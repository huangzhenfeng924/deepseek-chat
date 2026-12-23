import json
from collections.abc import AsyncIterator

import httpx

from app.providers.base import StreamEvent, UpstreamError, reasoning_enabled
from app.schemas.chat import SearchResult


class DeepSeekProvider:
    name = "deepseek"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        model_flash: str = "deepseek-chat",
        model_v4_pro: str = "deepseek-reasoner",
        client: httpx.AsyncClient | None = None,
    ):
        self.api_key = api_key
        self.base_url = base_url
        self.model_flash = model_flash
        self.model_v4_pro = model_v4_pro
        self._client = client

    def resolve_model(self, model: str, deep_think: bool) -> str:
        return self.model_v4_pro if reasoning_enabled(model, deep_think) else self.model_flash

    async def stream(
        self,
        messages: list[dict[str, str]],
        model: str,
        deep_think: bool,
        web_search: bool,
        search_results: list[SearchResult] | None = None,
    ) -> AsyncIterator[StreamEvent]:
        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0))
        try:
            payload = {
                "model": self.resolve_model(model, deep_think),
                "messages": messages,
                "stream": True,
            }
            headers = {"Authorization": f"Bearer {self.api_key}"}
            async with client.stream(
                "POST",
                f"{self.base_url.rstrip('/')}/chat/completions",
                headers=headers,
                json=payload,
            ) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode("utf-8", errors="replace")
                    raise UpstreamError(f"DeepSeek API {resp.status_code}: {body[:200]}")
                async for line in resp.aiter_lines():
                    line = line.strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[len("data:"):].strip()
                    if data == "[DONE]":
                        continue
                    try:
                        chunk = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    reasoning = delta.get("reasoning_content")
                    if reasoning:
                        yield StreamEvent("reasoning", reasoning)
                    content = delta.get("content")
                    if content:
                        yield StreamEvent("content", content)
        except httpx.TimeoutException as exc:
            raise UpstreamError(f"DeepSeek API timeout: {exc}") from exc
        except httpx.HTTPError as exc:
            raise UpstreamError(f"DeepSeek API request error: {exc}") from exc
        finally:
            if owns_client:
                await client.aclose()
