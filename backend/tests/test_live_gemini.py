"""Live end-to-end test against the real Gemini API. Skipped unless run with `-m live` and GEMINI_API_KEY set.

    .venv/bin/pytest -m live -s tests/test_live_gemini.py

Uses a small synthetic Hinglish/English group chat (test fixture, not user data). Costs a few cents.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app

from .conftest import make_settings, run
from .test_api import synthetic_chat

pytestmark = pytest.mark.live


# Real model calls: a full stage with retries can take minutes.
LIVE_TIMEOUT = 600


@pytest.fixture
def live_client(tmp_path):
    real = get_settings()
    if not real.ai_configured:
        pytest.skip("GEMINI_API_KEY not configured")
    # Use the models configured in backend/.env (make_settings ignores .env).
    settings = make_settings(
        tmp_path,
        gemini_api_key=real.gemini_api_key,
        gemini_model_analysis=real.gemini_model_analysis,
        gemini_model_fast=real.gemini_model_fast,
        gemini_model_image=real.gemini_model_image,
        gemini_max_retries=3,
        chunk_target_tokens=24_000,
    )
    with TestClient(create_app(settings)) as c:
        yield c


def _english(text: str) -> bool:
    return not re.search(r"[ऀ-ॿ]", text)  # no Devanagari in generated prose


def test_live_end_to_end(live_client: TestClient) -> None:
    c = live_client
    r = c.post("/api/chats", files={"file": ("chat.txt", synthetic_chat(160), "text/plain")}, data={"consent": "true"})
    chat = r.json()
    cid, pid = chat["id"], chat["participants"][0]["id"]

    job = run(c, cid, {"kind": "roasts", "participant_id": pid, "config": {"depth": "quick"}}, timeout=LIVE_TIMEOUT)
    assert job["status"] == "succeeded", job
    profile = c.get(f"/api/chats/{cid}/artifacts/profile", params={"subject": pid}).json()
    assert profile["data"]["archetype_title"] and _english(" ".join(profile["data"]["narrative"]))
    behaviour = c.get(f"/api/chats/{cid}/artifacts/behaviour", params={"subject": pid}).json()
    assert behaviour["data"]["observations"], behaviour["qa"]

    for body in (
        {"kind": "group"},
        {"kind": "universe", "universe": {"universe": "sitcom", "tone": "comedy"}, "config": {"depth": "quick"}},
        {"kind": "lore"},
        {"kind": "wrapped_group"},
    ):
        job = run(c, cid, body, timeout=LIVE_TIMEOUT) if body else None
        assert job and job["status"] == "succeeded", (body, job)

    r = c.post(f"/api/chats/{cid}/ask", json={"question": "What do they keep planning?"})
    assert r.status_code == 200, r.text
    print("\nUSAGE", c.get(f"/api/chats/{cid}/usage").json())
