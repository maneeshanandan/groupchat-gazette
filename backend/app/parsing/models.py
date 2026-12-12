"""Data structures produced by the WhatsApp parser."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class MessageType(StrEnum):
    TEXT = "text"
    MEDIA = "media"
    DELETED = "deleted"
    POLL = "poll"
    LOCATION = "location"
    CONTACT = "contact"
    UNAVAILABLE = "unavailable"  # "Waiting for this message", view-once "null"
    SYSTEM = "system"


class ChatType(StrEnum):
    GROUP = "group"
    DIRECT = "direct"


class DateOrder(StrEnum):
    DMY = "DMY"
    MDY = "MDY"
    YMD = "YMD"


@dataclass(slots=True)
class Message:
    id: str
    index: int
    timestamp: datetime
    sender_id: str | None  # None for system messages
    text: str
    type: MessageType
    edited: bool = False
    media_kind: str | None = None

    @property
    def is_participant_message(self) -> bool:
        return self.type is not MessageType.SYSTEM and self.sender_id is not None

    def to_compact(self) -> list[Any]:
        return [
            self.id,
            self.index,
            self.timestamp.isoformat(timespec="seconds"),
            self.sender_id,
            self.text,
            self.type.value,
            1 if self.edited else 0,
            self.media_kind,
        ]

    @classmethod
    def from_compact(cls, row: list[Any]) -> Message:
        return cls(
            id=row[0],
            index=row[1],
            timestamp=datetime.fromisoformat(row[2]),
            sender_id=row[3],
            text=row[4],
            type=MessageType(row[5]),
            edited=bool(row[6]),
            media_kind=row[7],
        )


@dataclass(slots=True)
class Participant:
    id: str
    name: str
    message_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "message_count": self.message_count}


@dataclass(slots=True)
class ParseReport:
    total_lines: int = 0
    header_lines: int = 0
    continuation_lines: int = 0
    preamble_lines: int = 0
    system_messages: int = 0
    date_order: DateOrder = DateOrder.DMY
    date_order_confident: bool = True
    platform: str = "unknown"  # android | ios | mixed
    encoding: str = "utf-8"
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_lines": self.total_lines,
            "header_lines": self.header_lines,
            "continuation_lines": self.continuation_lines,
            "preamble_lines": self.preamble_lines,
            "system_messages": self.system_messages,
            "date_order": self.date_order.value,
            "date_order_confident": self.date_order_confident,
            "platform": self.platform,
            "encoding": self.encoding,
            "warnings": list(self.warnings),
        }


@dataclass(slots=True)
class ParsedChat:
    chat_type: ChatType
    title: str
    participants: list[Participant]
    messages: list[Message]
    report: ParseReport

    @property
    def participant_by_id(self) -> dict[str, Participant]:
        return {p.id: p for p in self.participants}

    def name_of(self, participant_id: str | None) -> str:
        if participant_id is None:
            return "System"
        p = self.participant_by_id.get(participant_id)
        return p.name if p else "Unknown"

    def to_storage(self) -> tuple[dict[str, Any], list[list[Any]]]:
        """Split into (meta, compact messages) for encrypted storage."""
        first = next((m.timestamp for m in self.messages), None)
        last = self.messages[-1].timestamp if self.messages else None
        meta = {
            "chat_type": self.chat_type.value,
            "title": self.title,
            "participants": [p.to_dict() for p in self.participants],
            "report": self.report.to_dict(),
            "first_timestamp": first.isoformat(timespec="seconds") if first else None,
            "last_timestamp": last.isoformat(timespec="seconds") if last else None,
        }
        return meta, [m.to_compact() for m in self.messages]

    @classmethod
    def from_storage(cls, meta: dict[str, Any], rows: list[list[Any]]) -> ParsedChat:
        report_d = meta["report"]
        report = ParseReport(
            total_lines=report_d["total_lines"],
            header_lines=report_d["header_lines"],
            continuation_lines=report_d["continuation_lines"],
            preamble_lines=report_d["preamble_lines"],
            system_messages=report_d["system_messages"],
            date_order=DateOrder(report_d["date_order"]),
            date_order_confident=report_d["date_order_confident"],
            platform=report_d["platform"],
            encoding=report_d["encoding"],
            warnings=list(report_d["warnings"]),
        )
        return cls(
            chat_type=ChatType(meta["chat_type"]),
            title=meta["title"],
            participants=[Participant(**p) for p in meta["participants"]],
            messages=[Message.from_compact(r) for r in rows],
            report=report,
        )
