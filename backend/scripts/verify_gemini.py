"""Verify the real Gemini integration with your GEMINI_API_KEY (makes 1 tiny text call; --image adds 1 image call).

Usage (from backend/):
    .venv/bin/python -m scripts.verify_gemini           # structured JSON call (~$0.0001)
    .venv/bin/python -m scripts.verify_gemini --image   # also one image (~$0.07, needs billing)
Prints only model ids, token counts and OK/FAIL — never the key.
"""

from __future__ import annotations

import asyncio
import sys

from app.ai.client import AIClient
from app.ai.errors import AIError
from app.ai.gemini import GeminiProvider
from app.config import get_settings
from app.schemas.ai import QueryExpansion


async def main(check_image: bool) -> int:
    settings = get_settings()
    if not settings.ai_configured:
        print("FAIL: GEMINI_API_KEY is not set in backend/.env")
        return 1
    usage_log: list[tuple[str, int, int, bool, str | None]] = []

    def sink(chat_id, prompt_id, usage, ok, code, cost):  # type: ignore[no-untyped-def]
        usage_log.append((usage.model_id, usage.input_tokens, usage.output_tokens, ok, code))

    provider = GeminiProvider(settings.gemini_api_key.get_secret_value(), settings.gemini_timeout_seconds)
    ai = AIClient(provider, settings, sink)
    ok = True
    for tier in ("fast", "analysis"):
        model = ai.model_for(tier)
        try:
            result, _ = await ai.structured(
                "ask_expand",
                {"question": "Who keeps suggesting a Goa trip? (kaun bolta hai Goa chalo)", "topics": "travel plans"},
                QueryExpansion,
                chat_id=None,
                tier=tier,
            )
            print(f"OK   {tier:8} model={model} structured output validated ({len(result.keywords)} keywords)")
        except AIError as exc:
            ok = False
            print(f"FAIL {tier:8} model={model} {exc.code}: {exc}")
    if check_image:
        try:
            img, model = await ai.image(
                "A simple flat illustration of a friendly paper airplane, original design, no text.",
                chat_id=None,
                prompt_id="verify_image",
                aspect_ratio="1:1",
            )
            print(f"OK   image    model={model} {img.mime_type} {len(img.data)} bytes")
        except AIError as exc:
            ok = False
            print(f"FAIL image    model={settings.gemini_model_image} {exc.code}: {exc}")
    for model, tin, tout, success, code in usage_log:
        print(f"     usage model={model} in={tin} out={tout} ok={success} {code or ''}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main("--image" in sys.argv)))
