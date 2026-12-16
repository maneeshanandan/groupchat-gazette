"""Deterministic chat statistics. These numbers are the only numbers the product displays.

The AI never produces statistics; it may only narrate values computed here.
"""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

from pydantic import BaseModel

from app.parsing.models import Message, MessageType, ParsedChat

from .text import STOPWORDS, URL_RE, content_words, emojis, ngrams, words

STATS_VERSION = "stats_v1"
SESSION_GAP = timedelta(hours=2)
REPLY_WINDOW = timedelta(hours=6)
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class Count(BaseModel):
    key: str
    count: int


class PhraseStat(BaseModel):
    phrase: str
    count: int
    first_message_id: str
    first_seen: str
    speakers: int


class ParticipantStats(BaseModel):
    participant_id: str
    name: str
    messages: int
    share: float
    text_messages: int
    words: int
    avg_words_per_message: float
    longest_message_words: int
    media: int
    deleted: int
    edited: int
    links: int
    questions: int
    emoji_total: int
    top_emojis: list[Count]
    top_words: list[Count]
    top_phrases: list[PhraseStat]
    hourly: list[int]
    busiest_hour: int
    night_messages: int  # 00:00–04:59
    conversation_starts: int
    median_reply_minutes: float | None
    bursts: int  # runs of ≥3 consecutive messages
    first_message_at: str
    last_message_at: str
    active_days: int


class MonthStat(BaseModel):
    month: str  # YYYY-MM
    count: int
    by_participant: dict[str, int]


class DayStat(BaseModel):
    day: str
    count: int


class Era(BaseModel):
    start_month: str
    end_month: str
    level: str  # peak | active | quiet | dormant
    messages: int
    top_participant_ids: list[str]


class Session(BaseModel):
    start_message_id: str
    end_message_id: str
    started_at: str
    ended_at: str
    messages: int
    participants: int


class PairInteraction(BaseModel):
    from_id: str
    to_id: str
    replies: int


class ChatStats(BaseModel):
    version: str = STATS_VERSION
    total_messages: int
    text_messages: int
    media_messages: int
    deleted_messages: int
    system_messages: int
    total_words: int
    total_emojis: int
    first_message_at: str
    last_message_at: str
    span_days: int
    active_days: int
    avg_messages_per_active_day: float
    longest_streak_days: int
    longest_streak_start: str | None
    busiest_day: DayStat | None
    busiest_hour: int
    hourly: list[int]
    weekday: list[int]
    weekday_hour: list[list[int]]
    monthly: list[MonthStat]
    daily: list[DayStat]
    eras: list[Era]
    sessions_count: int
    longest_sessions: list[Session]
    top_emojis: list[Count]
    top_words: list[Count]
    top_phrases: list[PhraseStat]
    interactions: list[PairInteraction]
    participants: list[ParticipantStats]


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="minutes")


def _phrases(msgs: list[Message], min_count: int, limit: int) -> list[PhraseStat]:
    counts: Counter[str] = Counter()
    first: dict[str, Message] = {}
    speakers: dict[str, set[str]] = defaultdict(set)
    for m in msgs:
        toks = words(m.text)
        seen_in_msg: set[str] = set()
        for n in (2, 3, 4):
            for gram in ngrams(toks, n):
                if len(set(gram)) == 1:
                    continue
                # Skip filler such as "i have" or "is the": pairs need two content words, longer phrases one.
                if sum(1 for w in gram if w not in STOPWORDS and len(w) > 1) < (2 if n == 2 else 1):
                    continue
                phrase = " ".join(gram)
                if phrase in seen_in_msg:
                    continue
                seen_in_msg.add(phrase)
                counts[phrase] += 1
                first.setdefault(phrase, m)
                if m.sender_id:
                    speakers[phrase].add(m.sender_id)
    # Drop sub-phrases that are almost always part of a longer phrase.
    ranked = [p for p, c in counts.most_common(limit * 6) if c >= min_count]
    kept: list[str] = []
    for p in ranked:
        if any(p != k and p in k and counts[k] >= counts[p] * 0.8 for k in kept):
            continue
        kept = [k for k in kept if not (k in p and counts[p] >= counts[k] * 0.8)]
        kept.append(p)
        if len(kept) >= limit:
            break
    kept.sort(key=lambda p: -counts[p])
    return [
        PhraseStat(
            phrase=p,
            count=counts[p],
            first_message_id=first[p].id,
            first_seen=_iso(first[p].timestamp),
            speakers=len(speakers[p]),
        )
        for p in kept
    ]


