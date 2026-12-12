from __future__ import annotations

import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.crypto import generate_key
from app.main import create_app

from .fake_provider import FakeProvider

FIXTURES = Path(__file__).parent / "fixtures"


def make_settings(tmp_path: Path, **overrides: object) -> Settings:
    base: dict[str, object] = {
        "environment": "test",
        "data_dir": tmp_path / "data",
        "data_encryption_key": SecretStr(generate_key()),
        "gemini_api_key": SecretStr(""),
        "gemini_max_retries": 1,
        "chunk_target_tokens": 2_000,
    }
    base.update(overrides)
    return Settings(_env_file=None, **base)  # type: ignore[call-arg]


@pytest.fixture
def fake() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def client(tmp_path: Path, fake: FakeProvider) -> Iterator[TestClient]:
    app = create_app(make_settings(tmp_path), provider=fake)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def unconfigured_client(tmp_path: Path) -> Iterator[TestClient]:
    app = create_app(make_settings(tmp_path))
    with TestClient(app) as c:
        yield c


def upload(client: TestClient, name: str = "android_us_12h.txt", consent: bool = True) -> dict:
    data = (FIXTURES / name).read_bytes()
    r = client.post("/api/chats", files={"file": (name, data, "text/plain")}, data={"consent": str(consent).lower()})
    assert r.status_code == 201, r.text
    return r.json()


def wait_job(client: TestClient, job_id: str, timeout: float = 20) -> dict:
    end = time.time() + timeout
    while time.time() < end:
        job = client.get(f"/api/jobs/{job_id}").json()["job"]
        if job["status"] in ("succeeded", "failed"):
            return job
        time.sleep(0.05)
    raise AssertionError("job timed out")


def run(client: TestClient, chat_id: str, body: dict, timeout: float = 20) -> dict:
    r = client.post(f"/api/chats/{chat_id}/analysis", json=body)
    assert r.status_code == 202, r.text
    return wait_job(client, r.json()["job"]["id"], timeout=timeout)
