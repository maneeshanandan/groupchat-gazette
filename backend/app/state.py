"""Process-wide application state (constructed once at startup)."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field

from app.ai.client import AIClient
from app.ai.gemini import GeminiProvider
from app.ai.provider import LLMProvider
from app.config import Settings
from app.crypto import Cipher
from app.db import Database
from app.pipeline.context import ChatContext
from app.services.jobs import JobRunner
from app.services.store import Store


@dataclass
class AppState:
    settings: Settings
    db: Database
    cipher: Cipher
    store: Store
    jobs: JobRunner
    ai: AIClient
    _contexts: OrderedDict[str, ChatContext] = field(default_factory=OrderedDict)

    def context(self, chat_id: str) -> ChatContext:
        ctx = self._contexts.get(chat_id)
        if ctx is not None:
            self._contexts.move_to_end(chat_id)
            return ctx
        chat, stats = self.store.load_chat(chat_id)
        ctx = ChatContext(chat_id=chat_id, chat=chat, stats=stats)
        self._contexts[chat_id] = ctx
        while len(self._contexts) > 6:
            self._contexts.popitem(last=False)
        return ctx

    def forget(self, chat_id: str) -> None:
        self._contexts.pop(chat_id, None)


def build_state(settings: Settings, provider: LLMProvider | None = None) -> AppState:
    """Create state. `provider` overrides the Gemini provider (used only by the test suite)."""
    db = Database(settings.db_path)
    cipher = Cipher(settings.data_encryption_key.get_secret_value())
    store = Store(db, cipher, settings.images_dir, settings.retention_hours)
    if provider is None and settings.ai_configured:
        provider = GeminiProvider(settings.gemini_api_key.get_secret_value(), settings.gemini_timeout_seconds)
    ai = AIClient(provider, settings, store.record_usage)
    return AppState(settings=settings, db=db, cipher=cipher, store=store, jobs=JobRunner(db), ai=ai)
