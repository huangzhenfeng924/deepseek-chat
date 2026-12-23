from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation

DEFAULT_TITLE = "新对话"


def make_title(content: str) -> str:
    text = " ".join(content.split())
    if not text:
        return DEFAULT_TITLE
    return text[:20]


async def get_owned_conversation(
    db: AsyncSession, user_id: int, conversation_id: int
) -> Conversation:
    conversation = await db.get(Conversation, conversation_id)
    if conversation is None or conversation.user_id != user_id:
        raise HTTPException(status_code=404, detail="会话不存在")
    return conversation
