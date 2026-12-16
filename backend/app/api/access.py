"""Who may use a hosted app.

- ACCESS_CODE set: visitors must enter the shared code (the gate).
- PUBLIC_MODE=true: no code, but uploads and AI runs are capped per visitor and per day.
- Neither: local use, no gate and no caps.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import time
from collections import defaultdict, deque
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.config import Settings

from .deps import get_state

ACCESS_COOKIE = "gg_access"
ACCESS_MAX_AGE = 60 * 60 * 24 * 30
OPEN_PATHS = {"/api/health", "/api/access"}

# Failed attempts: per client and in total, within a sliding window.
WINDOW_SECONDS = 15 * 60
MAX_FAILURES_PER_CLIENT = 5
MAX_FAILURES_TOTAL = 50

router = APIRouter(prefix="/api", tags=["access"])


def access_token(settings: Settings) -> str | None:
    code = settings.access_code.get_secret_value()
    if not code or settings.public_mode:
        return None
    # Bound to the deployment's secret key, and changes whenever the code changes.
    key = settings.data_encryption_key.get_secret_value().encode()
    return hmac.new(key, code.encode(), hashlib.sha256).hexdigest()


def has_access(request: Request, settings: Settings) -> bool:
    token = access_token(settings)
    if token is None:
        return True
    return hmac.compare_digest(request.cookies.get(ACCESS_COOKIE, ""), token)


def requires_access(path: str) -> bool:
    return path.startswith("/api/") and path not in OPEN_PATHS


class _Throttle:
    def __init__(self) -> None:
        self.by_client: dict[str, deque[float]] = defaultdict(deque)
        self.total: deque[float] = deque()

    @staticmethod
    def _prune(q: deque[float], now: float) -> None:
        while q and now - q[0] > WINDOW_SECONDS:
            q.popleft()

    def blocked(self, client: str) -> bool:
        now = time.monotonic()
        self._prune(self.by_client[client], now)
        self._prune(self.total, now)
        return len(self.by_client[client]) >= MAX_FAILURES_PER_CLIENT or len(self.total) >= MAX_FAILURES_TOTAL

    def fail(self, client: str) -> None:
        now = time.monotonic()
        self.by_client[client].append(now)
        self.total.append(now)


throttle = _Throttle()


# Public mode caps -------------------------------------------------------------------------------------------------

HOUR = 60 * 60
DAY = 24 * HOUR
SAMPLES_PER_CLIENT_HOUR = 60  # no AI cost, so looser than uploads: many visitors can share one venue network
_AI_PATH = re.compile(r"^/api/chats/[^/]+/(analysis|ask|images)$")


class _Limiter:
    """Sliding-window counters, in memory (one backend process; a restart resets them)."""

    def __init__(self) -> None:
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int, window: float) -> bool:
        now = time.monotonic()
        q = self.hits[key]
        while q and now - q[0] > window:
            q.popleft()
        return len(q) < limit

    def add(self, *keys: str) -> None:
        now = time.monotonic()
        for key in keys:
            self.hits[key].append(now)


limiter = _Limiter()


def public_limit(method: str, path: str, client: str, settings: Settings) -> dict[str, str] | None:
    """In public mode, count a costly request; return an error body when over a cap, else None."""
    if not settings.public_mode or method != "POST":
        return None
    if path == "/api/chats":
        key = f"upload:{client}"
        if not limiter.allow(key, settings.public_uploads_per_client_hour, HOUR):
            return {"code": "rate_limited", "message": "Too many uploads from you this hour. Try again later."}
        limiter.add(key)
        return None
    if path == "/api/chats/sample":
        key = f"sample:{client}"
        if not limiter.allow(key, SAMPLES_PER_CLIENT_HOUR, HOUR):
            return {"code": "rate_limited", "message": "The sample was opened too often this hour. Try again later."}
        limiter.add(key)
        return None
    if _AI_PATH.match(path):
        key = f"ai:{client}"
        if not limiter.allow("ai:all", settings.public_ai_per_day, DAY):
            return {"code": "rate_limited", "message": "This app has hit its AI limit for today. Try again tomorrow."}
        if not limiter.allow(key, settings.public_ai_per_client_hour, HOUR):
            return {"code": "rate_limited", "message": "You've used your AI runs for this hour. Try again later."}
        limiter.add(key, "ai:all")
    return None


def client_key(request: Request) -> str:
    # Behind Cloudflare, CF-Connecting-IP is set by Cloudflare itself.
    return (
        request.headers.get("cf-connecting-ip")
        or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        or (request.client.host if request.client else "unknown")
    )


class AccessRequest(BaseModel):
    code: str = Field(min_length=1, max_length=200)


@router.get("/access")
def access_status(request: Request) -> dict[str, Any]:
    settings = get_state(request).settings
    return {"required": access_token(settings) is not None, "granted": has_access(request, settings)}


@router.post("/access")
def enter_access_code(request: Request, response: Response, req: AccessRequest) -> dict[str, Any]:
    settings = get_state(request).settings
    token = access_token(settings)
    if token is None:
        return {"required": False, "granted": True}
    client = client_key(request)
    if throttle.blocked(client):
        raise HTTPException(
            429, detail={"code": "too_many_attempts", "message": "Too many wrong codes. Try again in 15 minutes."}
        )
    if not hmac.compare_digest(req.code.strip().encode(), settings.access_code.get_secret_value().encode()):
        throttle.fail(client)
        raise HTTPException(401, detail={"code": "access_denied", "message": "That access code isn't right."})
    response.set_cookie(
        ACCESS_COOKIE,
        token,
        max_age=ACCESS_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )
    return {"required": True, "granted": True}
