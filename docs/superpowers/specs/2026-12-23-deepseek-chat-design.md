# DeepSeek 聊天页面 —— 设计文档

- 日期：2026-12-23
- 状态：待批准
- 方案：方案 A（Vite + React 单页应用 + 异步 FastAPI + MySQL）

## 1. 意图与背景

用 vibe coding 的方式，从零开发一套可用的 DeepSeek 聊天页面（前后端分离）。
前端 React，后端 FastAPI，数据库 MySQL。目标是做出一个功能完整、能真实对话、
本地可直接跑起来的聊天产品。项目起点为空目录，没有既有代码约束。

## 2. 目标

1. **用户登录注册**：用户名 + 密码注册、登录，JWT 认证，未登录不能进入聊天页。
2. **SSE 流式对话**：后端以 SSE 推送流式回答；回答逐字/逐块渲染。
3. **会话管理**：会话列表、新建会话、删除会话、重命名会话；切换会话加载历史消息。
4. **深度思考**：开启后展示模型思考过程（可折叠），随后展示正式回答。
5. **联网搜索**：开启后后端先执行搜索（DuckDuckGo 免 Key 搜索，失败时回退为模拟来源），
   将搜索来源通过 SSE 推给前端展示，并把搜索结果注入模型上下文供回答引用
   （DeepSeek 官方 API 无标准联网搜索参数，由后端自行检索后注入）。
6. **Markdown 流式渲染**：流式输出过程中即按 Markdown 渲染（标题、列表、表格、
   代码块高亮 + 复制）。
7. **模型切换**：前端可在 `flash` 与 `v4 Pro` 之间手动切换。
8. **后端双模式**：真实 DeepSeek API + 模拟 SSE 流，同一套对话接口，后端配置切换。
9. **Docker 容器化部署**：前后端各自的 Dockerfile（AI 生成），`docker-compose` 编排
   前端、后端、MySQL 三个容器，一条命令启动整套系统。
10. **工程规范**：产出规格设计文档与实施计划文档；严格遵循 gitflow（main / dev /
    feature 分支），功能完成后推送 dev 并提交 PR 合并到 main。

## 3. 非目标

- 不做第三方登录（OAuth）、找回密码、邮箱验证、刷新 Token。
- 不接入付费搜索 API（Tavily / Bing / Serper 等）；联网搜索使用免 Key 的 DuckDuckGo，
  不可用时回退为模拟来源。
- 不做消息编辑/重新生成、文件上传、多会话同时流式输出、会话内搜索。
- 不做 Kubernetes、CI/CD 流水线、HTTPS 证书、CDN、监控告警。
- 不做自动化端到端浏览器测试（Playwright 等）；前端靠手动验收 + `npm run build`。
- 不做深色主题切换；不做复杂移动端适配（基本可用即可）。
- 不做流式断点续传（刷新页面后未完成的回答不恢复）。

## 4. 反目标

- API Key 绝不能出现在前端代码、响应体、日志或版本库中。
- 真实模式不得用固定文本假装流式；模拟模式必须在界面上明确标识。
- 用户之间数据隔离：任何会话/消息接口都必须校验归属，不能越权访问他人会话。
- 不能因为没配 API Key 就整个后端不可用（自动降级到模拟模式）。

## 5. 约束

- 运行环境为 Windows 11 开发机，本地开发（端口：后端 8000，前端 5173）。
- 技术栈固定：前端 React（Vite + TypeScript），后端 FastAPI（Python 3.11+，异步），
  数据库 MySQL 8（utf8mb4），本地用 docker-compose 提供 MySQL 服务。
- 模型对外标识固定为 `flash` 和 `v4_pro`（显示名 `flash`、`v4 Pro`）。
- DeepSeek 接口按 OpenAI 兼容协议调用：`{DEEPSEEK_BASE_URL}/chat/completions`，
  默认 base URL 为 `https://api.deepseek.com`。
- 评分要求：gitflow 分支规范（main 分支禁止直接修改/提交/推送/删除；所有任务从 dev
  切 feature 分支，完成后合回 dev）；远程 GitHub 仓库配置分支保护（main 禁止删除和
  直接推送，合并必须走 PR）；产出规格设计文件与计划文档；Docker 容器化部署，前端、
  后端、数据库三容器用 docker-compose 编排。

