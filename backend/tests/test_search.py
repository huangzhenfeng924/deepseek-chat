from app.core.config import Settings
from app.schemas.chat import SearchResult
from app.search import service
from app.search.base import SearchError
from app.search.mock import MockSearchProvider


class FakeProvider:
    def __init__(self, results=None, error=False):
        self.results = results or []
        self.error = error
        self.queries = []

    async def search(self, query, max_results):
        self.queries.append(query)
        if self.error:
            raise SearchError("network down")
        return self.results[:max_results]


def _settings(**kw):
    return Settings(_env_file=None, **kw)


async def perform_search_helper(settings, fake):
    from app.search import service as svc

    orig = svc.DuckDuckGoSearchProvider
    svc.DuckDuckGoSearchProvider = lambda: fake
    try:
        return await svc.perform_search("查询", settings)
    finally:
        svc.DuckDuckGoSearchProvider = orig


async def test_mock_mode_returns_mock_source():
    results, source = await perform_search_helper(_settings(SEARCH_PROVIDER="mock"), FakeProvider())
    assert source == "mock" and len(results) == 3
    assert all(isinstance(r, SearchResult) and r.url and r.title for r in results)


async def test_auto_uses_duckduckgo_when_results(monkeypatch):
    fake = FakeProvider(results=[SearchResult("t", "https://a.com", "s")])
    monkeypatch.setattr(service, "DuckDuckGoSearchProvider", lambda: fake)
    results, source = await perform_search_helper(_settings(SEARCH_PROVIDER="auto"), fake)
    assert source == "duckduckgo" and results[0].url == "https://a.com"
    assert fake.queries == ["查询"]


async def test_auto_falls_back_on_error_and_empty(monkeypatch):
    for fake in (FakeProvider(error=True), FakeProvider(results=[])):
        monkeypatch.setattr(service, "DuckDuckGoSearchProvider", lambda f=fake: f)
        results, source = await perform_search_helper(_settings(SEARCH_PROVIDER="auto"), fake)
        assert source == "mock" and len(results) == 3


async def test_mock_search_provider_direct():
    r = await MockSearchProvider().search("Python", 2)
    assert len(r) == 2 and "Python" in r[0].title
