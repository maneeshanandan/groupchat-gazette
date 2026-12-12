"""FastAPI application entry point.

Run (from backend/):  .venv/bin/uvicorn --factory app.main:app_factory --reload --port 8000
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ai.provider import LLMProvider
from app.api import access, analysis, chats, system
from app.api.access import client_key, has_access, public_limit, requires_access
from app.config import Settings, get_settings
from app.logging_setup import configure_logging
from app.pipeline.ask import forget_index
from app.state import AppState, build_state

log = logging.getLogger("app")
CLEANUP_INTERVAL_SECONDS = 30 * 60


class ConfigurationError(RuntimeError):
    pass


def purge_expired(state: AppState) -> int:
    ids = state.store.expired_chat_ids()
    for cid in ids:
        state.store.delete_chat(cid)
        state.forget(cid)
        forget_index(cid)
    if ids:
        log.info("retention: deleted %d expired chat(s)", len(ids))
    return len(ids)


async def _cleanup_loop(state: AppState) -> None:
    while True:
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)
        try:
            purge_expired(state)
        except Exception:
            log.exception("retention cleanup failed")


def create_app(settings: Settings | None = None, provider: LLMProvider | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging()
    problems = settings.config_errors()
    if problems:
        raise ConfigurationError("Configuration problems:\n- " + "\n- ".join(problems))

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        state = build_state(settings, provider)
        app.state.app_state = state
        recovered = state.jobs.recover()
        if recovered:
            log.info("marked %d interrupted job(s) as failed", recovered)
        purge_expired(state)
        if not state.ai.configured:
            log.warning("GEMINI_API_KEY is not set: uploads and statistics work, AI features return ai_not_configured")
        cleanup = asyncio.create_task(_cleanup_loop(state))
        yield
        cleanup.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await cleanup
        await state.jobs.shutdown()
        state.db.close()

    app = FastAPI(
        title="Groupchat Gazette API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs" if settings.environment != "production" else None,
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.allowed_origins.split(",") if o.strip()],
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def access_gate(request: Request, call_next):  # type: ignore[no-untyped-def]
        if requires_access(request.url.path) and not has_access(request, settings):
            return JSONResponse(
                {"error": {"code": "access_required", "message": "Enter the access code to use this app."}},
                status_code=401,
            )
        limited = public_limit(request.method, request.url.path, client_key(request), settings)
        if limited:
            return JSONResponse({"error": limited}, status_code=429)
        return await call_next(request)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith("/api/chats"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, dict) else {"code": "error", "message": str(exc.detail)}
        return JSONResponse({"error": detail}, status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = [".".join(str(p) for p in e.get("loc", [])[1:]) for e in exc.errors()]
        return JSONResponse(
            {"error": {"code": "invalid_request", "message": "The request was invalid.", "fields": fields}},
            status_code=422,
        )

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error: %s", type(exc).__name__)
        return JSONResponse({"error": {"code": "internal_error", "message": "Something went wrong."}}, status_code=500)

    app.include_router(system.router)
    app.include_router(access.router)
    app.include_router(chats.router)
    app.include_router(analysis.router)
    return app


def app_factory() -> FastAPI:
    """Entry point for `uvicorn --factory app.main:app_factory`. Fails fast with a readable config message."""
    try:
        return create_app()
    except ConfigurationError as exc:
        raise SystemExit(str(exc)) from None