## 6. 方案对比（Approaches）

### 方案 A：Vite + React SPA + 异步 FastAPI（已选）

- 前端 Vite + React + TypeScript，纯客户端 SPA；React Router 管路由，Zustand 管状态，
  Tailwind 写样式，`react-markdown` + `remark-gfm` + `rehype-highlight` 做流式 Markdown。
- 流式用 `fetch` + `ReadableStream` 自行解析 SSE（`EventSource` 不支持 POST 和
  Authorization 头）。
- 后端 FastAPI + SQLAlchemy 2.0 异步 + asyncmy + Alembic；bcrypt 密码哈希；PyJWT；
  httpx 流式调用 DeepSeek；Provider 抽象下挂 `DeepSeekProvider` / `MockProvider`。
- 取舍：最轻、最直接，SSE 解析与状态管理自己写但完全可控、易排错。

### 方案 B：Next.js（React）+ 异步 FastAPI（未选）

- 用 Next.js App Router 做前端，登录页可 SSR。但聊天页全是浏览器端交互，SSR 基本用不上，
  多一层构建与部署复杂度，对本项目不划算。

**结论**：选方案 A。

## 7. 已定的设计

### 7.1 仓库结构

```
9/
├── docker-compose.yml          # 前端 + 后端 + MySQL 三容器编排
├── .gitignore
├── docs/superpowers/
│   ├── specs/                  # 规格设计文档
│   └── plans/                  # 实施计划文档
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/               # 配置、安全(JWT/密码)、依赖
│   │   ├── db/                 # 引擎/会话
│   │   ├── models/             # ORM 模型
│   │   ├── schemas/            # Pydantic 请求/响应
│   │   ├── api/                # 路由: auth / conversations / chat
│   │   ├── services/           # 业务逻辑
│   │   └── providers/          # base / deepseek / mock / factory
│   ├── alembic/                # 数据库迁移
│   ├── tests/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── .env.example
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api/                # 请求封装 + SSE 解析
    │   ├── store/              # zustand: auth / chat
    │   ├── pages/              # Login / Register / Chat
    │   ├── components/         # 侧栏、消息、输入框、Markdown 等
    │   └── types/
    ├── Dockerfile
    ├── nginx.conf
    ├── .dockerignore
    ├── .env.example
    └── package.json
```

### 7.2 后端设计

#### 配置（`backend/.env`，见 `.env.example`）

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | SQLAlchemy 连接串 | `mysql+asyncmy://chat:chat@localhost:3306/deepseek_chat` |
| `JWT_SECRET` | 签名密钥 | 无，必填 |
| `JWT_EXPIRE_MINUTES` | Token 有效期（分钟） | 10080（7 天） |
| `LLM_PROVIDER` | `auto` / `deepseek` / `mock` | `auto` |
| `DEEPSEEK_API_KEY` | DeepSeek 密钥 | 空 |
| `DEEPSEEK_BASE_URL` | 接口地址 | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL_FLASH` | `flash` 对应的上游模型 ID | `deepseek-chat` |
| `DEEPSEEK_MODEL_V4_PRO` | `v4_pro` 对应的上游模型 ID | `deepseek-reasoner` |
| `SEARCH_PROVIDER` | `auto` / `duckduckgo` / `mock` | `auto`（先试 DuckDuckGo，失败回退 mock） |
| `SEARCH_MAX_RESULTS` | 搜索返回条数上限 | 5 |
| `CORS_ORIGINS` | 允许的前端来源 | `http://localhost:5173` |

`auto` 规则：有 `DEEPSEEK_API_KEY` 用 `deepseek`，否则用 `mock`。

#### 数据模型

- **users**：`id` PK、`username` unique(3–32 字符)、`password_hash`、`created_at`。
- **conversations**：`id` PK、`user_id` FK(users, 级联删除)、`title`(默认 `新对话`)、
  `created_at`、`updated_at`。
- **messages**：`id` PK、`conversation_id` FK(conversations, 级联删除)、
  `role`(`user`/`assistant`)、`content` TEXT、`reasoning_content` TEXT 可空、
  `model`、`deep_think` BOOL、`web_search` BOOL、`search_results` JSON 可空、`created_at`。

