"""Encrypted persistence for chats, analysis artifacts, AI usage and images."""

from __future__ import annotations

import hashlib
import secrets
import shutil
import threading
import uuid
from collections import OrderedDict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from app.ai.provider import Usage
from app.analytics.stats import ChatStats, compute_stats
from app.crypto import Cipher
from app.db import Database
from app.parsing.models import ParsedChat


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


@dataclass(slots=True)
class ChatRecord:
    id: str
    owner_id: str
    created_at: str
    expires_at: str
    chat_type: str
    message_count: int
    participant_count: int
    meta: dict[str, Any]


@dataclass(slots=True)
class Artifact:
    id: str
    kind: str
    subject: str
    cache_key: str
    prompt_version: str
    schema_version: str
    model_id: str
    config_hash: str
    created_at: str
    payload: dict[str, Any]


class Store:
    def __init__(self, db: Database, cipher: Cipher, images_dir: Path, retention_hours: int) -> None:
        self.db = db
        self.cipher = cipher
        self.images_dir = images_dir
        self.retention = timedelta(hours=retention_hours)
        self._cache: OrderedDict[str, tuple[ParsedChat, ChatStats]] = OrderedDict()
        self._cache_lock = threading.Lock()

    # ------------------------------------------------------------------ chats
    def create_chat(self, owner_id: str, chat: ParsedChat, *, sample: bool = False) -> ChatRecord:
        chat_id = new_id("chat")
        meta, rows = chat.to_storage()
        if sample:
            meta["sample"] = True
        created = datetime.now(UTC)
        expires = created + self.retention
        msg_count = sum(1 for m in chat.messages if m.is_participant_message)
        with self.db.tx() as conn:
            conn.execute(
                "INSERT INTO chats (id, owner_id, created_at, expires_at, chat_type, message_count, participant_count, meta, messages)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    chat_id,
                    owner_id,
                    created.isoformat(timespec="seconds"),
                    expires.isoformat(timespec="seconds"),
                    chat.chat_type.value,
                    msg_count,
                    len(chat.participants),
                    self.cipher.encrypt_json(meta),
                    self.cipher.encrypt_json(rows),
                ),
            )
        return ChatRecord(
            chat_id,
            owner_id,
            created.isoformat(timespec="seconds"),
            expires.isoformat(timespec="seconds"),
            chat.chat_type.value,
            msg_count,
            len(chat.participants),
            meta,
        )

    def get_chat_record(self, chat_id: str, owner_id: str) -> ChatRecord | None:
        row = self.db.fetchone(
            "SELECT id, owner_id, created_at, expires_at, chat_type, message_count, participant_count, meta"
            " FROM chats WHERE id = ? AND owner_id = ?",
            (chat_id, owner_id),
        )
        if row is None:
            return None
        return ChatRecord(
            row["id"],
            row["owner_id"],
            row["created_at"],
            row["expires_at"],
            row["chat_type"],
            row["message_count"],
            row["participant_count"],
            self.cipher.decrypt_json(row["meta"]),
        )

    def list_chats(self, owner_id: str) -> list[ChatRecord]:
        rows = self.db.fetchall(
            "SELECT id, owner_id, created_at, expires_at, chat_type, message_count, participant_count, meta"
            " FROM chats WHERE owner_id = ? ORDER BY created_at DESC",
            (owner_id,),
        )
        return [
            ChatRecord(
                r["id"],
                r["owner_id"],
                r["created_at"],
                r["expires_at"],
                r["chat_type"],
                r["message_count"],
                r["participant_count"],
                self.cipher.decrypt_json(r["meta"]),
            )
            for r in rows
        ]

    def load_chat(self, chat_id: str) -> tuple[ParsedChat, ChatStats]:
        """Decrypt and rebuild a chat (+ deterministic stats). Caller must have checked ownership."""
        with self._cache_lock:
            if chat_id in self._cache:
                self._cache.move_to_end(chat_id)
                return self._cache[chat_id]
        row = self.db.fetchone("SELECT meta, messages FROM chats WHERE id = ?", (chat_id,))
        if row is None:
            raise KeyError(chat_id)
        chat = ParsedChat.from_storage(self.cipher.decrypt_json(row["meta"]), self.cipher.decrypt_json(row["messages"]))
        stats = compute_stats(chat)
        with self._cache_lock:
            self._cache[chat_id] = (chat, stats)
            while len(self._cache) > 6:
                self._cache.popitem(last=False)
        return chat, stats

    def chat_exists(self, chat_id: str) -> bool:
        return self.db.fetchone("SELECT 1 FROM chats WHERE id = ?", (chat_id,)) is not None

    def delete_chat(self, chat_id: str) -> None:
        with self.db.tx() as conn:
            conn.execute("DELETE FROM chats WHERE id = ?", (chat_id,))  # cascades to artifacts/jobs/usage/images
        with self._cache_lock:
            self._cache.pop(chat_id, None)
        folder = self._image_folder(chat_id)
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)

    def delete_owner(self, owner_id: str) -> int:
        ids = [r["id"] for r in self.db.fetchall("SELECT id FROM chats WHERE owner_id = ?", (owner_id,))]
        for cid in ids:
            self.delete_chat(cid)
        return len(ids)

    # ------------------------------------------------------------------ recovery
    def recovery_token(self, chat_id: str) -> str:
        """Return the chat's recovery token, creating it on first use. Caller must have checked ownership."""
        with self.db.tx() as conn:
            row = conn.execute("SELECT token FROM chat_recovery WHERE chat_id = ?", (chat_id,)).fetchone()
            if row is not None:
                return self.cipher.decrypt(row["token"]).decode("ascii")
            token = secrets.token_urlsafe(32)
            conn.execute(
                "INSERT INTO chat_recovery (chat_id, token_hash, token, created_at) VALUES (?,?,?,?)",
                (chat_id, _token_hash(token), self.cipher.encrypt(token.encode("ascii")), now_iso()),
            )
            return token

    def recover_chat(self, token: str, owner_id: str) -> str | None:
        """Move the unexpired chat a recovery token belongs to into ``owner_id``'s session; return its id."""
        with self.db.tx() as conn:
            row = conn.execute(
                "SELECT c.id FROM chat_recovery r JOIN chats c ON c.id = r.chat_id"
                " WHERE r.token_hash = ? AND c.expires_at >= ?",
                (_token_hash(token), now_iso()),
            ).fetchone()
            if row is None:
                return None
            conn.execute("UPDATE chats SET owner_id = ? WHERE id = ?", (owner_id, row["id"]))
            return str(row["id"])

    def expired_chat_ids(self) -> list[str]:
        return [r["id"] for r in self.db.fetchall("SELECT id FROM chats WHERE expires_at < ?", (now_iso(),))]

    # ------------------------------------------------------------------ artifacts
    def get_artifact(self, chat_id: str, kind: str, subject: str = "") -> Artifact | None:
        row = self.db.fetchone(
            "SELECT * FROM artifacts WHERE chat_id = ? AND kind = ? AND subject = ?", (chat_id, kind, subject)
        )
        if row is None:
            return None
        return Artifact(
            row["id"].partition("@")[0],  # see seed_artifact
            row["kind"],
            row["subject"],
            row["cache_key"],
            row["prompt_version"],
            row["schema_version"],
            row["model_id"],
            row["config_hash"],
            row["created_at"],
            self.cipher.decrypt_json(row["payload"]),
        )

    def list_artifacts(self, chat_id: str) -> list[dict[str, Any]]:
        rows = self.db.fetchall(
            "SELECT id, kind, subject, prompt_version, model_id, config_hash, created_at FROM artifacts WHERE chat_id = ?",
            (chat_id,),
        )
        return [dict(r) for r in rows]

    def put_artifact(
        self,
        chat_id: str,
        kind: str,
        subject: str,
        *,
        cache_key: str,
        prompt_version: str,
        schema_version: str,
        model_id: str,
        config_hash: str,
        payload: dict[str, Any],
    ) -> Artifact:
        art_id = new_id("art")
        created = now_iso()
        with self.db.tx() as conn:
            conn.execute(
                "INSERT INTO artifacts (id, chat_id, kind, subject, cache_key, prompt_version, schema_version, model_id,"
                " config_hash, created_at, payload) VALUES (?,?,?,?,?,?,?,?,?,?,?)"
                " ON CONFLICT(chat_id, kind, subject) DO UPDATE SET id=excluded.id, cache_key=excluded.cache_key,"
                " prompt_version=excluded.prompt_version, schema_version=excluded.schema_version, model_id=excluded.model_id,"
                " config_hash=excluded.config_hash, created_at=excluded.created_at, payload=excluded.payload",
                (
                    art_id,
                    chat_id,
                    kind,
                    subject,
                    cache_key,
                    prompt_version,
                    schema_version,
                    model_id,
                    config_hash,
                    created,
                    self.cipher.encrypt_json(payload),
                ),
            )
        return Artifact(
            art_id, kind, subject, cache_key, prompt_version, schema_version, model_id, config_hash, created, payload
        )

    def seed_artifact(self, chat_id: str, art: dict[str, Any]) -> None:
        """Copy a pre-generated artifact into a chat, keeping its original id, cache key and creation time.

        Downstream cache keys hash upstream artifact ids, so the id must survive the copy. Rows need unique ids,
        so the chat id is appended after "@" and removed again in get_artifact.
        """
        self.db.execute(
            "INSERT INTO artifacts (id, chat_id, kind, subject, cache_key, prompt_version, schema_version, model_id,"
            " config_hash, created_at, payload) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                f"{art['id']}@{chat_id}",
                chat_id,
                art["kind"],
                art["subject"],
                art["cache_key"],
                art["prompt_version"],
                art["schema_version"],
                art["model_id"],
                art["config_hash"],
                art["created_at"],
                self.cipher.encrypt_json(art["payload"]),
            ),
        )

    # ------------------------------------------------------------------ usage
    def record_usage(
        self, chat_id: str | None, prompt_id: str, usage: Usage, ok: bool, code: str | None, cost: float | None
    ) -> None:
        if chat_id is not None and not self.chat_exists(chat_id):
            chat_id = None  # chat deleted mid-job
        self.db.execute(
            "INSERT INTO ai_usage (chat_id, prompt_id, model_id, input_tokens, output_tokens, thinking_tokens, images,"
            " cost_usd, duration_ms, ok, error_code, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                chat_id,
                prompt_id,
                usage.model_id,
                usage.input_tokens,
                usage.output_tokens,
                usage.thinking_tokens,
                usage.images,
                cost or 0.0,
                usage.duration_ms,
                1 if ok else 0,
                code,
                now_iso(),
            ),
        )

    def usage_summary(self, chat_id: str) -> dict[str, Any]:
        rows = self.db.fetchall(
            "SELECT model_id, COUNT(*) AS calls, SUM(ok) AS ok_calls, SUM(input_tokens) AS input_tokens,"
            " SUM(output_tokens) AS output_tokens, SUM(thinking_tokens) AS thinking_tokens, SUM(images) AS images,"
            " SUM(cost_usd) AS cost_usd FROM ai_usage WHERE chat_id = ? GROUP BY model_id",
            (chat_id,),
        )
        models = [dict(r) for r in rows]
        return {
            "models": models,
            "total_calls": sum(m["calls"] for m in models),
            "total_cost_usd": round(sum(m["cost_usd"] or 0 for m in models), 4),
            "note": "Estimated at published paid-tier prices; free-tier usage is not billed.",
        }

    # ------------------------------------------------------------------ images
    def _image_folder(self, chat_id: str) -> Path:
        # chat_id is server-generated (chat_<hex>); never derived from user input.
        return self.images_dir / chat_id

    def save_image(
        self, chat_id: str, universe_key: str, target: str, data: bytes, mime: str, model_id: str, prompt_version: str
    ) -> str:
        folder = self._image_folder(chat_id)
        folder.mkdir(parents=True, exist_ok=True)
        file_name = secrets.token_hex(16) + ".bin"
        (folder / file_name).write_bytes(self.cipher.encrypt(data))
        image_id = new_id("img")
        old = self.db.fetchone(
            "SELECT file_name FROM images WHERE chat_id = ? AND universe_key = ? AND target = ?",
            (chat_id, universe_key, target),
        )
        with self.db.tx() as conn:
            conn.execute(
                "DELETE FROM images WHERE chat_id = ? AND universe_key = ? AND target = ?",
                (chat_id, universe_key, target),
            )
            conn.execute(
                "INSERT INTO images (id, chat_id, universe_key, target, file_name, mime_type, model_id, prompt_version, created_at)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (image_id, chat_id, universe_key, target, file_name, mime, model_id, prompt_version, now_iso()),
            )
        if old is not None:
            (folder / old["file_name"]).unlink(missing_ok=True)
        return image_id

    def list_images(self, chat_id: str, universe_key: str) -> list[dict[str, Any]]:
        rows = self.db.fetchall(
            "SELECT id, target, created_at, model_id FROM images WHERE chat_id = ? AND universe_key = ?",
            (chat_id, universe_key),
        )
        return [dict(r) for r in rows]

    def read_image(self, chat_id: str, image_id: str) -> tuple[bytes, str] | None:
        row = self.db.fetchone(
            "SELECT file_name, mime_type FROM images WHERE id = ? AND chat_id = ?", (image_id, chat_id)
        )
        if row is None:
            return None
        path = self._image_folder(chat_id) / row["file_name"]
        if not path.is_file():
            return None
        return self.cipher.decrypt(path.read_bytes()), row["mime_type"]
