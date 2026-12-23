from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


class ChatRequest(BaseModel):
    conversation_id: int | None = None
    content: str = Field(min_length=1)
    model: Literal["flash", "v4_pro"] = "flash"
    deep_think: bool = False
    web_search: bool = False
