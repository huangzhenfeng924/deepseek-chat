# DeepSeek 聊天页面

前后端分离的 DeepSeek 风格聊天应用：React + FastAPI + MySQL，支持登录注册、SSE 流式对话、会话管理、深度思考、联网搜索、Markdown 流式渲染与模型切换（flash / v4 Pro）。

## 功能

- 用户注册 / 登录（JWT 认证，未登录访问自动跳转登录页）
- SSE 流式对话，Markdown 实时渲染（标题、列表、表格、代码高亮与复制）
- 会话管理：会话列表、新建、重命名、删除、切换加载历史
- 深度思考：思考过程可折叠展示
- 联网搜索：DuckDuckGo 免 Key 搜索，失败自动回退模拟来源；来源卡片展示并注入模型上下文
- 模型切换：`flash` / `v4 Pro`；`v4 Pro` 始终深度思考并锁定开关
- 后端双模式：真实 DeepSeek API 与模拟 SSE 流自动切换（无 API Key 时走模拟模式，界面显示"模拟模式"徽标）

## 架构

```
浏览器 ──> frontend 容器（nginx：静态资源 + /api/ 反向代理，关闭缓冲支持 SSE）
              └──> backend 容器（FastAPI + SQLAlchemy 异步 + Alembic 迁移）
                       └──> mysql 容器（MySQL 8，utf8mb4）
```

- 后端 `app/providers/`：`ChatProvider` 抽象，`DeepSeekProvider`（httpx 流式调用）与 `MockProvider`（固定文案模拟流）。
- 后端 `app/search/`：`SearchProvider` 抽象，DuckDuckGo 搜索 + 模拟来源回退。
- 前端 `src/api/sse.ts`：`fetch` + `ReadableStream` 解析 POST SSE（支持 Authorization 头与中止）。

## 目录结构

```
├── docker-compose.yml          # 前端 + 后端 + MySQL 三容器编排
├── docs/superpowers/           # 规格设计文档（specs）与实施计划（plans）
├── backend/                    # FastAPI 后端（app / alembic / tests / Dockerfile）
└── frontend/                   # Vite + React + TypeScript 前端（Dockerfile / nginx.conf）
```

## Docker 一键部署

```bash
docker compose up -d --build
```

启动后访问 http://localhost:8080 （后端直连 http://localhost:8000，MySQL 映射 3306）。
前端通过 nginx 的 `/api/` 代理访问后端，同源无跨域问题；后端启动时自动执行 `alembic upgrade head`。

如需真实 DeepSeek API，可在根目录 `.env` 中设置 `DEEPSEEK_API_KEY=...`（compose 会自动读取）。

## 本地开发

1. 启动 MySQL（仅数据库容器）：

```bash
docker compose up -d mysql
```

2. 启动后端（端口 8000）：

```bash
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
cp .env.example .env          # 按需填写 DEEPSEEK_API_KEY；不填即模拟模式
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m uvicorn app.main:app --reload
```

3. 启动前端（端口 5173，已配置 `/api` 代理到 `http://localhost:8000`）：

```bash
cd frontend
npm install
npm run dev
```

浏览器访问 http://localhost:5173。

## 测试

```bash
cd backend && .venv/Scripts/python -m pytest -v     # 后端 32 个测试（SQLite，不依赖 MySQL）
cd frontend && npm run build                        # 前端类型检查 + 构建
```

## 环境变量（backend/.env）

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | SQLAlchemy 连接串 | `mysql+asyncmy://chat:chat@localhost:3306/deepseek_chat` |
| `JWT_SECRET` | JWT 签名密钥（必填） | 无 |
| `JWT_EXPIRE_MINUTES` | Token 有效期（分钟） | 10080 |
| `LLM_PROVIDER` | `auto` / `deepseek` / `mock` | `auto` |
| `DEEPSEEK_API_KEY` | DeepSeek API Key | 空 |
| `DEEPSEEK_BASE_URL` | DeepSeek 接口地址 | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL_FLASH` | `flash` 对应上游模型 | `deepseek-chat` |
| `DEEPSEEK_MODEL_V4_PRO` | `v4_pro` 对应上游模型 | `deepseek-reasoner` |
| `SEARCH_PROVIDER` | `auto` / `duckduckgo` / `mock` | `auto` |
| `SEARCH_MAX_RESULTS` | 搜索条数上限 | 5 |
| `CORS_ORIGINS` | 允许的前端来源（逗号分隔） | `http://localhost:5173` |

`LLM_PROVIDER=auto`：有 `DEEPSEEK_API_KEY` 走真实 API，否则走模拟模式。
模型映射：`v4_pro` 固定走推理模型并始终展示思考；`flash` 由深度思考开关决定走 `deepseek-chat` 或 `deepseek-reasoner`。

## Git 工作流

- `main`：受保护主分支，禁止直接提交 / 推送 / 删除，只接受 PR 合并。
- `dev`：集成分支，所有功能分支合并到这里，再通过 `dev → main` PR 发布。
- `feature/<task>`：每个任务从 `dev` 切出，完成后合并回 `dev` 并删除。
