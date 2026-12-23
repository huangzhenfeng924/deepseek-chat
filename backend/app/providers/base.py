from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Literal, Protocol

from app.schemas.chat import SearchResult


@dataclass
class StreamEvent:
    type: Literal["reasoning", "content"]
    delta: str


class UpstreamError(Exception):
    pass


def reasoning_enabled(model: str, deep_think: bool) -> bool:
    return deep_think or model == "v4_pro"


class ChatProvider(Protocol):
    name: str

    def stream(
        self,
        messages: list[dict[str, str]],
        model: str,
        deep_think: bool,
        web_search: bool,
        search_results: list[SearchResult] | None = None,
    ) -> AsyncIterator[StreamEvent]: ...