#### 接口

公共（无需登录）：
- `GET /api/config` → `{provider: "deepseek"|"mock", models: [{id: "flash", label: "flash"}, {id: "v4_pro", label: "v4 Pro"}]}`。
  前端启动时调用，用于在首次发消息前显示“模拟模式”徽标与模型选项。

认证（无需登录）：
- `POST /api/auth/register` `{username, password}` → 201 `{access_token, token_type:"bearer", user}`
  （注册成功即自动登录；密码 ≥ 6 位；用户名重复返回 409）。
- `POST /api/auth/login` `{username, password}` → 200 同上结构（错误 401）。

需要 `Authorization: Bearer <token>`：
- `GET /api/auth/me` → 当前用户。
- `GET /api/conversations` → 当前用户会话列表，按 `updated_at` 倒序。
- `POST /api/conversations` `{title?}` → 201 会话。
- `PATCH /api/conversations/{id}` `{title}` → 重命名（title 1–100 字符）。
- `DELETE /api/conversations/{id}` → 204，级联删除消息。
- `GET /api/conversations/{id}/messages` → 按时间正序的消息列表。
- `POST /api/chat/stream` `{conversation_id?: int|null, content: string, model: "flash"|"v4_pro", deep_think: bool, web_search: bool}`
  → `text/event-stream`。

所有会话/消息操作校验归属：非本人资源一律 404（不暴露存在性）。

#### SSE 协议

每帧格式：`event: <name>\ndata: <JSON>\n\n`。事件类型：

| event | data | 说明 |
|-------|------|------|
| `meta` | `{conversation_id, user_message_id, title, model, provider}` | 流开始；`conversation_id` 为 null 时后端新建会话并生成标题；`provider` 为 `deepseek` 或 `mock` |
| `search` | `{query, results: [{title, url, snippet}], source}` | 联网搜索开启时发送；`source` 为 `duckduckgo`（真实结果）或 `mock`（回退的模拟来源） |
| `reasoning` | `{delta}` | 思考过程增量 |
| `content` | `{delta}` | 正式回答增量 |
| `done` | `{message_id}` | 流正常结束 |
| `error` | `{code, message}` | 流中出错（HTTP 已返回 200 后） |

流开始前的错误（未登录 401、会话不存在 404、参数错误 422）用普通 HTTP 状态码返回。

#### 会话与消息落库规则

- 请求进入后先校验/创建会话，保存用户消息，再调用 Provider。
- 新会话标题：取首条用户消息前 20 个字符（换行替换为空格）；用户手动重命名后不再自动改。
- 等待 `meta` 即发送，前端据此插入/更新会话列表。
- 回答流正常结束或中途取消/断开时：若已产生任意 content 或 reasoning，把已收集到的
  部分作为 assistant 消息落库并更新会话 `updated_at`；若什么都没产生则不落库。
- 前端发送正文与后端从数据库读出的历史共同构成发送给模型的 `messages`
  （assistant 消息只回传 `content`，不回传思考内容；当前会话不含正在生成的这条）。
- 历史消息中 `role` 映射为 `user` / `assistant`。

#### Provider 抽象与模型映射

```python
class ChatProvider(Protocol):
    def stream(self, messages, model, deep_think, web_search)
        -> AsyncIterator[StreamEvent]: ...
```

`StreamEvent` 类型：`search(results)` / `reasoning(delta)` / `content(delta)`。

**DeepSeekProvider**：
- 真实模型映射：`v4_pro` 固定走推理模型（`DEEPSEEK_MODEL_V4_PRO`，默认
  `deepseek-reasoner`）并始终展示思考内容，等价于强制 `deep_think=true`；
  `flash` 在 `deep_think=true` 时走 `DEEPSEEK_MODEL_V4_PRO`（推理模型），
  `deep_think=false` 时走 `DEEPSEEK_MODEL_FLASH`（默认 `deepseek-chat`）。
- 用 httpx 异步流式 POST `{base}/chat/completions`，`stream: true`；
  解析 `choices[0].delta`：`reasoning_content` → `reasoning` 事件，`content` → `content` 事件。
- `web_search` 不传官方参数（官方无此参数）；由聊天服务把搜索结果作为上下文注入
  system 消息（列出 `title/url/snippet`，要求模型参考并引用），`web_search` 标记记录在消息上。
