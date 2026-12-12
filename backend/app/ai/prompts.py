"""Loads versioned prompt templates from app/prompts/*.md.

File format::

    ---
    id: personality
    version: personality_v1
    tier: analysis          # analysis | fast
    ---
    Template text with {{variables}}.

`_system.md` is prepended (as the system instruction) to every prompt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
_VAR_RE = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}")


@dataclass(frozen=True)
class PromptTemplate:
    id: str
    version: str
    tier: str
    body: str

    def variables(self) -> set[str]:
        return set(_VAR_RE.findall(self.body))

    def render(self, values: dict[str, str]) -> str:
        missing = self.variables() - values.keys()
        if missing:
            raise KeyError(f"prompt {self.id} missing variables: {sorted(missing)}")
        # Single pass substitution: inserted values are never re-scanned, so chat text containing
        # "{{x}}" cannot inject template variables.
        return _VAR_RE.sub(lambda m: values[m.group(1)], self.body)


def _parse(path: Path) -> PromptTemplate:
    text = path.read_text("utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, flags=re.S)
    if not m:
        raise ValueError(f"prompt file {path.name} is missing front matter")
    meta = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    return PromptTemplate(
        id=meta["id"], version=meta["version"], tier=meta.get("tier", "analysis"), body=m.group(2).strip()
    )


@lru_cache
def load_prompt(prompt_id: str) -> PromptTemplate:
    path = PROMPTS_DIR / f"{prompt_id}.md"
    if not path.is_file():
        raise FileNotFoundError(f"unknown prompt {prompt_id}")
    return _parse(path)


@lru_cache
def system_prompt() -> str:
    return (PROMPTS_DIR / "_system.md").read_text("utf-8").strip()


def all_prompt_versions() -> dict[str, str]:
    return {p.stem: load_prompt(p.stem).version for p in PROMPTS_DIR.glob("*.md") if not p.stem.startswith("_")}
