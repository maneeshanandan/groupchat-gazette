"""Analysis engine core: caching, locking, progress and shared fact builders.

Stage implementations live in sibling modules and are exposed as Engine methods. Each stage caches
its artifact under (chat, kind, subject) with a cache key derived from prompt versions, schema
version, models, configuration and upstream artifact ids — so changing roast intensity or the
fictional universe reuses all upstream analysis.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from app.ai.client import AIClient
from app.analytics.stats import ChatStats, participant_stats
from app.schemas.ai import SCHEMA_VERSION
from app.schemas.config import config_hash
from app.services.jobs import PipelineError, Progress
from app.services.store import Artifact, Store

from .context import ChatContext

log = logging.getLogger(__name__)

_LOCKS: dict[tuple[str, str, str], asyncio.Lock] = {}


def _lock(chat_id: str, kind: str, subject: str) -> asyncio.Lock:
    key = (chat_id, kind, subject)
    if key not in _LOCKS:
        _LOCKS[key] = asyncio.Lock()
    return _LOCKS[key]


BuildResult = tuple[dict[str, Any], str, str]  # payload, prompt_version(s), model_id(s)


class Engine:
    def __init__(self, ai: AIClient, store: Store, ctx: ChatContext, progress: Progress, settings: Any) -> None:
        self.ai = ai
        self.store = store
        self.ctx = ctx
        self.progress = progress
        self.settings = settings

    @property
    def chat_id(self) -> str:
        return self.ctx.chat_id

    @property
    def stats(self) -> ChatStats:
        return self.ctx.stats

    async def cached(
        self,
        kind: str,
        subject: str,
        key_parts: dict[str, Any],
        build: Callable[[], Awaitable[BuildResult]],
        *,
        force: bool = False,
    ) -> Artifact:
        cache_key = config_hash({"kind": kind, "schema": SCHEMA_VERSION, **key_parts})
        async with _lock(self.chat_id, kind, subject):
            existing = self.store.get_artifact(self.chat_id, kind, subject)
            if existing is not None and existing.cache_key == cache_key and not force:
                return existing
            if not self.ai.configured:
                from app.ai.errors import not_configured

                raise not_configured()
            payload, prompt_version, model_id = await build()
            if not self.store.chat_exists(self.chat_id):
                raise PipelineError("chat_deleted", "This chat was deleted while the analysis was running.")
            return self.store.put_artifact(
                self.chat_id,
                kind,
                subject,
                cache_key=cache_key,
                prompt_version=prompt_version,
                schema_version=SCHEMA_VERSION,
                model_id=model_id,
                config_hash=config_hash(key_parts.get("config", {})),
                payload=payload,
            )

    # ------------------------------------------------------------------ facts given to the model
    def require_participant(self, pid: str) -> None:
        if pid not in self.ctx.name_of:
            raise PipelineError("unknown_participant", "That participant isn't in this chat.")

    def participant_facts(self, pid: str) -> dict[str, Any]:
        ps = participant_stats(self.stats, pid)
        if ps is None:
            return {}
        return {
            "messages": ps.messages,
            "share_of_messages_pct": round(ps.share * 100, 1),
            "words": ps.words,
            "avg_words_per_message": ps.avg_words_per_message,
            "media_shared": ps.media,
            "deleted_messages": ps.deleted,
            "questions_asked": ps.questions,
            "links_shared": ps.links,
            "emoji_total": ps.emoji_total,
            "top_emojis": [e.key for e in ps.top_emojis[:5]],
            "top_phrases": [p.phrase for p in ps.top_phrases[:6]],
            "busiest_hour": f"{ps.busiest_hour:02d}:00",
            "messages_between_midnight_and_5am": ps.night_messages,
            "conversations_started": ps.conversation_starts,
            "median_reply_minutes": ps.median_reply_minutes,
            "bursts_of_3plus_messages": ps.bursts,
            "first_message": ps.first_message_at,
            "last_message": ps.last_message_at,
            "active_days": ps.active_days,
        }

    def group_facts(self) -> dict[str, Any]:
        s = self.stats
        return {
            "total_messages": s.total_messages,
            "participants": len(s.participants),
            "first_message": s.first_message_at,
            "last_message": s.last_message_at,
            "span_days": s.span_days,
            "active_days": s.active_days,
            "busiest_day": s.busiest_day.model_dump() if s.busiest_day else None,
            "busiest_hour": f"{s.busiest_hour:02d}:00",
            "longest_daily_streak": s.longest_streak_days,
            "conversation_sessions": s.sessions_count,
            "top_emojis": [e.key for e in s.top_emojis[:8]],
            "top_recurring_phrases": [p.phrase for p in s.top_phrases[:12]],
            "messages_by_participant": {self.ctx.ref_of[p.participant_id]: p.messages for p in s.participants},
        }
