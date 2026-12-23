from typing import Protocol

from app.schemas.chat import SearchResult


class SearchError(Exception):
    pass


class SearchProvider(Protocol):
    async def search(self, query: str, max_results: int) -> list[SearchResult]: ...
