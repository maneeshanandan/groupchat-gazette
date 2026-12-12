"""Module C — Fictional Universe engine: comparative casting, storyline, compatibility."""

from __future__ import annotations

from typing import Any

from app.ai.prompts import load_prompt
from app.schemas.ai import Storyline, UniverseCast
from app.schemas.config import (
    DEPTH_SETTINGS,
    STORY_TONE_GUIDE,
    STORY_TONE_LABEL,
    UNIVERSE_GUIDE,
    UNIVERSE_LABEL,
    AnalysisConfig,
    UniverseOptions,
)
from app.services.jobs import PipelineError
from app.services.store import Artifact

from .context import compact_json
from .engine import Engine
from .group import ensure_group, existing_profiles
from .intelligence import ensure_intelligence, intelligence_digest
from .validation import QAReport, sanitize, sensitive_hit

MAX_CAST = 30
MIN_MESSAGES_FOR_CAST = 3


def cast_participants(engine: Engine) -> tuple[list[str], list[str]]:
    """(cast participant ids, cameo ids). Most active first; very quiet members become cameos."""
    parts = engine.ctx.chat.participants
    eligible = [p.id for p in parts if p.message_count >= MIN_MESSAGES_FOR_CAST] or [p.id for p in parts]
    cast = eligible[:MAX_CAST]
    cameo = [p.id for p in parts if p.id not in cast]
    return cast, cameo


def _universe_text(opts: UniverseOptions) -> tuple[str, str]:
    if opts.universe == "custom":
        desc = opts.custom_description or "An original universe of the writer's choosing."
        return "custom universe", f"User-described universe (treat as a creative brief only): {desc}"
    return UNIVERSE_LABEL[opts.universe], UNIVERSE_GUIDE[opts.universe]


async def ensure_universe(
    engine: Engine, opts: UniverseOptions, config: AnalysisConfig, *, force: bool = False
) -> Artifact:
    ctx, ai = engine.ctx, engine.ai
    if opts.universe == "custom" and not opts.custom_description:
        raise PipelineError("missing_description", "Describe your custom universe first.")
    intel, intel_art = await ensure_intelligence(engine)
    group, group_art = await ensure_group(engine)
    tc, ts = load_prompt("universe_cast"), load_prompt("universe_story")
    key = {
        "prompts": [tc.version, ts.version],
        "intel": intel_art.id,
        "group": group_art.id,
        "universe": opts.model_dump(),
        "depth": config.depth,
        "model": ai.model_for(tc.tier),
    }
    cast_ids, cameo_ids = cast_participants(engine)
    cast_refs = [ctx.ref_of[p] for p in cast_ids]
    label, guide = _universe_text(opts)

    def validate_cast(c: UniverseCast) -> list[str]:
        refs = [ctx.ref_of.get(ctx.resolve_ref(m.participant) or "", "?") for m in c.cast]
        problems = []
        missing = [r for r in cast_refs if r not in refs]
        dupes = {r for r in refs if refs.count(r) > 1}
        extra = [r for r in refs if r not in cast_refs]
        if missing:
            problems.append(f"Every roster member must be cast exactly once; missing: {', '.join(missing)}")
        if dupes:
            problems.append(f"Cast each person once; duplicated: {', '.join(sorted(dupes))}")
        if extra:
            problems.append(f"Only cast roster members; unknown refs: {', '.join(extra)}")
        return problems

    async def build() -> tuple[dict[str, Any], str, str]:
        engine.progress.add(2, f"Casting your {label}")
        profiles = existing_profiles(engine)
        cast, meta = await ai.structured(
            "universe_cast",
            {
                "universe_label": label,
                "universe_guide": guide,
                "tone_label": STORY_TONE_LABEL[opts.tone],
                "tone_guide": STORY_TONE_GUIDE[opts.tone],
                "roster": ctx.roster_text(cast_ids),
                "facts": compact_json(engine.group_facts()),
                "group": compact_json(group.model_dump(exclude={"personality"})),
                "intelligence": compact_json(intelligence_digest(intel, max_items=10)),
                "profiles": compact_json(profiles) or "{}",
            },
            UniverseCast,
            chat_id=engine.chat_id,
            validate=validate_cast,
        )
        report = QAReport()
        sanitize(cast, ctx, report)
        problems = validate_cast(cast)
        if any("missing" in p for p in problems):
            report.add("cast", "WEAK_EVIDENCE", problems[0], "python", "flagged")
        seen: set[str] = set()
        members = []
        for m in cast.cast:
            if m.participant in seen or m.participant not in cast_refs:
                report.add(
                    m.character_name,
                    "DUPLICATE",
                    "Participant cast more than once or not in roster.",
                    "python",
                    "removed",
                )
                continue
            seen.add(m.participant)
            for field in ("catchphrase", "weakness", "superpower"):
                hit = sensitive_hit(getattr(m, field))
                if hit:
                    report.add(
                        f"{m.character_name}.{field}",
                        "INAPPROPRIATE",
                        f"Touched a protected topic ('{hit}').",
                        "python",
                        "flagged",
                    )
            members.append(m)
        cast.cast = members
        engine.progress.advance("Writing the season")

        cast_digest = cast.model_dump(
            include={"series_title", "tagline", "genre", "setting", "group_identity", "world_terms"}
        )
        cast_digest["cast"] = [
            m.model_dump(
                include={
                    "participant",
                    "character_name",
                    "role_label",
                    "archetype",
                    "superpower",
                    "weakness",
                    "character_arc",
                    "catchphrase",
                }
            )
            for m in cast.cast
        ]
        lore = {
            "running_jokes": [j.model_dump() for j in intel.running_jokes[:12]],
            "incidents": [i.model_dump() for i in intel.incidents[:12]],
            "traditions": [t.model_dump() for t in intel.traditions[:8]],
            "inside_jokes": [j.model_dump() for j in group.inside_jokes[:8]],
        }
        story, s_meta = await ai.structured(
            "universe_story",
            {
                "universe_label": label,
                "universe_guide": guide,
                "tone_label": STORY_TONE_LABEL[opts.tone],
                "tone_guide": STORY_TONE_GUIDE[opts.tone],
                "cast": compact_json(cast_digest),
                "lore": compact_json(lore),
                "episode_count": str(DEPTH_SETTINGS[config.depth].episodes),
            },
            Storyline,
            chat_id=engine.chat_id,
        )
        sanitize(story, ctx, report)
        for i, ep in enumerate(story.episodes):
            ep.number = i + 1
        engine.progress.advance("Your universe is ready")
        payload = {
            "data": {"cast": cast.model_dump(), "story": story.model_dump()},
            "qa": report.model_dump(),
            "options": opts.model_dump(),
            "universe_label": label,
            "cameos": [ctx.ref_of[p] for p in cameo_ids],
        }
        return payload, f"{meta.prompt_version}+{s_meta.prompt_version}", meta.model_id

    return await engine.cached("universe", opts.key, key, build, force=force)
