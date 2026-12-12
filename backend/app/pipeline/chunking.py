"""Chronological chunking with overlap, and focused windows for per-participant extraction."""

from __future__ import annotations

from dataclasses import dataclass

from app.parsing.models import Message

from .context import ChatContext, estimate_tokens


@dataclass(slots=True)
class Chunk:
    messages: list[Message]
    overlap_until: int  # message index; messages before it are context from the previous chunk

    @property
    def first(self) -> Message:
        return self.messages[0]

    @property
    def last(self) -> Message:
        return self.messages[-1]


def chunk_chat(ctx: ChatContext, target_tokens: int, overlap_messages: int) -> list[Chunk]:
    """Split all messages (system notices included, for context) into chronological chunks.

    Every message belongs to exactly one chunk's primary range; the first `overlap_messages`
    of each subsequent chunk repeat the previous chunk's tail so jokes spanning a boundary survive.
    """
    msgs = ctx.messages
    chunks: list[Chunk] = []
    start = 0
    while start < len(msgs):
        budget = 0
        end = start
        while end < len(msgs):
            cost = estimate_tokens(ctx.render(msgs[end])) + 1
            if budget + cost > target_tokens and end > start:
                break
            budget += cost
            end += 1
        ov_start = max(0, start - overlap_messages) if chunks else start
        chunks.append(Chunk(messages=msgs[ov_start:end], overlap_until=msgs[start].index))
        start = end
    return chunks


def participant_windows(
    ctx: ChatContext,
    participant_id: str,
    target_tokens: int,
    max_windows: int,
    priority_ids: set[str] | None = None,
    before: int = 2,
    after: int = 1,
) -> tuple[list[list[Message]], int]:
    """Messages by `participant_id` with surrounding context, split into windows.

    Returns (selected_windows, total_windows). When there are more windows than `max_windows`,
    windows are selected to cover the whole timeline evenly, preferring windows that contain
    `priority_ids` (evidence ids from conversation intelligence) — never by an early summary's
    judgement of relevance alone.
    """
    msgs = ctx.messages
    keep: set[int] = set()
    for i, m in enumerate(msgs):
        if m.sender_id == participant_id:
            keep.update(range(max(0, i - before), min(len(msgs), i + after + 1)))
    ordered = [msgs[i] for i in sorted(keep)]
    windows: list[list[Message]] = []
    cur: list[Message] = []
    budget = 0
    for m in ordered:
        cost = estimate_tokens(ctx.render(m, mark=participant_id)) + 1
        if cur and budget + cost > target_tokens:
            windows.append(cur)
            cur, budget = [], 0
        cur.append(m)
        budget += cost
    if cur:
        windows.append(cur)
    total = len(windows)
    if total <= max_windows:
        return windows, total

    priority_ids = priority_ids or set()
    scores = [sum(1 for m in w if m.id in priority_ids) for w in windows]
    # Even coverage: split the timeline into max_windows buckets, pick the best-scoring window per bucket.
    chosen: list[int] = []
    for b in range(max_windows):
        lo = b * total // max_windows
        hi = max(lo + 1, (b + 1) * total // max_windows)
        best = max(range(lo, hi), key=lambda i: (scores[i], -abs(i - (lo + hi) // 2)))
        chosen.append(best)
    return [windows[i] for i in sorted(set(chosen))], total
