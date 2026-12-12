"""WhatsApp chat export parser (Android and iOS text exports).

Pure function of the decoded text: no I/O, no logging of content.

Supported header shapes (after invisible-character normalisation):
    Android: ``31/12/23, 21:15 - Name: text``      ``12/31/23, 9:15 PM - Name: text``
    iOS:     ``[31/12/23, 21:15:07] Name: text``   ``[2023-12-31, 9:15:07 PM] Name: text``
Date separators ``/ . -``; 2 or 4 digit years; optional seconds; AM/PM variants
(``PM``, ``pm``, ``p.m.``, ``p. m.``); comma between date and time optional.
"""

from __future__ import annotations

import hashlib
import itertools
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime

from .models import (
    ChatType,
    DateOrder,
    Message,
    MessageType,
    ParsedChat,
    ParseReport,
    Participant,
)


class ChatParseError(ValueError):
    """Raised when the input cannot be interpreted as a WhatsApp export. Message is user-safe."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


# Directional marks / BOM that WhatsApp inserts around names, timestamps and placeholders.
_INVISIBLE = "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"
_INVISIBLE_RE = re.compile(f"[{_INVISIBLE}]")
_SPACES_RE = re.compile(r"[\u00a0\u202f\u2007\u2009]")

_DATE = r"(?P<date>\d{1,4}[./-]\d{1,2}[./-]\d{1,4})"
_TIME = r"(?P<time>\d{1,2}[:.]\d{2}(?:[:.]\d{2})?)"
_AMPM = r"(?:\s?(?P<ampm>[AaPp]\.?\s?[Mm]\.?))?"
ANDROID_RE = re.compile(rf"^{_DATE},?\s{_TIME}{_AMPM}\s?[-–]\s(?P<rest>.*)$")
IOS_RE = re.compile(rf"^\[{_DATE},?\s{_TIME}{_AMPM}\]\s(?P<rest>.*)$")

# Phrases that only appear in system notifications. Matched against the text *before* the first
# ": " (a would-be sender) or against the whole remainder when there is no sender separator.
_SYSTEM_PHRASES = [
    r"messages and calls are end-to-end encrypted",
    r"messages to this group are now secured",
    r"created (?:the )?group",
    r"created this group",
    r"\badded\b",
    r"\bremoved\b",
    r"\bleft$",
    r"joined using this group'?s invite link",
    r"joined using an? (?:group )?(?:invite )?link",
    r"joined from the community",
    r"\bjoined\b",
    r"changed the (?:group )?subject",
    r"changed the group name",
    r"changed (?:this )?group'?s? (?:icon|description|settings)",
    r"changed the group description",
    r"deleted this group'?s icon",
    r"changed their phone number",
    r"changed (?:to|from) \+?\d",
    r"security code (?:with .+ )?changed",
    r"you'?re now an admin",
    r"is now an admin",
    r"no longer an admin",
    r"turned (?:on|off) disappearing messages",
    r"updated the message timer",
    r"disappearing messages",
    r"\bpinned a message\b",
    r"\bunpinned\b",
    r"this chat is with a business account",
    r"missed (?:voice|video|group) call",
    r"you blocked this contact",
    r"you unblocked this contact",
    r"reset this group'?s invite link",
    r"changed the settings",
    r"requested to join",
    r"now allows",
    r"tap to (?:learn more|change)",
    r"is a contact",
    r"started a (?:voice |video )?call",
    r"this group has over",
    r"settings so only admins",
    r"you were added",
    r"you'?re no longer",
]
_SYSTEM_RE = re.compile("|".join(_SYSTEM_PHRASES), re.IGNORECASE)
_SYSTEM_VERB_RE = re.compile(r"\b(?:changed|created|added|removed|joined|left|deleted|turned|pinned|reset)\b", re.I)
_SUBJECT_RE = re.compile(
    r"(?:created group|changed the (?:group )?subject(?: from .+?)? to|changed the group name(?: from .+?)? to)\s+[\"“](?P<title>.+?)[\"”]",
    re.IGNORECASE,
)
_GROUP_EVIDENCE_RE = re.compile(
    r"created (?:the )?group|created this group|\badded\b|\bremoved\b|\bleft$|joined using|changed the (?:group )?subject|group'?s? (?:icon|description|settings)|admin",
    re.IGNORECASE,
)

_MEDIA_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^<media omitted>$", re.I), "media"),
    (re.compile(r"^(image|video|audio|sticker|gif|document|video note) omitted$", re.I), "{0}"),
    (re.compile(r"^contact card omitted$", re.I), "contact"),
    (re.compile(r"^<attached: [^>]+>$", re.I), "attachment"),
    (
        re.compile(
            r"^.{1,200}\.(?:jpe?g|png|webp|gif|mp4|3gp|opus|ogg|m4a|mp3|aac|pdf|docx?|xlsx?|pptx?|vcf|webm|heic)\s\(file attached\)",
            re.I,
        ),
        "attachment",
    ),
    (re.compile(r"^.{0,200}<attached: [^>]+>$", re.I), "document"),
]
_DELETED_RE = re.compile(
    r"^(?:this message was deleted\.?|you deleted this message\.?|this message was deleted by (?:an )?admin.*)$",
    re.IGNORECASE,
)
_EDITED_SUFFIX_RE = re.compile(r"\s*<this message was edited>$", re.IGNORECASE)
_UNAVAILABLE_RE = re.compile(
    r"^(?:null|waiting for this message\..*|view once (?:photo|video|voice message))$", re.IGNORECASE
)
_LOCATION_RE = re.compile(r"^(?:location|live location shared|live location ended)\b", re.IGNORECASE)
_POLL_RE = re.compile(r"^poll:", re.IGNORECASE)


def normalize_name(name: str) -> str:
    name = _INVISIBLE_RE.sub("", name)
    name = _SPACES_RE.sub(" ", name)
    name = unicodedata.normalize("NFC", name)
    return " ".join(name.split())


def participant_id_for(name: str) -> str:
    digest = hashlib.sha256(normalize_name(name).casefold().encode("utf-8")).hexdigest()
    return f"p_{digest[:10]}"


@dataclass(slots=True)
class _Raw:
    date: tuple[str, str, str]
    time: str
    ampm: str | None
    rest: str
    platform: str
    line: str
    continuation: list[str]


def _split_date(date: str) -> tuple[str, str, str]:
    parts = re.split(r"[./-]", date)
    return parts[0], parts[1], parts[2]


def _strip_leading_invisible(line: str) -> str:
    i = 0
    while i < len(line) and line[i] in _INVISIBLE:
        i += 1
    return line[i:]


def _match_header(line: str) -> _Raw | None:
    candidate = _SPACES_RE.sub(" ", _strip_leading_invisible(line))
    # iOS puts LRM inside brackets too, e.g. "[\u200e31/12/23, ...]"; strip invisible chars only within the header area.
    head, sep, tail = candidate.partition("]")
    if candidate.startswith("[") and sep:
        candidate = _INVISIBLE_RE.sub("", head) + sep + tail
        m = IOS_RE.match(candidate)
        platform = "ios"
    else:
        m = ANDROID_RE.match(candidate)
        platform = "android"
    if not m:
        return None
    return _Raw(
        date=_split_date(m.group("date")),
        time=m.group("time"),
        ampm=m.group("ampm"),
        rest=m.group("rest"),
        platform=platform,
        line=line,
        continuation=[],
    )


def _detect_date_order(raws: list[_Raw], report: ParseReport) -> DateOrder:
    if not raws:
        return DateOrder.DMY
    if all(len(r.date[0]) == 4 for r in raws[:50]):
        return DateOrder.YMD
    first_gt12 = sum(1 for r in raws if int(r.date[0]) > 12)
    second_gt12 = sum(1 for r in raws if int(r.date[1]) > 12)
    if first_gt12 and not second_gt12:
        return DateOrder.DMY
    if second_gt12 and not first_gt12:
        return DateOrder.MDY
    if first_gt12 and second_gt12:
        report.warnings.append("The export mixes day-first and month-first dates; the most common format was used.")
        return DateOrder.DMY if first_gt12 >= second_gt12 else DateOrder.MDY
    # Fully ambiguous (all day values ≤ 12): choose the order with fewer backwards jumps in time.
    report.date_order_confident = False

    def backwards(order: DateOrder) -> int:
        count, prev = 0, None
        for r in raws:
            dt = _build_datetime(r, order)
            if dt is None:
                continue
            if prev is not None and dt < prev:
                count += 1
            prev = dt
        return count

    dmy, mdy = backwards(DateOrder.DMY), backwards(DateOrder.MDY)
    chosen = DateOrder.MDY if mdy < dmy else DateOrder.DMY
    report.warnings.append(
        "Dates in this export are ambiguous (every day value is 12 or less). "
        f"Interpreted as {'month/day/year' if chosen is DateOrder.MDY else 'day/month/year'}; "
        "you can re-upload choosing the other format if dates look wrong."
    )
    return chosen


def _build_datetime(r: _Raw, order: DateOrder) -> datetime | None:
    a, b, c = (int(x) for x in r.date)
    if order is DateOrder.YMD:
        year, month, day = a, b, c
    elif order is DateOrder.MDY:
        month, day, year = a, b, c
    else:
        day, month, year = a, b, c
    if year < 100:
        year += 2000
    tparts = [int(x) for x in re.split(r"[:.]", r.time)]
    hour, minute = tparts[0], tparts[1]
    second = tparts[2] if len(tparts) > 2 else 0
    if r.ampm:
        is_pm = r.ampm.strip().lower().startswith("p")
        if hour == 12:
            hour = 0 if not is_pm else 12
        elif is_pm:
            hour += 12
    try:
        return datetime(year, month, day, hour, minute, second)
    except ValueError:
        return None


def _classify_content(text: str) -> tuple[MessageType, str | None, str, bool]:
    """Return (type, media_kind, cleaned_text, edited)."""
    edited = False
    cleaned = text
    if _EDITED_SUFFIX_RE.search(cleaned):
        edited = True
        cleaned = _EDITED_SUFFIX_RE.sub("", cleaned)
    probe = _INVISIBLE_RE.sub("", cleaned).strip()
    first_line = probe.split("\n", 1)[0]
    if _DELETED_RE.match(probe):
        return MessageType.DELETED, None, "", edited
    if _UNAVAILABLE_RE.match(probe):
        return MessageType.UNAVAILABLE, None, "", edited
    for pattern, kind in _MEDIA_PATTERNS:
        m = pattern.match(first_line)
        if m:
            media_kind = kind.format(*(g.lower() for g in m.groups())) if "{0}" in kind else kind
            if media_kind == "contact":
                return MessageType.CONTACT, "contact", "", edited
            caption = probe.split("\n", 1)[1].strip() if "\n" in probe else ""
            return MessageType.MEDIA, media_kind, caption, edited
    if _POLL_RE.match(first_line):
        return MessageType.POLL, None, probe, edited
    if _LOCATION_RE.match(first_line) and ("maps." in probe or "live location" in probe.lower()):
        return MessageType.LOCATION, None, "", edited
    return MessageType.TEXT, None, _INVISIBLE_RE.sub("", cleaned).strip("\n"), edited


def parse_whatsapp_export(
    text: str, *, date_order: DateOrder | None = None, encoding: str = "utf-8", max_messages: int | None = None
) -> ParsedChat:
    report = ParseReport(encoding=encoding)
    if not text or not text.strip():
        raise ChatParseError("empty_file", "The file is empty.")

    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    report.total_lines = len(lines)
    raws: list[_Raw] = []
    for line in lines:
        raw = _match_header(line)
        if raw is not None:
            raws.append(raw)
            if max_messages is not None and len(raws) > max_messages:
                raise ChatParseError(
                    "too_many_messages",
                    f"This export has more than {max_messages:,} messages, which is above the supported limit.",
                )
        elif raws:
            raws[-1].continuation.append(line)
            report.continuation_lines += 1
        elif line.strip():
            report.preamble_lines += 1

    if not raws:
        raise ChatParseError(
            "not_whatsapp_export",
            "This doesn't look like a WhatsApp chat export. Export the chat from WhatsApp "
            "(Chat → More → Export chat → Without media) and upload the .txt file.",
        )
    report.header_lines = len(raws)
    if report.preamble_lines:
        report.warnings.append(f"Ignored {report.preamble_lines} line(s) before the first message.")
    platforms = {r.platform for r in raws}
    report.platform = platforms.pop() if len(platforms) == 1 else "mixed"

    order = date_order or _detect_date_order(raws, report)
    if date_order:
        report.date_order_confident = True
    report.date_order = order

    messages: list[Message] = []
    names: dict[str, str] = {}
    counts: dict[str, int] = {}
    titles: list[str] = []
    group_evidence = False
    invalid_dates = 0

    for raw in raws:
        ts = _build_datetime(raw, order)
        if ts is None:
            # A header-shaped line with an impossible date is treated as message content.
            invalid_dates += 1
            if messages:
                extra = "\n".join([raw.line, *raw.continuation])
                messages[-1].text = (messages[-1].text + "\n" + extra).strip("\n")
            continue
        body = "\n".join([raw.rest, *raw.continuation]).rstrip("\n")
        sender_part, sep, content = raw.rest.partition(": ")
        idx = len(messages)
        mid = f"m{idx}"

        is_system = False
        if not sep:
            is_system = True
        else:
            sender_clean = normalize_name(sender_part)
            content_probe = _INVISIBLE_RE.sub("", content).strip()
            if not sender_clean:
                is_system = True
            elif _SYSTEM_RE.search(sender_clean) and _SYSTEM_VERB_RE.search(sender_clean):
                # e.g. 'Alex changed the subject from "Trip: Goa" to ...' split at the inner colon.
                is_system = True
            elif content.startswith("\u200e") and _SYSTEM_RE.search(content_probe) and not _media_like(content_probe):
                # iOS: system notification attributed to the group name.
                is_system = True

        if is_system:
            sys_text = _INVISIBLE_RE.sub("", body).strip()
            if raw.platform == "ios" and sep and content.startswith("\u200e"):
                sys_text = _INVISIBLE_RE.sub("", "\n".join([content, *raw.continuation])).strip()
            m_title = _SUBJECT_RE.search(sys_text)
            if m_title:
                titles.append(m_title.group("title"))
            if _GROUP_EVIDENCE_RE.search(sys_text):
                group_evidence = True
            messages.append(Message(mid, idx, ts, None, sys_text, MessageType.SYSTEM))
            report.system_messages += 1
            continue

        name = normalize_name(sender_part)
        pid = participant_id_for(name)
        names.setdefault(pid, name)
        counts[pid] = counts.get(pid, 0) + 1
        full_content = "\n".join([content, *raw.continuation])
        mtype, media_kind, cleaned, edited = _classify_content(full_content)
        messages.append(Message(mid, idx, ts, pid, cleaned, mtype, edited, media_kind))

    if invalid_dates:
        report.warnings.append(f"{invalid_dates} line(s) had impossible dates and were kept as message text.")

    participants = [Participant(pid, names[pid], counts[pid]) for pid in names]
    participants.sort(key=lambda p: (-p.message_count, p.name.casefold()))
    if not participants:
        raise ChatParseError(
            "no_participant_messages",
            "The export only contains system notifications — there are no messages to analyse.",
        )

    backwards = sum(1 for a, b in itertools.pairwise(messages) if b.timestamp < a.timestamp)
    if backwards > max(3, len(messages) // 100):
        report.warnings.append(
            f"{backwards} messages are out of chronological order; the date format may be misdetected."
        )

    if len(participants) > 2 or group_evidence:
        chat_type = ChatType.GROUP
    else:
        chat_type = ChatType.DIRECT
        if len(participants) == 1:
            report.warnings.append("Only one person sent messages in this export.")

    if titles:
        title = titles[-1]
    elif chat_type is ChatType.DIRECT:
        title = " & ".join(p.name for p in participants[:2])
    else:
        title = f"Group chat · {len(participants)} people"

    return ParsedChat(chat_type, title, participants, messages, report)


def _media_like(text: str) -> bool:
    return any(p.match(text.split("\n", 1)[0]) for p, _ in _MEDIA_PATTERNS) or bool(_DELETED_RE.match(text))
