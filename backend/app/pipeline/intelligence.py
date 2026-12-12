"""Pass 1 — Conversation intelligence: chunked extraction + hierarchical merge."""

from __future__ import annotations

import asyncio
from typing import Any

from app.ai.prompts import load_prompt
from app.schemas.ai import ConversationIntelligence
from app.services.store import Artifact

from .chunking import chunk_chat
from .context import compact_json
from .engine import Engine
from .validation import QAReport, sanitize

MERGE_FANIN = 6


def _dump(intel: ConversationIntelligence) -> dict[str, Any]:
    return intel.model_dump(exclude_defaults=True)


async def ensure_intelligence(engine: Engine, *, force: bool = False) -> tuple[ConversationIntelligence, Artifact]:
    ctx, ai, settings = engine.ctx, engine.ai, engine.settings
    chunk_prompt, merge_prompt = load_prompt("intelligence_chunk"), load_prompt("intelligence_merge")
    key = {
        "prompts": [chunk_prompt.version, merge_prompt.version],
        "models": [ai.model_for(chunk_prompt.tier), ai.model_for(merge_prompt.tier)],
        "chunk_tokens": settings.chunk_target_tokens,
        "overlap": settings.chunk_overlap_messages,
    }

    async def build() -> tuple[dict[str, Any], str, str]:
        chunks = chunk_chat(ctx, settings.chunk_target_tokens, settings.chunk_overlap_messages)
        merges = 0
        n = len(chunks)
        while n > 1:
            n = (n + MERGE_FANIN - 1) // MERGE_FANIN
            merges += n
        engine.progress.add(len(chunks) + merges, "Reading the conversation")
        roster = ctx.roster_text()
        report = QAReport()

        async def run_chunk(i: int) -> ConversationIntelligence:
            ch = chunks[i]
            result, _ = await ai.structured(
                "intelligence_chunk",
                {
                    "chunk_number": str(i + 1),
                    "chunk_count": str(len(chunks)),
                    "chat_type": ctx.chat.chat_type.value,
                    "roster": roster,
                    "transcript": ctx.transcript(ch.messages, overlap_until=ch.overlap_until if i else None),
                },
                ConversationIntelligence,
                chat_id=engine.chat_id,
            )
            sanitize(result, ctx, report)
            engine.progress.advance(f"Read part {i + 1} of {len(chunks)}")
            return result

        partials = list(await asyncio.gather(*(run_chunk(i) for i in range(len(chunks)))))
        facts = compact_json(engine.group_facts())
        level = 0
        while len(partials) > 1:
            level += 1
            groups = [partials[i : i + MERGE_FANIN] for i in range(0, len(partials), MERGE_FANIN)]

            async def run_merge(
                group: list[ConversationIntelligence], idx: int, total: int
            ) -> ConversationIntelligence:
                if len(group) == 1:
                    engine.progress.advance()
                    return group[0]
                merged, _ = await ai.structured(
                    "intelligence_merge",
                    {
                        "chat_type": ctx.chat.chat_type.value,
                        "roster": roster,
                        "facts": facts,
                        "partials": compact_json([{"slice": n + 1, **_dump(p)} for n, p in enumerate(group)]),
                    },
                    ConversationIntelligence,
                    chat_id=engine.chat_id,
                )
                sanitize(merged, ctx, report)
                engine.progress.advance(f"Connecting the story ({idx + 1}/{total})")
                return merged

            partials = list(await asyncio.gather(*(run_merge(g, i, len(groups)) for i, g in enumerate(groups))))

        intel = partials[0]
        payload = {"data": intel.model_dump(), "qa": report.model_dump(), "chunks": len(chunks)}
        return payload, f"{chunk_prompt.version}+{merge_prompt.version}", "+".join(dict.fromkeys(key["models"]))

    art = await engine.cached("intelligence", "", key, build, force=force)
    return ConversationIntelligence.model_validate(art.payload["data"]), art


def evidence_ids_for(intel: ConversationIntelligence, ref: str) -> set[str]:
    ids: set[str] = set()
    for note in intel.participant_notes:
        if note.participant == ref:
            ids.update(note.message_ids)
    for coll in (intel.topics, intel.incidents, intel.running_jokes, intel.interaction_patterns):
        for item in coll:
            if ref in item.participants:
                ids.update(item.message_ids)
    return ids


def notes_for(intel: ConversationIntelligence, ref: str) -> str:
    lines = [f"- {n}" for note in intel.participant_notes if note.participant == ref for n in note.notes]
    jokes = [
        f"- running joke involving them: {j.name} — {j.description}"
        for j in intel.running_jokes
        if ref in j.participants
    ]
    return "\n".join(lines + jokes[:5]) or "(none)"


def intelligence_digest(intel: ConversationIntelligence, max_items: int = 12) -> dict[str, Any]:
    """Compact view for downstream prompts (keeps message ids for evidence)."""
    return {
        "summary": intel.summary,
        "language_notes": intel.language_notes,
        "topics": [t.model_dump() for t in intel.topics[:max_items]],
        "running_jokes": [j.model_dump() for j in intel.running_jokes[:max_items]],
        "incidents": [i.model_dump() for i in intel.incidents[:max_items]],
        "references": [r.model_dump() for r in intel.references[:max_items]],
        "nicknames": [n.model_dump() for n in intel.nicknames[:max_items]],
        "traditions": [t.model_dump() for t in intel.traditions[:max_items]],
        "interaction_patterns": [p.model_dump() for p in intel.interaction_patterns[:max_items]],
        "periods": [p.model_dump() for p in intel.periods],
        "participant_notes": [n.model_dump() for n in intel.participant_notes],
    }
