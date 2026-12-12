from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api import access
from app.main import create_app

from .conftest import FIXTURES, make_settings


@pytest.fixture(autouse=True)
def _reset_throttle() -> Iterator[None]:
    access.throttle = access._Throttle()
    access.limiter = access._Limiter()
    yield


def gated(tmp_path: Path, code: str = "mango lassi tuesday", key: str | None = None) -> TestClient:
    overrides: dict[str, object] = {"access_code": SecretStr(code)}
    if key:
        overrides["data_encryption_key"] = SecretStr(key)
    return TestClient(create_app(make_settings(tmp_path, **overrides)))


def upload(c: TestClient):
    data = (FIXTURES / "ios_group.txt").read_bytes()
    return c.post("/api/chats", files={"file": ("c.txt", data, "text/plain")}, data={"consent": "true"})


def test_gate_off_by_default(client: TestClient) -> None:
    assert client.get("/api/access").json() == {"required": False, "granted": True}
    assert client.get("/api/chats").status_code == 200


def test_gate_blocks_everything_but_health_and_access(tmp_path: Path) -> None:
    with gated(tmp_path) as c:
        assert c.get("/api/health").status_code == 200
        assert c.get("/api/access").json() == {"required": True, "granted": False}
        for r in (c.get("/api/chats"), c.get("/api/meta"), upload(c), c.get("/api/openapi.json")):
            assert r.status_code == 401 and r.json()["error"]["code"] == "access_required"


def test_right_code_grants_access(tmp_path: Path) -> None:
    with gated(tmp_path) as c:
        r = c.post("/api/access", json={"code": "  mango lassi tuesday "})
        assert r.status_code == 200 and "gg_access" in r.cookies
        assert c.get("/api/access").json()["granted"] is True
        assert upload(c).status_code == 201


def test_wrong_codes_are_throttled(tmp_path: Path) -> None:
    with gated(tmp_path) as c:
        for _ in range(access.MAX_FAILURES_PER_CLIENT):
            r = c.post("/api/access", json={"code": "guess"})
            assert r.status_code == 401 and r.json()["error"]["code"] == "access_denied"
        # Even the right code is refused while throttled.
        r = c.post("/api/access", json={"code": "mango lassi tuesday"})
        assert r.status_code == 429 and r.json()["error"]["code"] == "too_many_attempts"


def test_changing_the_code_invalidates_old_cookies(tmp_path: Path) -> None:
    from app.crypto import generate_key

    key = generate_key()
    with gated(tmp_path, "old code", key) as c:
        c.post("/api/access", json={"code": "old code"})
        cookie = c.cookies.get("gg_access")
    with gated(tmp_path / "b", "new code", key) as c2:
        c2.cookies.set("gg_access", cookie)
        assert c2.get("/api/chats").status_code == 401


def public(tmp_path: Path, **overrides: object) -> TestClient:
    settings = make_settings(tmp_path, access_code=SecretStr("ignored in public mode"), public_mode=True, **overrides)
    return TestClient(create_app(settings))


def test_public_mode_needs_no_code(tmp_path: Path) -> None:
    with public(tmp_path) as c:
        assert c.get("/api/access").json() == {"required": False, "granted": True}
        assert upload(c).status_code == 201


def test_public_mode_caps_uploads_per_visitor(tmp_path: Path) -> None:
    with public(tmp_path, public_uploads_per_client_hour=2) as c:
        assert upload(c).status_code == 201
        assert upload(c).status_code == 201
        r = upload(c)
        assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"
        # Reading is never capped.
        assert c.get("/api/chats").status_code == 200


def test_public_mode_caps_ai_per_visitor_and_per_day(tmp_path: Path) -> None:
    with public(tmp_path, public_ai_per_client_hour=2, public_ai_per_day=3) as c:
        ask = {"question": "who talks most?"}
        for _ in range(2):
            assert c.post("/api/chats/nope/ask", json=ask).status_code != 429
        assert c.post("/api/chats/nope/ask", json=ask).status_code == 429
        # Another visitor still has an hourly allowance, until the daily total runs out.
        other = {"cf-connecting-ip": "203.0.113.9"}
        assert c.post("/api/chats/nope/ask", json=ask, headers=other).status_code != 429
        r = c.post("/api/chats/nope/analysis", json={}, headers=other)
        assert r.status_code == 429 and "today" in r.json()["error"]["message"]


def test_caps_are_off_outside_public_mode(client: TestClient) -> None:
    for _ in range(12):
        assert upload(client).status_code == 201