- 上游错误/超时转为 `error` 事件（如 `upstream_error`），并保存已收到的部分内容。

**MockProvider**：
- 固定文案（非随机），按 20–40ms 间隔分片推送，便于联调与测试。
- 深度思考生效时（`deep_think=true` 或 `model=v4_pro`）先发若干 `reasoning` 分片，再发 `content`。
- 回答内容包含标题、列表、表格、代码块，用于验证 Markdown 流式渲染。
- 尊重取消（`asyncio.CancelledError`），停止后不再产出。

**取消处理**：客户端断开或点击“停止”时，后端停止读取上游并保存已收到的部分内容。

#### 联网搜索（独立于 LLM Provider，由聊天服务在调用模型前执行）

- 抽象 `SearchProvider.search(query, max_results) -> list[SearchResult]`，
  `SearchResult{title, url, snippet}`。
- `DuckDuckGoSearchProvider`：使用 `ddgs` 库（免 Key）搜索，限制超时（约 5 秒）。
- `MockSearchProvider`：返回固定 3 条模拟来源（标题/摘要包含查询词）。
- 选择：`SEARCH_PROVIDER=auto` 时先试 DuckDuckGo，异常 / 超时 / 0 条结果则回退 mock；
  `search` 事件的 `source` 标明是 `duckduckgo` 还是 `mock`。
- 查询词：当前会话最新的用户消息（截取前 100 字）。
- 流程：`web_search=true` 时，服务层先搜索并发送 `search` 事件，然后把搜索结果作为
  system 上下文附加在发给模型的消息之前（要求模型参考来源作答）；`MockProvider` 的回答
  文案中提及来源。搜索结果随 assistant 消息写入 `search_results` JSON
  （`{query, source, results}`）。
- `search` 事件不属于模型输出：即使模型随后无内容，也不因此单独落库 assistant 消息。

### 7.3 前端设计

#### 技术选型

Vite + React + TypeScript；React Router；Zustand；Tailwind CSS；
`react-markdown` + `remark-gfm` + `rehype-highlight`（highlight.js 主题）；图标可用 lucide-react。

#### 路由与页面

- `/login` 登录页、`/register` 注册页：表单 + 错误提示；成功后存 token 并跳转 `/`。
- `/` 聊天页：受保护路由，无 token 重定向到 `/login`。
- token 存 localStorage；任何接口返回 401 时清除登录态并跳转 `/login`。

#### 聊天页布局

- **左侧栏**：`新建会话` 按钮；会话列表（当前选中高亮；每项支持重命名、删除，
  删除需确认）；底部当前用户名 + `退出登录`。
- **主区域**：消息列表（用户消息靠右气泡；助手消息靠左，含可折叠的“深度思考”块、
  搜索来源卡片、Markdown 正文）；顶部显示当前模型标签，模拟模式时显示“模拟模式”徽标；
  底部输入区。
- **输入区**：自适应高度 textarea（Enter 发送、Shift+Enter 换行）；模型选择
  `flash` / `v4 Pro`；`深度思考` 开关；`联网搜索` 开关；发送按钮在流式期间变为停止按钮
  （AbortController 取消请求）。
- **模型与深度思考联动**：选中 `v4 Pro` 时“深度思考”开关强制开启并锁定（不可关闭）；
  切回 `flash` 后恢复可自由切换。后端同样按 `model=v4_pro` 视为深度思考开启，
  不依赖前端是否正确传参。

#### 交互行为

- `新建会话`：不调用后端，仅清空当前会话与消息，回到空白态；首条消息由后端创建会话，
  前端根据 `meta` 事件把新会话插入列表顶部。
- 切换会话：加载历史消息；若有正在进行的流，先中止再切换。
- 删除当前会话：先中止流，再回到空白态。重命名：侧栏内联或弹窗，成功后更新列表。
- 流式渲染：每收到 `content` 增量立即更新消息并用 Markdown 渲染；`reasoning` 增量
  进入“深度思考”块（生成期间展开，收到首个 content 后自动折叠，用户可手动展开）。
- 流式结束/出错：`done` 后结束状态；`error` 时在消息下方显示错误提示，保留已输出内容。
- 用户消息与助手占位消息在发送时即加入本地消息列表。

