from datetime import datetime, timedelta

from app.analytics.stats import compute_stats
from app.analytics.text import content_words, emojis
from app.parsing.whatsapp import parse_whatsapp_export, participant_id_for


def build(lines: list[tuple[datetime, str, str]]) -> str:
    return "".join(f"{t:%d/%m/%Y, %H:%M} - {who}: {text}\n" for t, who, text in lines)


def test_counts_hours_and_replies():
    t0 = datetime(2024, 1, 15, 22, 0)
    lines = [
        (t0, "A", "hello there 😂😂"),
        (t0 + timedelta(minutes=2), "B", "hi! what's the plan?"),
        (t0 + timedelta(minutes=3), "B", "anyone?"),
        (t0 + timedelta(minutes=4), "B", "chalo phir"),
        (t0 + timedelta(minutes=10), "A", "<Media omitted>"),
        (t0 + timedelta(days=1, hours=3), "A", "new session https://example.com"),
        (t0 + timedelta(days=40), "B", "bhai kal milte hai"),
    ]
    stats = compute_stats(parse_whatsapp_export(build(lines)))
    assert stats.total_messages == 7
    assert stats.media_messages == 1
    assert stats.hourly[22] == 6  # incl. the message 40 days later, also at 22:00
    assert stats.hourly[1] == 1
    assert stats.sessions_count == 3
    a = next(p for p in stats.participants if p.participant_id == participant_id_for("A"))
    b = next(p for p in stats.participants if p.participant_id == participant_id_for("B"))
    assert a.messages == 3 and b.messages == 4
    assert a.links == 1 and b.questions == 2
    assert b.bursts == 1
    assert a.emoji_total == 2 and a.top_emojis[0].key == "😂"
    assert b.median_reply_minutes == 2.0
    assert a.conversation_starts == 2 and b.conversation_starts == 1
    assert [m.month for m in stats.monthly] == ["2024-01", "2024-02"]
    assert sum(m.count for m in stats.monthly) == 7
    assert stats.span_days == 41
    assert stats.longest_streak_days == 1  # 15 Jan and 17 Jan are not consecutive


def test_phrases_and_first_occurrence():
    t0 = datetime(2024, 3, 1, 12, 0)
    lines = [(t0 + timedelta(minutes=i), "AB"[i % 2], f"msg {i} the council of 3am again") for i in range(6)]
    stats = compute_stats(parse_whatsapp_export(build(lines)))
    phrase = next(p for p in stats.top_phrases if "council" in p.phrase)
    assert phrase.count == 6 and phrase.first_message_id == "m0" and phrase.speakers == 2


def test_text_helpers():
    assert emojis("ok 👍🏽 and 🇮🇳 and 👨‍👩‍👧") == ["👍🏽", "🇮🇳", "👨‍👩‍👧"]
    assert "goa" in content_words("bhai Goa chalte hai yaar")
    assert "hai" not in content_words("bhai Goa chalte hai yaar")


def test_phrases_skip_filler_made_of_function_words():
    texts = [
        "i have the localised rain again",
        "i have seen localised rain",
        "is the localised rain here, i have to ask",
    ]
    raw = "\n".join(f"01/02/2026, 10:0{i} - {'Asha' if i % 2 else 'Ravi'}: {t}" for i, t in enumerate(texts))
    phrases = [p.phrase for p in compute_stats(parse_whatsapp_export(raw)).top_phrases]
    assert "localised rain" in phrases
    assert "i have" not in phrases
