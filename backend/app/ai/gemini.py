"""Google Gemini implementation of `LLMProvider` using the official Google Gen AI SDK."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from typing import Any

import httpx
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from . import errors as codes
from .errors import AIError
from .provider import ImageResult, JSONResult, Usage


def _usage(model: str, response: Any, started: float, images: int = 0) -> Usage:
    meta = getattr(response, "usage_metadata", None)
    return Usage(
        model_id=model,
        input_tokens=int(getattr(meta, "prompt_token_count", 0) or 0),
        output_tokens=int(getattr(meta, "candidates_token_count", 0) or 0),
        thinking_tokens=int(getattr(meta, "thoughts_token_count", 0) or 0),
        images=images,
        duration_ms=int((time.monotonic() - started) * 1000),
    )


log = logging.getLogger(__name__)


def _daily_quota_message(text: str) -> str:
    """Name the exhausted model and when it resets, from Google's 429 body (which carries no chat content)."""
    model = re.search(r"model: ([\w.-]+)", text)
    delay = re.search(r"retryDelay'?\"?:\s*'?\"?(\d+)s", text)
    which = f" for {model.group(1)}" if model else ""
    when = ""
    if delay:
        minutes = int(delay.group(1)) // 60
        when = f" It resets in about {minutes // 60}h {minutes % 60:02d}m (midnight Pacific)."
    return (
        f"Gemini's daily request limit{which} is used up.{when} "
        "Try again after the reset, or enable billing / switch to a lighter model on the server."
    )


def _categorise(exc: Exception) -> AIError:
    if isinstance(exc, AIError):
        return exc
    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None) or 0
        status = str(getattr(exc, "status", "") or "")
        if code == 429:
            text = str(exc)
            if "quota" in text.lower() and "per day" in text.lower():
                return AIError(codes.QUOTA, _daily_quota_message(text), retryable=False)
            return AIError(codes.RATE_LIMITED, "Gemini rate limit reached; retrying shortly.", retryable=True)
        if code in (401, 403) or status in ("UNAUTHENTICATED", "PERMISSION_DENIED"):
            return AIError(
                codes.AUTH, "Gemini rejected the API key (check GEMINI_API_KEY and that the API is enabled)."
            )
        if code == 400:
            if "api key" in str(exc).lower():
                return AIError(codes.AUTH, "Gemini rejected the API key (check GEMINI_API_KEY).")
            return AIError(codes.BAD_REQUEST, "Gemini rejected the request.")
        if code == 404:
            return AIError(
                codes.BAD_REQUEST, "The configured Gemini model was not found. Check the GEMINI_MODEL_* settings."
            )
        if code >= 500:
            log.warning("gemini returned %s %s", code, status)
            return AIError(codes.SERVER, "Gemini is temporarily unavailable.", retryable=True)
        return AIError(codes.BAD_REQUEST, f"Gemini request failed ({code}).")
    if isinstance(exc, (httpx.TimeoutException, asyncio.TimeoutError)):
        return AIError(codes.TIMEOUT, "Gemini took too long to respond.", retryable=True)
    if isinstance(exc, httpx.HTTPError | OSError):
        return AIError(codes.NETWORK, "Network error while contacting Gemini.", retryable=True)
    # Type only: exception messages may echo request content.
    log.warning("unexpected error during Gemini call: %s", type(exc).__name__)
    return AIError(codes.SERVER, "Unexpected error while contacting Gemini.", retryable=True)


def _block_reason(response: Any) -> str | None:
    fb = getattr(response, "prompt_feedback", None)
    if fb is not None and getattr(fb, "block_reason", None):
        return str(fb.block_reason)
    cands = getattr(response, "candidates", None) or []
    if cands:
        reason = str(getattr(cands[0], "finish_reason", "") or "")
        if any(k in reason for k in ("SAFETY", "PROHIBITED", "BLOCKLIST", "SPII", "RECITATION")):
            return reason
    return None


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, timeout_seconds: int) -> None:
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=timeout_seconds * 1000),
        )

    async def generate_json(
        self, *, model: str, system: str, prompt: str, json_schema: dict[str, Any], temperature: float | None
    ) -> JSONResult:
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=json_schema,
            temperature=temperature,
        )
        started = time.monotonic()
        try:
            response = await self._client.aio.models.generate_content(model=model, contents=prompt, config=config)
        except Exception as exc:
            raise _categorise(exc) from exc
        usage = _usage(model, response, started)
        reason = _block_reason(response)
        if reason:
            raise AIError(codes.BLOCKED, "Gemini declined to generate this content for safety reasons.")
        text = response.text or ""
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            err = AIError(codes.INVALID_OUTPUT, "Gemini returned malformed JSON.", retryable=True)
            err.usage = usage  # type: ignore[attr-defined]
            raise err from exc
        return JSONResult(data=data, raw_text=text, usage=usage)

    async def generate_image(self, *, model: str, prompt: str, aspect_ratio: str) -> ImageResult:
        config = types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
        )
        started = time.monotonic()
        try:
            response = await self._client.aio.models.generate_content(model=model, contents=prompt, config=config)
        except Exception as exc:
            raise _categorise(exc) from exc
        if _block_reason(response):
            raise AIError(codes.BLOCKED, "The image model declined this request for safety reasons.")
        for cand in response.candidates or []:
            for part in (cand.content.parts if cand.content else None) or []:
                inline = getattr(part, "inline_data", None)
                if inline is not None and inline.data:
                    return ImageResult(
                        data=inline.data,
                        mime_type=inline.mime_type or "image/png",
                        usage=_usage(model, response, started, images=1),
                    )
        raise AIError(codes.NO_IMAGE, "The image model returned no image.", retryable=True)
