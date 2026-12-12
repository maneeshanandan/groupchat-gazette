"""TEST-ONLY fake LLM provider. Never imported by application code.

Generates schema-valid JSON from the response JSON schema, citing only message ids / roster refs that
actually appear in the prompt, so the real pipeline (validation, QA, caching, jobs, API) can be
exercised without network access. It is a plumbing double, not a model of analysis quality.
"""

from __future__ import annotations

import re
from typing import Any

from app.ai.errors import AIError
from app.ai.provider import ImageResult, JSONResult, Usage

WORDS = (
    "amber",
    "brisk",
    "cobalt",
    "dune",
    "ember",
    "fable",
    "glint",
    "harbor",
    "indigo",
    "jolt",
    "kestrel",
    "lumen",
    "meadow",
    "nimbus",
    "orbit",
    "prism",
    "quartz",
    "ripple",
    "sable",
    "tundra",
    "umber",
    "vortex",
    "willow",
    "zephyr",
)
PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"
)


class FakeProvider:
    name = "fake"

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail_next: AIError | None = None

    async def generate_json(
        self, *, model: str, system: str, prompt: str, json_schema: dict[str, Any], temperature: float | None
    ) -> JSONResult:
        if self.fail_next is not None:
            err, self.fail_next = self.fail_next, None
            raise err
        self.calls.append(prompt.split("\n", 1)[0])
        gen = _Gen(prompt)
        data = gen.value(json_schema, "root")
        return JSONResult(
            data=data, raw_text="", usage=Usage(model_id=model, input_tokens=len(prompt) // 4, output_tokens=200)
        )

    async def generate_image(self, *, model: str, prompt: str, aspect_ratio: str) -> ImageResult:
        self.calls.append("image")
        return ImageResult(data=PNG_1PX, mime_type="image/png", usage=Usage(model_id=model, images=1))


class _Gen:
    def __init__(self, prompt: str) -> None:
        starred = re.findall(r"^★ \[(m\d+)\]", prompt, flags=re.M)
        all_ids = re.findall(r"\[(m\d+)\]", prompt) + re.findall(r'"(m\d+)"', prompt)
        self.ids = list(dict.fromkeys(starred or all_ids)) or ["m0"]
        self.refs = list(dict.fromkeys(re.findall(r"^(P\d+) = ", prompt, flags=re.M))) or ["P1"]
        block = prompt.split("CHARACTER CATALOGUE", 1)[1] if "CHARACTER CATALOGUE" in prompt else ""
        self.catalogue = list(dict.fromkeys(re.findall(r'"id":"([a-z0-9-]+)"', block)))
        self.counter = 0
        self.char_counter = 0

    def word(self) -> str:
        self.counter += 1
        c = self.counter
        return f"{WORDS[c % len(WORDS)]} {WORDS[(c * 7 + 3) % len(WORDS)]} {WORDS[(c * 13 + 5) % len(WORDS)]}"

    def value(self, schema: dict[str, Any], name: str) -> Any:
        if "anyOf" in schema:
            non_null = [s for s in schema["anyOf"] if s.get("type") != "null"]
            return self.value(non_null[0], name) if non_null else None
        if "enum" in schema:
            return schema["enum"][0] if name != "frequency" else "recurring"
        t = schema.get("type")
        if t == "object":
            return {k: self.value(v, k) for k, v in schema.get("properties", {}).items()}
        if t == "array":
            return self.array(schema["items"], name)
        if t == "integer":
            if name == "era_index":
                return 0
            return 70 if name == "resemblance" else self.counter + 1
        if t == "number":
            return 0.8
        if t == "boolean":
            return False
        return self.string(name)

    def array(self, item: dict[str, Any], name: str) -> list[Any]:
        if name == "message_ids":
            start = self.counter % max(1, len(self.ids) - 3)
            self.counter += 1
            return self.ids[start : start + 3]
        if name in ("participants", "featured"):
            return self.refs[:2]
        if name == "observation_ids":
            return ["o1", "o2"]
        if name == "cast":
            return [self.cast_member(item, ref) for ref in self.refs]
        if item.get("type") == "string":
            return [self.word() for _ in range(3)]
        return [self.value(item, name) for _ in range(3)]

    def cast_member(self, item: dict[str, Any], ref: str) -> dict[str, Any]:
        member = self.value(item, "member")
        member["participant"] = ref
        return member

    def string(self, name: str) -> str:
        if name == "participant" or name == "refers_to":
            self.counter += 1
            return self.refs[self.counter % len(self.refs)]
        if name == "character_id":
            self.char_counter += 1
            return self.catalogue[self.char_counter % len(self.catalogue)] if self.catalogue else "unknown"
        if name == "id":
            self.counter += 1
            return f"o{self.counter}"
        if name in ("date", "start_date", "end_date"):
            return "2024-01-01"
        if name == "stat_key":
            return "total_messages"
        if name == "item_id":
            return "r1"
        return self.word()
