import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import asdict
from datetime import datetime, timezone

from app.core.config import Settings
from app.db.session import async_session_factory
from app.models import Conversation, Message
from app.providers.base import ChatProvider, UpstreamError, reasoning_enabled
from app.schemas.chat import ChatRequest, SearchResult
from app.search.service import perform_search


def format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def build_llm_messages(history: list[Message]) -> list[dict[str, str]]:
    return [{"role": m.role, "content": m.content} for m in history if m.content]


def inject_search_context(
    messages: list[dict[str, str]], results: list[SearchResult]
) -> list[dict[str, str]]:
    lines = "\n".join(
        f"[{i}] {r.title} - {r.url}\n{r.snippet}" for i, r in enumerate(results, start=1)
    )
    system = {
        "role": "system",
        "content": "以下是联网搜索结果，请参考这些来源作答：\n" + lines,
    }
    return [system, *messages]


async def save_assistant_message(
    *,
    conversation_id: int,
    content: str,
    reasoning_content: str | None,
    model: str,
    deep_think: bool,
    web_search: bool,
    search_results: dict | None,
) -> int:
    async with async_session_factory() as db:
        msg = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            reasoning_content=reasoning_content,
            model=model,
            deep_think=deep_think,
            web_search=web_search,
            search_results=search_results,
        )
        db.add(msg)
        conversation = await db.get(Conversation, conversation_id)
        if conversation is not None:
            conversation.updated_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(msg)
        return msg.id


async def stream_chat(
    *,
    conversation_id: int,
    title: str,
    user_message_id: int,
    history: list[Message],
    payload: ChatRequest,
    provider: ChatProvider,
    settings: Settings,
) -> AsyncIterator[str]:
    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    search_payload: dict | None = None
    effective_deep_think = reasoning_enabled(payload.model, payload.deep_think)

    async def persist() -> int | None:
        if not content_parts and not reasoning_parts:
            return None
        return await save_assistant_message(
            conversation_id=conversation_id,
            content="".join(content_parts),
            reasoning_content="".join(reasoning_parts) or None,
            model=payload.model,
            deep_think=effective_deep_think,
            web_search=payload.web_search,
            search_results=search_payload,
        )

    try:
        yield format_sse(
            "meta",
            {
                "conversation_id": conversation_id,
                "user_message_id": user_message_id,
                "title": title,
                "model": payload.model,
                "provider": provider.name,
            },
        )
        messages = build_llm_messages(history) + [
            {"role": "user", "content": payload.content}
        ]
        search_results: list[SearchResult] | None = None
        if payload.web_search:
            results, source = await perform_search(payload.content, settings)
            search_results = results
            search_payload = {
                "query": payload.content.strip()[:100],
                "results": [asdict(r) for r in results],
                "source": source,
            }
            yield format_sse("search", search_payload)
            messages = inject_search_context(messages, results)

        async for ev in provider.stream(
            messages,
            payload.model,
            effective_deep_think,
            payload.web_search,
            search_results,
        ):
            if ev.type == "reasoning":
                reasoning_parts.append(ev.delta)
                yield format_sse("reasoning", {"delta": ev.delta})
            else:
                content_parts.append(ev.delta)
                yield format_sse("content", {"delta": ev.delta})

        message_id = await persist()
        yield format_sse("done", {"message_id": message_id})
    except (asyncio.CancelledError, GeneratorExit):
        if content_parts or reasoning_parts:
            try:
                await asyncio.shield(persist())
            except Exception:  # noqa: BLE001 - best effort on disconnect
                pass
        raise
    except UpstreamError as exc:
        try:
            await persist()
        except Exception:  # noqa: BLE001
            pass
        yield format_sse("error", {"code": "upstream_error", "message": str(exc)})
    except Exception:  # noqa: BLE001
        try:
            await persist()
        except Exception:  # noqa: BLE001
            pass
        yield format_sse("error", {"code": "internal_error", "message": "服务内部错误"})
