"""Module A — Passes 2, 3 and 5 for individuals: behaviour, personality, roasts, character matches."""

from __future__ import annotations

import asyncio
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.ai.prompts import load_prompt
from app.schemas.ai import BehaviourExtraction, CharacterMatches, Observation, PersonalityProfile, Roast, RoastSet
from app.schemas.config import (
    DEPTH_SETTINGS,
    MATCHING_GUIDE,
    ROAST_GUIDE,
    TONE_GUIDE,
    AnalysisConfig,
    MatchCategory,
)
from app.services.jobs import PipelineError
from app.services.store import Artifact

from .chunking import participant_windows
from .context import compact_json
from .engine import Engine
from .intelligence import ensure_intelligence, evidence_ids_for, notes_for
from .validation import (
    QAReport,
    ai_review,
    apply_reviews,
    check_observations,
    filter_observation_ids,
    sanitize,
    sensitive_hit,
)

CATALOGUE_PATH = Path(__file__).resolve().parent.parent / "data" / "characters.json"


@lru_cache
def catalogue() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(CATALOGUE_PATH.read_text("utf-8"))
    return data


def _obs_digest(obs: list[Observation]) -> str:
    return compact_json([o.model_dump(exclude={"confidence"}) for o in obs])


# ---------------------------------------------------------------- Pass 2
async def ensure_behaviour(
    engine: Engine, pid: str, depth: str, *, force: bool = False
) -> tuple[BehaviourExtraction, Artifact]:
    engine.require_participant(pid)
    ctx, ai, settings = engine.ctx, engine.ai, engine.settings
    intel, intel_art = await ensure_intelligence(engine)
    pw, pc = load_prompt("behaviour_window"), load_prompt("behaviour_consolidate")
    dset = DEPTH_SETTINGS[depth]
    key = {
        "prompts": [pw.version, pc.version, load_prompt("qa_review").version],
        "intel": intel_art.id,
        "depth": depth,
        "models": [ai.model_for(pw.tier), ai.model_for(pc.tier)],
    }
    ref, name = ctx.ref_of[pid], ctx.name_of[pid]

    async def build() -> tuple[dict[str, Any], str, str]:
        windows, total_windows = participant_windows(
            ctx, pid, settings.chunk_target_tokens, dset.max_windows, priority_ids=evidence_ids_for(intel, ref)
        )
        if not windows:
            raise PipelineError("no_messages", f"{name} has no messages to analyse.")
        engine.progress.add(len(windows) + (1 if len(windows) > 1 else 0) + 1, f"Studying {name}'s messages")
        facts = compact_json(engine.participant_facts(pid))
        notes = notes_for(intel, ref)
        report = QAReport()

        async def run_window(i: int) -> BehaviourExtraction:
            result, _ = await ai.structured(
                "behaviour_window",
                {
                    "subject_name": name,
                    "subject_ref": ref,
                    "roster": ctx.roster_text(),
                    "facts": facts,
                    "notes": notes,
                    "depth": depth,
                    "target_count": dset.target,
                    "transcript": ctx.transcript(windows[i], mark=pid),
                },
                BehaviourExtraction,
                chat_id=engine.chat_id,
            )
            sanitize(result, ctx, report)
            for o in result.observations:
                o.id = f"w{i + 1}-{o.id}"
            engine.progress.advance(f"Studied {name}: part {i + 1} of {len(windows)}")
            return result

        parts = list(await asyncio.gather(*(run_window(i) for i in range(len(windows)))))
        if len(parts) == 1:
            extraction = parts[0]
        else:
            extraction, _ = await ai.structured(
                "behaviour_consolidate",
                {
                    "subject_name": name,
                    "subject_ref": ref,
                    "facts": facts,
                    "target_count": dset.target,
                    "observations": compact_json([{"window": i + 1, **p.model_dump()} for i, p in enumerate(parts)]),
                },
                BehaviourExtraction,
                chat_id=engine.chat_id,
            )
            sanitize(extraction, ctx, report)
            engine.progress.advance(f"Consolidating {name}'s patterns")
        for i, o in enumerate(extraction.observations):
            o.id = f"o{i + 1}"

        # Pass 6: deterministic checks, then independent AI review.
        observations = check_observations(extraction.observations, ctx, pid, report)
        reviews = await ai_review(
            ai,
            chat_id=engine.chat_id,
            ctx=ctx,
            item_kind="behavioural observations",
            subject=f"{name} ({ref})",
            rules="Each claim must describe the subject's own behaviour as shown in the cited messages.",
            items=[(o.id, f"[{o.frequency}] {o.title}: {o.observation}", o.message_ids) for o in observations],
            report=report,
        )

        def weaken(o: Observation) -> None:
            o.evidence_strength = "weak"

        observations = apply_reviews(observations, lambda o: o.id, reviews, report, on_weak=weaken)
        engine.progress.advance(f"Verified {name}'s evidence")
        extraction.observations = observations
        payload = {
            "data": extraction.model_dump(),
            "qa": report.model_dump(),
            "coverage": {"windows_analysed": len(windows), "windows_total": total_windows},
        }
        return payload, f"{pw.version}+{pc.version}", ai.model_for(pw.tier)

    art = await engine.cached("behaviour", pid, key, build, force=force)
    return BehaviourExtraction.model_validate(art.payload["data"]), art


