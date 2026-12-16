"""Pass 6 — Quality assurance.

Python validation is authoritative and always runs: it verifies message ids, participant refs,
authorship of cited evidence, repeated-pattern claims, duplicates, digits in narrated captions and
sensitive-topic roasts. The AI reviewer (qa_review prompt) adds semantic checks on top; if it fails,
Python-validated results are kept and the failure is recorded in the QA report.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.ai.client import AIClient
from app.ai.errors import AIError
from app.schemas.ai import Observation, QAReview, Review

from .context import ChatContext, compact_json

log = logging.getLogger(__name__)

REF_FIELDS = {"participant", "participants", "featured", "refers_to"}
REMOVE_VERDICTS = {"UNSUPPORTED", "CONTRADICTED", "DUPLICATE", "INAPPROPRIATE"}


class QAIssue(BaseModel):
    item: str
    verdict: str
    reason: str
    source: Literal["python", "ai"]
    action: Literal["removed", "flagged", "corrected"]


class QAReport(BaseModel):
    invalid_message_ids_removed: int = 0
    invalid_refs_removed: int = 0
    items_checked: int = 0
    items_removed: int = 0
    items_flagged: int = 0
    ai_reviewed: bool = False
    ai_review_error: str | None = None
    issues: list[QAIssue] = Field(default_factory=list)

    def add(
        self,
        item: str,
        verdict: str,
        reason: str,
        source: Literal["python", "ai"],
        action: Literal["removed", "flagged", "corrected"],
    ) -> None:
        self.issues.append(QAIssue(item=item, verdict=verdict, reason=reason, source=source, action=action))
        if action == "removed":
            self.items_removed += 1
        elif action == "flagged":
            self.items_flagged += 1


_REF_WITH_NAME = re.compile(r"\bP(\d{1,3})\s*\(([^()]{1,60})\)")
_REF_IN_TEXT = re.compile(r"\bP(\d{1,3})\b")
# Internal citations such as "(o1)" or "(m12, m14)" that the model sometimes copies into prose.
_INLINE_IDS = re.compile(r"\s*[(\[](?:[mo]\d{1,6}(?:\s*(?:,|;|and|-|–)\s*)?)+[)\]]")
_NON_PROSE_FIELDS = {"observation_ids", "stat_key", "category", "character_id", "status", "confidence"}


def humanise_refs(text: str, ctx: ChatContext) -> str:
    """Replace roster refs the model left in prose ("P3", "P4 (Sohom)") with display names, and drop
    inline evidence ids (the UI shows evidence separately)."""

    def name(m: re.Match[str]) -> str:
        pid = ctx.resolve_ref(f"P{m.group(1)}")
        return ctx.name_of[pid] if pid else m.group(0)

    return _REF_IN_TEXT.sub(name, _REF_WITH_NAME.sub(name, _INLINE_IDS.sub("", text)))


def sanitize(obj: Any, ctx: ChatContext, report: QAReport) -> None:
    """Recursively drop unknown message ids and participant refs from any AI output model (in place),
    and turn refs mentioned in prose into names."""
    if isinstance(obj, BaseModel):
        for name in type(obj).model_fields:
            value = getattr(obj, name)
            if name == "message_ids" and isinstance(value, list):
                seen: list[str] = []
                for mid in value:
                    mid = str(mid).strip().strip("[]")
                    if mid in ctx.by_id and mid not in seen:
                        seen.append(mid)
                    elif mid not in ctx.by_id:
                        report.invalid_message_ids_removed += 1
                setattr(obj, name, seen)
            elif name in REF_FIELDS:
                if isinstance(value, list):
                    refs = []
                    for r in value:
                        pid = ctx.resolve_ref(str(r))
                        if pid is None:
                            report.invalid_refs_removed += 1
                        elif ctx.ref_of[pid] not in refs:
                            refs.append(ctx.ref_of[pid])
                    setattr(obj, name, refs)
                elif isinstance(value, str):
                    pid = ctx.resolve_ref(value)
                    if pid is None:
                        report.invalid_refs_removed += 1
                        if name == "refers_to":
                            setattr(obj, name, None)
                    else:
                        setattr(obj, name, ctx.ref_of[pid])
            elif name in _NON_PROSE_FIELDS:
                continue
            elif isinstance(value, str):
                setattr(obj, name, humanise_refs(value, ctx))
            elif isinstance(value, list) and value and all(isinstance(v, str) for v in value):
                setattr(obj, name, [humanise_refs(v, ctx) for v in value])
            else:
                sanitize(value, ctx, report)
    elif isinstance(obj, list):
        for v in obj:
            sanitize(v, ctx, report)


def filter_observation_ids(obj: Any, valid: set[str]) -> None:
    """Drop observation_ids that don't exist in the behavioural extraction."""
    if isinstance(obj, BaseModel):
        for name in type(obj).model_fields:
            value = getattr(obj, name)
            if name == "observation_ids" and isinstance(value, list):
                setattr(obj, name, [o for o in value if o in valid])
            else:
                filter_observation_ids(value, valid)
    elif isinstance(obj, list):
        for v in obj:
            filter_observation_ids(v, valid)