def _streak(days: list[date]) -> tuple[int, date | None]:
    best, best_start, cur, cur_start = 0, None, 0, None
    prev: date | None = None
    for d in days:
        if prev is not None and d - prev == timedelta(days=1):
            cur += 1
        else:
            cur, cur_start = 1, d
        if cur > best:
            best, best_start = cur, cur_start
        prev = d
    return best, best_start


def _eras(monthly: list[MonthStat]) -> list[Era]:
    if not monthly:
        return []
    counts = [m.count for m in monthly]
    peak = max(counts)
    med = statistics.median(counts)

    def level(c: int) -> str:
        if c == 0:
            return "dormant"
        if c >= max(med * 1.6, peak * 0.6):
            return "peak"
        if c >= med * 0.5:
            return "active"
        return "quiet"

    eras: list[Era] = []
    for m in monthly:
        lv = level(m.count)
        if eras and eras[-1].level == lv:
            e = eras[-1]
            e.end_month = m.month
            e.messages += m.count
        else:
            eras.append(Era(start_month=m.month, end_month=m.month, level=lv, messages=m.count, top_participant_ids=[]))
    # top participants per era
    idx = 0
    for e in eras:
        agg: Counter[str] = Counter()
        while idx < len(monthly) and monthly[idx].month <= e.end_month:
            agg.update(monthly[idx].by_participant)
            idx += 1
        e.top_participant_ids = [pid for pid, _ in agg.most_common(3)]
    return eras


