"""Upload, listing, inspection, statistics, evidence lookup, recovery links and deletion of chats."""

from __future__ import annotations

import logging
from typing import Annotated, Any

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, Response, UploadFile
from pydantic import BaseModel, Field

from app.parsing.models import DateOrder, MessageType
from app.parsing.upload import extract_chat_text
from app.parsing.whatsapp import ChatParseError, parse_whatsapp_export
from app.pipeline.ask import forget_index
from app.services.sample import open_sample
from app.services.store import ChatRecord

from .deps import SESSION_COOKIE, current_owner, ensure_owner, get_state, require_chat

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chats"])


def chat_summary(record: ChatRecord) -> dict[str, Any]:
    meta = record.meta
    return {
        "id": record.id,
        "title": meta["title"],
        "chat_type": record.chat_type,
        "message_count": record.message_count,
        "participant_count": record.participant_count,
        "participants": [
            {"id": p["id"], "ref": f"P{i + 1}", "name": p["name"], "message_count": p["message_count"]}
            for i, p in enumerate(meta["participants"])
        ],
        "first_message_at": meta["first_timestamp"],
        "last_message_at": meta["last_timestamp"],
        "parse_report": meta["report"],
        "created_at": record.created_at,
        "expires_at": record.expires_at,
        "is_sample": bool(meta.get("sample")),
    }


def _bad_request(code: str, message: str, status: int = 400) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


@router.post("/chats", status_code=201)
async def upload_chat(
    request: Request,
    response: Response,
    file: Annotated[UploadFile, File()],
    consent: Annotated[bool, Form()] = False,
    date_order: Annotated[DateOrder | None, Form()] = None,
) -> dict[str, Any]:
    state = get_state(request)
    if not consent:
        raise _bad_request(
            "consent_required", "Please confirm you have permission to upload and analyse this conversation."
        )
    limit = state.settings.max_upload_bytes
    data = await file.read(limit + 1)
    try:
        decoded = extract_chat_text(file.filename or "", data, limit)
        chat = parse_whatsapp_export(
            decoded.text, date_order=date_order, encoding=decoded.encoding, max_messages=state.settings.max_messages
        )
    except ChatParseError as exc:
        status = 413 if exc.code == "too_large" else 422 if exc.code not in ("unsupported_type",) else 415
        raise _bad_request(exc.code, str(exc), status) from exc
    finally:
        del data  # raw upload never persisted
    owner = ensure_owner(request, response)
    record = state.store.create_chat(owner, chat)
    log.info("chat %s created: %d messages, %d participants", record.id, record.message_count, record.participant_count)
    return chat_summary(record)


@router.post("/chats/sample", status_code=201)
def open_sample_chat(request: Request, response: Response) -> dict[str, Any]:
    """Give the caller their own copy of the synthetic sample chat, with its pre-generated analyses."""
    record = open_sample(get_state(request).store, ensure_owner(request, response))
    log.info("sample chat %s opened", record.id)
    return chat_summary(record)


@router.get("/chats")
def list_chats(request: Request) -> dict[str, Any]:
    owner = current_owner(request)
    if owner is None:
        return {"chats": []}
    return {"chats": [chat_summary(r) for r in get_state(request).store.list_chats(owner)]}


@router.get("/chats/{chat_id}")
def get_chat(request: Request, chat_id: str) -> dict[str, Any]:
    record = require_chat(request, chat_id)
    summary = chat_summary(record)
    summary["artifacts"] = get_state(request).store.list_artifacts(chat_id)
    return summary


@router.get("/chats/{chat_id}/stats")
def get_stats(request: Request, chat_id: str) -> dict[str, Any]:
    require_chat(request, chat_id)
    ctx = get_state(request).context(chat_id)
    data = ctx.stats.model_dump()
    data["measured"] = True
    return data


@router.get("/chats/{chat_id}/messages")
def get_messages(
    request: Request,
    chat_id: str,
    ids: Annotated[str | None, Query(max_length=4000)] = None,
    around: Annotated[str | None, Query(max_length=20)] = None,
    radius: Annotated[int, Query(ge=0, le=25)] = 4,
) -> dict[str, Any]:
    """Evidence lookup: specific message ids, or a window around one message."""
    require_chat(request, chat_id)
    ctx = get_state(request).context(chat_id)
    selected = []
    if ids:
        for mid in ids.split(",")[:60]:
            m = ctx.by_id.get(mid.strip())
            if m is not None:
                selected.append(m)
    elif around:
        m = ctx.by_id.get(around)
        if m is None:
            raise _bad_request("not_found", "Message not found.", 404)
        selected = ctx.messages[max(0, m.index - radius) : m.index + radius + 1]
    else:
        raise _bad_request("missing_query", "Provide ids or around.")
    return {
        "messages": [
            {
                "id": m.id,
                "timestamp": m.timestamp.isoformat(timespec="minutes"),
                "sender_id": m.sender_id,
                "sender_name": ctx.name_of.get(m.sender_id or "", None),
                "text": m.text,
                "type": m.type.value,
                "media_kind": m.media_kind,
                "edited": m.edited,
                "is_system": m.type is MessageType.SYSTEM,
            }
            for m in selected
        ]
    }


@router.get("/chats/{chat_id}/usage")
def get_usage(request: Request, chat_id: str) -> dict[str, Any]:
    require_chat(request, chat_id)
    return get_state(request).store.usage_summary(chat_id)


@router.delete("/chats/{chat_id}", status_code=204)
def delete_chat(request: Request, chat_id: str) -> Response:
    require_chat(request, chat_id)
    state = get_state(request)
    state.store.delete_chat(chat_id)
    state.forget(chat_id)
    forget_index(chat_id)
    log.info("chat %s deleted by owner", chat_id)
    return Response(status_code=204)


@router.delete("/session", status_code=204)
def delete_session(request: Request) -> Response:
    owner = current_owner(request)
    state = get_state(request)
    if owner is not None:
        for record in state.store.list_chats(owner):
            state.forget(record.id)
            forget_index(record.id)
        state.store.delete_owner(owner)
    resp = Response(status_code=204)
    resp.delete_cookie(SESSION_COOKIE, path="/")
    return resp


RECOVER_INVALID = {"code": "not_found", "message": "This recovery link is not valid, or the chat has expired."}


class RecoverRequest(BaseModel):
    token: str = Field(min_length=20, max_length=64)


@router.post("/chats/{chat_id}/recovery")
def get_recovery_token(request: Request, chat_id: str) -> dict[str, str]:
    """The chat's recovery token (owner only). The same token is returned every time."""
    require_chat(request, chat_id)
    return {"token": get_state(request).store.recovery_token(chat_id)}


@router.post("/recover")
def recover_chat(request: Request, response: Response, body: RecoverRequest) -> dict[str, str]:
    """Move the chat a recovery token belongs to into the caller's session (creating one if needed)."""
    if not body.token.isascii():
        raise HTTPException(404, detail=RECOVER_INVALID)
    state = get_state(request)
    owner = ensure_owner(request, response)
    chat_id = state.store.recover_chat(body.token, owner)
    if chat_id is None:
        raise HTTPException(404, detail=RECOVER_INVALID)
    log.info("chat %s recovered into a session", chat_id)
    return {"chat_id": chat_id}
