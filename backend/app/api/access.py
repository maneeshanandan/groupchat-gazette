"""Optional shared access code for hosted deployments (ACCESS_CODE). Unset: the gate is off."""

from __future__ import annotations

import hashlib
import hmac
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
    if not code:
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
