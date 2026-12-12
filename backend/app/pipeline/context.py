"""Per-chat context used by every pipeline stage: roster refs, message lookup, transcript rendering."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any

from app.analytics.stats import ChatStats
from app.parsing.models import Message, MessageType, ParsedChat

MAX_MESSAGE_CHARS = 1200
CHARS_PER_TOKEN = 3.2  # conservative for mixed Hinglish/Devanagari/emoji text

_MEDIA_LABEL = {
    MessageType.MEDIA: "<attachment{kind}>",
    MessageType.DELETED: "<deleted message>",
    MessageType.LOCATION: "<shared a location>",
    MessageType.CONTACT: "<shared a contact>",
    MessageType.UNAVAILABLE: "<unavailable message>",
}


def estimate_tokens(text: str) -> int:
    return int(len(text) / CHARS_PER_TOKEN) + 1


def _neutralise(text: str) -> str:
    # Prevent chat content from closing our delimiter tags or forging new transcript lines.
    return (
        text.replace("</chat_transcript", "<\\/chat_transcript")
        .replace("</data", "<\\/data")
        .replace("<chat_transcript", "<\\chat_transcript")
    )


@dataclass
class ChatContext:
    chat_id: str
    chat: ParsedChat
    stats: ChatStats
    _render_cache: dict[str, str] = field(default_factory=dict)

    @cached_property
    def messages(self) -> list[Message]:
        return self.chat.messages

    @cached_property
    def by_id(self) -> dict[str, Message]:
        return {m.id: m for m in self.chat.messages}

    @cached_property
    def ref_of(self) -> dict[str, str]:
        """participant_id -> roster ref (P1 = most active)."""
        return {p.id: f"P{i + 1}" for i, p in enumerate(self.chat.participants)}

    @cached_property
    def pid_of_ref(self) -> dict[str, str]:
        return {ref: pid for pid, ref in self.ref_of.items()}

    @cached_property
    def name_of(self) -> dict[str, str]:
        return {p.id: p.name for p in self.chat.participants}

    def resolve_ref(self, ref: str | None) -> str | None:
        if not ref:
            return None
        ref = ref.strip().upper()
        if ref in self.pid_of_ref:
            return self.pid_of_ref[ref]
        # Tolerate the model returning a display name instead of a ref.
        for pid, name in self.name_of.items():
            if name.casefold() == ref.casefold():
                return pid
        return None

    def roster_text(self, pids: list[str] | None = None) -> str:
        lines = []
        for p in self.chat.participants:
            if pids is not None and p.id not in pids:
                continue
            lines.append(f"{self.ref_of[p.id]} = {p.name}")
        return "\n".join(lines)

    def render(self, m: Message, *, mark: str | None = None) -> str:
        key = m.id if mark is None else f"{m.id}*"
        cached = self._render_cache.get(key)
        if cached is not None:
            return cached
        ts = m.timestamp.strftime("%Y-%m-%d %H:%M")
        if m.type is MessageType.SYSTEM:
            line = f"[{m.id}] {ts} (system notice) {m.text[:300]}"
        else:
            who = self.name_of.get(m.sender_id or "", "Unknown")
            star = "★ " if mark and m.sender_id == mark else ""
            if m.type in _MEDIA_LABEL:
                body = _MEDIA_LABEL[m.type].format(kind=f": {m.media_kind}" if m.media_kind else "")
                if m.text:
                    body += " " + m.text
            elif m.type is MessageType.POLL:
                body = "<poll> " + m.text
            else:
                body = m.text
            if len(body) > MAX_MESSAGE_CHARS:
                body = body[:MAX_MESSAGE_CHARS] + " …[truncated]"
            if m.edited:
                body += " (edited)"
            body = _neutralise(body).replace("\n", "\n        ")
            line = f"{star}[{m.id}] {ts} {who}: {body}"
        self._render_cache[key] = line
        return line

    def transcript(self, msgs: list[Message], *, mark: str | None = None, overlap_until: int | None = None) -> str:
        out = []
        for m in msgs:
            prefix = "(overlap) " if overlap_until is not None and m.index < overlap_until else ""
            out.append(prefix + self.render(m, mark=mark))
        return "\n".join(out)

    def earliest(self, ids: list[str]) -> str | None:
        valid = [self.by_id[i] for i in ids if i in self.by_id]
        return min(valid, key=lambda m: m.index).id if valid else None


def compact_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