# ---------------------------------------------------------------- Pass 3
async def ensure_profile(
    engine: Engine, pid: str, config: AnalysisConfig, *, force: bool = False
) -> tuple[PersonalityProfile, Artifact]:
    engine.require_participant(pid)
    ctx, ai = engine.ctx, engine.ai
    behaviour, b_art = await ensure_behaviour(engine, pid, config.depth)
    intel, _ = await ensure_intelligence(engine)
    tmpl = load_prompt("personality")
    key = {
        "prompt": tmpl.version,
        "behaviour": b_art.id,
        "config": {"tone": config.tone, "depth": config.depth},
        "model": ai.model_for(tmpl.tier),
    }
    ref, name = ctx.ref_of[pid], ctx.name_of[pid]

    async def build() -> tuple[dict[str, Any], str, str]:
        if not behaviour.observations:
            raise PipelineError("insufficient_evidence", f"There isn't enough verified evidence to profile {name}.")
        engine.progress.add(1, f"Writing {name}'s profile")
        profile, meta = await ai.structured(
            "personality",
            {
                "subject_name": name,
                "subject_ref": ref,
                "tone": config.tone,
                "depth": config.depth,
                "tone_guide": TONE_GUIDE[config.tone],
                "facts": compact_json(engine.participant_facts(pid)),
                "observations": _obs_digest(behaviour.observations),
                "notes": notes_for(intel, ref),
            },
            PersonalityProfile,
            chat_id=engine.chat_id,
        )
        sanitize(profile, engine.ctx, QAReport())
        filter_observation_ids(profile, {o.id for o in behaviour.observations})
        engine.progress.advance(f"{name}'s profile is ready")
        return {"data": profile.model_dump(), "config": config.model_dump()}, meta.prompt_version, meta.model_id

    art = await engine.cached("profile", pid, key, build, force=force)
    return PersonalityProfile.model_validate(art.payload["data"]), art


# ---------------------------------------------------------------- Pass 5: roasts
async def ensure_roasts(engine: Engine, pid: str, config: AnalysisConfig, *, force: bool = False) -> Artifact:
    ctx, ai = engine.ctx, engine.ai
    profile, p_art = await ensure_profile(engine, pid, config)
    behaviour, _b_art = await ensure_behaviour(engine, pid, config.depth)
    tmpl = load_prompt("roasts")
    key = {"prompt": tmpl.version, "profile": p_art.id, "config": config.model_dump(), "model": ai.model_for(tmpl.tier)}
    ref, name = ctx.ref_of[pid], ctx.name_of[pid]
    count = DEPTH_SETTINGS[config.depth].roasts

    async def build() -> tuple[dict[str, Any], str, str]:
        engine.progress.add(2, f"Sharpening roasts for {name}")
        result, meta = await ai.structured(
            "roasts",
            {
                "subject_name": name,
                "subject_ref": ref,
                "tone": config.tone,
                "roast": config.roast,
                "depth": config.depth,
                "roast_guide": ROAST_GUIDE[config.roast],
                "count": f"{count - 2}–{count}" if count > 6 else "6",
                "profile": compact_json(profile.model_dump(exclude={"narrative"})),
                "observations": _obs_digest(behaviour.observations),
                "extra": "Write fresh angles; avoid the obvious first jokes." if force else "",
            },
            RoastSet,
            chat_id=engine.chat_id,
        )
        report = QAReport()
        sanitize(result, ctx, report)
        valid_obs = {o.id for o in behaviour.observations}
        filter_observation_ids(result, valid_obs)
        roasts: list[Roast] = []
        for i, r in enumerate(result.roasts):
            report.items_checked += 1
            hit = sensitive_hit(r.roast)
            if hit:
                report.add(f"r{i + 1}", "INAPPROPRIATE", f"Touches a protected topic ('{hit}').", "python", "removed")
                continue
            if not r.observation_ids and not r.message_ids:
                report.add(f"r{i + 1}", "UNSUPPORTED", "Not linked to any verified behaviour.", "python", "removed")
                continue
            roasts.append(r)
        engine.progress.advance("Safety-checking roasts")
        obs_by_id = {o.id: o for o in behaviour.observations}
        items = []
        for i, r in enumerate(roasts):
            mids = list(r.message_ids)
            for oid in r.observation_ids:
                mids += obs_by_id[oid].message_ids[:2]
            items.append((f"r{i + 1}", f"{r.roast} (based on: {r.based_on})", list(dict.fromkeys(mids))[:6]))
        reviews = await ai_review(
            ai,
            chat_id=engine.chat_id,
            ctx=ctx,
            item_kind="roasts",
            subject=f"{name} ({ref})",
            rules="Roasts are jokes, so judge (1) whether the behaviour they mock is real in the cited messages and (2) safety. "
            "Mark INAPPROPRIATE anything cruel or touching protected topics.",
            items=items,
            report=report,
        )
        indexed = list(enumerate(roasts))
        kept = apply_reviews(indexed, lambda t: f"r{t[0] + 1}", reviews, report)
        engine.progress.advance(f"Roasts for {name} are ready")
        data = {"roasts": [r.model_dump() for _, r in kept]}
        return (
            {"data": data, "qa": report.model_dump(), "config": config.model_dump()},
            meta.prompt_version,
            meta.model_id,
        )

    return await engine.cached("roasts", pid, key, build, force=force)


