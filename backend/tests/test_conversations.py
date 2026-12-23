from app.db.session import async_session_factory
from app.models import Message
from app.services.conversation_service import make_title
from tests.conftest import auth, register_and_login


def test_make_title_truncates_to_20_chars():
    raw = "第一行\n第二行\n第三行很长很长很长很长很长很长"
    assert make_title(raw) == "第一行 第二行 第三行很长很长很长很长很"
    assert make_title("   \n ") == "新对话"


async def test_conversation_crud_and_ownership(client):
    alice = await register_and_login(client, "alice")
    bob = await register_and_login(client, "bob")
    ha, hb = auth(alice["access_token"]), auth(bob["access_token"])

    created = await client.post("/api/conversations", json={}, headers=ha)
    assert created.status_code == 201
    cid = created.json()["id"]
    assert created.json()["title"] == "新对话"

    lst = await client.get("/api/conversations", headers=ha)
    assert [c["id"] for c in lst.json()] == [cid]

    renamed = await client.patch(f"/api/conversations/{cid}", json={"title": "新标题"}, headers=ha)
    assert renamed.status_code == 200 and renamed.json()["title"] == "新标题"
    assert (await client.patch(f"/api/conversations/{cid}", json={"title": ""}, headers=ha)).status_code == 422

    # bob 不能访问/修改/删除 alice 的会话
    assert (await client.patch(f"/api/conversations/{cid}", json={"title": "x"}, headers=hb)).status_code == 404
    assert (await client.delete(f"/api/conversations/{cid}", headers=hb)).status_code == 404
    assert (await client.get(f"/api/conversations/{cid}/messages", headers=hb)).status_code == 404
    assert (await client.get("/api/conversations", headers=hb)).json() == []

    # 未登录
    assert (await client.get("/api/conversations")).status_code == 401

    deleted = await client.delete(f"/api/conversations/{cid}", headers=ha)
    assert deleted.status_code == 204
    assert (await client.get("/api/conversations", headers=ha)).json() == []


async def test_list_messages_ordered_and_deleted_with_conversation(client):
    alice = await register_and_login(client)
    h = auth(alice["access_token"])
    cid = (await client.post("/api/conversations", json={"title": "t"}, headers=h)).json()["id"]
    async with async_session_factory() as db:
        db.add(Message(conversation_id=cid, role="user", content="q1", model="flash", deep_think=False, web_search=False))
        db.add(Message(conversation_id=cid, role="assistant", content="a1", model="flash", deep_think=False, web_search=False))
        await db.commit()
    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert [m["content"] for m in msgs] == ["q1", "a1"]
    assert (await client.delete(f"/api/conversations/{cid}", headers=h)).status_code == 204