def _tokens(s: str) -> set[str]:
    return {w for w in re.findall(r"\w+", s.casefold()) if len(w) > 2}


def similar(a: str, b: str, threshold: float = 0.7) -> bool:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return a.strip().casefold() == b.strip().casefold()
    return len(ta & tb) / len(ta | tb) >= threshold


def check_observations(
    observations: list[Observation], ctx: ChatContext, subject_id: str, report: QAReport
) -> list[Observation]:
    """Deterministic checks: evidence exists, is authored by the subject, repeated claims are repeated, no duplicates."""
    kept: list[Observation] = []
    for obs in observations:
        report.items_checked += 1
        authored = [i for i in obs.message_ids if ctx.by_id[i].sender_id == subject_id]
        if not obs.message_ids:
            report.add(obs.id, "UNSUPPORTED", "No valid message ids cited.", "python", "removed")
            continue
        if not authored and obs.category not in ("interaction_patterns", "group_contribution"):
            report.add(
                obs.id,
                "CONTRADICTED",
                "None of the cited messages were written by this participant.",
                "python",
                "removed",
            )
            continue
        if obs.frequency in ("recurring", "constant") and len(authored) < 2:
            obs.frequency = "occasional"
            obs.evidence_strength = "weak"
            report.add(
                obs.id,
                "WEAK_EVIDENCE",
                "Claimed as a repeated pattern but fewer than two cited messages by this participant; downgraded.",
                "python",
                "corrected",
            )
        dup = next(
            (k for k in kept if similar(k.title, obs.title) or similar(k.observation, obs.observation, 0.8)), None
        )
        if dup is not None:
            dup.message_ids = list(dict.fromkeys(dup.message_ids + obs.message_ids))[:12]
            report.add(obs.id, "DUPLICATE", f"Duplicate of {dup.id}; evidence merged.", "python", "removed")
            continue
        kept.append(obs)
    return kept


_SENSITIVE = re.compile(
    r"\b(fat|obese|skinny|ugly|weight|bald(?:ing)?|acne|pimples?|body[- ]?shap\w*|"
    r"depress(?:ed|ion)|anxiety|adhd|autis\w*|bipolar|ocd|mental(?:ly)? ill\w*|suicid\w*|self[- ]harm|"
    r"cancer|disease|illness|diagnos\w*|disorder|pregnan\w*|miscarriage|"
    r"died|funeral|passed away|divorc\w*|orphan\w*|abus(?:e|ed|ive)|trauma\w*|"
    r"religio\w*|caste|hindu|muslim|christian|sikh|jewish|gay|lesbian|queer|transgender|sexuality|"
    r"debt|unemploy\w*|racial|skin colou?r|dark[- ]skinned)\b",
    re.IGNORECASE,
)


def sensitive_hit(text: str) -> str | None:
    m = _SENSITIVE.search(text)
    return m.group(0) if m else None


_DIGIT = re.compile(r"\d")


def has_digits(text: str, ignore: tuple[str, ...] = ()) -> bool:
    """Digits in narration, ignoring ones that belong to known names (chat title, phone-number participants)."""
    for name in sorted(ignore, key=len, reverse=True):
        if name:
            text = text.replace(name, "")
    return bool(_DIGIT.search(text))


async def ai_review(
    ai: AIClient,
    *,
    chat_id: str,
    ctx: ChatContext,
    item_kind: str,
    subject: str,
    rules: str,
    items: list[tuple[str, str, list[str]]],
    report: QAReport,
) -> dict[str, Review]:
    """Ask the AI reviewer for verdicts. items = [(item_id, claim_text, message_ids)]."""
    if not items:
        report.ai_reviewed = True
        return {}
    payload = []
    for item_id, claim, mids in items:
        evidence = [ctx.render(ctx.by_id[m])[:400] for m in mids[:6] if m in ctx.by_id]
        payload.append({"item_id": item_id, "claim": claim, "cited_messages": evidence})
    try:
        result, _ = await ai.structured(
            "qa_review",
            {"item_kind": item_kind, "subject": subject, "rules": rules, "items": compact_json(payload)},
            QAReview,
            chat_id=chat_id,
        )
    except AIError as exc:
        report.ai_review_error = exc.code
        log.warning("AI QA review failed (%s); keeping Python-validated output", exc.code)
        return {}
    report.ai_reviewed = True
    return {r.item_id: r for r in result.reviews}


def apply_reviews(
    items: list[Any], get_id: Any, reviews: dict[str, Review], report: QAReport, on_weak: Any = None
) -> list[Any]:
    kept = []
    for item in items:
        review = reviews.get(get_id(item))
        if review is None or review.verdict == "VALID":
            kept.append(item)
            continue
        if review.verdict in REMOVE_VERDICTS:
            report.add(get_id(item), review.verdict, review.reason, "ai", "removed")
            continue
        report.add(get_id(item), review.verdict, review.reason, "ai", "flagged")
        if on_weak:
            on_weak(item)
        kept.append(item)
    return kept
