"""User-selectable analysis configuration and fictional-universe options."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Tone = Literal["analytical", "comedic", "balanced", "unfiltered"]
Depth = Literal["quick", "deep", "extreme"]
RoastLevel = Literal["light", "medium", "high"]
Matching = Literal["accurate", "balanced", "comedic"]
UniverseKind = Literal["anime", "superhero", "sitcom", "fantasy", "horror", "school_drama", "custom"]
StoryTone = Literal["comedy", "drama", "dark_comedy", "epic", "balanced"]
MatchCategory = Literal["all", "anime", "superhero", "sitcom", "fantasy", "horror", "school_drama"]


class AnalysisConfig(BaseModel):
    tone: Tone = "unfiltered"
    depth: Depth = "deep"
    roast: RoastLevel = "high"
    character_matching: Matching = "balanced"


DEFAULT_CONFIG = AnalysisConfig()


class UniverseOptions(BaseModel):
    universe: UniverseKind = "anime"
    tone: StoryTone = "comedy"
    custom_description: str | None = Field(default=None, max_length=400)

    @field_validator("custom_description")
    @classmethod
    def _strip(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        return v or None

    @property
    def key(self) -> str:
        base = f"{self.universe}:{self.tone}"
        if self.universe == "custom":
            digest = hashlib.sha256((self.custom_description or "").encode()).hexdigest()[:8]
            base += f":{digest}"
        return base


def config_hash(obj: object) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


TONE_GUIDE = {
    "analytical": "Measured and precise; humour only where it illuminates.",
    "comedic": "Playful and witty throughout, still accurate.",
    "balanced": "Insightful with a light, warm sense of humour.",
    "unfiltered": "Candid and direct — say the quiet part out loud — but never cruel.",
}


@dataclass(frozen=True)
class DepthSettings:
    max_windows: int  # behaviour-extraction windows per participant
    target: str  # target number of observations
    roasts: int
    episodes: int


DEPTH_SETTINGS = {
    "quick": DepthSettings(max_windows=2, target="8–12", roasts=6, episodes=5),
    "deep": DepthSettings(max_windows=6, target="12–20", roasts=8, episodes=6),
    "extreme": DepthSettings(max_windows=12, target="15–20", roasts=10, episodes=8),
}
ROAST_GUIDE = {
    "light": "Gentle teasing; affectionate; nothing that stings.",
    "medium": "Clever, pointed teasing with a friendly wink.",
    "high": "Sharp, creative, highly personalised roasts — the kind that get screenshotted — candid but never abusive.",
}
MATCHING_GUIDE = {
    "accurate": "Prioritise genuine behavioural resemblance above everything.",
    "balanced": "Genuine behavioural resemblance first; entertainment value as the tie-breaker.",
    "comedic": "Prefer the funniest defensible comparison, while keeping a real behavioural link.",
}
UNIVERSE_LABEL = {
    "anime": "anime",
    "superhero": "superhero universe",
    "sitcom": "sitcom",
    "fantasy": "fantasy kingdom",
    "horror": "horror movie",
    "school_drama": "school drama",
    "custom": "custom universe",
}
UNIVERSE_GUIDE = {
    "anime": "Shōnen/slice-of-life anime: power systems, dramatic inner monologues, rivalries, training arcs, named attacks.",
    "superhero": "Original superhero team: origin stories, powers, a headquarters, a nemesis, team-up dynamics.",
    "sitcom": "Multi-camera ensemble sitcom: a shared hangout, running gags, cold opens, misunderstandings, catchphrases.",
    "fantasy": "High-fantasy kingdom: houses, councils, quests, magic systems, prophecies, taverns.",
    "horror": "Horror movie: an isolated location, an eerie threat, who survives and why, tension and dark humour.",
    "school_drama": "School drama: cliques, clubs, exams, rivalries, gossip, school events.",
}
STORY_TONE_LABEL = {
    "comedy": "Comedy",
    "drama": "Drama",
    "dark_comedy": "Dark comedy",
    "epic": "Epic",
    "balanced": "Balanced",
}
STORY_TONE_GUIDE = {
    "comedy": "Big laughs, absurd escalation, warm ending.",
    "drama": "Emotional stakes, character growth, sincere moments.",
    "dark_comedy": "Deadpan, morbid humour and ironic twists — never about real sensitive topics.",
    "epic": "Grand stakes, legendary moments, triumphant music cues.",
    "balanced": "A mix of comedy, heart and adventure.",
}
