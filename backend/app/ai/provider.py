"""Provider abstraction. Any LLM backend implements `LLMProvider`."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(slots=True)
class Usage:
    model_id: str
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    images: int = 0
    duration_ms: int = 0


@dataclass(slots=True)
class JSONResult:
    data: Any  # parsed JSON (validated by the caller against a Pydantic schema)
    raw_text: str
    usage: Usage


@dataclass(slots=True)
class ImageResult:
    data: bytes
    mime_type: str
    usage: Usage


class LLMProvider(Protocol):
    name: str

    async def generate_json(
        self, *, model: str, system: str, prompt: str, json_schema: dict[str, Any], temperature: float | None
    ) -> JSONResult:
        """Return a JSON object conforming (as far as the provider guarantees) to `json_schema`.
        Raise `AIError` with a category on failure. Retrying is handled by the caller."""
        ...

    async def generate_image(self, *, model: str, prompt: str, aspect_ratio: str) -> ImageResult: ...
