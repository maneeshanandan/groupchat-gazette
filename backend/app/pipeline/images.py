"""Module C6 — Character visuals. Optional and isolated: failures never affect text analysis.

All images are built from the universe's consistent per-character VisualSpec + shared art_style,
so the same character keeps a recognisable design across portrait, poster and episode art.
"""

from __future__ import annotations

from typing import Any, Literal

from app.ai.prompts import load_prompt
from app.services.jobs import PipelineError

from .engine import Engine

ImageTarget = Literal["portrait", "poster", "episode"]


def _char_line(m: dict[str, Any]) -> str:
    v = m["visual"]
    return (
        f"- {m['character_name']} ({m['role_label']}): {v['appearance']}; outfit: {v['outfit']}; "
        f"palette: {', '.join(v['colour_palette'])}; prop: {v['signature_prop']}"
    )


def build_image_prompt(universe_payload: dict[str, Any], target: ImageTarget, ref: str | None) -> tuple[str, str, str]:
    """Return (prompt text, prompt version, aspect ratio)."""
    cast = universe_payload["data"]["cast"]
    story = universe_payload["data"]["story"]
    label = universe_payload["universe_label"]
    members = {m["participant"]: m for m in cast["cast"]}
    if target == "portrait":
        m = members.get(ref or "")
        if m is None:
            raise PipelineError("unknown_character", "That character isn't in this universe.")
        v = m["visual"]
        tmpl = load_prompt("image_portrait")
        text = tmpl.render(
            {
                "universe_label": label,
                "series_title": cast["series_title"],
                "art_style": cast["art_style"],
                "character_name": m["character_name"],
                "role_label": m["role_label"],
                "archetype": m["archetype"],
                "appearance": v["appearance"],
                "outfit": v["outfit"],
                "prop": v["signature_prop"],
                "expression": v["expression"],
                "pose": v["pose"],
                "palette": ", ".join(v["colour_palette"]),
            }
        )
        return text, tmpl.version, "3:4"
    if target == "poster":
        tmpl = load_prompt("image_poster")
        chars = "\n".join(_char_line(m) for m in cast["cast"][:10])
        text = tmpl.render(
            {
                "universe_label": label,
                "series_title": cast["series_title"],
                "tagline": cast["tagline"],
                "art_style": cast["art_style"],
                "concept": cast["poster_concept"],
                "characters": chars,
            }
        )
        return text, tmpl.version, "2:3"
    # episode
    try:
        number = int(ref or "")
    except ValueError as exc:
        raise PipelineError("unknown_episode", "Unknown episode.") from exc
    ep = next((e for e in story["episodes"] if e["number"] == number), None)
    if ep is None:
        raise PipelineError("unknown_episode", "Unknown episode.")
    chars = "\n".join(_char_line(members[r]) for r in ep["featured"] if r in members) or "(ensemble)"
    tmpl = load_prompt("image_episode")
    text = tmpl.render(
        {
            "number": str(number),
            "title": ep["title"],
            "universe_label": label,
            "series_title": cast["series_title"],
            "art_style": cast["art_style"],
            "concept": ep["cover_concept"],
            "characters": chars,
        }
    )
    return text, tmpl.version, "16:9"


async def generate_image(engine: Engine, universe_key: str, target: ImageTarget, ref: str | None) -> str:
    art = engine.store.get_artifact(engine.chat_id, "universe", universe_key)
    if art is None:
        raise PipelineError("universe_missing", "Generate the fictional universe first.")
    prompt, version, aspect = build_image_prompt(art.payload, target, ref)
    engine.progress.add(1, "Painting the artwork")
    result, model = await engine.ai.image(
        prompt, chat_id=engine.chat_id, prompt_id=f"image_{target}", aspect_ratio=aspect
    )
    target_key = target if target == "poster" else f"{target}:{ref}"
    image_id = engine.store.save_image(
        engine.chat_id, universe_key, target_key, result.data, result.mime_type, model, version
    )
    engine.progress.advance("Artwork ready")
    return image_id
