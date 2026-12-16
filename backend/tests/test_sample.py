"""The built-in sample chat: pre-generated results, private copies, and cache keys that survive the copy."""

from __future__ import annotations

import json
import re

from fastapi.testclient import TestClient

from app.analytics.stats import compute_stats
from app.api.access import SAMPLES_PER_CLIENT_HOUR, public_limit
from app.pipeline.context import ChatContext
from app.pipeline.validation import humanise_refs
from app.services.sample import ANALYSIS_PATH, parse_sample, sample_artifacts
from scripts.export_showcase import OUT, export

from .conftest import make_settings


def test_bundle_matches_the_export() -> None:
    """Every cited message id in the bundle exists in the export it was generated from."""
    valid = {m.id for m in parse_sample().messages}
    cited: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "message_ids" and isinstance(value, list):
                    cited.update(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for art in sample_artifacts():
        walk(art["payload"]["data"] if "data" in art["payload"] else art["payload"])
    assert len(cited) > 50
    assert cited <= valid


def test_bundle_covers_every_section() -> None:
    people = {p.id for p in parse_sample().participants}
    have = {(a["kind"], a["subject"]) for a in json.loads(ANALYSIS_PATH.read_text("utf-8"))["artifacts"]}
    for pid in people:
        assert {("profile", pid), ("roasts", pid), ("wrapped_individual", pid), ("matches", f"{pid}:all")} <= have
    assert {
        ("group", ""),
        ("lore", ""),
        ("wrapped_group", ""),
        ("universe", "anime:comedy"),
        ("ask_history", ""),
    } <= have


def test_sample_opens_with_results_and_without_ai(unconfigured_client: TestClient) -> None:
    c = unconfigured_client
    r = c.post("/api/chats/sample")
    assert r.status_code == 201, r.text
    chat = r.json()
    assert chat["is_sample"] is True
    group = c.get(f"/api/chats/{chat['id']}/artifacts/group")
    assert group.status_code == 200
    assert "@" not in group.json()["id"]
    assert c.get(f"/api/chats/{chat['id']}/stats").json()["total_messages"] == chat["message_count"]
    assert len(c.get(f"/api/chats/{chat['id']}/ask").json()["items"]) >= 3
    # Opening it again returns the same copy instead of piling up duplicates.
    assert c.post("/api/chats/sample").json()["id"] == chat["id"]
    assert len(c.get("/api/chats").json()["chats"]) == 1


def test_each_visitor_gets_a_private_copy(client: TestClient) -> None:
    first = client.post("/api/chats/sample").json()["id"]
    client.cookies.clear()
    second = client.post("/api/chats/sample").json()["id"]
    assert first != second
    assert client.get(f"/api/chats/{first}").status_code == 404
    assert client.delete(f"/api/chats/{second}").status_code == 204


def test_public_mode_caps_sample_opens_separately(tmp_path) -> None:
    settings = make_settings(tmp_path, public_mode=True, public_uploads_per_client_hour=1)
    for _ in range(SAMPLES_PER_CLIENT_HOUR):
        assert public_limit("POST", "/api/chats/sample", "sample-cap-test", settings) is None
    blocked = public_limit("POST", "/api/chats/sample", "sample-cap-test", settings)
    assert blocked and blocked["code"] == "rate_limited"
    assert public_limit("POST", "/api/chats", "sample-cap-test", settings) is None


def test_inline_evidence_ids_are_removed_from_prose() -> None:
    chat = parse_sample()
    ctx = ChatContext(chat_id="chat_x", chat=chat, stats=compute_stats(chat))
    assert humanise_refs("He names birds (o1), often (m12, m14).", ctx) == "He names birds, often."
    assert humanise_refs("A model (o-ring) costs (more).", ctx) == "A model (o-ring) costs (more)."


def test_bundle_prose_has_no_internal_ids() -> None:
    assert not re.search(r"\((?:o|m)\d+[),]", ANALYSIS_PATH.read_text("utf-8"))


def test_static_showcase_matches_the_sample() -> None:
    """The showcase file must be re-exported (scripts.export_showcase) whenever the sample changes."""
    stored = json.loads(OUT.read_text("utf-8"))
    fresh = export()
    for part in ("stats", "ask", "messages", "artifacts"):
        assert stored[part] == fresh[part], f"{part} is out of date"
