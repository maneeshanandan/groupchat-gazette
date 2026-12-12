"""Module B — Pass 4: group analysis and on-demand pair analysis."""

from __future__ import annotations

from typing import Any

from app.ai.prompts import load_prompt
from app.parsing.models import Message
from app.schemas.ai import GroupProfile, PairReport
from app.services.jobs import PipelineError
from app.services.store import Artifact

from .chunking import participant_windows
from .context import compact_json, estimate_tokens
from .engine import Engine
from .intelligence import ensure_intelligence, intelligence_digest, notes_for
from .validation import QAReport, sanitize


def existing_profiles(engine: Engine) -> dict[str, Any]:
    """Summaries of any personality profiles already generated (never triggers new ones)."""
    out: dict[str, Any] = {}
    for p in engine.ctx.chat.participants:
        art = engine.store.get_artifact(engine.chat_id, "profile", p.id)
        if art is not None:
            d = art.payload["data"]
            out[engine.ctx.ref_of[p.id]] = {
                "archetype": d["archetype_title"],
                "summary": d["archetype_summary"],
                "group_role": d["group_role"]["title"],
                "signature": d["signature_sentence"],
            }
    return out


async def ensure_group(engine: Engine, *, force: bool = False) -> tuple[GroupProfile, Artifact]:
    ctx, ai = engine.ctx, engine.ai
    intel, intel_art = await ensure_intelligence(engine)
    tmpl = load_prompt("group")
    key = {"prompt": tmpl.version, "intel": intel_art.id, "model": ai.model_for(tmpl.tier)}

    async def build() -> tuple[dict[str, Any], str, str]:
        engine.progress.add(1, "Analysing the group dynamic")
        result, meta = await ai.structured(
            "group",
            {
                "chat_type": ctx.chat.chat_type.value,
                "roster": ctx.roster_text(),
                "facts": compact_json(engine.group_facts()),
                "intelligence": compact_json(intelligence_digest(intel)),
                "profiles": compact_json(existing_profiles(engine)) or "{}",
            },
            GroupProfile,
            chat_id=engine.chat_id,
        )
        report = QAReport()
        sanitize(result, ctx, report)
        result.awards = [a for a in result.awards if a.participant]
        unsupported = [a for a in result.awards if not a.message_ids]
        for a in unsupported:
            report.add(a.title, "UNSUPPORTED", "Award had no valid evidence.", "python", "removed")
        result.awards = [a for a in result.awards if a.message_ids]
        result.pairs = [p for p in result.pairs if len(p.participants) == 2]
        engine.progress.advance("Group analysis ready")
        return {"data": result.model_dump(), "qa": report.model_dump()}, meta.prompt_version, meta.model_id

    art = await engine.cached("group", "", key, build, force=force)
    return GroupProfile.model_validate(art.payload["data"]), art


def _pair_messages(engine: Engine, a: str, b: str, budget: int) -> list[Message]:
    msgs = engine.ctx.messages
    keep: set[int] = set()
    for i in range(1, len(msgs)):
        x, y = msgs[i - 1].sender_id, msgs[i].sender_id
        if {x, y} == {a, b}:
            keep.update(range(max(0, i - 2), min(len(msgs), i + 2)))
    ordered = [msgs[i] for i in sorted(keep)]
    if not ordered:
        return []
    # Even sample across the timeline if over budget.
    total = sum(estimate_tokens(engine.ctx.render(m)) for m in ordered)
    if total <= budget:
        return ordered
    step = total / budget
    return [m for i, m in enumerate(ordered) if int(i % max(1, round(step))) == 0]


async def ensure_pair(engine: Engine, a: str, b: str, *, force: bool = False) -> Artifact:
    engine.require_participant(a)
    engine.require_participant(b)
    if a == b:
        raise PipelineError("invalid_pair", "Pick two different people.")
    a, b = sorted((a, b))
    ctx, ai = engine.ctx, engine.ai
    intel, intel_art = await ensure_intelligence(engine)
    tmpl = load_prompt("pair")
    key = {"prompt": tmpl.version, "intel": intel_art.id, "model": ai.model_for(tmpl.tier)}

    async def build() -> tuple[dict[str, Any], str, str]:
        msgs = _pair_messages(engine, a, b, engine.settings.chunk_target_tokens)
        if not msgs:
            # Fall back to each person's own context windows when they never directly exchange messages.
            wa, _ = participant_windows(ctx, a, engine.settings.chunk_target_tokens // 2, 1)
            wb, _ = participant_windows(ctx, b, engine.settings.chunk_target_tokens // 2, 1)
            msgs = sorted(
                {m.index: m for m in (wa[0] if wa else []) + (wb[0] if wb else [])}.values(), key=lambda m: m.index
            )
        engine.progress.add(1, f"Comparing {ctx.name_of[a]} and {ctx.name_of[b]}")
        facts = {ctx.ref_of[a]: engine.participant_facts(a), ctx.ref_of[b]: engine.participant_facts(b)}
        replies = {
            f"{ctx.ref_of[i.from_id]}->{ctx.ref_of[i.to_id]}": i.replies
            for i in engine.stats.interactions
            if {i.from_id, i.to_id} == {a, b}
        }
        facts["direct_replies"] = replies
        result, meta = await ai.structured(
            "pair",
            {
                "a_name": ctx.name_of[a],
                "a_ref": ctx.ref_of[a],
                "b_name": ctx.name_of[b],
                "b_ref": ctx.ref_of[b],
                "facts": compact_json(facts),
                "notes": notes_for(intel, ctx.ref_of[a]) + "\n" + notes_for(intel, ctx.ref_of[b]),
                "transcript": ctx.transcript(msgs),
            },
            PairReport,
            chat_id=engine.chat_id,
        )
        report = QAReport()
        sanitize(result, ctx, report)
        engine.progress.advance("Pair analysis ready")
        return (
            {"data": result.model_dump(), "qa": report.model_dump(), "pair": [ctx.ref_of[a], ctx.ref_of[b]]},
            meta.prompt_version,
            meta.model_id,
        )

    return await engine.cached("pair", f"{a}|{b}", key, build, force=force)