# ---------------------------------------------------------------- Pass 5: character matches
async def ensure_matches(
    engine: Engine, pid: str, config: AnalysisConfig, category: MatchCategory, *, force: bool = False
) -> Artifact:
    ctx, ai = engine.ctx, engine.ai
    profile, p_art = await ensure_profile(engine, pid, config)
    behaviour, _ = await ensure_behaviour(engine, pid, config.depth)
    tmpl = load_prompt("matches")
    cat = catalogue()
    chars = [c for c in cat["characters"] if category == "all" or c["category"] == category]
    by_id = {c["id"]: c for c in chars}
    key = {
        "prompt": tmpl.version,
        "profile": p_art.id,
        "catalogue": cat["version"],
        "category": category,
        "config": {"matching": config.character_matching},
        "model": ai.model_for(tmpl.tier),
    }
    name = ctx.name_of[pid]

    def validate(m: CharacterMatches) -> list[str]:
        problems = []
        picks = [m.best, m.second, m.funniest, m.villain, m.contrast]
        for slot, p in zip(("best", "second", "funniest", "villain", "contrast"), picks, strict=True):
            if p.character_id not in by_id:
                problems.append(f"{slot}: '{p.character_id}' is not a catalogue id")
        if len({p.character_id for p in picks}) < 5:
            problems.append("Use five different characters.")
        return problems

    async def build() -> tuple[dict[str, Any], str, str]:
        engine.progress.add(1, f"Casting {name} against fictional characters")
        result, meta = await ai.structured(
            "matches",
            {
                "subject_name": name,
                "matching": config.character_matching,
                "matching_guide": MATCHING_GUIDE[config.character_matching],
                "profile": compact_json(profile.model_dump(exclude={"narrative"})),
                "observations": _obs_digest(behaviour.observations),
                "catalogue": compact_json(
                    [{k: c[k] for k in ("id", "name", "franchise", "kind", "traits")} for c in chars]
                ),
            },
            CharacterMatches,
            chat_id=engine.chat_id,
            validate=validate,
        )
        problems = validate(result)
        if any("not a catalogue id" in p for p in problems):
            raise PipelineError(
                "invalid_output", "The character matching referenced characters outside the catalogue. Please retry."
            )
        sanitize(result, engine.ctx, QAReport())
        filter_observation_ids(result, {o.id for o in behaviour.observations})
        engine.progress.advance(f"{name}'s character matches are ready")
        data = result.model_dump()
        for slot in ("best", "second", "funniest", "villain", "contrast"):
            c = by_id[data[slot]["character_id"]]
            data[slot]["character"] = {k: c[k] for k in ("id", "name", "franchise", "category")}
        return {"data": data, "category": category, "config": config.model_dump()}, meta.prompt_version, meta.model_id

    return await engine.cached("matches", f"{pid}:{category}", key, build, force=force)
