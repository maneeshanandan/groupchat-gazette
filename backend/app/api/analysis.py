"""Analysis jobs, artifacts, Ask AI and images."""

from __future__ import annotations

import logging
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field, field_validator

from app.ai.errors import AIError
from app.pipeline.ask import ask
from app.pipeline.engine import Engine
from app.pipeline.group import ensure_group, ensure_pair
from app.pipeline.images import ImageTarget, generate_image
from app.pipeline.intelligence import ensure_intelligence
from app.pipeline.people import ensure_behaviour, ensure_matches, ensure_profile, ensure_roasts
from app.pipeline.recap import ensure_group_wrapped, ensure_individual_wrapped, ensure_lore
from app.pipeline.universe import ensure_universe
from app.schemas.config import AnalysisConfig, MatchCategory, UniverseOptions
from app.services.jobs import PipelineError, Progress
from app.state import AppState

from .deps import get_state, require_chat

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["analysis"])

Kind = Literal[
    "intelligence",
    "behaviour",
    "profile",
    "roasts",
    "matches",
    "group",
    "pair",
    "universe",
    "wrapped_group",
    "wrapped_individual",
    "lore",
]
PARTICIPANT_KINDS = {"behaviour", "profile", "roasts", "matches", "pair", "wrapped_individual"}


class AnalysisRequest(BaseModel):
    kind: Kind
    participant_id: str | None = Field(default=None, max_length=40)
    other_participant_id: str | None = Field(default=None, max_length=40)
    config: AnalysisConfig = Field(default_factory=AnalysisConfig)
    universe: UniverseOptions | None = None
    category: MatchCategory = "all"
    force: bool = False


def subject_for(req: AnalysisRequest) -> str:
    if req.kind in ("behaviour", "profile", "roasts", "wrapped_individual"):
        return req.participant_id or ""
    if req.kind == "matches":
        return f"{req.participant_id}:{req.category}"
    if req.kind == "pair":
        return "|".join(sorted([req.participant_id or "", req.other_participant_id or ""]))
    if req.kind == "universe":
        return (req.universe or UniverseOptions()).key
    return ""


def _engine(state: AppState, chat_id: str, progress: Progress) -> Engine:
    return Engine(state.ai, state.store, state.context(chat_id), progress, state.settings)


async def _run(state: AppState, chat_id: str, req: AnalysisRequest, progress: Progress) -> None:
    e = _engine(state, chat_id, progress)
    pid = req.participant_id or ""
    match req.kind:
        case "intelligence":
            await ensure_intelligence(e, force=req.force)
        case "behaviour":
            await ensure_behaviour(e, pid, req.config.depth, force=req.force)
        case "profile":
            await ensure_profile(e, pid, req.config, force=req.force)
        case "roasts":
            await ensure_roasts(e, pid, req.config, force=req.force)
        case "matches":
            await ensure_matches(e, pid, req.config, req.category, force=req.force)
        case "group":
            await ensure_group(e, force=req.force)
        case "pair":
            await ensure_pair(e, pid, req.other_participant_id or "", force=req.force)
        case "universe":
            await ensure_universe(e, req.universe or UniverseOptions(), req.config, force=req.force)
        case "wrapped_group":
            await ensure_group_wrapped(e, force=req.force)
        case "wrapped_individual":
            await ensure_individual_wrapped(e, pid, req.config, force=req.force)
        case "lore":
            await ensure_lore(e, force=req.force)


