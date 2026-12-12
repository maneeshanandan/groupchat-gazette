"""High-level AI client used by the pipeline: prompt rendering, schema enforcement, Pydantic validation,
retries with backoff, concurrency limits and usage/cost recording."""

from __future__ import annotations

import asyncio
import copy
import logging
import random
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.config import Settings

from . import errors as codes
from .errors import AIError
from .pricing import estimate_cost
from .prompts import load_prompt, system_prompt
from .provider import ImageResult, LLMProvider, Usage

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

UsageSink = Callable[[str | None, str, Usage, bool, str | None, float | None], None]


def to_json_schema(model: type[BaseModel]) -> dict[str, Any]:
    """Pydantic JSON schema with $refs inlined (maximises compatibility with structured-output APIs)."""
    schema = model.model_json_schema()
    defs = schema.pop("$defs", {})

    def resolve(node: Any, in_properties: bool = False) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                name = node["$ref"].rsplit("/", 1)[-1]
                return resolve(copy.deepcopy(defs[name]))
            if in_properties:  # keys are field names (a field may be called "title")
                return {k: resolve(v) for k, v in node.items()}
            return {
                k: resolve(v, in_properties=(k == "properties"))
                for k, v in node.items()
                if k not in ("title", "default")  # schema metadata only
            }
        if isinstance(node, list):
            return [resolve(v) for v in node]
        return node

    return resolve(schema)


@dataclass(slots=True)
class CallMeta:
    prompt_id: str
    prompt_version: str
    model_id: str


class AIClient:
    def __init__(self, provider: LLMProvider | None, settings: Settings, usage_sink: UsageSink) -> None:
        self.provider = provider
        self.settings = settings
        self._usage_sink = usage_sink
        self._sem = asyncio.Semaphore(settings.gemini_max_concurrency)

    @property
    def configured(self) -> bool:
        return self.provider is not None

    def model_for(self, tier: str) -> str:
        return self.settings.gemini_model_fast if tier == "fast" else self.settings.gemini_model_analysis

    def _record(self, chat_id: str | None, prompt_id: str, usage: Usage, ok: bool, code: str | None) -> None:
        cost = estimate_cost(
            usage.model_id, usage.input_tokens, usage.output_tokens + usage.thinking_tokens, usage.images
        )
        try:
            self._usage_sink(chat_id, prompt_id, usage, ok, code, cost)
        except Exception:  # usage tracking must never break analysis
            log.exception("failed to record AI usage")

    async def _backoff(self, attempt: int) -> None:
        await asyncio.sleep(min(60.0, 2.0 * (2**attempt)) + random.uniform(0, 1.5))

    async def structured(
        self,
        prompt_id: str,
        values: dict[str, str],
        schema: type[T],
        *,
        chat_id: str | None,
        tier: str | None = None,
        temperature: float | None = None,
        validate: Callable[[T], list[str]] | None = None,
    ) -> tuple[T, CallMeta]:
        """Render `prompt_id`, call the model with `schema` enforced, validate, retry on failure.

        `validate` may return semantic problems (e.g. missing participants); they trigger one repair retry.
        """
        if self.provider is None:
            raise codes.not_configured()
        template = load_prompt(prompt_id)
        model = self.model_for(tier or template.tier)
        prompt = template.render(values)
        json_schema = to_json_schema(schema)
        max_attempts = self.settings.gemini_max_retries + 1
        repair_note = ""
        last_error: AIError | None = None
        for attempt in range(max_attempts):
            usage = Usage(model_id=model)
            try:
                async with self._sem:
                    result = await self.provider.generate_json(
                        model=model,
                        system=system_prompt(),
                        prompt=prompt + repair_note,
                        json_schema=json_schema,
                        temperature=temperature,
                    )
                usage = result.usage
                parsed = schema.model_validate(result.data)
                problems = validate(parsed) if validate else []
                if problems and attempt < max_attempts - 1 and not repair_note:
                    self._record(chat_id, prompt_id, usage, False, codes.INVALID_OUTPUT)
                    repair_note = (
                        "\n\nYOUR PREVIOUS ANSWER HAD THESE PROBLEMS — fix them in this answer:\n- "
                        + "\n- ".join(problems[:15])
                    )
                    log.info("prompt=%s semantic repair retry (%d problems)", prompt_id, len(problems))
                    continue
                self._record(chat_id, prompt_id, usage, True, None)
                return parsed, CallMeta(prompt_id, template.version, model)
            except ValidationError as exc:
                self._record(chat_id, prompt_id, usage, False, codes.INVALID_OUTPUT)
                last_error = AIError(
                    codes.INVALID_OUTPUT, "The AI response did not match the expected structure.", retryable=True
                )
                repair_note = (
                    "\n\nYOUR PREVIOUS ANSWER FAILED SCHEMA VALIDATION. Return JSON that matches the schema exactly. "
                    f"Errors: {exc.errors(include_input=False, include_url=False)[:8]}"
                )
                log.warning("prompt=%s attempt=%d schema validation failed", prompt_id, attempt + 1)
            except AIError as exc:
                failed_usage = getattr(exc, "usage", usage)
                self._record(chat_id, prompt_id, failed_usage, False, exc.code)
                last_error = exc
                log.warning("prompt=%s attempt=%d error=%s", prompt_id, attempt + 1, exc.code)
                if not exc.retryable:
                    raise
                await self._backoff(attempt)
        assert last_error is not None
        raise last_error

    async def image(
        self, prompt: str, *, chat_id: str | None, prompt_id: str, aspect_ratio: str = "3:4"
    ) -> tuple[ImageResult, str]:
        if self.provider is None:
            raise codes.not_configured()
        model = self.settings.gemini_model_image
        last_error: AIError | None = None
        for attempt in range(min(3, self.settings.gemini_max_retries + 1)):
            try:
                async with self._sem:
                    result = await self.provider.generate_image(model=model, prompt=prompt, aspect_ratio=aspect_ratio)
                self._record(chat_id, prompt_id, result.usage, True, None)
                return result, model
            except AIError as exc:
                self._record(chat_id, prompt_id, Usage(model_id=model), False, exc.code)
                last_error = exc
                if not exc.retryable:
                    raise
                await self._backoff(attempt)
        assert last_error is not None
        raise last_error
