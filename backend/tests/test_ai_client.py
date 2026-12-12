from __future__ import annotations

import pytest

from app.ai.client import AIClient, to_json_schema
from app.ai.errors import AIError
from app.ai.prompts import PromptTemplate, all_prompt_versions, load_prompt
from app.schemas.ai import ConversationIntelligence, GroupProfile, PersonalityProfile, UniverseCast

from .conftest import make_settings
from .fake_provider import FakeProvider


def test_schema_keeps_fields_named_title_and_inlines_refs() -> None:
    s = to_json_schema(ConversationIntelligence)
    assert "$defs" not in str(s) and "$ref" not in str(s)
    incident = s["properties"]["incidents"]["items"]
    assert "title" in incident["properties"] and "title" in incident["required"]
    for model in (PersonalityProfile, GroupProfile, UniverseCast):
        assert "$ref" not in str(to_json_schema(model))


def test_prompts_have_versions_and_render_safely() -> None:
    versions = all_prompt_versions()
    assert versions["personality"] == "personality_v1" and versions["roasts"] == "roast_v1"
    t = PromptTemplate("x", "x_v1", "fast", "Hello {{name}} -> {{body}}")
    # Values are inserted once; template syntax inside data is not re-expanded.
    assert t.render({"name": "A", "body": "{{name}}"}) == "Hello A -> {{name}}"
    with pytest.raises(KeyError):
        t.render({"name": "A"})
    for pid in versions:
        assert load_prompt(pid).body


class _FlakyProvider(FakeProvider):
    def __init__(self, failures: list[AIError]) -> None:
        super().__init__()
        self.failures = failures

    async def generate_json(self, **kw):  # type: ignore[override]
        if self.failures:
            raise self.failures.pop(0)
        return await super().generate_json(**kw)


async def test_retries_retryable_errors_and_records_usage(tmp_path, monkeypatch) -> None:
    records = []
    provider = _FlakyProvider([AIError("ai_rate_limited", "slow down", retryable=True)])
    client = AIClient(provider, make_settings(tmp_path, gemini_max_retries=2), lambda *a: records.append(a))

    async def no_sleep(_attempt: int) -> None:
        return None

    monkeypatch.setattr(client, "_backoff", no_sleep)
    result, meta = await client.structured(
        "ask_expand",
        {"question": "q", "topics": "t"},
        __import__("app.schemas.ai", fromlist=["QueryExpansion"]).QueryExpansion,
        chat_id=None,
    )
    assert result.keywords and meta.prompt_version == "ask_expand_v1"
    assert [r[3] for r in records] == [False, True]  # one failed attempt, one success
    assert records[0][4] == "ai_rate_limited"


async def test_non_retryable_error_raises_immediately(tmp_path) -> None:
    provider = _FlakyProvider([AIError("ai_auth_failed", "bad key")])
    client = AIClient(provider, make_settings(tmp_path, gemini_max_retries=3), lambda *a: None)
    from app.schemas.ai import QueryExpansion

    with pytest.raises(AIError) as err:
        await client.structured("ask_expand", {"question": "q", "topics": "t"}, QueryExpansion, chat_id=None)
    assert err.value.code == "ai_auth_failed"


async def test_not_configured(tmp_path) -> None:
    from app.schemas.ai import QueryExpansion

    client = AIClient(None, make_settings(tmp_path), lambda *a: None)
    with pytest.raises(AIError) as err:
        await client.structured("ask_expand", {"question": "q", "topics": "t"}, QueryExpansion, chat_id=None)
    assert err.value.code == "ai_not_configured"


def test_daily_quota_message_names_model_and_reset() -> None:
    from app.ai.gemini import _daily_quota_message

    body = (
        "429 RESOURCE_EXHAUSTED. {'error': {'message': 'Quota exceeded for metric: x, limit: 20, "
        "model: gemini-3.8-flash, description: Generate content requests per day limit exceeded on Free Tier.', "
        "'details': [{'@type': 'type.googleapis.com/google.rpc.RetryInfo', 'retryDelay': '5891s'}]}}"
    )
    msg = _daily_quota_message(body)
    assert "gemini-3.8-flash" in msg and "1h 38m" in msg
    assert _daily_quota_message("per day quota").startswith("Gemini's daily request limit is used up.")
