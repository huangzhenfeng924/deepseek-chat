from app.core.config import Settings
from app.schemas.chat import SearchResult
from app.search.duckduckgo import DuckDuckGoSearchProvider
from app.search.mock import MockSearchProvider


async def perform_search(query: str, settings: Settings) -> tuple[list[SearchResult], str]:
    q = (query or "").strip()[:100] or "查询"
    n = settings.SEARCH_MAX_RESULTS
    mock = MockSearchProvider()

    if settings.SEARCH_PROVIDER == "mock":
        return await mock.search(q, n), "mock"

    try:
        results = await DuckDuckGoSearchProvider().search(q, n)
    except Exception:  # noqa: BLE001 - fall back to mock on any search failure
        results = []
    if results:
        return results, "duckduckgo"
    return await mock.search(q, n), "mock"
