import json

from app.api.chat import get_chat_provider
from app.main import app
from app.providers.base import StreamEvent, UpstreamError
from app.providers.mock import MockProvider
from tests.conftest import auth, register_and_login


def parse_sse(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in text.strip().split("\n\n"):
        event, data = None, None
        for line in block.splitlines():
            if line.startswith("event: "):
                event = line[len("event: "):]
            elif line.startswith("data: "):
                data = json.loads(line[len("data: "):])
        if event:
            out.append((event, data))
    return out


def fast_mock(monkeypatch):
    monkeypatch.setattr("app.providers.factory.MockProvider", lambda: MockProvider(chunk_delay=0))


async def test_stream_mock_flow_creates_conversation(client, monkeypatch):
    fast_mock(monkeypatch)
    data = await register_and_login(client)
    h = auth(data["access_token"])
    resp = await client.post(
        "/api/chat/stream",
        json={"content": "你好世界", "model": "flash", "deep_think": False, "web_search": False},
        headers=h,
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(resp.text)
    names = [n for n, _ in events]
    assert names[0] == "meta" and names[-1] == "done"
    meta = events[0][1]
    assert meta["provider"] == "mock" and meta["title"] == "你好世界" and meta["model"] == "flash"
    assert "reasoning" not in names
    streamed = "".join(d["delta"] for n, d in events if n == "content")
    assert streamed and events[-1][1]["message_id"]

    convs = (await client.get("/api/conversations", headers=h)).json()
    assert convs[0]["id"] == meta["conversation_id"] and convs[0]["title"] == "你好世界"
    msgs = (await client.get(f"/api/conversations/{meta['conversation_id']}/messages", headers=h)).json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert msgs[0]["content"] == "你好世界"
    assert msgs[1]["content"] == streamed and msgs[1]["reasoning_content"] is None


async def test_v4_pro_emits_reasoning_even_with_switch_off(client, monkeypatch):
    fast_mock(monkeypatch)
    h = auth((await register_and_login(client))["access_token"])
    resp = await client.post("/api/chat/stream", json={"content": "hi", "model": "v4_pro", "deep_think": False}, headers=h)
    events = parse_sse(resp.text)
    names = [n for n, _ in events]
    assert "reasoning" in names and names.index("reasoning") < names.index("content")
    cid = events[0][1]["conversation_id"]
    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert msgs[1]["reasoning_content"] and msgs[1]["deep_think"] is True


async def test_web_search_emits_search_event_and_persists_results(client, monkeypatch):
    fast_mock(monkeypatch)
    h = auth((await register_and_login(client))["access_token"])
    resp = await client.post("/api/chat/stream", json={"content": "今天新闻", "model": "flash", "web_search": True}, headers=h)
    events = parse_sse(resp.text)
    search = [d for n, d in events if n == "search"]
    assert len(search) == 1 and search[0]["source"] == "mock" and len(search[0]["results"]) == 3
    cid = events[0][1]["conversation_id"]
    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert msgs[1]["search_results"]["source"] == "mock"


async def test_renamed_conversation_title_kept(client, monkeypatch):
    fast_mock(monkeypatch)
    h = auth((await register_and_login(client))["access_token"])
    cid = (await client.post("/api/conversations", json={"title": "固定标题"}, headers=h)).json()["id"]
    resp = await client.post("/api/chat/stream", json={"conversation_id": cid, "content": "新消息", "model": "flash"}, headers=h)
    meta = parse_sse(resp.text)[0][1]
    assert meta["title"] == "固定标题"


async def test_other_users_conversation_404_and_empty_content_422(client, monkeypatch):
    fast_mock(monkeypatch)
    ha = auth((await register_and_login(client, "alice"))["access_token"])
    hb = auth((await register_and_login(client, "bob"))["access_token"])
    cid = (await client.post("/api/conversations", json={}, headers=ha)).json()["id"]
    r = await client.post("/api/chat/stream", json={"conversation_id": cid, "content": "x", "model": "flash"}, headers=hb)
    assert r.status_code == 404
    r = await client.post("/api/chat/stream", json={"content": "", "model": "flash"}, headers=ha)
    assert r.status_code == 422


class PartialFailProvider:
    name = "mock"

    async def stream(self, messages, model, deep_think, web_search, search_results=None):
        yield StreamEvent("content", "部分内容")
        raise UpstreamError("boom")


async def test_upstream_error_emits_error_event_and_saves_partial(client, monkeypatch):
    fast_mock(monkeypatch)
    h = auth((await register_and_login(client))["access_token"])
    app.dependency_overrides[get_chat_provider] = lambda: PartialFailProvider()
    try:
        resp = await client.post("/api/chat/stream", json={"content": "hi", "model": "flash"}, headers=h)
    finally:
        app.dependency_overrides.pop(get_chat_provider, None)
    events = parse_sse(resp.text)
    names = [n for n, _ in events]
    assert "content" in names and names[-1] == "error"
    assert events[-1][1]["code"] == "upstream_error"
    cid = events[0][1]["conversation_id"]
    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert len(msgs) == 2 and msgs[1]["content"] == "部分内容"


async def test_stopping_generator_mid_stream_saves_partial(client, monkeypatch):
    fast_mock(monkeypatch)
    from sqlalchemy import select

    from app.core.config import get_settings
    from app.db.session import async_session_factory
    from app.models import Message
    from app.schemas.chat import ChatRequest
    from app.services.chat_service import stream_chat

    data = await register_and_login(client)
    h = auth(data["access_token"])
    cid = (await client.post("/api/conversations", json={}, headers=h)).json()["id"]

    async with async_session_factory() as db:
        um = Message(conversation_id=cid, role="user", content="hi", model="flash", deep_think=False, web_search=False)
        db.add(um)
        await db.commit()
        await db.refresh(um)
        um_id = um.id

    gen = stream_chat(
        conversation_id=cid, title="新对话", user_message_id=um_id, history=[],
        payload=ChatRequest(content="hi", model="flash"),
        provider=MockProvider(chunk_delay=0), settings=get_settings(),
    )
    await gen.__anext__()
    await gen.__anext__()
    await gen.aclose()

    async with async_session_factory() as db:
        assistant = (await db.execute(select(Message).where(Message.role == "assistant"))).scalars().all()
    assert len(assistant) == 1 and assistant[0].content != ""
