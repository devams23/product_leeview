"""Any OpenAI-compatible chat API (OpenAI, Groq, Together, Ollama, LM Studio) as the interviewer."""
import asyncio
import json

import httpx
import pytest

from services.keys import ResolvedKeys
from services.llm import factory
from services.llm.fallback import FallbackLLMProvider
from services.llm.openai_compatible import OpenAICompatibleProvider

MESSAGES = [{"role": "user", "content": "Hi."}]


def with_transport(provider, handler):
    provider._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return provider


def capture(provider):
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}], "usage": {"prompt_tokens": 3, "completion_tokens": 1}})

    with_transport(provider, handler)
    return seen


def test_payload_uses_max_completion_tokens_for_reasoning_models():
    p = OpenAICompatibleProvider("https://api.openai.com/v1", "sk-test", "o3-mini")
    seen = capture(p)
    assert asyncio.run(p.generate(MESSAGES, max_tokens=300)) == "ok"
    assert seen["url"] == "https://api.openai.com/v1/chat/completions"
    assert seen["auth"] == "Bearer sk-test"
    assert seen["body"]["max_completion_tokens"] == 300
    assert "max_tokens" not in seen["body"]


def test_payload_omits_temperature_for_gpt5():
    p = OpenAICompatibleProvider("https://api.openai.com/v1", "sk-test", "gpt-5-mini")
    seen = capture(p)
    asyncio.run(p.generate(MESSAGES, temperature=0.7))
    assert "temperature" not in seen["body"]


def test_ordinary_models_keep_temperature_and_max_tokens():
    p = OpenAICompatibleProvider("http://localhost:11434/v1", "", "llama3.1")
    seen = capture(p)
    asyncio.run(p.generate(MESSAGES, temperature=0.4, max_tokens=200))
    assert seen["body"]["temperature"] == 0.4
    assert seen["body"]["max_tokens"] == 200
    assert seen["auth"] is None  # a local server may need no key
    assert p.usage_snapshot() == (3, 1, 1)


def test_streams_chunks_like_nim():
    lines = [
        'data: {"choices": [{"delta": {"content": "Hel"}}]}',
        'data: {"choices": [{"delta": {"content": "lo"}}]}',
        'data: {"choices": [], "usage": {"prompt_tokens": 5, "completion_tokens": 2}}',
        "data: [DONE]",
    ]

    def handler(request):
        body = json.loads(request.content)
        assert body["stream"] is True
        return httpx.Response(200, text="\n\n".join(lines) + "\n\n", headers={"content-type": "text/event-stream"})

    p = with_transport(OpenAICompatibleProvider("https://api.groq.com/openai/v1", "gsk", "llama-3.3-70b"), handler)

    async def run():
        return [c async for c in p.stream(MESSAGES)]

    assert asyncio.run(run()) == ["Hel", "lo"]
    assert p.usage_snapshot()[:2] == (5, 2)


def test_rejected_key_raises_status_error():
    p = with_transport(OpenAICompatibleProvider("https://api.openai.com/v1", "bad", "gpt-4o-mini"), lambda r: httpx.Response(401))
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(p.generate(MESSAGES))


def keys(**kw):
    base = dict(nvidia_nim="", openrouter="", deepgram="dg")
    base.update(kw)
    return ResolvedKeys(**base)


def test_factory_includes_provider_when_configured(monkeypatch):
    monkeypatch.setattr(factory.get_settings(), "llm_provider", "nvidia_nim")
    only = factory.create_llm_provider(keys(openai_compatible="sk", openai_base_url="https://api.openai.com/v1", openai_model="gpt-4o-mini"))
    assert isinstance(only, OpenAICompatibleProvider)
    assert only.model == "gpt-4o-mini"

    both = factory.create_llm_provider(keys(nvidia_nim="nv", openai_compatible="sk", openai_base_url="https://x/v1", openai_model="m"))
    assert isinstance(both, FallbackLLMProvider)
    assert [p.provider_name for p in both.providers] == ["nvidia_nim", "openai_compatible"]


def test_factory_primary_can_be_openai_compatible(monkeypatch):
    monkeypatch.setattr(factory.get_settings(), "llm_provider", "openai_compatible")
    both = factory.create_llm_provider(keys(nvidia_nim="nv", openai_compatible="sk", openai_base_url="https://x/v1", openai_model="m"))
    assert [p.provider_name for p in both.providers] == ["openai_compatible", "nvidia_nim"]


def test_factory_skips_key_without_settings(monkeypatch):
    monkeypatch.setattr(factory.get_settings(), "llm_provider", "nvidia_nim")
    with pytest.raises(Exception) as exc:
        factory.create_llm_provider(keys(openai_compatible="sk"))
    assert "llm" in str(exc.value.args) or getattr(exc.value, "missing", None) == ["llm"]
