"""Pydantic schemas for every structured AI output (also sent to Gemini as the response JSON schema).

Conventions:
- `message_ids` are ids like "m123" exactly as shown in the transcript; validated against the chat in Python.
- `participant` / `participants` use roster refs like "P1"; validated and mapped to participant ids in Python.
- `observation_ids` reference observation ids ("o3") from the behavioural extraction.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SCHEMA_VERSION = "schema_v1"

MsgIds = list[str]


def _ids(desc: str = 'Supporting message ids, e.g. ["m12", "m40"]') -> MsgIds:
    return Field(default_factory=list, description=desc)


# ---------------------------------------------------------------- Pass 1: conversation intelligence
class Topic(BaseModel):
    name: str = Field(description="Short English topic label")
    description: str
    participants: list[str] = Field(default_factory=list, description="Roster refs most involved, e.g. P1")
    message_ids: MsgIds = _ids()


class Incident(BaseModel):
    title: str
    summary: str
    date: str = Field(description="YYYY-MM-DD of the incident, from the transcript")
    participants: list[str] = Field(default_factory=list)
    message_ids: MsgIds = _ids()


class RunningJoke(BaseModel):
    name: str
    description: str = Field(description="What the joke is and why it is funny to the group, in English")
    participants: list[str] = Field(default_factory=list)
    message_ids: MsgIds = _ids()


class Reference(BaseModel):
    term: str = Field(description="The term/phrase as written in the chat (may be Hinglish)")
    meaning: str = Field(description="English explanation of what it refers to")
    message_ids: MsgIds = _ids()


class Nickname(BaseModel):
    nickname: str
    refers_to: str | None = Field(default=None, description="Roster ref (P#) if it refers to a participant, else null")
    refers_to_other: str | None = Field(default=None, description="If not a participant: who/what it refers to")
    message_ids: MsgIds = _ids()


class Tradition(BaseModel):
    name: str
    description: str
    message_ids: MsgIds = _ids()


class InteractionPattern(BaseModel):
    description: str
    participants: list[str] = Field(default_factory=list)
    message_ids: MsgIds = _ids()


class Period(BaseModel):
    label: str
    start_date: str = Field(description="YYYY-MM-DD")
    end_date: str = Field(description="YYYY-MM-DD")
    description: str
    message_ids: MsgIds = _ids()


class TimelineEvent(BaseModel):
    date: str = Field(description="YYYY-MM-DD")
    title: str
    description: str
    message_ids: MsgIds = _ids()


class ParticipantNote(BaseModel):
    participant: str = Field(description="Roster ref, e.g. P2")
    notes: list[str] = Field(description="Specific behavioural notes about this person in this part of the chat")
    message_ids: MsgIds = _ids()


class ConversationIntelligence(BaseModel):
    summary: str = Field(description="What this conversation is about overall")
    language_notes: str = Field(description="Languages/scripts/slang used (e.g. Hinglish + English)")
    topics: list[Topic] = Field(default_factory=list)
    incidents: list[Incident] = Field(default_factory=list)
    running_jokes: list[RunningJoke] = Field(default_factory=list)
    references: list[Reference] = Field(default_factory=list)
    nicknames: list[Nickname] = Field(default_factory=list)
    traditions: list[Tradition] = Field(default_factory=list)
    interaction_patterns: list[InteractionPattern] = Field(default_factory=list)
    periods: list[Period] = Field(default_factory=list)
    timeline: list[TimelineEvent] = Field(default_factory=list)
    participant_notes: list[ParticipantNote] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list, description="Things that are ambiguous or unclear")


# ---------------------------------------------------------------- Pass 2: behavioural extraction
Category = Literal[
    "communication_fingerprint",
    "humour_mechanics",
    "conversation_habits",
    "topic_behaviour",
    "argument_patterns",
    "interaction_patterns",
    "contradictions",
    "signature_behaviours",
    "group_contribution",
    "temporal_changes",
]
Frequency = Literal["one-off", "occasional", "recurring", "constant"]
Strength = Literal["weak", "moderate", "strong"]


class Observation(BaseModel):
    id: str = Field(description="Unique id like o1, o2 …")
    category: Category
    title: str = Field(description="Specific, vivid title (not a generic adjective)")
    observation: str = Field(description="Detailed description of the observable behaviour")
    explanation: str = Field(description="Why this pattern matters / what it reveals about their conversational style")
    context: str = Field(description="When/where it shows up (topics, times, who they are talking to)")
    frequency: Frequency
    message_ids: MsgIds = _ids("Message ids that show this behaviour; several for recurring patterns")
    evidence_strength: Strength
    confidence: float = Field(ge=0, le=1)
    alternative_interpretation: str | None = None


class Phrase(BaseModel):
    phrase: str = Field(description="As written in the chat")
    meaning: str = Field(description="English meaning / how they use it")
    message_ids: MsgIds = _ids()


class BehaviourExtraction(BaseModel):
    observations: list[Observation]
    recurring_phrases: list[Phrase] = Field(default_factory=list)


# ---------------------------------------------------------------- Pass 3: personality synthesis
class Linked(BaseModel):
    title: str
    description: str
    observation_ids: list[str] = Field(default_factory=list, description="Observation ids (o#) that support this")


class HumourProfile(BaseModel):
    style: str = Field(description="Named humour style, specific to them")
    mechanics: str = Field(description="How their jokes actually work")
    observation_ids: list[str] = Field(default_factory=list)


class TopicBehaviour(BaseModel):
    topic: str
    behaviour: str
    observation_ids: list[str] = Field(default_factory=list)


class PersonalityProfile(BaseModel):
    archetype_title: str = Field(description="Original archetype title, e.g. 'The Midnight Logistics Minister'")
    archetype_summary: str = Field(description="One or two sentences explaining the archetype")
    narrative: list[str] = Field(description="3–5 paragraphs of nuanced, evidence-grounded narrative")
    signature_traits: list[Linked]
    communication_fingerprint: list[Linked]
    humour_profile: HumourProfile
    conversation_habits: list[Linked]
    distinctive_behaviours: list[Linked]
    contradictions: list[Linked] = Field(description="Dualities / tensions in their behaviour")
    topic_behaviour: list[TopicBehaviour]
    group_role: Linked
    strengths: list[Linked]
    blind_spots: list[Linked] = Field(description="Possible communication blind spots, framed kindly")
    changes_over_time: str | None = None
    signature_sentence: str = Field(description="One memorable sentence that captures them")


# ---------------------------------------------------------------- Pass 4: group & pairs
class EvidenceItem(BaseModel):
    title: str
    description: str
    participants: list[str] = Field(default_factory=list)
    message_ids: MsgIds = _ids()


class GroupRole(BaseModel):
    participant: str
    role: str
    description: str
    message_ids: MsgIds = _ids()


class Award(BaseModel):
    title: str = Field(description="Award name, e.g. 'Most Likely to Derail a Conversation'")
    participant: str = Field(description="Roster ref of the winner")
    reason: str = Field(description="Evidence-based, playful justification")
    message_ids: MsgIds = _ids()


class PairDynamic(BaseModel):
    participants: list[str] = Field(description="Exactly two roster refs")
    label: str
    description: str
    message_ids: MsgIds = _ids()


class GroupProfile(BaseModel):
    archetype_title: str
    archetype_summary: str
    personality: list[str] = Field(description="2–4 paragraphs describing the group's collective personality")
    collective_humour: EvidenceItem
    discussion_patterns: list[EvidenceItem]
    traditions: list[EvidenceItem]
    inside_jokes: list[EvidenceItem]
    dynamics: list[EvidenceItem]
    distinctive_behaviours: list[EvidenceItem]
    evolution: str = Field(description="How the group's conversation changed over time (qualitative, no numbers)")
    fictional_identity: EvidenceItem = Field(description="What the group would be as a fictional entity")
    roles: list[GroupRole]
    awards: list[Award]
    pairs: list[PairDynamic] = Field(default_factory=list)


class PairReport(BaseModel):
    label: str
    summary: str
    dynamics: list[EvidenceItem]
    contrasts: list[EvidenceItem]
    shared_jokes: list[EvidenceItem]
    compatibility_take: str = Field(description="Playful, non-romantic description of how they work together in chat")


# ---------------------------------------------------------------- Pass 5: entertainment
RoastCategory = Literal["overall", "communication", "humour", "contradictions", "group_role", "fictional"]


class Roast(BaseModel):
    category: RoastCategory
    roast: str
    based_on: str = Field(description="Short note on which real behaviour this roast is built on")
    observation_ids: list[str] = Field(default_factory=list)
    message_ids: MsgIds = _ids()


class RoastSet(BaseModel):
    roasts: list[Roast]


class CharacterMatch(BaseModel):
    character_id: str = Field(description="Must be an id from the provided catalogue")
    resemblance: int = Field(ge=0, le=100, description="Entertainment resemblance score")
    similarities: list[str]
    differences: list[str]
    explanation: str
    observation_ids: list[str] = Field(default_factory=list)


class CharacterMatches(BaseModel):
    best: CharacterMatch
    second: CharacterMatch
    funniest: CharacterMatch
    villain: CharacterMatch
    contrast: CharacterMatch


RoleName = Literal[
    "main character",
    "antagonist",
    "comic relief",
    "strategist",
    "wildcard",
    "mentor",
    "side character",
    "plot twist",
    "unpredictable ally",
    "unconventional hero",
    "other",
]


class VisualSpec(BaseModel):
    appearance: str = Field(
        description="Fictional character design (not the real person): silhouette, hair, build, age range"
    )
    outfit: str
    colour_palette: list[str] = Field(description="3–5 colour names")
    signature_prop: str
    pose: str
    expression: str


class CharacterEvidence(BaseModel):
    observation: str
    message_ids: MsgIds = _ids()


class CastMember(BaseModel):
    participant: str = Field(description="Roster ref")
    character_name: str
    role: RoleName
    role_label: str = Field(description="Display role, can be more specific than `role`")
    archetype: str
    superpower: str
    weakness: str
    character_arc: str
    signature_move: str
    catchphrase: str
    explanation: str = Field(description="Why this person got this role compared with the rest of the group")
    evidence: list[CharacterEvidence]
    visual: VisualSpec


class Duo(BaseModel):
    participants: list[str]
    label: str
    reason: str
    message_ids: MsgIds = _ids()


class AntagonistCandidate(BaseModel):
    participant: str
    reason: str


class Compatibility(BaseModel):
    best_duo: Duo
    funniest_duo: Duo
    rival_duo: Duo
    best_team: Duo
    unlikely_alliance: Duo
    chaos_combination: Duo
    antagonist_candidates: list[AntagonistCandidate]


class UniverseCast(BaseModel):
    series_title: str
    tagline: str
    genre: str
    setting: str
    group_identity: str
    world_terms: list[str] = Field(
        default_factory=list, description="Universe-specific terminology used in this adaptation"
    )
    art_style: str = Field(description="Consistent art direction for all visuals of this universe")
    cast: list[CastMember]
    compatibility: Compatibility
    poster_concept: str = Field(description="Composition of the group cast poster")


class Episode(BaseModel):
    number: int
    title: str
    description: str
    featured: list[str] = Field(description="Roster refs")
    inspired_by: str = Field(
        description="Real recurring pattern/joke that inspired it (described, not claimed as real event)"
    )
    message_ids: MsgIds = _ids()
    cover_concept: str


class Storyline(BaseModel):
    plot_summary: str
    main_conflict: str
    season_arc: str
    episodes: list[Episode]
    finale_title: str
    finale: str
    post_credit_scene: str


class StatCaption(BaseModel):
    stat_key: str
    caption: str = Field(description="Witty caption WITHOUT any digits")


class Highlight(BaseModel):
    title: str
    description: str
    message_ids: MsgIds = _ids()


class EraName(BaseModel):
    era_index: int
    name: str
    description: str


class GroupWrapped(BaseModel):
    headline: str
    year_in_one_sentence: str
    era_names: list[EraName]
    topic_highlights: list[Highlight]
    memorable_moments: list[Highlight]
    stat_captions: list[StatCaption]
    group_identity_line: str
    individual_highlights: list[EvidenceItem]


class IndividualWrapped(BaseModel):
    headline: str
    one_sentence: str
    highlights: list[Highlight]
    stat_captions: list[StatCaption]
    signature_phrase_comment: str
    era_comment: str


class MuseumExhibit(BaseModel):
    name: str
    origin_story: str
    why_it_endures: str
    status: Literal["active", "retired", "legendary"]
    message_ids: MsgIds = _ids()


class Article(BaseModel):
    number: int
    title: str
    text: str


class Rule(BaseModel):
    rule: str
    explanation: str
    message_ids: MsgIds = _ids()


class Lore(BaseModel):
    museum: list[MuseumExhibit]
    recurring_phrases: list[Phrase]
    nicknames: list[Nickname]
    events: list[TimelineEvent]
    traditions: list[EvidenceItem]
    recurring_incidents: list[EvidenceItem]
    constitution_preamble: str
    constitution: list[Article]
    unwritten_rules: list[Rule]


class QueryExpansion(BaseModel):
    keywords: list[str] = Field(
        description="Search terms incl. Hinglish/Romanised Hindi/Devanagari/slang variants and synonyms"
    )
    topics: list[str] = Field(default_factory=list, description="Relevant topic names from the provided topic list")


class Answer(BaseModel):
    answer: str = Field(description="English answer grounded only in the provided messages")
    message_ids: MsgIds = _ids("Message ids that support the answer")
    confidence: Literal["low", "medium", "high"]
    insufficient_evidence: bool


Verdict = Literal["VALID", "WEAK_EVIDENCE", "UNSUPPORTED", "CONTRADICTED", "DUPLICATE", "INAPPROPRIATE"]


class Review(BaseModel):
    item_id: str
    verdict: Verdict
    reason: str


class QAReview(BaseModel):
    reviews: list[Review]
