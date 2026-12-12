"""Health check and public configuration metadata."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

from app.ai.prompts import all_prompt_versions
from app.schemas.config import (
    DEFAULT_CONFIG,
    STORY_TONE_GUIDE,
    STORY_TONE_LABEL,
    UNIVERSE_GUIDE,
    UNIVERSE_LABEL,
)

from .deps import get_state

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health(request: Request) -> dict[str, Any]:
    state = get_state(request)
    db_ok = state.db.ping()
    try:
        state.cipher.decrypt(state.cipher.encrypt(b"ok"))
        enc_ok = True
    except Exception:
        enc_ok = False
    return {
        "status": "ok" if db_ok and enc_ok else "degraded",
        "database": "ok" if db_ok else "error",
        "encryption": "ok" if enc_ok else "error",
        "ai_configured": state.ai.configured,
    }


@router.get("/meta")
def meta(request: Request) -> dict[str, Any]:
    state = get_state(request)
    return {
        **state.settings.public_summary(),
        # Same source of truth as /api/health: whether the AI client can actually make calls.
        "ai_configured": state.ai.configured,
        "default_config": DEFAULT_CONFIG.model_dump(),
        "universes": [
            {"key": k, "label": UNIVERSE_LABEL[k], "description": UNIVERSE_GUIDE.get(k, "Describe your own world.")}
            for k in UNIVERSE_LABEL
        ],
        "story_tones": [
            {"key": k, "label": v, "description": STORY_TONE_GUIDE[k]} for k, v in STORY_TONE_LABEL.items()
        ],
        "prompt_versions": all_prompt_versions(),
    }
