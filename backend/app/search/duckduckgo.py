import asyncio

from ddgs import DDGS

from app.schemas.chat import SearchResult
from app.search.base import SearchError


class DuckDuckGoSearchProvider:
    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout

    def _search_sync(self, query: str, max_results: int) -> list[dict]:
        return DDGS(timeout=self.timeout).text(query, max_results=max_results)

    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        try:
            raw = await asyncio.to_thread(self._search_sync, query, max_results)
        except Exception as exc:  # noqa: BLE001 - any network/parse failure falls back to mock
            raise SearchError(str(exc)) from exc
        return [
            SearchResult(
                title=r.get("title") or "",
                url=r.get("href") or r.get("url") or "",
                snippet=r.get("body") or "",
            )
            for r in (raw or [])
        ]
