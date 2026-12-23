from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.deps import get_current_user
from app.db.session import get_db
from app.models import Conversation, Message, User
from app.providers.base import ChatProvider, reasoning_enabled
from app.providers.factory import get_chat_provider
from app.schemas.chat import ChatRequest
from app.services.chat_service import stream_chat
from app.services.conversation_service import (
    DEFAULT_TITLE,
    get_owned_conversation,
    make_title,
)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/stream")
async def chat_stream(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    provider: ChatProvider = Depends(get_chat_provider),
    settings: Settings = Depends(get_settings),
):
    if payload.conversation_id is not None:
        conversation = await get_owned_conversation(db, current_user.id, payload.conversation_id)
    else:
        conversation = Conversation(user_id=current_user.id, title=DEFAULT_TITLE)
        db.add(conversation)
        await db.flush()

    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.id)
    )
    history = list(result.scalars().all())

    title = conversation.title
    if not history and conversation.title == DEFAULT_TITLE:
        title = make_title(payload.content)
        conversation.title = title

    user_msg = Message(
        conversation_id=conversation.id,
        role="user",
        content=payload.content,
        model=payload.model,
        deep_think=reasoning_enabled(payload.model, payload.deep_think),
        web_search=payload.web_search,
    )
    db.add(user_msg)
    conversation.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(user_msg)

    return StreamingResponse(
        stream_chat(
            conversation_id=conversation.id,
            title=title,
            user_message_id=user_msg.id,
            history=history,
            payload=payload,
            provider=provider,
            settings=settings,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
