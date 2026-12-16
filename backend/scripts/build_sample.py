"""Regenerate the sample chat's analyses with real Gemini calls (costs a little API credit).

    .venv/bin/python -m scripts.build_sample

Runs the normal pipeline on the synthetic export and writes app/data/sample/analysis.json. Work is kept in
data/sample-build/, so a run stopped by a quota or network error continues where it left off. Rerun it after
changing the export, a prompt version, the output schema or the models.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any

from app.config import REPO_DIR, get_settings
from app.pipeline.ask import ask
from app.pipeline.engine import Engine
from app.pipeline.group import ensure_group, ensure_pair
from app.pipeline.people import ensure_matches, ensure_profile, ensure_roasts
from app.pipeline.recap import ensure_group_wrapped, ensure_individual_wrapped, ensure_lore
from app.pipeline.universe import ensure_universe
from app.schemas.config import DEFAULT_CONFIG, UniverseOptions
from app.services.jobs import Progress
from app.services.sample import ANALYSIS_PATH, parse_sample
from app.state import build_state

OWNER = "sample-build"
QUESTIONS = [
    "What does Dev do for a living?",  # not in the chat: shows the honest "not enough evidence" answer
    "Why does Dev know so much about pigeons?",
    "Has Kabir ever been on time?",
]


async def main() -> None:
    settings = get_settings().model_copy(update={"data_dir": REPO_DIR / "data" / "sample-build"})
    if not settings.ai_configured:
        raise SystemExit("GEMINI_API_KEY is not set in backend/.env")
    state = build_state(settings)
    store = state.store
    chats = store.list_chats(OWNER)
    record = chats[0] if chats else store.create_chat(OWNER, parse_sample())
    engine = Engine(state.ai, store, state.context(record.id), Progress(lambda *_: None), settings)
    people = [p["id"] for p in record.meta["participants"]]

    steps: list[tuple[str, Callable[[], Awaitable[Any]]]] = []
    for n, pid in enumerate(people, 1):
        steps += [
            (f"P{n} profile", lambda pid=pid: ensure_profile(engine, pid, DEFAULT_CONFIG)),  # type: ignore[misc]
            (f"P{n} roasts", lambda pid=pid: ensure_roasts(engine, pid, DEFAULT_CONFIG)),  # type: ignore[misc]
            (f"P{n} matches", lambda pid=pid: ensure_matches(engine, pid, DEFAULT_CONFIG, "all")),  # type: ignore[misc]
            (f"P{n} wrapped", lambda pid=pid: ensure_individual_wrapped(engine, pid, DEFAULT_CONFIG)),  # type: ignore[misc]
        ]
    steps += [
        ("group", lambda: ensure_group(engine)),
        ("pair", lambda: ensure_pair(engine, people[0], people[1])),
        ("universe anime", lambda: ensure_universe(engine, UniverseOptions(), DEFAULT_CONFIG)),
        ("universe sitcom", lambda: ensure_universe(engine, UniverseOptions(universe="sitcom"), DEFAULT_CONFIG)),
        ("wrapped group", lambda: ensure_group_wrapped(engine)),
        ("lore", lambda: ensure_lore(engine)),
    ]
    for label, step in steps:
        await step()
        print("done:", label, flush=True)

    history = store.get_artifact(record.id, "ask_history", "")
    asked = {item["question"] for item in history.payload["items"]} if history else set()
    for question in QUESTIONS:
        if question not in asked:
            await ask(engine, question)
    print("done: ask", flush=True)

    artifacts = []
    for row in store.list_artifacts(record.id):
        art = store.get_artifact(record.id, row["kind"], row["subject"])
        assert art is not None
        artifacts.append({name: getattr(art, name) for name in art.__slots__})
    artifacts.sort(key=lambda a: (a["kind"], a["subject"]))
    ANALYSIS_PATH.write_text(json.dumps({"artifacts": artifacts}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    usage = store.usage_summary(record.id)
    print(f"wrote {len(artifacts)} artifacts; {usage['total_calls']} calls, about ${usage['total_cost_usd']}")


if __name__ == "__main__":
    asyncio.run(main())