def _err(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


@router.post("/chats/{chat_id}/analysis", status_code=202)
async def start_analysis(request: Request, chat_id: str, req: AnalysisRequest) -> dict[str, Any]:
    require_chat(request, chat_id)
    state = get_state(request)
    if not state.ai.configured:
        raise _err(
            503, "ai_not_configured", "AI analysis isn't configured yet: GEMINI_API_KEY is missing on the server."
        )
    if req.kind in PARTICIPANT_KINDS:
        ctx = state.context(chat_id)
        ids = [req.participant_id] + ([req.other_participant_id] if req.kind == "pair" else [])
        if any(i not in ctx.name_of for i in ids):
            raise _err(422, "unknown_participant", "That participant isn't in this chat.")
    if (
        req.kind == "universe"
        and req.universe
        and req.universe.universe == "custom"
        and not req.universe.custom_description
    ):
        raise _err(422, "missing_description", "Describe your custom universe first.")
    subject = subject_for(req)
    params = req.model_dump(mode="json")
    if params.get("universe") and params["universe"].get("custom_description"):
        params["universe"]["custom_description"] = "(provided)"  # keep free text out of plaintext job rows

    async def fn(progress: Progress) -> None:
        await _run(state, chat_id, req, progress)

    job = state.jobs.submit(chat_id, req.kind, subject, params, fn)
    return {"job": job}


@router.get("/jobs/{job_id}")
def get_job(request: Request, job_id: str) -> dict[str, Any]:
    state = get_state(request)
    job = state.jobs.get(job_id) if job_id.startswith("job_") else None
    if job is None:
        raise _err(404, "not_found", "Job not found.")
    require_chat(request, job["chat_id"])  # ownership via the chat
    return {"job": job}


@router.get("/chats/{chat_id}/jobs")
def list_jobs(request: Request, chat_id: str) -> dict[str, Any]:
    require_chat(request, chat_id)
    return {"jobs": get_state(request).jobs.list_for_chat(chat_id)}


@router.get("/chats/{chat_id}/artifacts/{kind}")
def get_artifact(
    request: Request, chat_id: str, kind: str, subject: Annotated[str, Query(max_length=200)] = ""
) -> dict[str, Any]:
    require_chat(request, chat_id)
    state = get_state(request)
    art = state.store.get_artifact(chat_id, kind, subject)
    if art is None:
        raise _err(404, "not_generated", "This hasn't been generated yet.")
    return {
        "id": art.id,
        "kind": art.kind,
        "subject": art.subject,
        "created_at": art.created_at,
        "prompt_version": art.prompt_version,
        "schema_version": art.schema_version,
        "model_id": art.model_id,
        **art.payload,
    }


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)

    @field_validator("question")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()


@router.post("/chats/{chat_id}/ask")
async def ask_question(request: Request, chat_id: str, req: AskRequest) -> dict[str, Any]:
    require_chat(request, chat_id)
    state = get_state(request)
    if not state.ai.configured:
        raise _err(503, "ai_not_configured", "AI isn't configured yet: GEMINI_API_KEY is missing on the server.")
    progress = Progress(lambda *_: None)
    try:
        entry = await ask(_engine(state, chat_id, progress), req.question)
    except AIError as exc:
        raise _err(502 if exc.code != "ai_not_configured" else 503, exc.code, str(exc)) from exc
    except PipelineError as exc:
        raise _err(422, exc.code, str(exc)) from exc
    return {"entry": entry}


@router.get("/chats/{chat_id}/ask")
def ask_history(request: Request, chat_id: str) -> dict[str, Any]:
    require_chat(request, chat_id)
    art = get_state(request).store.get_artifact(chat_id, "ask_history", "")
    return {"items": art.payload["items"] if art else []}


class ImageRequest(BaseModel):
    universe_key: str = Field(max_length=80)
    target: ImageTarget
    ref: str | None = Field(default=None, max_length=10)


@router.post("/chats/{chat_id}/images", status_code=202)
async def start_image(request: Request, chat_id: str, req: ImageRequest) -> dict[str, Any]:
    require_chat(request, chat_id)
    state = get_state(request)
    if not state.ai.configured:
        raise _err(503, "ai_not_configured", "AI isn't configured yet: GEMINI_API_KEY is missing on the server.")
    if state.store.get_artifact(chat_id, "universe", req.universe_key) is None:
        raise _err(422, "universe_missing", "Generate the fictional universe first.")

    async def fn(progress: Progress) -> None:
        await generate_image(_engine(state, chat_id, progress), req.universe_key, req.target, req.ref)

    subject = f"{req.universe_key}:{req.target}:{req.ref or ''}"
    return {"job": state.jobs.submit(chat_id, "image", subject, req.model_dump(), fn)}


@router.get("/chats/{chat_id}/images")
def list_images(request: Request, chat_id: str, universe_key: Annotated[str, Query(max_length=80)]) -> dict[str, Any]:
    require_chat(request, chat_id)
    return {"images": get_state(request).store.list_images(chat_id, universe_key)}


@router.get("/chats/{chat_id}/images/{image_id}")
def get_image(request: Request, chat_id: str, image_id: str) -> Response:
    require_chat(request, chat_id)
    found = get_state(request).store.read_image(chat_id, image_id)
    if found is None:
        raise _err(404, "not_found", "Image not found.")
    data, mime = found
    return Response(content=data, media_type=mime, headers={"Cache-Control": "private, max-age=3600"})
