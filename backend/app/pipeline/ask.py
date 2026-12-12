"""Module F — Ask AI: hybrid retrieval (query expansion + BM25 + topic evidence) and grounded answers."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any

from app.analytics.text import words
from app.parsing.models import Message, MessageType
from app.schemas.ai import Answer, ConversationIntelligence, QueryExpansion
from app.services.store import now_iso

from .context import ChatContext, compact_json, estimate_tokens
from .engine import Engine
from .intelligence import ensure_intelligence
from .validation import QAReport, sanitize

MAX_HISTORY = 50
CONTEXT_BEFORE, CONTEXT_AFTER = 3, 3
TRANSCRIPT_BUDGET = 18_000


@dataclass
class BM25Index:
    postings: dict[str, list[tuple[int, int]]]  # term -> [(doc, tf)]
    lengths: list[int]
    avgdl: float
    msg_positions: list[int]

    @classmethod
    def build(cls, messages: list[Message]) -> BM25Index:
        postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        lengths: list[int] = []
        positions: list[int] = []
        for pos, m in enumerate(messages):
            if m.type not in (MessageType.TEXT, MessageType.POLL) or not m.text:
                continue
            toks = Counter(words(m.text))
            doc = len(lengths)
            for term, tf in toks.items():
                postings[term].append((doc, tf))
            lengths.append(sum(toks.values()))
            positions.append(pos)
        avg = sum(lengths) / len(lengths) if lengths else 1.0
        return cls(dict(postings), lengths, avg, positions)

    def search(self, terms: list[str], limit: int, k1: float = 1.4, b: float = 0.75) -> list[tuple[int, float]]:
        n = len(self.lengths)
        q: list[str] = []
        for t in terms:
            q.extend(words(t))
        scores: dict[int, float] = defaultdict(float)
        for term in dict.fromkeys(q):
            plist = self.postings.get(term)
            if not plist:
                continue
            df = len(plist)
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            for doc, tf in plist:
                scores[doc] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * self.lengths[doc] / self.avgdl))
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:limit]
        return [(self.msg_positions[d], s) for d, s in ranked]


_INDEX_CACHE: dict[str, BM25Index] = {}


def index_for(ctx: ChatContext) -> BM25Index:
    if ctx.chat_id not in _INDEX_CACHE:
        if len(_INDEX_CACHE) > 8:
            _INDEX_CACHE.clear()
        _INDEX_CACHE[ctx.chat_id] = BM25Index.build(ctx.messages)
    return _INDEX_CACHE[ctx.chat_id]


def forget_index(chat_id: str) -> None:
    _INDEX_CACHE.pop(chat_id, None)


def retrieve(
    ctx: ChatContext, intel: ConversationIntelligence | None, expansion: QueryExpansion, question: str
) -> list[Message]:
    idx = index_for(ctx)
    hits = idx.search([question, *expansion.keywords], limit=40)
    seeds: dict[int, float] = {pos: score for pos, score in hits}
    if intel is not None:
        wanted = {t.casefold() for t in expansion.topics}
        for coll in (intel.topics, intel.running_jokes, intel.incidents, intel.traditions):
            for item in coll:
                label = str(getattr(item, "name", None) or getattr(item, "title", ""))
                if label.casefold() in wanted:
                    for mid in item.message_ids[:8]:
                        m = ctx.by_id.get(mid)
                        if m is not None:
                            seeds[m.index] = max(seeds.get(m.index, 0), 5.0)
    # Expand seeds with neighbouring context, best seeds first, within the token budget.
    selected: set[int] = set()
    budget = 0
    for pos, _ in sorted(seeds.items(), key=lambda kv: -kv[1]):
        window = range(max(0, pos - CONTEXT_BEFORE), min(len(ctx.messages), pos + CONTEXT_AFTER + 1))
        add = [i for i in window if i not in selected]
        cost = sum(estimate_tokens(ctx.render(ctx.messages[i])) for i in add)
        if budget + cost > TRANSCRIPT_BUDGET:
            break
        selected.update(add)
        budget += cost
    return [ctx.messages[i] for i in sorted(selected)]


async def ask(engine: Engine, question: str) -> dict[str, Any]:
    ctx, ai = engine.ctx, engine.ai
    intel: ConversationIntelligence | None = None
    art = engine.store.get_artifact(engine.chat_id, "intelligence", "")
    if art is not None:
        intel = ConversationIntelligence.model_validate(art.payload["data"])
    else:
        intel, _ = await ensure_intelligence(engine)

    topics = [t.name for t in intel.topics] + [j.name for j in intel.running_jokes] if intel else []
    expansion, _ = await ai.structured(
        "ask_expand",
        {"question": question, "topics": "\n".join(topics) or "(none)"},
        QueryExpansion,
        chat_id=engine.chat_id,
    )
    msgs = retrieve(ctx, intel, expansion, question)
    answer, meta = await ai.structured(
        "ask_answer",
        {
            "roster": ctx.roster_text(),
            "facts": compact_json(engine.group_facts()),
            "summary": intel.summary if intel else "(not available)",
            "question": question,
            "transcript": ctx.transcript(msgs) if msgs else "(no matching messages found)",
        },
        Answer,
        chat_id=engine.chat_id,
    )
    report = QAReport()
    sanitize(answer, ctx, report)
    retrieved = {m.id for m in msgs}
    outside = [m for m in answer.message_ids if m not in retrieved]
    if outside:
        # The model may only cite what it was shown.
        answer.message_ids = [m for m in answer.message_ids if m in retrieved]
        report.invalid_message_ids_removed += len(outside)
    entry = {
        "id": f"q{abs(hash((question, now_iso()))) % 10**10}",
        "question": question,
        "answer": answer.model_dump(),
        "retrieved_count": sum(1 for m in msgs if m.sender_id is not None),
        "qa": report.model_dump(),
        "model_id": meta.model_id,
        "prompt_version": meta.prompt_version,
        "created_at": now_iso(),
    }
    history_art = engine.store.get_artifact(engine.chat_id, "ask_history", "")
    history = history_art.payload["items"] if history_art else []
    history = [entry, *history][:MAX_HISTORY]
    engine.store.put_artifact(
        engine.chat_id,
        "ask_history",
        "",
        cache_key="history",
        prompt_version=meta.prompt_version,
        schema_version="schema_v1",
        model_id=meta.model_id,
        config_hash="",
        payload={"items": history},
    )
    return entry
