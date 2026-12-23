import asyncio
from collections.abc import AsyncIterator

from app.providers.base import StreamEvent, reasoning_enabled
from app.schemas.chat import SearchResult

REASONING_CHUNKS = [
    "让我先理解一下用户的问题。",
    "这个问题可以从几个方面来分析：",
    "第一，明确核心概念和背景；第二，考虑常见的实现方式；",
    "第三，比较不同方案的优缺点；第四，给出可执行的示例。",
    "检查一下是否有遗漏的边界情况……",
    "好的，思路清晰了，下面组织正式回答。",
]

ANSWER_MARKDOWN = """## 示例回答

这是**模拟模式**下生成的回答，用于验证 Markdown 流式渲染。

### 要点

1. 支持标题、列表与强调样式
2. 支持代码块高亮与复制
3. 支持表格渲染

| 模型 | 说明 |
| --- | --- |
| flash | 快速响应 |
| v4 Pro | 始终深度思考 |

```python
def greet(name: str) -> str:
    return f"你好，{name}！"

print(greet("DeepSeek"))
```

> 配置好 `DEEPSEEK_API_KEY` 后即可切换到真实 API 模式。
"""


class MockProvider:
    name = "mock"

    def __init__(self, chunk_delay: float = 0.02):
        self.chunk_delay = chunk_delay

    async def stream(
        self,
        messages: list[dict[str, str]],
        model: str,
        deep_think: bool,
        web_search: bool,
        search_results: list[SearchResult] | None = None,
    ) -> AsyncIterator[StreamEvent]:
        if reasoning_enabled(model, deep_think):
            for chunk in REASONING_CHUNKS:
                if self.chunk_delay:
                    await asyncio.sleep(self.chunk_delay)
                yield StreamEvent("reasoning", chunk)

        text = ANSWER_MARKDOWN
        if search_results:
            refs = "\n".join(f"- [{r.title}]({r.url})" for r in search_results)
            text = f"根据联网搜索到的来源：\n{refs}\n\n{text}"

        for line in text.splitlines(keepends=True):
            if self.chunk_delay:
                await asyncio.sleep(self.chunk_delay)
            yield StreamEvent("content", line)
