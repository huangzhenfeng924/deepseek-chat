import json

import httpx
import pytest

from app.core.config import Settings
from app.providers.base import StreamEvent, UpstreamError, reasoning_enabled
from app.providers.deepseek import DeepSeekProvider
from app.providers.factory import create_chat_provider
from app.providers.mock import MockProvider


async def collect(gen):
    return [ev async for ev in gen]


def test_reasoning_enabled_rules():
    assert reasoning_enabled("flash", False) is False
    assert reasoning_enabled("flash", True) is True
    assert reasoning_enabled("v4_pro", False) is True


def test_resolve_model_mapping():
    p = DeepSeekProvider(api_key="sk-test", model_flash="F", model_v4_pro="P")
    assert p.resolve_model("flash", False) == "F"
    assert p.resolve_model("flash", True) == "P"
    assert p.resolve_model("v4_pro", False) == "P"


def _sse_transport(captured: dict, status: int = 200):
    body = (
        'data: {"choices":[{"delta":{"reasoning_content":"想"}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"你好"}}]}\n\n'
        "data: [DONE]\n\n"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        captured["json"] = json.loads(request.content)
        if status != 200:
            return httpx.Response(status, json={"error": {"message": "bad key"}})
        return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})

    return httpx.MockTransport(handler)


async def test_deepseek_stream_parses_events_and_sends_model():
    captured = {}
    client = httpx.AsyncClient(transport=_sse_transport(captured))
    p = DeepSeekProvider(api_key="sk-test", base_url="https://api.deepseek.com", client=client)
    events = await collect(p.stream([{"role": "user", "content": "hi"}], "flash", False, False))
    await client.aclose()
    assert events == [StreamEvent("reasoning", "想"), StreamEvent("content", "你好")]
    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    assert captured["auth"] == "Bearer sk-test"
    assert captured["json"]["model"] == "deepseek-chat"
    assert captured["json"]["stream"] is True


async def test_deepseek_v4_pro_or_deep_think_uses_reasoner_model():
    for model, deep_think in [("v4_pro", False), ("flash", True)]:
        captured = {}
        client = httpx.AsyncClient(transport=_sse_transport(captured))
        p = DeepSeekProvider(api_key="k", client=client)
        await collect(p.stream([{"role": "user", "content": "hi"}], model, deep_think, False))
        await client.aclose()
        assert captured["json"]["model"] == "deepseek-reasoner"


async def test_deepseek_non_200_raises_upstream_error():
    client = httpx.AsyncClient(transport=_sse_transport({}, status=401))
    p = DeepSeekProvider(api_key="k", client=client)
    with pytest.raises(UpstreamError):
        await collect(p.stream([{"role": "user", "content": "hi"}], "flash", False, False))
    await client.aclose()


async def test_mock_stream_reasoning_and_markdown():
    events = await collect(MockProvider(chunk_delay=0).stream([{"role": "user", "content": "hi"}], "flash", False, False))
    assert all(ev.type == "content" for ev in events)
    text = "".join(ev.delta for ev in events)
    assert "##" in text and "```" in text and "|" in text

    events = await collect(MockProvider(chunk_delay=0).stream([{"role": "user", "content": "hi"}], "v4_pro", False, False))
    types = [ev.type for ev in events]
    assert "reasoning" in types and "content" in types
    assert max(i for i, t in enumerate(types) if t == "reasoning") < types.index("content")


def test_factory_selects_provider():
    assert isinstance(create_chat_provider(Settings(_env_file=None, LLM_PROVIDER="mock")), MockProvider)
    auto_no_key = Settings(_env_file=None, LLM_PROVIDER="auto", DEEPSEEK_API_KEY="")
    assert isinstance(create_chat_provider(auto_no_key), MockProvider)
    auto_with_key = Settings(_env_file=None, LLM_PROVIDER="auto", DEEPSEEK_API_KEY="sk-test")
    assert isinstance(create_chat_provider(auto_with_key), DeepSeekProvider)
