"""The built-in sample chat: an invented conversation plus analyses generated from it ahead of time.

`export.txt` is synthetic (no real people). `analysis.json` is real pipeline output, written by
`scripts/build_sample.py`; it is never hand-edited or faked. Each visitor gets a private copy that they can
regenerate, ask questions about or delete like any other chat.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.parsing.models import ParsedChat
from app.parsing.whatsapp import parse_whatsapp_export

from .store import ChatRecord, Store

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "data" / "sample"
EXPORT_PATH = SAMPLE_DIR / "export.txt"
ANALYSIS_PATH = SAMPLE_DIR / "analysis.json"


def parse_sample() -> ParsedChat:
    return parse_whatsapp_export(EXPORT_PATH.read_text(encoding="utf-8"))


@lru_cache
def sample_artifacts() -> list[dict[str, Any]]:
    artifacts: list[dict[str, Any]] = json.loads(ANALYSIS_PATH.read_text(encoding="utf-8"))["artifacts"]
    return artifacts


def open_sample(store: Store, owner_id: str) -> ChatRecord:
    """Return the owner's sample chat, creating it on first use."""
    for record in store.list_chats(owner_id):
        if record.meta.get("sample"):
            return record
    record = store.create_chat(owner_id, parse_sample(), sample=True)
    for art in sample_artifacts():
        store.seed_artifact(record.id, art)
    return record