#### SSE 解析（前端）

`api/sse.ts`：用 `fetch` 发起 POST（带 Authorization 头），读取 `response.body.getReader()`，
用 `TextDecoder({stream:true})` 累积文本，以空行（`\n\n`）切分帧，解析 `event:` / 多行
`data:` 字段并 JSON.parse，回调给调用方。处理非 2xx 响应（提前解析错误 JSON）、
网络中断与 AbortError。

#### 开发环境联调

Vite dev server 配置代理：`/api` → `http://localhost:8000`，前端代码统一以相对路径
`/api` 请求；同时后端 CORS 放行 `http://localhost:5173` 以支持直连。

### 7.4 本地运行方式（交付验收路径）

1. `docker compose up -d` 启动 MySQL（库名 `deepseek_chat`，账号 `chat/chat`，utf8mb4）。
2. backend：复制 `.env.example` 为 `.env`（不填 Key 即模拟模式），安装依赖，
   `alembic upgrade head`，`uvicorn app.main:app --reload`（8000 端口）。
3. frontend：`npm install`，`npm run dev`（5173 端口）。
4. 浏览器访问 `http://localhost:5173`：注册 → 登录 → 新建并发送消息 → 流式 Markdown
   回答 → 深度思考/联网搜索/模型切换 → 重命名/删除会话。

说明：本次交付没有可用的真实 DeepSeek API Key，界面验收走模拟模式（`provider=mock`，
顶部显示“模拟模式”徽标，此时选中 `v4 Pro` 也走深度思考）。真实模式的行为由 7.5 的
模拟上游测试覆盖；填上 `DEEPSEEK_API_KEY` 后应无需改代码即可切到真实模式。

### 7.5 测试

- 后端：pytest + pytest-asyncio + httpx。测试数据库用 SQLite（aiosqlite）避免依赖 MySQL；
  DeepSeekProvider 用 mock 的 httpx transport 验证模型映射（含 `v4_pro` 强制推理、
  `flash` 按开关映射、模型 ID 可由环境变量覆盖）与事件解析；MockProvider 验证
  事件顺序与取消；覆盖认证、会话越权、`/api/config`、SSE 帧格式。
- 前端：不引入单元测试框架，靠手动验收 + `npm run build` 类型检查通过。

### 7.6 Git 工作流与远程仓库

分支模型：
- `main`：只读主分支。**禁止直接修改、提交、推送、强推、删除**，只接受 PR 合并。
  Agent 对 main 只能读取和推送 PR 合并操作，不得在 main 上执行任何写操作。
- `dev`：集成分支。所有 feature 分支合并到这里；全部功能完成后推送 dev 到远程，
  再创建 `dev → main` 的 PR 合并到主分支。
- `feature/<task-slug>`：每个任务从最新 `dev` 切出，完成后合并回 `dev` 并删除。

单个任务的流程（每个任务都如此，不例外）：
1. `git switch dev && git pull origin dev`
2. `git switch -c feature/<task-slug>`
3. 开发、测试，小步提交（提交信息用 `feat:` / `fix:` / `docs:` / `chore:` 前缀）
4. `git switch dev && git merge --no-ff feature/<task-slug>`
5. `git push origin dev`，删除已合并的 feature 分支

约束：不得 force push 任何已推送分支；不得跳过 feature 分支直接在 dev 上开发；
不得向 main 直接 push；PR 合并用 `gh pr create` + `gh pr merge` 完成。

初始化与远程（本机已具备 git、gh（已登录 GitHub）、Docker）：
- 远程 GitHub 仓库由 `gh repo create deepseek-chat --add-readme` 创建（先建为私有仓库，
  如需公开可随后用 `gh repo edit --visibility public` 切换），
  main 由 GitHub 生成初始提交；本地 `git init` 后 `git fetch origin`，基于 `origin/main`
  建 `dev`，之后不碰本地 main 的提交。
- 通过 GitHub API（`gh api`）给 main 配置分支保护：禁止删除（allow_deletions=false）、
  禁止强推（allow_force_pushes=false）、必须通过 PR 才能合入
  （required_pull_request_reviews，审批人数 0 以便自己合并），生效于管理员。
