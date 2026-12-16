"""Modules D and E — Chat Wrapped (narration over deterministic stats) and the Lore archive."""

from __future__ import annotations

import re
from typing import Any

from app.ai.prompts import load_prompt
from app.analytics.stats import participant_stats
from app.schemas.ai import GroupWrapped, IndividualWrapped, Lore, StatCaption
from app.schemas.config import AnalysisConfig
from app.services.store import Artifact

from .context import ChatContext, compact_json
from .engine import Engine
from .group import ensure_group
from .intelligence import ensure_intelligence, intelligence_digest
from .people import ensure_profile
from .validation import QAReport, has_digits, sanitize

GROUP_CAPTION_KEYS = [
    "total_messages",
    "busiest_day",
    "busiest_hour",
    "longest_streak",
    "top_emoji",
    "night_owl",
    "most_active",
    "top_phrase",
    "conversation_starter",
]
INDIVIDUAL_CAPTION_KEYS = ["messages", "busiest_hour", "top_emoji", "top_phrase", "reply_speed", "conversation_starts"]


def _known_names(ctx: ChatContext) -> tuple[str, ...]:
    return (ctx.chat.title or "", *(p.name for p in ctx.chat.participants))


def _clean_captions(
    captions: list[StatCaption], allowed: list[str], report: QAReport, known: tuple[str, ...] = ()
) -> list[StatCaption]:
    out = []
    for c in captions:
        if c.stat_key not in allowed:
            continue
        if has_digits(c.caption, known):
            report.add(
                f"caption:{c.stat_key}",
                "UNSUPPORTED",
                "Narration contained a number; numbers must come from the app.",
                "python",
                "removed",
            )
            continue
        out.append(c)
    return out


def drop_misattributed_captions(
    captions: list[StatCaption], facts: dict[str, Any], names: list[str], report: QAReport
) -> list[StatCaption]:
    """Remove a caption on a person's card (e.g. the night owl) that names only other people."""

    def mentions(text: str, name: str) -> bool:
        return re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text, re.IGNORECASE) is not None

    out = []
    for c in captions:
        fact = facts.get(c.stat_key)
        owner = fact.get("name") if isinstance(fact, dict) else None
        if owner and not mentions(c.caption, owner) and any(mentions(c.caption, n) for n in names if n != owner):
            report.add(f"caption:{c.stat_key}", "CONTRADICTED", "Caption was about someone else.", "python", "removed")
            continue
        out.append(c)
    return out


def group_wrapped_facts(engine: Engine) -> dict[str, Any]:
    s, ctx = engine.stats, engine.ctx
    by_msgs = max(s.participants, key=lambda p: p.messages)
    night = max(s.participants, key=lambda p: p.night_messages)
    starter = max(s.participants, key=lambda p: p.conversation_starts)
    return {
        "total_messages": s.total_messages,
        "busiest_day": s.busiest_day.model_dump() if s.busiest_day else None,
        "busiest_hour": f"{s.busiest_hour:02d}:00",
        "longest_streak": f"{s.longest_streak_days} days",
        "top_emoji": s.top_emojis[0].key if s.top_emojis else None,
        "night_owl": {
            "participant": ctx.ref_of[night.participant_id],
            "name": ctx.name_of[night.participant_id],
            "messages_after_midnight": night.night_messages,
        }
        if night.night_messages
        else None,
        "most_active": {
            "participant": ctx.ref_of[by_msgs.participant_id],
            "name": ctx.name_of[by_msgs.participant_id],
            "messages": by_msgs.messages,
        },
        "top_phrase": s.top_phrases[0].phrase if s.top_phrases else None,
        "conversation_starter": {
            "participant": ctx.ref_of[starter.participant_id],
            "name": ctx.name_of[starter.participant_id],
            "starts": starter.conversation_starts,
        },
        "first_message": s.first_message_at,
        "last_message": s.last_message_at,
    }


async def ensure_group_wrapped(engine: Engine, *, force: bool = False) -> Artifact:
    ctx, ai = engine.ctx, engine.ai
    intel, intel_art = await ensure_intelligence(engine)
    group, group_art = await ensure_group(engine)
    tmpl = load_prompt("wrapped_group")
    key = {"prompt": tmpl.version, "intel": intel_art.id, "group": group_art.id, "model": ai.model_for(tmpl.tier)}

    async def build() -> tuple[dict[str, Any], str, str]:
        engine.progress.add(1, "Wrapping your chat")
        eras = [f"{i}: {e.start_month}→{e.end_month}, {e.level}" for i, e in enumerate(engine.stats.eras)]
        result, meta = await ai.structured(
            "wrapped_group",
            {
                "facts": compact_json(group_wrapped_facts(engine)),
                "eras": "\n".join(eras) or "(single period)",
                "intelligence": compact_json(intelligence_digest(intel, max_items=8)),
                "group": compact_json(
                    {
                        "awards": [a.model_dump() for a in group.awards],
                        "archetype": group.archetype_title,
                        "identity": group.fictional_identity.model_dump(),
                    }
                ),
                "caption_keys": ", ".join(GROUP_CAPTION_KEYS),
            },
            GroupWrapped,
            chat_id=engine.chat_id,
        )
        report = QAReport()
        sanitize(result, ctx, report)
        result.stat_captions = _clean_captions(result.stat_captions, GROUP_CAPTION_KEYS, report, _known_names(ctx))
        result.stat_captions = drop_misattributed_captions(
            result.stat_captions, group_wrapped_facts(engine), [p.name for p in ctx.chat.participants], report
        )
        result.era_names = [e for e in result.era_names if 0 <= e.era_index < len(engine.stats.eras)]
        for field in ("headline", "year_in_one_sentence"):
            if has_digits(getattr(result, field), _known_names(ctx)):
                report.add(field, "WEAK_EVIDENCE", "Contains a number not computed by the app.", "python", "flagged")
        engine.progress.advance("Wrapped is ready")
        return (
            {"data": result.model_dump(), "qa": report.model_dump(), "facts": group_wrapped_facts(engine)},
            meta.prompt_version,
            meta.model_id,
        )

    return await engine.cached("wrapped_group", "", key, build, force=force)


