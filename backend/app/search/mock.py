from app.schemas.chat import SearchResult


class MockSearchProvider:
    async def search(self, query: str, max_results: int) -> list[SearchResult]:
        results = [
            SearchResult(
                title=f"{query} - 模拟搜索结果 {i}",
                url=f"https://example.com/search/{i}",
                snippet=f"关于“{query}”的模拟摘要 {i}",
            )
            for i in range(1, 4)
        ]
        return results[:max_results]
