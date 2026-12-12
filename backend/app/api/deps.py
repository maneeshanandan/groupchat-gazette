"""Request dependencies: application state, anonymous session ownership and chat access control."""

from __future__ import annotations

import hashlib
import secrets

from fastapi import HTTPException, Request, Response

from app.services.store import ChatRecord
from app.state import AppState

SESSION_COOKIE = "ycu_session"
SESSION_MAX_AGE = 60 * 60 * 24 * 30


def get_state(request: Request) -> AppState:
    state: AppState = request.app.state.app_state
    return state


def _owner_from_token(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def current_owner(request: Request) -> str | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token or len(token) > 128 or not token.isascii():
        return None
    return _owner_from_token(token)


def ensure_owner(request: Request, response: Response) -> str:
    """Return the session owner id, creating an anonymous session cookie if needed."""
    owner = current_owner(request)
    if owner is not None:
        return owner
    token = secrets.token_urlsafe(32)
    state = get_state(request)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=state.settings.cookie_secure,
        path="/",
    )
    return _owner_from_token(token)


def require_chat(request: Request, chat_id: str) -> ChatRecord:
    """Return the chat only if it belongs to the caller's session; otherwise 404 (no existence leak)."""
    owner = current_owner(request)
    if owner is None or not chat_id.startswith("chat_") or len(chat_id) > 64:
        raise HTTPException(404, detail={"code": "not_found", "message": "Chat not found."})
    record = get_state(request).store.get_chat_record(chat_id, owner)
    if record is None:
        raise HTTPException(404, detail={"code": "not_found", "message": "Chat not found."})
    return record