async def ensure_individual_wrapped(
    engine: Engine, pid: str, config: AnalysisConfig, *, force: bool = False
) -> Artifact:
    ctx, ai = engine.ctx, engine.ai
    profile, p_art = await ensure_profile(engine, pid, config)
    tmpl = load_prompt("wrapped_individual")
    key = {"prompt": tmpl.version, "profile": p_art.id, "model": ai.model_for(tmpl.tier)}
    ps = participant_stats(engine.stats, pid)
    assert ps is not None

    async def build() -> tuple[dict[str, Any], str, str]:
        engine.progress.add(1, f"Wrapping {ctx.name_of[pid]}'s year")
        facts = {
            "messages": ps.messages,
            "busiest_hour": f"{ps.busiest_hour:02d}:00",
            "top_emoji": ps.top_emojis[0].key if ps.top_emojis else None,
            "top_phrase": ps.top_phrases[0].phrase if ps.top_phrases else None,
            "reply_speed": f"median {ps.median_reply_minutes} minutes" if ps.median_reply_minutes is not None else None,
            "conversation_starts": ps.conversation_starts,
        }
        result, meta = await ai.structured(
            "wrapped_individual",
            {
                "subject_name": ctx.name_of[pid],
                "facts": compact_json(facts),
                "profile": compact_json(
                    profile.model_dump(
                        include={
                            "archetype_title",
                            "archetype_summary",
                            "signature_traits",
                            "humour_profile",
                            "group_role",
                            "signature_sentence",
                        }
                    )
                ),
                "caption_keys": ", ".join(INDIVIDUAL_CAPTION_KEYS),
            },
            IndividualWrapped,
            chat_id=engine.chat_id,
        )
        report = QAReport()
        sanitize(result, ctx, report)
        result.stat_captions = _clean_captions(result.stat_captions, INDIVIDUAL_CAPTION_KEYS, report, _known_names(ctx))
        engine.progress.advance("Wrapped is ready")
        return {"data": result.model_dump(), "qa": report.model_dump()}, meta.prompt_version, meta.model_id

    return await engine.cached("wrapped_individual", pid, key, build, force=force)


async def ensure_lore(engine: Engine, *, force: bool = False) -> Artifact:
    ctx, ai = engine.ctx, engine.ai
    intel, intel_art = await ensure_intelligence(engine)
    tmpl = load_prompt("lore")
    key = {"prompt": tmpl.version, "intel": intel_art.id, "model": ai.model_for(tmpl.tier)}

    async def build() -> tuple[dict[str, Any], str, str]:
        engine.progress.add(1, "Opening the archives")
        phrases = [f"{p.phrase} | {p.count} | {p.first_message_id}" for p in engine.stats.top_phrases[:20]]
        digest = intelligence_digest(intel, max_items=20)
        digest["timeline"] = [t.model_dump() for t in intel.timeline]
        result, meta = await ai.structured(
            "lore",
            {
                "roster": ctx.roster_text(),
                "phrases": "\n".join(phrases) or "(none)",
                "intelligence": compact_json(digest),
            },
            Lore,
            chat_id=engine.chat_id,
        )
        report = QAReport()
        sanitize(result, ctx, report)
        before = len(result.museum)
        result.museum = [e for e in result.museum if e.message_ids]
        for _ in range(before - len(result.museum)):
            report.add("museum exhibit", "UNSUPPORTED", "Exhibit had no valid evidence.", "python", "removed")
        result.constitution.sort(key=lambda a: a.number)
        data = result.model_dump()
        # First appearances are computed deterministically from cited evidence, not taken from the model.
        for exhibit in data["museum"]:
            first = ctx.earliest(exhibit["message_ids"])
            exhibit["first_message_id"] = first
            exhibit["first_seen"] = ctx.by_id[first].timestamp.isoformat(timespec="minutes") if first else None
        for ev in data["events"]:
            first = ctx.earliest(ev["message_ids"])
            if first:
                ev["date"] = ctx.by_id[first].timestamp.date().isoformat()
        data["events"].sort(key=lambda e: e["date"])
        engine.progress.advance("Lore archive ready")
        return (
            {
                "data": data,
                "qa": report.model_dump(),
                "measured_phrases": [p.model_dump() for p in engine.stats.top_phrases[:20]],
            },
            meta.prompt_version,
            meta.model_id,
        )

    return await engine.cached("lore", "", key, build, force=force)
