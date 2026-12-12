"""In-process background job runner with state persisted in SQLite.

Progress values are real: stages register the number of AI calls they are about to make and advance
as each completes. Jobs interrupted by a restart are marked failed (never silently "succeeded").
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.ai.errors import AIError
from app.db import Database

from .store import new_id, now_iso

log = logging.getLogger(__name__)


class Progress:
    def __init__(self, on_change: Callable[[int, int, str], None]) -> None:
        self.total = 0
        self.done = 0
        self.label = "Queued"
        self._on_change = on_change
        self._last_flush = 0.0

    def _flush(self, force: bool = False) -> None:
        now = time.monotonic()
        if force or now - self._last_flush > 0.4:
            self._last_flush = now
            self._on_change(self.done, max(self.total, self.done), self.label)

    def add(self, n: int, label: str | None = None) -> None:
        self.total += n
        if label:
            self.label = label
        self._flush(force=True)

    def advance(self, label: str | None = None, n: int = 1) -> None:
        self.done += n
        if label:
            self.label = label
        self._flush()

    def stage(self, label: str) -> None:
        self.label = label
        self._flush(force=True)


class PipelineError(RuntimeError):
    """User-safe failure raised by pipeline stages."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


JobFn = Callable[[Progress], Awaitable[None]]


class JobRunner:
    def __init__(self, db: Database) -> None:
        self.db = db
        self._tasks: set[asyncio.Task[None]] = set()

    def recover(self) -> int:
        cur = self.db.execute(
            "UPDATE jobs SET status='failed', error_code='interrupted',"
            " error_message='The server restarted while this was running. Please retry.', updated_at=?"
            " WHERE status IN ('queued','running')",
            (now_iso(),),
        )
        return cur.rowcount

    def active_job(self, chat_id: str, kind: str, subject: str) -> dict[str, Any] | None:
        row = self.db.fetchone(
            "SELECT * FROM jobs WHERE chat_id=? AND kind=? AND subject=? AND status IN ('queued','running')"
            " ORDER BY created_at DESC LIMIT 1",
            (chat_id, kind, subject),
        )
        return self._row(row) if row else None

    def get(self, job_id: str) -> dict[str, Any] | None:
        row = self.db.fetchone("SELECT * FROM jobs WHERE id=?", (job_id,))
        return self._row(row) if row else None

    def list_for_chat(self, chat_id: str, limit: int = 30) -> list[dict[str, Any]]:
        rows = self.db.fetchall("SELECT * FROM jobs WHERE chat_id=? ORDER BY created_at DESC LIMIT ?", (chat_id, limit))
        return [self._row(r) for r in rows]

    @staticmethod
    def _row(row: Any) -> dict[str, Any]:
        d = dict(row)
        d["params"] = json.loads(d["params"])
        return d

    def submit(self, chat_id: str, kind: str, subject: str, params: dict[str, Any], fn: JobFn) -> dict[str, Any]:
        existing = self.active_job(chat_id, kind, subject)
        if existing is not None:
            return existing
        job_id = new_id("job")
        ts = now_iso()
        self.db.execute(
            "INSERT INTO jobs (id, chat_id, kind, subject, params, status, created_at, updated_at, progress_label)"
            " VALUES (?,?,?,?,?,'queued',?,?, 'Queued')",
            (job_id, chat_id, kind, subject, json.dumps(params), ts, ts),
        )
        task = asyncio.create_task(self._run(job_id, fn), name=f"job:{job_id}")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        job = self.get(job_id)
        assert job is not None
        return job

    def _update(self, job_id: str, **fields: Any) -> None:
        fields["updated_at"] = now_iso()
        cols = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE jobs SET {cols} WHERE id=?", (*fields.values(), job_id))

    async def _run(self, job_id: str, fn: JobFn) -> None:
        progress = Progress(
            lambda d, t, label: self._update(job_id, progress_done=d, progress_total=t, progress_label=label)
        )
        self._update(job_id, status="running", progress_label="Starting")
        started = time.monotonic()
        try:
            await fn(progress)
        except (AIError, PipelineError) as exc:
            log.warning("job %s failed: %s", job_id, exc.code)
            self._safe_update(job_id, status="failed", error_code=exc.code, error_message=str(exc))
        except Exception:
            log.exception("job %s crashed", job_id)
            self._safe_update(
                job_id,
                status="failed",
                error_code="internal_error",
                error_message="Something went wrong while generating this. Please retry.",
            )
        else:
            log.info("job %s succeeded in %.1fs", job_id, time.monotonic() - started)
            self._safe_update(
                job_id,
                status="succeeded",
                progress_done=max(progress.total, progress.done),
                progress_total=max(progress.total, progress.done),
                progress_label="Done",
            )

    def _safe_update(self, job_id: str, **fields: Any) -> None:
        try:
            self._update(job_id, **fields)
        except Exception:  # chat (and its jobs) may have been deleted mid-run
            log.info("job %s could not be updated (deleted?)", job_id)

    async def shutdown(self) -> None:
        for t in list(self._tasks):
            t.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
