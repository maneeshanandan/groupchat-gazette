"""Write the sample chat as one JSON file for the static showcase site (no server, no AI).

    .venv/bin/python -m scripts.export_showcase

The file holds the API's own responses for the built-in sample, so the showcase shows exactly what the app shows.
Rerun it after scripts.build_sample.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import REPO_DIR, Settings
from app.crypto import generate_key
from app.main import create_app
from app.services.sample import parse_sample, sample_artifacts

OUT = REPO_DIR / "frontend" / "showcase" / "data.json"
CHAT_ID = "sample"


def export() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            data_dir=Path(tmp),
            data_encryption_key=SecretStr(generate_key()),
            gemini_api_key=SecretStr(""),
        )
        with TestClient(create_app(settings)) as client:

            def get(path: str, **params: str) -> Any:
                r = client.get(path, params=params)
                r.raise_for_status()
                return r.json()

            chat_id = client.post("/api/chats/sample").json()["id"]
            base = f"/api/chats/{chat_id}"
            ids = [m.id for m in parse_sample().messages]
            messages: list[Any] = []
            for i in range(0, len(ids), 50):
                messages += get(f"{base}/messages", ids=",".join(ids[i : i + 50]))["messages"]
            chat = get(base)
            chat.pop("artifacts")
            return {
                "meta": get("/api/meta"),
                "chat": {**chat, "id": CHAT_ID},
                "stats": get(f"{base}/stats"),
                "usage": get(f"{base}/usage"),
                "ask": get(f"{base}/ask"),
                "messages": messages,
                "artifacts": {
                    f"{a['kind']}|{a['subject']}": get(f"{base}/artifacts/{a['kind']}", subject=a["subject"])
                    for a in sample_artifacts()
                    if a["kind"] != "ask_history"
                },
            }


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(export(), ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")
    print(f"wrote {OUT.relative_to(REPO_DIR)} ({OUT.stat().st_size // 1024} KB)")