- 本设计文档与实施计划文档作为 `feature/docs` 分支的提交合入 dev；`.env`、`node_modules`、
  `dist`、`__pycache__`、`.venv` 等加入 `.gitignore`，`.env.example` 入库。
- 最终交付：所有 feature 合入 dev → `git push origin dev` → `gh pr create --base main --head dev`
  → 合并 PR → 远程 main 得到完整代码（此时 main 的历史由 GitHub PR 写入，符合规范）。

### 7.7 容器化部署

- **backend/Dockerfile**：`python:3.12-slim`；安装 `requirements.txt`；复制 `app/`、
  `alembic/`、`alembic.ini`；入口脚本先执行 `alembic upgrade head` 再
  `uvicorn app.main:app --host 0.0.0.0 --port 8000`；`.dockerignore` 排除 `.env`、
  `.venv`、`__pycache__`、`tests`。
- **frontend/Dockerfile**（多阶段）：`node:20-alpine` 中 `npm ci && npm run build`
  （`VITE_API_BASE` 默认 `/api`，同源相对路径）；产物复制到 `nginx:alpine`，配
  `nginx.conf`：
  - SPA 回退：`try_files $uri $uri/ /index.html`；
  - `/api/` 反向代理到 `http://backend:8000`，并关闭缓冲以支持 SSE
    （`proxy_buffering off; proxy_cache off; proxy_read_timeout 3600s;
    proxy_http_version 1.1; proxy_set_header Connection ""`）。
- **docker-compose.yml**（根目录，三容器编排）：
  - `mysql`：`mysql:8`，utf8mb4，数据卷 `mysql_data:/var/lib/mysql`，
    `healthcheck`（mysqladmin ping）；开发时也可单独 `docker compose up -d mysql`。
  - `backend`：`build: ./backend`，`depends_on: mysql (service_healthy)`，
    环境变量 `DATABASE_URL` 指向 `mysql:3306`，其余配置（`JWT_SECRET`、
    `LLM_PROVIDER`、`DEEPSEEK_API_KEY` 等）从 `backend/.env` 读取（缺省即模拟模式）；
    映射 `8000:8000`。
  - `frontend`：`build: ./frontend`，`depends_on: backend`，映射 `8080:80`。
- 一键部署：`docker compose up -d --build`，浏览器访问 `http://localhost:8080`。
  前端页面通过 nginx 的 `/api/` 代理访问后端，同源，无跨域问题。

## 8. 留给构建者的决定

- 依赖库的具体版本号、Tailwind 版本（v3/v4 均可）与 highlight.js 主题选择。
- 目录内部更细的拆分、函数命名、错误码命名。
- 视觉细节（配色、间距、圆角、字体）：参考 DeepSeek 网页版的简洁浅色风格。
- MockProvider 的具体示例文案与分片大小。
- 测试夹具结构与 SQLite 测试库的建表方式。
- 前端自动滚动到底部的触发策略（是否在用户上滑后暂停跟随）。

## 9. 评审后补充的决定

- **“模拟模式”徽标**（设计方决定）：新增无需登录的 `GET /api/config`，返回当前
  `provider` 和模型列表；前端启动时调用，解决首次发消息前无法知道模式的问题。
- **上游模型 ID 可配置**（设计方决定）：新增 `DEEPSEEK_MODEL_FLASH` /
  `DEEPSEEK_MODEL_V4_PRO` 环境变量，默认 `deepseek-chat` / `deepseek-reasoner`。
- **v4 Pro 与深度思考的关系**（用户决定，选“始终深度思考”）：`v4_pro` 固定走推理模型并
  始终展示思考内容；界面选 `v4 Pro` 时深度思考开关锁定为开；`flash` 由开关自由控制。
- **真实模式验收**（用户说明）：暂无可用 API Key，界面验收只走模拟模式，真实调用逻辑
  由模拟上游的单元测试覆盖。
- **联网搜索加强**（用户确认）：后端增加可插拔 `SearchProvider`，用免 Key 的 DuckDuckGo
  做真实搜索（失败回退模拟来源），结果通过 SSE 推送并注入模型上下文。
- **远程仓库**（用户确认）：GitHub 仓库名 `deepseek-chat`，先建私有，可按需改为公开。
