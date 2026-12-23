from sqlalchemy import func, select

from app.db.session import async_session_factory
from app.models import Conversation, Message, User


async def test_conversation_default_title_and_cascade_delete():
    async with async_session_factory() as db:
        u = User(username="u1", password_hash="x")
        db.add(u)
        await db.flush()
        c = Conversation(user_id=u.id)
        db.add(c)
        await db.flush()
        assert c.title == "新对话"
        db.add(Message(conversation_id=c.id, role="user", content="hi", model="flash", deep_think=False, web_search=False))
        await db.commit()

        await db.delete(c)
        await db.commit()

        assert (await db.execute(select(func.count()).select_from(Conversation))).scalar_one() == 0
        assert (await db.execute(select(func.count()).select_from(Message))).scalar_one() == 0


async def test_message_fields_persist():
    async with async_session_factory() as db:
        u = User(username="u2", password_hash="x")
        db.add(u)
        await db.flush()
        c = Conversation(user_id=u.id, title="我的会话")
        db.add(c)
        await db.flush()
        m = Message(
            conversation_id=c.id, role="assistant", content="答", reasoning_content="想",
            model="v4_pro", deep_think=True, web_search=True,
            search_results={"query": "q", "source": "mock", "results": []},
        )
        db.add(m)
        await db.commit()
        loaded = await db.get(Message, m.id)
        assert loaded.reasoning_content == "想"
        assert loaded.search_results["source"] == "mock"
        assert loaded.deep_think is True