def _month_range(first: datetime, last: datetime) -> list[str]:
    out, y, m = [], first.year, first.month
    while (y, m) <= (last.year, last.month):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def compute_stats(chat: ParsedChat) -> ChatStats:
    msgs = [m for m in chat.messages if m.is_participant_message]
    system_count = sum(1 for m in chat.messages if m.type is MessageType.SYSTEM)
    if not msgs:
        raise ValueError("chat has no participant messages")

    hourly = [0] * 24
    weekday = [0] * 7
    weekday_hour = [[0] * 24 for _ in range(7)]
    daily: Counter[date] = Counter()
    monthly: dict[str, Counter[str]] = defaultdict(Counter)
    all_emojis: Counter[str] = Counter()
    all_words: Counter[str] = Counter()
    total_words = 0

    per: dict[str, dict] = {
        p.id: {
            "msgs": [],
            "hourly": [0] * 24,
            "emojis": Counter(),
            "words": Counter(),
            "word_total": 0,
            "longest": 0,
            "links": 0,
            "questions": 0,
            "starts": 0,
            "reply_minutes": [],
            "bursts": 0,
            "days": set(),
        }
        for p in chat.participants
    }

    for m in msgs:
        ts = m.timestamp
        hourly[ts.hour] += 1
        weekday[ts.weekday()] += 1
        weekday_hour[ts.weekday()][ts.hour] += 1
        daily[ts.date()] += 1
        monthly[f"{ts.year:04d}-{ts.month:02d}"][m.sender_id or ""] += 1
        d = per[m.sender_id or ""]
        d["msgs"].append(m)
        d["hourly"][ts.hour] += 1
        d["days"].add(ts.date())
        if m.type is MessageType.TEXT:
            w = words(m.text)
            total_words += len(w)
            d["word_total"] += len(w)
            d["longest"] = max(d["longest"], len(w))
            cw = content_words(m.text)
            d["words"].update(cw)
            all_words.update(cw)
            e = emojis(m.text)
            d["emojis"].update(e)
            all_emojis.update(e)
            d["links"] += len(URL_RE.findall(m.text))
            if "?" in m.text:
                d["questions"] += 1

    # sessions, starts, replies, bursts, interactions
    sessions: list[Session] = []
    interactions: Counter[tuple[str, str]] = Counter()
    sess_start = 0
    run_len = 1
    for i, m in enumerate(msgs):
        prev = msgs[i - 1] if i else None
        new_session = prev is None or m.timestamp - prev.timestamp > SESSION_GAP
        if new_session:
            if prev is not None:
                seg = msgs[sess_start:i]
                sessions.append(_session(seg))
            sess_start = i
            per[m.sender_id or ""]["starts"] += 1
        if prev is not None and prev.sender_id == m.sender_id and not new_session:
            run_len += 1
            if run_len == 3:
                per[m.sender_id or ""]["bursts"] += 1
        else:
            run_len = 1
        if prev is not None and prev.sender_id != m.sender_id and m.timestamp - prev.timestamp <= REPLY_WINDOW:
            per[m.sender_id or ""]["reply_minutes"].append((m.timestamp - prev.timestamp).total_seconds() / 60)
            interactions[(m.sender_id or "", prev.sender_id or "")] += 1
    sessions.append(_session(msgs[sess_start:]))

    first, last = msgs[0].timestamp, msgs[-1].timestamp
    for m in msgs:  # exports can be slightly out of order
        first, last = min(first, m.timestamp), max(last, m.timestamp)
    month_keys = _month_range(first, last)
    monthly_stats = [
        MonthStat(month=k, count=sum(monthly[k].values()), by_participant=dict(monthly[k])) for k in month_keys
    ]
    days_sorted = sorted(daily)
    streak, streak_start = _streak(days_sorted)
    busiest = max(daily.items(), key=lambda kv: kv[1]) if daily else None

    participants_stats: list[ParticipantStats] = []
    for p in chat.participants:
        d = per[p.id]
        pm: list[Message] = d["msgs"]
        if not pm:
            continue
        text_msgs = [m for m in pm if m.type is MessageType.TEXT]
        replies = d["reply_minutes"]
        participants_stats.append(
            ParticipantStats(
                participant_id=p.id,
                name=p.name,
                messages=len(pm),
                share=round(len(pm) / len(msgs), 4),
                text_messages=len(text_msgs),
                words=d["word_total"],
                avg_words_per_message=round(d["word_total"] / len(text_msgs), 2) if text_msgs else 0.0,
                longest_message_words=d["longest"],
                media=sum(1 for m in pm if m.type is MessageType.MEDIA),
                deleted=sum(1 for m in pm if m.type is MessageType.DELETED),
                edited=sum(1 for m in pm if m.edited),
                links=d["links"],
                questions=d["questions"],
                emoji_total=sum(d["emojis"].values()),
                top_emojis=[Count(key=k, count=c) for k, c in d["emojis"].most_common(8)],
                top_words=[Count(key=k, count=c) for k, c in d["words"].most_common(15)],
                top_phrases=_phrases(text_msgs, min_count=3, limit=10),
                hourly=d["hourly"],
                busiest_hour=max(range(24), key=lambda h: d["hourly"][h]),
                night_messages=sum(d["hourly"][0:5]),
                conversation_starts=d["starts"],
                median_reply_minutes=round(statistics.median(replies), 1) if replies else None,
                bursts=d["bursts"],
                first_message_at=_iso(pm[0].timestamp),
                last_message_at=_iso(pm[-1].timestamp),
                active_days=len(d["days"]),
            )
        )

    text_all = [m for m in msgs if m.type is MessageType.TEXT]
    return ChatStats(
        total_messages=len(msgs),
        text_messages=len(text_all),
        media_messages=sum(1 for m in msgs if m.type is MessageType.MEDIA),
        deleted_messages=sum(1 for m in msgs if m.type is MessageType.DELETED),
        system_messages=system_count,
        total_words=total_words,
        total_emojis=sum(all_emojis.values()),
        first_message_at=_iso(first),
        last_message_at=_iso(last),
        span_days=(last.date() - first.date()).days + 1,
        active_days=len(daily),
        avg_messages_per_active_day=round(len(msgs) / len(daily), 1),
        longest_streak_days=streak,
        longest_streak_start=streak_start.isoformat() if streak_start else None,
        busiest_day=DayStat(day=busiest[0].isoformat(), count=busiest[1]) if busiest else None,
        busiest_hour=max(range(24), key=lambda h: hourly[h]),
        hourly=hourly,
        weekday=weekday,
        weekday_hour=weekday_hour,
        monthly=monthly_stats,
        daily=[DayStat(day=d.isoformat(), count=daily[d]) for d in days_sorted],
        eras=_eras(monthly_stats),
        sessions_count=len(sessions),
        longest_sessions=sorted(sessions, key=lambda s: -s.messages)[:10],
        top_emojis=[Count(key=k, count=c) for k, c in all_emojis.most_common(20)],
        top_words=[Count(key=k, count=c) for k, c in all_words.most_common(40)],
        top_phrases=_phrases(text_all, min_count=3, limit=25),
        interactions=[
            PairInteraction(from_id=a, to_id=b, replies=c) for (a, b), c in interactions.most_common() if a and b
        ],
        participants=participants_stats,
    )


def _session(seg: list[Message]) -> Session:
    return Session(
        start_message_id=seg[0].id,
        end_message_id=seg[-1].id,
        started_at=_iso(seg[0].timestamp),
        ended_at=_iso(seg[-1].timestamp),
        messages=len(seg),
        participants=len({m.sender_id for m in seg}),
    )


def participant_stats(stats: ChatStats, participant_id: str) -> ParticipantStats | None:
    return next((p for p in stats.participants if p.participant_id == participant_id), None)


def weekday_name(i: int) -> str:
    return WEEKDAYS[i]
