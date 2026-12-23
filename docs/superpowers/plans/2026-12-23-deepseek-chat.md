# DeepSeek 聊天页面 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 交付一套前后端分离的 DeepSeek 聊天页面（React + FastAPI + MySQL），具备登录注册、SSE 流式对话、会话管理、深度思考、联网搜索、Markdown 流式渲染、模型切换，并完成 Docker 三容器部署与 gitflow / PR 交付。

**Architecture:** 单仓库两目录：`frontend/`（Vite + React + TS SPA，fetch + ReadableStream 解析 SSE）与 `backend/`（FastAPI 异步 + SQLAlchemy 2.0 + MySQL，`ChatProvider` / `SearchProvider` 两个可插拔抽象，`DeepSeekProvider` 与 `MockProvider` 双模式）。生产形态为 nginx（前端静态 + `/api/` 反向代理）→ backend → MySQL，由根目录 `docker-compose.yml` 编排。

**Tech Stack:** React 19 + Vite + TypeScript + React Router + Zustand + Tailwind CSS v4 + react-markdown/remark-gfm/rehype-highlight + highlight.js；FastAPI + SQLAlchemy 2.0 async + asyncmy + Alembic + PyJWT + bcrypt + httpx + ddgs；MySQL 8；Docker / Docker Compose；pytest + pytest-asyncio + httpx。

**Spec:** `docs/superpowers/specs/2026-12-23-deepseek-chat-design.md`

## Global Constraints

- **Gitflow（每任务必守）**：`main` 只读——Agent 不得在 main 上 commit / push / merge / 删除 / 强推。每个任务：`git switch dev && git pull origin dev` → `git switch -c feature/<slug>` → 开发提交 → `git switch dev && git merge --no-ff feature/<slug>` → `git push origin dev` → `git branch -d feature/<slug>`。不得 force push；不得跳过 feature 分支。
- 远程仓库：`github.com/huangzhenfeng924/deepseek-chat`（先私有）；main 分支保护：禁删、禁强推、必须 PR。若私有仓库因账号套餐不支持保护，停下询问用户是否改公开后再试。
- 端口：后端 8000、前端 dev 5173、compose 前端宿主 8080（容器内 80）、MySQL 3306。数据库名 `deepseek_chat`，账号 `chat/chat`，utf8mb4。
- 对外模型 ID 固定 `flash` / `v4_pro`，显示名 `flash` / `v4 Pro`；`v4_pro` 或 `deep_think=true` 时一律视为深度思考开启（前端锁定开关，后端强制）。上游模型默认 `deepseek-chat` / `deepseek-reasoner`，可被 `DEEPSEEK_MODEL_FLASH` / `DEEPSEEK_MODEL_V4_PRO` 覆盖。
- 环境变量名固定：`DATABASE_URL`、`JWT_SECRET`、`JWT_EXPIRE_MINUTES`、`LLM_PROVIDER`(`auto|deepseek|mock`，默认 auto)、`DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DEEPSEEK_MODEL_FLASH`、`DEEPSEEK_MODEL_V4_PRO`、`SEARCH_PROVIDER`(`auto|duckduckgo|mock`)、`SEARCH_MAX_RESULTS`、`CORS_ORIGINS`。`auto` = 有 `DEEPSEEK_API_KEY` 用 deepseek，否则 mock。
- 所有 API 路径以 `/api` 开头；所有需登录接口 Bearer JWT；非本人会话一律 404。API Key 仅在后端 `.env`/compose 环境变量，绝不进前端或版本库（`.env` 在 `.gitignore`）。`JWT_SECRET` 无默认值，必填。
- 后端本地 Python 3.13（测试用 SQLite `sqlite+aiosqlite://`），容器内 `python:3.12-slim`；Node 24 / npm。
- 后端表名与列名以 §7.2 为准：`users(id, username, password_hash, created_at)`、`conversations(id, user_id, title, created_at, updated_at)`、`messages(id, conversation_id, role, content, reasoning_content, model, deep_think, web_search, search_results, created_at)`。
- 测试先行（TDD）：每个后端任务先写失败测试再实现；前端无单测框架，以 `npm run build` 通过为准。

## Review Focus

- 未登录 / 伪造或过期 Token / 访问他人会话（读消息、重命名、删除、向其发消息）→ 必须 401/404，且删除会话级联删除消息（Task 3、4、5、8 的测试）。
- 上游 DeepSeek 返回非 200、超时或中途失败 → 流内发 `error` 事件，已产出的部分内容落库，不留空 assistant 消息（Task 6、8 测试）。
- 流式过程中客户端断开 / 点“停止”（生成器被关闭）→ 已产出内容落库、不抛未处理异常（Task 8 `aclose` 测试）。
- 用户名重复注册、密码错误、密码过短/用户名过短、空消息 → 409 / 401 / 422，不 500（Task 4、8 测试）。
- 搜索服务异常、超时或 0 结果（含无外网）→ 自动回退模拟来源，仍正常出流并带 `search` 事件（Task 7、8 测试）。

---

### Task 1: 仓库初始化、gitflow 与远程分支保护

**Files:**
- Create: `.gitignore`
- Commit: `docs/superpowers/specs/2026-12-23-deepseek-chat-design.md`, `docs/superpowers/plans/2026-12-23-deepseek-chat.md`

**Interfaces:**
- Consumes: 无（本机已登录 `gh` 账号 `huangzhenfeng924`）
- Produces: 远程仓库 `origin`（main 受保护）、本地 `dev` 分支与 `origin/dev`

- [ ] **Step 1: 创建远程仓库并接入本地**

```bash
gh repo create deepseek-chat --private --add-readme --description "DeepSeek 聊天页面"
git init
git remote add origin git@github.com:huangzhenfeng924/deepseek-chat.git
git fetch origin
git switch -c dev origin/main
git push -u origin dev
```

- [ ] **Step 2: 新建 feature/docs 分支并写 `.gitignore`**

```bash
git switch -c feature/docs
```

`.gitignore` 内容：

```gitignore
# Python
__pycache__/
*.py[cod]
.venv/
.pytest_cache/
*.db

# Env
.env
!.env.example

# Node
node_modules/
dist/
*.local

# IDE / OS
.idea/
.vscode/
.DS_Store
```

- [ ] **Step 3: 提交文档与 .gitignore 并合入 dev**

```bash
git add .gitignore docs/superpowers
git commit -m "docs: add design spec, implementation plan and gitignore"
git switch dev
git merge --no-ff feature/docs
git push origin dev
git branch -d feature/docs
```

- [ ] **Step 4: 配置 main 分支保护**

```bash
gh api -X PUT repos/huangzhenfeng924/deepseek-chat/branches/main/protection --input - <<'EOF'
{
  "required_status_checks": null,
  "enforce_admins": true,
  "required_pull_request_reviews": {"required_approving_review_count": 0, "dismiss_stale_reviews": false},
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}
EOF
```

Expected: 返回 JSON 中含 `"enabled": true` 的 protection 对象。若报 403/422 且提示需要升级套餐（私有仓库不支持保护），停止并询问用户是否执行 `gh repo edit --visibility public` 后重试。

- [ ] **Step 5: 验证保护生效**

```bash
gh api repos/huangzhenfeng924/deepseek-chat/branches/main/protection \
  --jq '{pr: .required_pull_request_reviews != null, force: .allow_force_pushes.enabled, del: .allow_deletions.enabled}'
```

Expected: `{"pr":true,"force":false,"del":false}`

---

### Task 2: 后端脚手架、配置与 `/api/config`

**Files:**
- Create: `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/pyproject.toml`, `backend/.env.example`, `backend/app/__init__.py`, `backend/app/main.py`, `backend/app/core/__init__.py`, `backend/app/core/config.py`, `backend/app/db/__init__.py`, `backend/app/db/base.py`, `backend/app/db/session.py`, `backend/app/api/__init__.py`, `backend/app/api/router.py`, `backend/app/api/config.py`, `backend/tests/__init__.py`, `backend/tests/conftest.py`, `backend/tests/test_config.py`

**Interfaces:**
- Consumes: 无
- Produces: `Settings`（字段见 Global Constraints，另有属性 `effective_provider -> Literal["deepseek","mock"]`、`cors_origins_list -> list[str]`）、`get_settings() -> Settings`（`lru_cache`）、`Base`（`DeclarativeBase`）、`engine`、`async_session_factory`（`async_sessionmaker(expire_on_commit=False)`）、`get_db() -> AsyncIterator[AsyncSession]`、`api_router`（前缀 `/api`）、`app`、测试夹具 `client`、`register_and_login`、`auth(token)`。

- [ ] **Step 1: 建分支并写依赖与配置**

```bash
git switch dev && git pull origin dev
git switch -c feature/backend-scaffold
```

`backend/requirements.txt`：

```
fastapi>=0.115,<1
uvicorn[standard]>=0.30,<1
sqlalchemy[asyncio]>=2.0,<2.1
asyncmy>=0.2.9
aiosqlite>=0.20
alembic>=1.13,<2
pydantic-settings>=2.4,<3
PyJWT>=2.9,<3
bcrypt>=4.2,<5
httpx>=0.27,<1
ddgs>=9.0
```

`backend/requirements-dev.txt`：`-r requirements.txt`、`pytest>=8`、`pytest-asyncio>=0.24`。

`backend/pyproject.toml`：

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

`backend/.env.example`：

```env
DATABASE_URL=mysql+asyncmy://chat:chat@localhost:3306/deepseek_chat
JWT_SECRET=change-me
JWT_EXPIRE_MINUTES=10080
LLM_PROVIDER=auto
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL_FLASH=deepseek-chat
DEEPSEEK_MODEL_V4_PRO=deepseek-reasoner
SEARCH_PROVIDER=auto
SEARCH_MAX_RESULTS=5
CORS_ORIGINS=http://localhost:5173
```

- [ ] **Step 2: 写配置测试 `backend/tests/test_config.py`**

```python
from app.core.config import Settings


def test_auto_uses_mock_without_key():
    s = Settings(_env_file=None, LLM_PROVIDER="auto", DEEPSEEK_API_KEY="")
    assert s.effective_provider == "mock"


def test_auto_uses_deepseek_with_key():
    s = Settings(_env_file=None, LLM_PROVIDER="auto", DEEPSEEK_API_KEY="sk-test")
    assert s.effective_provider == "deepseek"


def test_explicit_mock_overrides_key():
    s = Settings(_env_file=None, LLM_PROVIDER="mock", DEEPSEEK_API_KEY="sk-test")
    assert s.effective_provider == "mock"


async def test_config_endpoint_reports_provider(client):
    resp = await client.get("/api/config")
    assert resp.status_code == 200
    assert resp.json() == {
        "provider": "mock",
        "models": [
            {"id": "flash", "label": "flash"},
            {"id": "v4_pro", "label": "v4 Pro"},
        ],
    }
```

`backend/tests/conftest.py`（环境变量必须在导入 app 之前设置）：

```python
import os

os.environ["DATABASE_URL"] = "sqlite+aiosqlite://"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["SEARCH_PROVIDER"] = "mock"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.db.base import Base
from app.db.session import engine
from app.main import app


@pytest_asyncio.fixture(autouse=True)
async def fresh_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def register_and_login(client, username="alice", password="secret123"):
    resp = await client.post("/api/auth/register", json={"username": username, "password": password})
    assert resp.status_code == 201
    return resp.json()


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
```

- [ ] **Step 3: 运行测试确认失败**

Run: `cd backend && python -m venv .venv && .venv/Scripts/python -m pip install -r requirements-dev.txt && .venv/Scripts/python -m pytest tests/test_config.py -v`
Expected: FAIL（`ModuleNotFoundError: app`）

- [ ] **Step 4: 实现配置、数据库会话、路由与入口**

- `app/core/config.py`：`Settings(BaseSettings)`，`model_config = SettingsConfigDict(env_file=".env", extra="ignore")`；字段与默认值见 Global Constraints / `.env.example`（`JWT_SECRET: str` 无默认值；`LLM_PROVIDER: Literal["auto","deepseek","mock"] = "auto"`；`SEARCH_PROVIDER: Literal["auto","duckduckgo","mock"] = "auto"`；`SEARCH_MAX_RESULTS: int = 5`；`CORS_ORIGINS: str = "http://localhost:5173"`）。`effective_provider`：`LLM_PROVIDER == "mock"` 或（`"auto"` 且无 `DEEPSEEK_API_KEY`）→ `"mock"`，否则 `"deepseek"`。`cors_origins_list`：按逗号切分去空白。`@lru_cache def get_settings() -> Settings: return Settings()`。
- `app/db/base.py`：`class Base(DeclarativeBase): pass`。
- `app/db/session.py`：`settings = get_settings()`；sqlite URL 用 `create_async_engine(url, poolclass=StaticPool, connect_args={"check_same_thread": False})`，否则 `create_async_engine(url, pool_pre_ping=True, pool_recycle=1800)`；`async_session_factory = async_sessionmaker(engine, expire_on_commit=False)`；`async def get_db()` 产出 session。
- `app/api/config.py`：`router = APIRouter()`；`GET /config` 依赖 `get_settings`，返回 `{"provider": settings.effective_provider, "models": [{"id": "flash", "label": "flash"}, {"id": "v4_pro", "label": "v4 Pro"}]}`。
- `app/api/router.py`：`api_router = APIRouter(prefix="/api")`，`api_router.include_router(config.router)`。
- `app/main.py`：`app = FastAPI(title="DeepSeek Chat API")`；加 `CORSMiddleware`（`allow_origins=settings.cors_origins_list`、`allow_credentials=True`、`allow_methods=["*"]`、`allow_headers=["*"]`）；`app.include_router(api_router)`。

- [ ] **Step 5: 运行测试确认通过**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_config.py -v`
Expected: 4 passed

- [ ] **Step 6: 提交、合并回 dev**

```bash
git add backend
git commit -m "feat(backend): scaffold FastAPI app with settings, db session and /api/config"
git switch dev && git merge --no-ff feature/backend-scaffold && git push origin dev && git branch -d feature/backend-scaffold
```

---

### Task 3: 数据模型与 Alembic 初始迁移

**Files:**
- Create: `backend/app/models/__init__.py`, `backend/app/models/user.py`, `backend/app/models/conversation.py`, `backend/app/models/message.py`, `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako`, `backend/alembic/versions/0001_initial.py`, `backend/tests/test_models.py`

**Interfaces:**
- Consumes: `Base`、`async_session_factory`
- Produces: ORM 模型 `User`、`Conversation`、`Message`（`app.models` 导出三者）；表 `users`、`conversations`、`messages`。`Conversation.title` 默认 `"新对话"`；`Conversation.messages` 关系 `cascade="all, delete-orphan"`、`order_by=Message.id`；`User.conversations` 同理。`Message.search_results` 为 `JSON` 可空。

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/backend-models
```

- [ ] **Step 2: 写失败测试 `backend/tests/test_models.py`**

```python
from sqlalchemy import func, select

from app.db.session import async_session_factory
from app.models import Conversation, Message, User


async def test_conversation_default_title_and_cascade_delete():
    async with async_session_factory() as db:
        u = User(username="u1", password_hash="x")
        db.add(u)
        await db.flush()
        c = Conversation(user_id=u.id)
        db.add(c)
        await db.flush()
        assert c.title == "新对话"
        db.add(Message(conversation_id=c.id, role="user", content="hi", model="flash", deep_think=False, web_search=False))
        await db.commit()

        await db.delete(c)
        await db.commit()

        assert (await db.execute(select(func.count()).select_from(Conversation))).scalar_one() == 0
        assert (await db.execute(select(func.count()).select_from(Message))).scalar_one() == 0


async def test_message_fields_persist():
    async with async_session_factory() as db:
        u = User(username="u2", password_hash="x")
        db.add(u)
        await db.flush()
        c = Conversation(user_id=u.id, title="我的会话")
        db.add(c)
        await db.flush()
        m = Message(
            conversation_id=c.id, role="assistant", content="答", reasoning_content="想",
            model="v4_pro", deep_think=True, web_search=True,
            search_results={"query": "q", "source": "mock", "results": []},
        )
        db.add(m)
        await db.commit()
        loaded = await db.get(Message, m.id)
        assert loaded.reasoning_content == "想"
        assert loaded.search_results["source"] == "mock"
        assert loaded.deep_think is True
```

- [ ] **Step 3: 运行确认失败**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_models.py -v`
Expected: FAIL（`cannot import name 'Conversation'`）

- [ ] **Step 4: 实现模型与 Alembic**

- `user.py`：`class User(Base)`，`__tablename__ = "users"`；`id: Mapped[int] = mapped_column(Integer, primary_key=True)`；`username: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)`；`password_hash: Mapped[str] = mapped_column(String(255), nullable=False)`；`created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())`；`conversations` 关系 + `cascade="all, delete-orphan"`。
- `conversation.py`：`__tablename__ = "conversations"`；`id`、`user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)`、`title: Mapped[str] = mapped_column(String(100), nullable=False, default="新对话")`、`created_at`、`updated_at`（`server_default=func.now(), onupdate=func.now()`）；关系 `user`、`messages`。
- `message.py`：`__tablename__ = "messages"`；`id`、`conversation_id`（FK `conversations.id` ondelete CASCADE, index）、`role: Mapped[str] = mapped_column(String(16))`、`content: Mapped[str] = mapped_column(Text, default="")`、`reasoning_content: Mapped[str | None] = mapped_column(Text, nullable=True)`、`model: Mapped[str] = mapped_column(String(16))`、`deep_think: Mapped[bool] = mapped_column(Boolean, default=False)`、`web_search: Mapped[bool] = mapped_column(Boolean, default=False)`、`search_results: Mapped[dict | None] = mapped_column(JSON, nullable=True)`、`created_at`；关系 `conversation`。
- `models/__init__.py`：导出 `User, Conversation, Message`（保证 `Base.metadata` 注册全部表）。
- Alembic：`alembic.ini` 的 `script_location = alembic`、`sqlalchemy.url` 留空；`alembic/env.py` 用 `get_settings().DATABASE_URL` 覆盖 `sqlalchemy.url`，`target_metadata = Base.metadata`，采用 async 模板（`async_engine_from_config` + `connection.run_sync(do_run_migrations)`）。`versions/0001_initial.py` 手写 `op.create_table` 建三张表（列与模型一致，`search_results` 用 `sa.JSON()`，`created_at`/`updated_at` 用 `server_default=sa.text("CURRENT_TIMESTAMP")`，为 `username`、`conversations.user_id`、`messages.conversation_id` 建索引，外键 `ondelete="CASCADE"`）及 `downgrade` 逆序删表。

- [ ] **Step 5: 运行测试并验证迁移**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_models.py -v`
Expected: 2 passed
Run: `cd backend && DATABASE_URL=sqlite+aiosqlite:///./_mig_check.db .venv/Scripts/python -m alembic upgrade head && rm -f _mig_check.db`
Expected: 退出码 0（输出 `Running upgrade -> 0001`）

- [ ] **Step 6: 提交、合并回 dev**

```bash
git add backend
git commit -m "feat(backend): add user/conversation/message models and initial alembic migration"
git switch dev && git merge --no-ff feature/backend-models && git push origin dev && git branch -d feature/backend-models
```

---

### Task 4: 用户注册、登录与 JWT 认证

**Files:**
- Create: `backend/app/core/security.py`, `backend/app/core/deps.py`, `backend/app/schemas/__init__.py`, `backend/app/schemas/auth.py`, `backend/app/api/auth.py`, `backend/tests/test_auth.py`
- Modify: `backend/app/api/router.py`（挂载 auth 路由）

**Interfaces:**
- Consumes: `User`、`get_db`、`get_settings`
- Produces: `hash_password(password) -> str`、`verify_password(password, password_hash) -> bool`、`create_access_token(user_id: int, expires_minutes: int) -> str`、`decode_access_token(token: str) -> int`（失败抛 `jwt.InvalidTokenError`）、`get_current_user` 依赖返回 `User`、Pydantic 模型 `RegisterRequest`、`LoginRequest`、`UserOut`、`TokenResponse`；接口 `POST /api/auth/register`(201)、`POST /api/auth/login`(200)、`GET /api/auth/me`(200)。

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/backend-auth
```

- [ ] **Step 2: 写失败测试 `backend/tests/test_auth.py`**

```python
from app.core.security import create_access_token
from tests.conftest import auth, register_and_login


async def test_register_returns_token_and_user(client):
    data = await register_and_login(client)
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "alice"
    me = await client.get("/api/auth/me", headers=auth(data["access_token"]))
    assert me.status_code == 200
    assert me.json()["username"] == "alice"


async def test_duplicate_username_409(client):
    await register_and_login(client)
    resp = await client.post("/api/auth/register", json={"username": "alice", "password": "secret123"})
    assert resp.status_code == 409


async def test_short_password_422(client):
    resp = await client.post("/api/auth/register", json={"username": "bob", "password": "123"})
    assert resp.status_code == 422


async def test_login_success_and_wrong_password(client):
    await register_and_login(client)
    ok = await client.post("/api/auth/login", json={"username": "alice", "password": "secret123"})
    assert ok.status_code == 200 and ok.json()["access_token"]
    bad = await client.post("/api/auth/login", json={"username": "alice", "password": "wrongpass"})
    assert bad.status_code == 401


async def test_me_requires_valid_token(client):
    assert (await client.get("/api/auth/me")).status_code == 401
    assert (await client.get("/api/auth/me", headers=auth("not-a-jwt"))).status_code == 401
    expired = create_access_token(1, -1)
    assert (await client.get("/api/auth/me", headers=auth(expired))).status_code == 401
```

- [ ] **Step 3: 运行确认失败**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_auth.py -v`
Expected: FAIL（`ModuleNotFoundError: app.core.security`）

- [ ] **Step 4: 实现**

- `security.py`：bcrypt `hashpw/checkpw`（`hash_password` 返回 str；`verify_password` 捕获 `ValueError` 返回 False）；PyJWT `jwt.encode({"sub": str(user_id), "exp": now + minutes}, secret, algorithm="HS256")`；`decode_access_token` 用 `jwt.decode(..., algorithms=["HS256"])` 并校验 `sub` 可转 int，否则抛 `jwt.InvalidTokenError`。配置用 `get_settings()` 取 `JWT_SECRET` / `JWT_EXPIRE_MINUTES`（可作模块级 `security.py` 函数内调用）。
- `schemas/auth.py`：`RegisterRequest(username: str = Field(min_length=3, max_length=32), password: str = Field(min_length=6, max_length=72))`；`LoginRequest(username: str, password: str)`；`UserOut(id: int, username: str)`（`from_attributes=True`）；`TokenResponse(access_token: str, token_type: str = "bearer", user: UserOut)`。
- `deps.py`：`bearer_scheme = HTTPBearer(auto_error=False)`；`async def get_current_user(credentials = Depends(bearer_scheme), db = Depends(get_db)) -> User`：无凭证 / 解码失败 / 用户不存在 → `HTTPException(401, "未认证", headers={"WWW-Authenticate": "Bearer"})`。
- `api/auth.py`：`router = APIRouter(prefix="/auth", tags=["auth"])`；`POST /register` 先查同名用户（409 "用户名已被注册"），否则建用户并返回 `TokenResponse`（status 201）；`POST /login` 校验失败统一 401 "用户名或密码错误"；`GET /me` 返回 `UserOut`。
- `api/router.py`：`api_router.include_router(auth.router)`。

- [ ] **Step 5: 运行测试确认通过**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_auth.py -v`
Expected: 5 passed

- [ ] **Step 6: 提交、合并回 dev**

```bash
git add backend
git commit -m "feat(backend): add JWT auth with register/login/me endpoints"
git switch dev && git merge --no-ff feature/backend-auth && git push origin dev && git branch -d feature/backend-auth
```

---

### Task 5: 会话管理 API 与会话服务

**Files:**
- Create: `backend/app/services/__init__.py`, `backend/app/services/conversation_service.py`, `backend/app/schemas/conversation.py`, `backend/app/api/conversations.py`, `backend/tests/test_conversations.py`
- Modify: `backend/app/api/router.py`

**Interfaces:**
- Consumes: `User`、`get_db`、`get_current_user`、`Conversation`、`Message`
- Produces: `DEFAULT_TITLE = "新对话"`；`make_title(content: str) -> str`；`async def get_owned_conversation(db: AsyncSession, user_id: int, conversation_id: int) -> Conversation`（不存在或非本人 → HTTPException 404 "会话不存在"）；schemas `ConversationCreate(title: str | None = Field(default=None, min_length=1, max_length=100))`、`ConversationRename(title: str = Field(min_length=1, max_length=100))`、`ConversationOut`、`MessageOut`（`from_attributes=True`，`search_results: dict | None`）；接口 `GET/POST /api/conversations`、`PATCH/DELETE /api/conversations/{id}`、`GET /api/conversations/{id}/messages`。

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/backend-conversations
```

- [ ] **Step 2: 写失败测试 `backend/tests/test_conversations.py`**

```python
from app.db.session import async_session_factory
from app.models import Message
from app.services.conversation_service import make_title
from tests.conftest import auth, register_and_login


def test_make_title_truncates_to_20_chars():
    raw = "第一行\n第二行\n第三行很长很长很长很长很长很长"
    assert make_title(raw) == "第一行 第二行 第三行很长很长很长很长很"
    assert make_title("   \n ") == "新对话"


async def test_conversation_crud_and_ownership(client):
    alice = await register_and_login(client, "alice")
    bob = await register_and_login(client, "bob")
    ha, hb = auth(alice["access_token"]), auth(bob["access_token"])

    created = await client.post("/api/conversations", json={}, headers=ha)
    assert created.status_code == 201
    cid = created.json()["id"]
    assert created.json()["title"] == "新对话"

    lst = await client.get("/api/conversations", headers=ha)
    assert [c["id"] for c in lst.json()] == [cid]

    renamed = await client.patch(f"/api/conversations/{cid}", json={"title": "新标题"}, headers=ha)
    assert renamed.status_code == 200 and renamed.json()["title"] == "新标题"
    assert (await client.patch(f"/api/conversations/{cid}", json={"title": ""}, headers=ha)).status_code == 422

    # bob 不能访问/修改/删除 alice 的会话
    assert (await client.patch(f"/api/conversations/{cid}", json={"title": "x"}, headers=hb)).status_code == 404
    assert (await client.delete(f"/api/conversations/{cid}", headers=hb)).status_code == 404
    assert (await client.get(f"/api/conversations/{cid}/messages", headers=hb)).status_code == 404
    assert (await client.get("/api/conversations", headers=hb)).json() == []

    # 未登录
    assert (await client.get("/api/conversations")).status_code == 401

    deleted = await client.delete(f"/api/conversations/{cid}", headers=ha)
    assert deleted.status_code == 204
    assert (await client.get("/api/conversations", headers=ha)).json() == []


async def test_list_messages_ordered_and_deleted_with_conversation(client):
    alice = await register_and_login(client)
    h = auth(alice["access_token"])
    cid = (await client.post("/api/conversations", json={"title": "t"}, headers=h)).json()["id"]
    async with async_session_factory() as db:
        db.add(Message(conversation_id=cid, role="user", content="q1", model="flash", deep_think=False, web_search=False))
        db.add(Message(conversation_id=cid, role="assistant", content="a1", model="flash", deep_think=False, web_search=False))
        await db.commit()
    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert [m["content"] for m in msgs] == ["q1", "a1"]
    assert (await client.delete(f"/api/conversations/{cid}", headers=h)).status_code == 204
```

- [ ] **Step 3: 运行确认失败**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_conversations.py -v`
Expected: FAIL（`ModuleNotFoundError: app.services`）

- [ ] **Step 4: 实现**

- `conversation_service.py`：`DEFAULT_TITLE = "新对话"`；`make_title(content)`：`text = " ".join(content.split())`，空则 `DEFAULT_TITLE`，否则 `text[:20]`；`get_owned_conversation(db, user_id, conversation_id)`：`await db.get(Conversation, ...)`，`None` 或 `user_id` 不符 → `HTTPException(404, "会话不存在")`。
- `schemas/conversation.py` 如 Interfaces；`MessageOut` 字段：`id, role, content, reasoning_content, model, deep_think, web_search, search_results, created_at`。
- `api/conversations.py`：`router = APIRouter(prefix="/conversations", tags=["conversations"])`，每个端点都 `Depends(get_current_user)`。列表按 `updated_at.desc(), id.desc()` 过滤 `user_id == current_user.id`；创建标题取 `payload.title or DEFAULT_TITLE`；重命名与删除经 `get_owned_conversation`；删除用 `await db.delete(conv)`（依赖 ORM 级联）并 `commit` 返回 204；消息列表按 `Message.id.asc()`。
- `api/router.py`：`api_router.include_router(conversations.router)`。

- [ ] **Step 5: 运行测试确认通过**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_conversations.py -v`
Expected: 3 passed

- [ ] **Step 6: 提交、合并回 dev**

```bash
git add backend
git commit -m "feat(backend): add conversation CRUD, message listing and ownership checks"
git switch dev && git merge --no-ff feature/backend-conversations && git push origin dev && git branch -d feature/backend-conversations
```

---

### Task 6: ChatProvider 抽象、MockProvider、DeepSeekProvider 与工厂

**Files:**
- Create: `backend/app/schemas/chat.py`, `backend/app/providers/__init__.py`, `backend/app/providers/base.py`, `backend/app/providers/mock.py`, `backend/app/providers/deepseek.py`, `backend/app/providers/factory.py`, `backend/tests/test_providers.py`

**Interfaces:**
- Consumes: `Settings`
- Produces:
  - `schemas/chat.py`：`@dataclass class SearchResult: title: str; url: str; snippet: str`；`class ChatRequest(BaseModel): conversation_id: int | None = None; content: str = Field(min_length=1); model: Literal["flash", "v4_pro"] = "flash"; deep_think: bool = False; web_search: bool = False`
  - `providers/base.py`：`@dataclass class StreamEvent: type: Literal["reasoning", "content"]; delta: str`；`class UpstreamError(Exception)`；`def reasoning_enabled(model: str, deep_think: bool) -> bool`（`deep_think or model == "v4_pro"`）；`class ChatProvider(Protocol)`，属性 `name: str`，方法 `def stream(self, messages: list[dict[str, str]], model: str, deep_think: bool, web_search: bool, search_results: list[SearchResult] | None = None) -> AsyncIterator[StreamEvent]`
  - `MockProvider(chunk_delay: float = 0.02)`（`name = "mock"`）
  - `DeepSeekProvider(api_key: str, base_url: str = "https://api.deepseek.com", model_flash: str = "deepseek-chat", model_v4_pro: str = "deepseek-reasoner", client: httpx.AsyncClient | None = None)`（`name = "deepseek"`），方法 `resolve_model(model: str, deep_think: bool) -> str`
  - `create_chat_provider(settings: Settings) -> ChatProvider`；`get_chat_provider(settings: Settings = Depends(get_settings)) -> ChatProvider`

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/backend-providers
```

- [ ] **Step 2: 写失败测试 `backend/tests/test_providers.py`**

```python
import json

import httpx
import pytest

from app.core.config import Settings
from app.providers.base import StreamEvent, UpstreamError, reasoning_enabled
from app.providers.deepseek import DeepSeekProvider
from app.providers.factory import create_chat_provider
from app.providers.mock import MockProvider


async def collect(gen):
    return [ev async for ev in gen]


def test_reasoning_enabled_rules():
    assert reasoning_enabled("flash", False) is False
    assert reasoning_enabled("flash", True) is True
    assert reasoning_enabled("v4_pro", False) is True


def test_resolve_model_mapping():
    p = DeepSeekProvider(api_key="sk-test", model_flash="F", model_v4_pro="P")
    assert p.resolve_model("flash", False) == "F"
    assert p.resolve_model("flash", True) == "P"
    assert p.resolve_model("v4_pro", False) == "P"


def _sse_transport(captured: dict, status: int = 200):
    body = (
        'data: {"choices":[{"delta":{"reasoning_content":"想"}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"你好"}}]}\n\n'
        "data: [DONE]\n\n"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        captured["json"] = json.loads(request.content)
        if status != 200:
            return httpx.Response(status, json={"error": {"message": "bad key"}})
        return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})

    return httpx.MockTransport(handler)


async def test_deepseek_stream_parses_events_and_sends_model():
    captured = {}
    client = httpx.AsyncClient(transport=_sse_transport(captured))
    p = DeepSeekProvider(api_key="sk-test", base_url="https://api.deepseek.com", client=client)
    events = await collect(p.stream([{"role": "user", "content": "hi"}], "flash", False, False))
    await client.aclose()
    assert events == [StreamEvent("reasoning", "想"), StreamEvent("content", "你好")]
    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    assert captured["auth"] == "Bearer sk-test"
    assert captured["json"]["model"] == "deepseek-chat"
    assert captured["json"]["stream"] is True


async def test_deepseek_v4_pro_or_deep_think_uses_reasoner_model():
    for model, deep_think in [("v4_pro", False), ("flash", True)]:
        captured = {}
        client = httpx.AsyncClient(transport=_sse_transport(captured))
        p = DeepSeekProvider(api_key="k", client=client)
        await collect(p.stream([{"role": "user", "content": "hi"}], model, deep_think, False))
        await client.aclose()
        assert captured["json"]["model"] == "deepseek-reasoner"


async def test_deepseek_non_200_raises_upstream_error():
    client = httpx.AsyncClient(transport=_sse_transport({}, status=401))
    p = DeepSeekProvider(api_key="k", client=client)
    with pytest.raises(UpstreamError):
        await collect(p.stream([{"role": "user", "content": "hi"}], "flash", False, False))
    await client.aclose()


async def test_mock_stream_reasoning_and_markdown():
    events = await collect(MockProvider(chunk_delay=0).stream([{"role": "user", "content": "hi"}], "flash", False, False))
    assert all(ev.type == "content" for ev in events)
    text = "".join(ev.delta for ev in events)
    assert "##" in text and "```" in text and "|" in text

    events = await collect(MockProvider(chunk_delay=0).stream([{"role": "user", "content": "hi"}], "v4_pro", False, False))
    types = [ev.type for ev in events]
    assert "reasoning" in types and "content" in types
    assert max(i for i, t in enumerate(types) if t == "reasoning") < types.index("content")


def test_factory_selects_provider():
    assert isinstance(create_chat_provider(Settings(_env_file=None, LLM_PROVIDER="mock")), MockProvider)
    auto_no_key = Settings(_env_file=None, LLM_PROVIDER="auto", DEEPSEEK_API_KEY="")
    assert isinstance(create_chat_provider(auto_no_key), MockProvider)
    auto_with_key = Settings(_env_file=None, LLM_PROVIDER="auto", DEEPSEEK_API_KEY="sk-test")
    assert isinstance(create_chat_provider(auto_with_key), DeepSeekProvider)
```

- [ ] **Step 3: 运行确认失败**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_providers.py -v`
Expected: FAIL（`ModuleNotFoundError: app.providers`）

- [ ] **Step 4: 实现**

- `mock.py`：模块常量 `REASONING_CHUNKS: list[str]`（约 6–8 段中文思考过程）与 `ANSWER_MARKDOWN: str`（含 `##` 标题、无序列表、表格、` ```python ` 代码块）；`stream` 为 async generator：若 `reasoning_enabled(model, deep_think)` 先逐段 `yield StreamEvent("reasoning", chunk)`，每段 `await asyncio.sleep(self.chunk_delay)`；再把回答按段落/行切成若干 chunk `yield StreamEvent("content", chunk)`；若传入 `search_results` 非空，在回答前加一段引用来源的 Markdown 列表（`[title](url)`）。
- `deepseek.py`：`resolve_model` = `self.model_v4_pro if reasoning_enabled(model, deep_think) else self.model_flash`；`stream`：若无外部 client 自建 `httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0))` 并在结束时关闭；`async with client.stream("POST", f"{base_url.rstrip('/')}/chat/completions", headers={"Authorization": f"Bearer {api_key}"}, json={"model": resolved, "messages": messages, "stream": True}) as resp`；非 200 抛 `UpstreamError(f"DeepSeek API {resp.status_code}: {body[:200]}")`；`httpx.TimeoutException` / `httpx.HTTPError` 包装成 `UpstreamError`；逐行解析 `aiter_lines()`：`data:` 开头、跳过 `[DONE]`、`json.loads` 后取 `choices[0].delta`，`reasoning_content` 非空 yield reasoning，`content` 非空 yield content。
- `factory.py`：`create_chat_provider` 按 `settings.effective_provider` 构造；`get_chat_provider` 为 FastAPI 依赖（`Depends(get_settings)`）。
- `base.py` 如 Interfaces。

- [ ] **Step 5: 运行测试确认通过**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_providers.py -v`
Expected: 7 passed

- [ ] **Step 6: 提交、合并回 dev**

```bash
git add backend
git commit -m "feat(backend): add ChatProvider abstraction with mock and DeepSeek providers"
git switch dev && git merge --no-ff feature/backend-providers && git push origin dev && git branch -d feature/backend-providers
```

---

### Task 7: 联网搜索模块 SearchProvider

**Files:**
- Create: `backend/app/search/__init__.py`, `backend/app/search/base.py`, `backend/app/search/duckduckgo.py`, `backend/app/search/mock.py`, `backend/app/search/service.py`, `backend/tests/test_search.py`

**Interfaces:**
- Consumes: `SearchResult`（`app.schemas.chat`）、`Settings`
- Produces: `SearchError(Exception)`；`class SearchProvider(Protocol): async def search(self, query: str, max_results: int) -> list[SearchResult]`；`DuckDuckGoSearchProvider(timeout: float = 5.0)`；`MockSearchProvider`；`async def perform_search(query: str, settings: Settings) -> tuple[list[SearchResult], str]`（返回 `(results, source)`，`source ∈ {"duckduckgo", "mock"}`，`query` 取前 100 字符）。

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/backend-search
```

- [ ] **Step 2: 写失败测试 `backend/tests/test_search.py`**

```python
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


async def perform_search_helper(settings, fake):
    from app.search import service as svc
    orig = svc.DuckDuckGoSearchProvider
    svc.DuckDuckGoSearchProvider = lambda: fake
    try:
        return await svc.perform_search("查询", settings)
    finally:
        svc.DuckDuckGoSearchProvider = orig


async def test_mock_search_provider_direct():
    r = await MockSearchProvider().search("Python", 2)
    assert len(r) == 2 and "Python" in r[0].title
```

- [ ] **Step 3: 运行确认失败**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_search.py -v`
Expected: FAIL（`ModuleNotFoundError: app.search`）

- [ ] **Step 4: 实现**

- `base.py`：`SearchError`；`SearchProvider` Protocol。
- `duckduckgo.py`：模块顶层 `from ddgs import DDGS`；`search` 用 `await asyncio.to_thread(self._search_sync, query, max_results)`；`_search_sync` 调 `DDGS(timeout=self.timeout).text(query, max_results=max_results)`，逐条映射 `SearchResult(title=r.get("title") or "", url=r.get("href") or r.get("url") or "", snippet=r.get("body") or "")`，任何异常包装为 `SearchError`。
- `mock.py`：`MockSearchProvider.search` 返回 3 条：`SearchResult(f"{query} - 模拟搜索结果 {i}", f"https://example.com/search/{i}", f"关于“{query}”的模拟摘要 {i}")`（i = 1..3，按 `max_results` 截断）。
- `service.py`：`perform_search(query, settings)`：`q = (query or "").strip()[:100] or "查询"`；若 `settings.SEARCH_PROVIDER == "mock"` 直接返回 `(await MockSearchProvider().search(q, n), "mock")`；否则（auto / duckduckgo）`try: results = await DuckDuckGoSearchProvider().search(q, n)`，捕获 `Exception` 或 `not results` → 回退 mock（source `"mock"`），成功返回 `(results, "duckduckgo")`。`n = settings.SEARCH_MAX_RESULTS`。

- [ ] **Step 5: 运行测试确认通过**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_search.py -v`
Expected: 5 passed

- [ ] **Step 6: 提交、合并回 dev**

```bash
git add backend
git commit -m "feat(backend): add pluggable search provider with DuckDuckGo and mock fallback"
git switch dev && git merge --no-ff feature/backend-search && git push origin dev && git branch -d feature/backend-search
```

---

### Task 8: 聊天流式接口 `/api/chat/stream`

**Files:**
- Create: `backend/app/services/chat_service.py`, `backend/app/api/chat.py`, `backend/tests/test_chat_stream.py`
- Modify: `backend/app/api/router.py`

**Interfaces:**
- Consumes: `ChatRequest`、`SearchResult`、`reasoning_enabled`、`ChatProvider`、`UpstreamError`、`get_chat_provider`、`perform_search`、`get_owned_conversation`、`make_title`、`DEFAULT_TITLE`、`Conversation`、`Message`、`async_session_factory`、`get_settings`
- Produces（`chat_service.py`）：
  - `format_sse(event: str, data: dict) -> str` → `f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"`
  - `build_llm_messages(history: list[Message]) -> list[dict[str, str]]`（只保留 content 非空的消息，`role`/`content`）
  - `inject_search_context(messages: list[dict[str, str]], results: list[SearchResult]) -> list[dict[str, str]]`（在头部插入一条 `system` 消息，列出 `[i] title - url\nsnippet`，要求参考来源作答）
  - `async def save_assistant_message(*, conversation_id: int, content: str, reasoning_content: str | None, model: str, deep_think: bool, web_search: bool, search_results: dict | None) -> int`（新建 `async_session_factory()` 会话：插入 assistant `Message`，更新 `Conversation.updated_at` 为当前 UTC 时间，commit，返回消息 id）
  - `async def stream_chat(*, conversation_id: int, title: str, user_message_id: int, history: list[Message], payload: ChatRequest, provider: ChatProvider, settings: Settings) -> AsyncIterator[str]`
  - 接口：`POST /api/chat/stream` → `StreamingResponse(..., media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})`

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/backend-chat-stream
```

- [ ] **Step 2: 写失败测试 `backend/tests/test_chat_stream.py`**

```python
import json

from app.api.chat import get_chat_provider
from app.main import app
from app.providers.base import StreamEvent, UpstreamError
from app.providers.mock import MockProvider
from tests.conftest import auth, register_and_login


def parse_sse(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in text.strip().split("\n\n"):
        event, data = None, None
        for line in block.splitlines():
            if line.startswith("event: "):
                event = line[len("event: "):]
            elif line.startswith("data: "):
                data = json.loads(line[len("data: "):])
        if event:
            out.append((event, data))
    return out


def fast_mock(monkeypatch):
    monkeypatch.setattr("app.providers.factory.MockProvider", lambda: MockProvider(chunk_delay=0))


async def test_stream_mock_flow_creates_conversation(client, monkeypatch):
    fast_mock(monkeypatch)
    data = await register_and_login(client)
    h = auth(data["access_token"])
    resp = await client.post(
        "/api/chat/stream",
        json={"content": "你好世界", "model": "flash", "deep_think": False, "web_search": False},
        headers=h,
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(resp.text)
    names = [n for n, _ in events]
    assert names[0] == "meta" and names[-1] == "done"
    meta = events[0][1]
    assert meta["provider"] == "mock" and meta["title"] == "你好世界" and meta["model"] == "flash"
    assert "reasoning" not in names
    streamed = "".join(d["delta"] for n, d in events if n == "content")
    assert streamed and events[-1][1]["message_id"]

    convs = (await client.get("/api/conversations", headers=h)).json()
    assert convs[0]["id"] == meta["conversation_id"] and convs[0]["title"] == "你好世界"
    msgs = (await client.get(f"/api/conversations/{meta['conversation_id']}/messages", headers=h)).json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert msgs[0]["content"] == "你好世界"
    assert msgs[1]["content"] == streamed and msgs[1]["reasoning_content"] is None


async def test_v4_pro_emits_reasoning_even_with_switch_off(client, monkeypatch):
    fast_mock(monkeypatch)
    h = auth((await register_and_login(client))["access_token"])
    resp = await client.post("/api/chat/stream", json={"content": "hi", "model": "v4_pro", "deep_think": False}, headers=h)
    events = parse_sse(resp.text)
    names = [n for n, _ in events]
    assert "reasoning" in names and names.index("reasoning") < names.index("content")
    cid = events[0][1]["conversation_id"]
    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert msgs[1]["reasoning_content"] and msgs[1]["deep_think"] is True


async def test_web_search_emits_search_event_and_persists_results(client, monkeypatch):
    fast_mock(monkeypatch)
    h = auth((await register_and_login(client))["access_token"])
    resp = await client.post("/api/chat/stream", json={"content": "今天新闻", "model": "flash", "web_search": True}, headers=h)
    events = parse_sse(resp.text)
    search = [d for n, d in events if n == "search"]
    assert len(search) == 1 and search[0]["source"] == "mock" and len(search[0]["results"]) == 3
    cid = events[0][1]["conversation_id"]
    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert msgs[1]["search_results"]["source"] == "mock"


async def test_renamed_conversation_title_kept(client, monkeypatch):
    fast_mock(monkeypatch)
    h = auth((await register_and_login(client))["access_token"])
    cid = (await client.post("/api/conversations", json={"title": "固定标题"}, headers=h)).json()["id"]
    resp = await client.post("/api/chat/stream", json={"conversation_id": cid, "content": "新消息", "model": "flash"}, headers=h)
    meta = parse_sse(resp.text)[0][1]
    assert meta["title"] == "固定标题"


async def test_other_users_conversation_404_and_empty_content_422(client, monkeypatch):
    fast_mock(monkeypatch)
    ha = auth((await register_and_login(client, "alice"))["access_token"])
    hb = auth((await register_and_login(client, "bob"))["access_token"])
    cid = (await client.post("/api/conversations", json={}, headers=ha)).json()["id"]
    r = await client.post("/api/chat/stream", json={"conversation_id": cid, "content": "x", "model": "flash"}, headers=hb)
    assert r.status_code == 404
    r = await client.post("/api/chat/stream", json={"content": "", "model": "flash"}, headers=ha)
    assert r.status_code == 422


class PartialFailProvider:
    name = "mock"

    async def stream(self, messages, model, deep_think, web_search, search_results=None):
        yield StreamEvent("content", "部分内容")
        raise UpstreamError("boom")


async def test_upstream_error_emits_error_event_and_saves_partial(client, monkeypatch):
    fast_mock(monkeypatch)
    h = auth((await register_and_login(client))["access_token"])
    app.dependency_overrides[get_chat_provider] = lambda: PartialFailProvider()
    try:
        resp = await client.post("/api/chat/stream", json={"content": "hi", "model": "flash"}, headers=h)
    finally:
        app.dependency_overrides.pop(get_chat_provider, None)
    events = parse_sse(resp.text)
    names = [n for n, _ in events]
    assert "content" in names and names[-1] == "error"
    assert events[-1][1]["code"] == "upstream_error"
    cid = events[0][1]["conversation_id"]
    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert len(msgs) == 2 and msgs[1]["content"] == "部分内容"


async def test_stopping_generator_mid_stream_saves_partial(client, monkeypatch):
    fast_mock(monkeypatch)
    from app.schemas.chat import ChatRequest
    from app.services.chat_service import stream_chat
    from app.core.config import get_settings

    data = await register_and_login(client)
    h = auth(data["access_token"])
    cid = (await client.post("/api/conversations", json={}, headers=h)).json()["id"]
    # 先用接口写入一条 user 消息不可行（会完整流完），直接从服务层调用验证关闭语义
    from app.models import Message
    from app.db.session import async_session_factory
    from sqlalchemy import select

    async with async_session_factory() as db:
        um = Message(conversation_id=cid, role="user", content="hi", model="flash", deep_think=False, web_search=False)
        db.add(um)
        await db.commit()
        await db.refresh(um)
        um_id = um.id

    gen = stream_chat(
        conversation_id=cid, title="新对话", user_message_id=um_id, history=[],
        payload=ChatRequest(content="hi", model="flash"),
        provider=MockProvider(chunk_delay=0), settings=get_settings(),
    )
    await gen.__anext__()  # meta
    await gen.__anext__()  # 一条 content
    await gen.aclose()

    async with async_session_factory() as db:
        assistant = (await db.execute(select(Message).where(Message.role == "assistant"))).scalars().all()
    assert len(assistant) == 1 and assistant[0].content != ""
```

- [ ] **Step 3: 运行确认失败**

Run: `cd backend && .venv/Scripts/python -m pytest tests/test_chat_stream.py -v`
Expected: FAIL（`ModuleNotFoundError: app.services.chat_service`）

- [ ] **Step 4: 实现 `chat_service.py`**

`stream_chat` 逻辑（要点，实现者补全细节）：

1. `content_parts: list[str]`、`reasoning_parts: list[str]`、`search_payload: dict | None = None`。
2. `try:` 内：
   - `yield format_sse("meta", {"conversation_id": conversation_id, "user_message_id": user_message_id, "title": title, "model": payload.model, "provider": provider.name})`
   - `messages = build_llm_messages(history) + [{"role": "user", "content": payload.content}]`
   - 若 `payload.web_search`：`results, source = await perform_search(payload.content, settings)`；`search_payload = {"query": payload.content.strip()[:100], "results": [asdict(r) for r in results], "source": source}`；`yield format_sse("search", search_payload)`；`messages = inject_search_context(messages, results)`。
   - `effective_deep_think = reasoning_enabled(payload.model, payload.deep_think)`
   - `async for ev in provider.stream(messages, payload.model, effective_deep_think, payload.web_search, results if payload.web_search else None)`：reasoning 追加并 `yield format_sse("reasoning", {"delta": ev.delta})`；content 追加并 `yield format_sse("content", {"delta": ev.delta})`。
   - 若 `content_parts or reasoning_parts`：`message_id = await save_assistant_message(...)`（`reasoning_content="".join(reasoning_parts) or None`、`deep_think=effective_deep_think`、`search_results=search_payload`），`yield format_sse("done", {"message_id": message_id})`；否则 `yield format_sse("done", {"message_id": None})`。
3. `except (asyncio.CancelledError, GeneratorExit):` 若有部分内容 `await asyncio.shield(save_assistant_message(...))`，然后 `raise`。
4. `except UpstreamError as exc:` 若有部分内容先 `save_assistant_message(...)`，`yield format_sse("error", {"code": "upstream_error", "message": str(exc)})`。
5. `except Exception as exc:` 同样保存部分内容，`yield format_sse("error", {"code": "internal_error", "message": "服务内部错误"})`。

`save_assistant_message` 用独立 `async_session_factory()` 会话；更新 `Conversation.updated_at = datetime.now(timezone.utc)`。

- [ ] **Step 5: 实现 `api/chat.py` 与路由**

`router = APIRouter(prefix="/chat", tags=["chat"])`；`@router.post("/stream")`，依赖 `get_current_user`、`get_db`、`get_chat_provider`、`get_settings`：

1. 若 `payload.conversation_id is not None`：`conversation = await get_owned_conversation(db, user.id, payload.conversation_id)`；否则新建 `Conversation(user_id=user.id, title=DEFAULT_TITLE)` 并 `flush`。
2. 读历史：`history = list((await db.execute(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.id))).scalars())`。
3. `title = conversation.title`；若 `not history and conversation.title == DEFAULT_TITLE`：`title = conversation.title = make_title(payload.content)`。
4. 写用户消息：`Message(conversation_id=conversation.id, role="user", content=payload.content, model=payload.model, deep_think=reasoning_enabled(payload.model, payload.deep_think), web_search=payload.web_search)`；`db.add`；`conversation.updated_at = datetime.now(timezone.utc)`；`await db.commit()`；`await db.refresh(user_msg)`。
5. 返回 `StreamingResponse(stream_chat(conversation_id=conversation.id, title=title, user_message_id=user_msg.id, history=history, payload=payload, provider=provider, settings=settings), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})`。

`api/router.py`：`api_router.include_router(chat.router)`。

- [ ] **Step 6: 运行测试确认通过（全量）**

Run: `cd backend && .venv/Scripts/python -m pytest -v`
Expected: 全部 passed（含前面任务的测试）

- [ ] **Step 7: 提交、合并回 dev**

```bash
git add backend
git commit -m "feat(backend): add SSE chat stream endpoint with search, reasoning and partial persistence"
git switch dev && git merge --no-ff feature/backend-chat-stream && git push origin dev && git branch -d feature/backend-chat-stream
```

---

### Task 9: 前端脚手架（Vite + React + TS + Tailwind + 类型与 API 客户端）

**Files:**
- Create: `frontend/`（Vite 模板）、`frontend/vite.config.ts`、`frontend/.env.example`、`frontend/src/types/index.ts`、`frontend/src/api/client.ts`、`frontend/src/index.css`（覆盖），可能调整 `frontend/src/App.tsx`、`frontend/src/main.tsx`

**Interfaces:**
- Consumes: 无（开发代理 `/api` → `http://localhost:8000`）
- Produces: `TOKEN_KEY = "ds_token"`；`apiFetch<T>(path: string, options?: RequestInit): Promise<T>`（自动带 `Authorization: Bearer`、JSON 头；`path` 以 `/` 开头相对 `VITE_API_BASE`，默认 `/api`；非 2xx 抛出 `Error(detail)`；401 时清除 token 并 `window.location.href = "/login"`）；类型 `ModelId`、`User`、`Conversation`、`SearchResult`、`SearchPayload`、`Message`、`AppConfig`。

- [ ] **Step 1: 建分支并初始化 Vite 项目**

```bash
git switch dev && git pull origin dev && git switch -c feature/frontend-scaffold
npm create vite@latest frontend -- --template react-ts
cd frontend && npm install
npm install react-router-dom zustand react-markdown remark-gfm rehype-highlight highlight.js lucide-react
npm install -D tailwindcss @tailwindcss/vite
```

- [ ] **Step 2: 配置 Vite、Tailwind、代理与类型**

`vite.config.ts`：`plugins: [react(), tailwindcss()]`；`server: { proxy: { "/api": { target: "http://localhost:8000", changeOrigin: true } } }`。
`src/index.css`：`@import "tailwindcss";` 加少量基础样式（`html, body, #root { height: 100%; }`）。
`frontend/.env.example`：`VITE_API_BASE=/api`。
`src/types/index.ts`：

```ts
export type ModelId = 'flash' | 'v4_pro'

export interface User { id: number; username: string }
export interface Conversation { id: number; title: string; created_at: string; updated_at: string }
export interface SearchResult { title: string; url: string; snippet: string }
export interface SearchPayload { query: string; results: SearchResult[]; source: 'duckduckgo' | 'mock' }
export interface Message {
  id: number | string
  role: 'user' | 'assistant'
  content: string
  reasoning_content?: string | null
  model?: string
  deep_think?: boolean
  web_search?: boolean
  search_results?: SearchPayload | null
  created_at?: string
  status?: 'streaming' | 'done' | 'error'
  error?: string
}
export interface AppConfig { provider: 'deepseek' | 'mock'; models: { id: ModelId; label: string }[] }
```

`src/api/client.ts`：

```ts
export const TOKEN_KEY = 'ds_token'
const API_BASE = import.meta.env.VITE_API_BASE || '/api'

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem(TOKEN_KEY)
  const headers = new Headers(options.headers)
  if (!headers.has('Content-Type') && options.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (res.status === 401) {
    localStorage.removeItem(TOKEN_KEY)
    if (!window.location.pathname.startsWith('/login')) window.location.href = '/login'
    throw new Error('未认证')
  }
  if (!res.ok) {
    let detail = `请求失败 (${res.status})`
    try { const data = await res.json(); if (data?.detail) detail = typeof data.detail === 'string' ? data.detail : detail } catch { /* ignore */ }
    throw new Error(detail)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}
```

- [ ] **Step 3: 验证构建**

Run: `cd frontend && npm run build`
Expected: 退出码 0（`tsc -b && vite build` 成功）

- [ ] **Step 4: 提交、合并回 dev**

```bash
git add frontend
git commit -m "feat(frontend): scaffold Vite React TS app with Tailwind, API client and types"
git switch dev && git merge --no-ff feature/frontend-scaffold && git push origin dev && git branch -d feature/frontend-scaffold
```

---

### Task 10: 前端登录注册页与路由守卫

**Files:**
- Create: `frontend/src/api/auth.ts`, `frontend/src/store/auth.ts`, `frontend/src/components/ProtectedRoute.tsx`, `frontend/src/pages/LoginPage.tsx`, `frontend/src/pages/RegisterPage.tsx`, `frontend/src/pages/ChatPage.tsx`（占位）
- Modify: `frontend/src/App.tsx`, `frontend/src/main.tsx`（引入 router）

**Interfaces:**
- Consumes: `apiFetch`、`TOKEN_KEY`、`User`
- Produces: `api/auth.ts`：`login(username, password): Promise<AuthResponse>`、`register(username, password): Promise<AuthResponse>`、`fetchMe(): Promise<User>`；`AuthResponse = { access_token: string; token_type: string; user: User }`；`useAuthStore`：`{ token: string | null, user: User | null, login, register, logout, hydrate }`（`hydrate()`：有 token 且无 user 时调 `fetchMe()` 填充 user，失败则 `logout()`）。

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/frontend-auth
```

- [ ] **Step 2: 实现认证 API、store、页面与路由**

- `api/auth.ts`：`login` → `apiFetch<AuthResponse>('/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) })`；`register` 同理 `/auth/register`；`fetchMe` → `apiFetch<User>('/auth/me')`。
- `store/auth.ts`：Zustand `create<AuthState>()`；初始 `token = localStorage.getItem(TOKEN_KEY)`、`user = null`；`login/register` 成功后 `localStorage.setItem(TOKEN_KEY, access_token)` 并 `set({ token, user })`；`logout` 清除 localStorage 并 `set({ token: null, user: null })`；`hydrate` 见 Interfaces。
- `ProtectedRoute.tsx`：`const token = useAuthStore(s => s.token)`；`useEffect(() => { void hydrate() }, [])`；无 token → `<Navigate to="/login" replace />`；有 → `<Outlet />`。
- `LoginPage` / `RegisterPage`：居中卡片表单（用户名、密码），提交调 store 动作，成功 `navigate('/')`，失败在表单上方显示红色错误文本；登录页有去注册的链接，注册页有去登录的链接；提交中禁用按钮。
- `ChatPage.tsx`（占位）：读取 `useAuthStore`，显示用户名与"退出登录"按钮，退出后 `navigate('/login')`。
- `App.tsx`：`<BrowserRouter><Routes>`：`/login`→LoginPage、`/register`→RegisterPage、`/` 包在 `<Route element={<ProtectedRoute />}>` 下 → ChatPage；未匹配 `*` → `<Navigate to="/" replace />`。
- `main.tsx`：引入 `./index.css`、`highlight.js/styles/github.css`，渲染 `<App />`（去掉默认样板样式与计数器）。

- [ ] **Step 3: 验证构建**

Run: `cd frontend && npm run build`
Expected: 退出码 0，无 TS 错误

- [ ] **Step 4: 提交、合并回 dev**

```bash
git add frontend
git commit -m "feat(frontend): add login/register pages, auth store and protected routes"
git switch dev && git merge --no-ff feature/frontend-auth && git push origin dev && git branch -d feature/frontend-auth
```

---

### Task 11: 前端聊天布局与会话管理（侧栏、列表、新建/切换/重命名/删除）

**Files:**
- Create: `frontend/src/api/conversations.ts`, `frontend/src/store/chat.ts`, `frontend/src/components/Sidebar.tsx`
- Modify: `frontend/src/pages/ChatPage.tsx`

**Interfaces:**
- Consumes: `apiFetch`、`Conversation`、`Message`、`AppConfig`
- Produces: `api/conversations.ts`：`fetchConfig(): Promise<AppConfig>`、`listConversations(): Promise<Conversation[]>`、`createConversation(title?: string)`、`renameConversation(id, title): Promise<Conversation>`、`deleteConversation(id): Promise<void>`、`listMessages(id): Promise<Message[]>`；`useChatStore` 状态与动作：
  - 状态：`conversations: Conversation[]`、`activeId: number | null`、`messages: Message[]`、`config: AppConfig | null`、`model: ModelId`（默认 `'flash'`）、`deepThink: boolean`（默认 false）、`webSearch: boolean`（默认 false）、`streaming: boolean`、`abortController: AbortController | null`
  - 动作：`init(): Promise<void>`（并发拉 config 与 conversations）、`selectConversation(id): Promise<void>`、`newConversation(): void`、`deleteConversation(id): Promise<void>`、`renameConversation(id, title): Promise<void>`、`setModel(m: ModelId)`、`setDeepThink(v: boolean)`、`setWebSearch(v: boolean)`（后三个 Task 12 会用到，本任务先实现 `setModel/setDeepThink/setWebSearch`：选 `v4_pro` 时 `deepThink` 强制 true，`setDeepThink` 在 `model === 'v4_pro'` 时忽略关闭）
  - `activeId` 与 `messages` 在切会话时的规则：`selectConversation` 拉取历史消息并替换 `messages`；`newConversation` 置 `activeId = null`、`messages = []`；`deleteConversation` 若删的是当前会话则回到空白态；任何切换/新建/删除前若 `streaming`，先中止（`abortController?.abort()`，Task 12 接入后生效）。

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/frontend-conversations
```

- [ ] **Step 2: 实现 API、store 与侧栏**

- `api/conversations.ts`：各函数调用 `apiFetch`（`/config`、`/conversations`、`/conversations/${id}`、`/conversations/${id}/messages`）；`deleteConversation` 用 `DELETE`。
- `store/chat.ts`：按 Interfaces 实现；`init` 中 `useAuthStore.getState().token` 不存在时直接返回；`renameConversation` 成功后更新列表中对应项；`deleteConversation` 成功后从列表移除。
- `Sidebar.tsx`：顶部"新建会话"按钮；会话列表（点击切换；当前项高亮）；每项右侧有重命名（铅笔图标 `Pencil`）与删除（`Trash2`）按钮：重命名切换为内联输入框（Enter/失焦提交，Esc 取消），删除用 `window.confirm('确定删除该会话吗？')` 确认；底部显示当前用户名 + "退出登录"。
- `ChatPage.tsx`：`useEffect(() => { void init() }, [])`；整体两栏布局：左侧 `Sidebar`（`w-72`），右侧主区域（顶部栏、消息区占位"开始新的对话"、输入区占位）。顶部栏若 `config?.provider === 'mock'` 显示"模拟模式"徽标。样式参考 DeepSeek 网页版：浅色、白底、侧栏浅灰、圆角。

- [ ] **Step 3: 验证构建**

Run: `cd frontend && npm run build`
Expected: 退出码 0

- [ ] **Step 4: 提交、合并回 dev**

```bash
git add frontend
git commit -m "feat(frontend): add chat store, conversation API and sidebar session management"
git switch dev && git merge --no-ff feature/frontend-conversations && git push origin dev && git branch -d feature/frontend-conversations
```

---

### Task 12: 前端流式对话、Markdown 流式渲染、深度思考/联网搜索/模型切换

**Files:**
- Create: `frontend/src/api/sse.ts`, `frontend/src/components/MessageList.tsx`, `frontend/src/components/MessageItem.tsx`, `frontend/src/components/MarkdownContent.tsx`, `frontend/src/components/ReasoningBlock.tsx`, `frontend/src/components/SearchResults.tsx`, `frontend/src/components/Composer.tsx`
- Modify: `frontend/src/store/chat.ts`, `frontend/src/pages/ChatPage.tsx`

**Interfaces:**
- Consumes: `useChatStore`、`apiFetch`、`TOKEN_KEY`、`Message`、`SearchResult`、`SearchPayload`
- Produces:
  - `api/sse.ts`：`export type SSEHandler = (event: string, data: Record<string, unknown>) => void`；`export async function postSSE(path: string, body: unknown, signal: AbortSignal, onEvent: SSEHandler): Promise<void>`（POST 到 `${API_BASE}${path}`，带 `Authorization` 和 JSON；非 2xx 读 `detail` 抛 `Error`；`res.body.getReader()` + `TextDecoder`；按空行切帧、兼容 `\r\n`；解析 `event:` 与多行 `data:` 合并后 `JSON.parse` 调 `onEvent`；AbortError 原样抛出）
  - `store/chat.ts` 新增：`sendMessage(content: string): Promise<void>`、`stopStreaming(): void`；`selectConversation/newConversation/deleteConversation` 在 `streaming` 时先 `stopStreaming()`。
  - `Composer` 绑定：模型切换 `flash`/`v4 Pro`；`深度思考` 开关（`model === 'v4_pro'` 时禁用且显示为开）；`联网搜索` 开关；发送/停止按钮。

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/frontend-chat-stream
```

- [ ] **Step 2: 实现 `api/sse.ts`**

要点：读循环 `while (true) { const { done, value } = await reader.read(); if (done) break; buffer += decoder.decode(value, { stream: true }); ... }`；用正则/`split(/\r?\n\r?\n/)` 取出完整帧、保留末尾残帧；结束时处理残留；帧内按行解析，`data:` 行去掉前缀后 `join('\n')`；`event` 缺省为 `"message"`。SSE 事件名与后端一致：`meta/search/reasoning/content/done/error`。

- [ ] **Step 3: 实现 store 的 `sendMessage` 与 `stopStreaming`**

`sendMessage(content)` 流程：
1. 若 `streaming` 或 `content.trim() === ''` 返回。
2. 本地生成 `userMsg`（`id: 'local-u-' + Date.now()`，`role: 'user'`）与 `assistantMsg`（`id: 'local-a-' + Date.now()`，`role: 'assistant', content: '', reasoning_content: '', status: 'streaming'`），追加到 `messages`；`streaming = true`；`const controller = new AbortController()` 存入 state。
3. `postSSE('/chat/stream', { conversation_id: activeId, content, model, deep_think: deepThink, web_search: webSearch }, controller.signal, (event, data) => { ... })`，处理器按事件更新：
   - `meta`：若 `activeId === null`，设 `activeId = data.conversation_id`，并把 `{ id: data.conversation_id, title: data.title, created_at: now, updated_at: now }` 插到 `conversations` 最前面；若 `config` 存在且 `data.provider` 不同则更新 `config.provider`。
   - `search`：`assistantMsg.search_results = { query, results, source }`。
   - `reasoning`：`assistantMsg.reasoning_content += delta`。
   - `content`：`assistantMsg.content += delta`。
   - `done`：`assistantMsg.status = 'done'`（并用 `data.message_id` 替换本地 id 若为数字）。
   - `error`：`assistantMsg.status = 'error'`、`assistantMsg.error = data.message as string`。
   - 每次更新都产生新的 `messages` 数组引用（不可变更新）。
4. `finally`：`streaming = false`、`abortController = null`；若助手消息既无 content 也无 reasoning 且状态为 done（空回答）则从列表移除；成功后刷新会话列表（把对应会话的 `updated_at` 更新或重新 `listConversations()`）。
5. 捕获错误：`AbortError` → 若已有内容保留并把状态置 `done`，否则移除占位消息；其他错误 → 助手消息 `status = 'error'`、`error = err.message`。

`stopStreaming()`：`get().abortController?.abort()`。

- [ ] **Step 4: 实现展示组件**

- `MarkdownContent({ content, streaming })`：`<ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]} components={{ code: CodeBlock }}>`；`CodeBlock` 用 `pre` 包裹并加右上角"复制"按钮（`navigator.clipboard.writeText`，2 秒内显示"已复制"），保留 highlight.js 注入的 className；流式时末尾可显示光标。
- `ReasoningBlock({ content, hasContent })`：`const [manual, setManual] = useState<boolean | null>(null)`；`const open = manual ?? !hasContent`；标题"深度思考"，点击切换 `manual`；内容区显示思考文本（小字、浅灰、保留换行），折叠时显示一行提示。
- `SearchResults({ data })`：标题"联网搜索来源"（`data.source === 'mock'` 时追加"（模拟）"）；每条为卡片：标题（`<a href={url} target="_blank" rel="noopener noreferrer">`）、域名/url、snippet。
- `MessageItem({ message, isLast })`：用户消息右对齐圆角气泡；助手消息左对齐：依次 `ReasoningBlock`（有 `reasoning_content` 时，`hasContent={!!message.content}`）、`SearchResults`（有 `search_results` 时）、`MarkdownContent`（content 非空时）；`status === 'error'` 时在下方显示红色错误提示"生成失败：{error}"；流式且内容为空且无 reasoning 时显示"正在思考…"。
- `MessageList`：容器滚动，`useEffect` 在 `messages` 变化时滚到底部（用底部 `ref.scrollIntoView({ behavior: 'smooth' })` 或直接设 `scrollTop`）。
- `Composer`：受控 textarea（自动增高可选）；`Enter` 无 Shift 发送并 `preventDefault`，Shift+Enter 换行；模型切换为两个按钮（`flash` / `v4 Pro`）；`深度思考` 按钮（`disabled={model === 'v4_pro'}`，点击调 `setDeepThink(!deepThink)`，显示开启态；`v4_pro` 时视觉为锁定开启）；`联网搜索` 按钮（`setWebSearch(!webSearch)`）；右侧发送按钮（`streaming` 时变为"停止"，点击 `stopStreaming()`）；流式期间禁用模型/开关切换。
- `ChatPage.tsx`：主区域 `flex flex-col`：顶部栏（模型名 + 模拟模式徽标）、`MessageList`（空态显示居中欢迎语）、`Composer`。

- [ ] **Step 5: 验证构建**

Run: `cd frontend && npm run build`
Expected: 退出码 0

- [ ] **Step 6: 提交、合并回 dev**

```bash
git add frontend
git commit -m "feat(frontend): add SSE streaming chat, markdown rendering, reasoning and search UI"
git switch dev && git merge --no-ff feature/frontend-chat-stream && git push origin dev && git branch -d feature/frontend-chat-stream
```

---

### Task 13: Docker 容器化（Dockerfile × 2 + nginx + docker-compose 三容器）

**Files:**
- Create: `backend/Dockerfile`, `backend/.dockerignore`, `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/.dockerignore`, `docker-compose.yml`

**Interfaces:**
- Consumes: 前面全部产物；后端镜像内 `alembic upgrade head` 依赖 `alembic.ini` 与 `settings.DATABASE_URL`
- Produces: `docker compose up -d --build` 后 `http://localhost:8080` 可用；`/api/*` 经 nginx 反代到 `backend:8000`；`http://localhost:8000/api/config` 直连可用。

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/docker
```

- [ ] **Step 2: 编写 Docker 相关文件**

`backend/Dockerfile`：

```dockerfile
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
```

`backend/.dockerignore`：`.env`、`.venv`、`__pycache__`、`*.pyc`、`tests`、`.pytest_cache`、`*.db`。

`frontend/Dockerfile`：

```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
```

`frontend/.dockerignore`：`node_modules`、`dist`、`.env`。

`frontend/nginx.conf`：

```nginx
server {
    listen 80;
    root /usr/share/nginx/html;
    index index.html;

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

`docker-compose.yml`：

```yaml
services:
  mysql:
    image: mysql:8
    environment:
      MYSQL_ROOT_PASSWORD: chat_root
      MYSQL_DATABASE: deepseek_chat
      MYSQL_USER: chat
      MYSQL_PASSWORD: chat
    command: --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci
    volumes:
      - mysql_data:/var/lib/mysql
    ports:
      - "3306:3306"
    healthcheck:
      test: ["CMD-SHELL", "mysqladmin ping -h localhost -u root -p$$MYSQL_ROOT_PASSWORD || exit 1"]
      interval: 5s
      timeout: 5s
      retries: 20
  backend:
    build: ./backend
    environment:
      DATABASE_URL: mysql+asyncmy://chat:chat@mysql:3306/deepseek_chat
      JWT_SECRET: ${JWT_SECRET:-dev-compose-secret}
      LLM_PROVIDER: ${LLM_PROVIDER:-auto}
      DEEPSEEK_API_KEY: ${DEEPSEEK_API_KEY:-}
      SEARCH_PROVIDER: ${SEARCH_PROVIDER:-auto}
    depends_on:
      mysql:
        condition: service_healthy
    ports:
      - "8000:8000"
  frontend:
    build: ./frontend
    depends_on:
      - backend
    ports:
      - "8080:80"
volumes:
  mysql_data:
```

- [ ] **Step 3: 构建并启动三容器**

Run: `docker compose up -d --build`
Expected: 构建成功；`docker compose ps` 三个服务均为 running/healthy

- [ ] **Step 4: 容器内端到端冒烟（经 nginx 8080 → backend → MySQL）**

```bash
curl -s http://localhost:8080/api/config
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8080/
curl -s -X POST http://localhost:8080/api/auth/register -H "Content-Type: application/json" -d '{"username":"smoke","password":"secret123"}'
```

Expected: 第一条返回 `{"provider":"mock","models":[...]}`；第二条 `200`；第三条返回含 `access_token` 的 JSON。

再用返回的 token 验证 SSE（`-N` 不缓冲）：

```bash
curl -sN -X POST http://localhost:8080/api/chat/stream -H "Content-Type: application/json" -H "Authorization: Bearer <TOKEN>" -d '{"content":"你好","model":"v4_pro","web_search":true}'
```

Expected: 依次出现 `event: meta`、`event: search`、`event: reasoning`、`event: content`、`event: done` 帧；命令在 done 后结束。

- [ ] **Step 5: 停止并提交、合并回 dev**

```bash
docker compose down
git add backend/Dockerfile backend/.dockerignore frontend/Dockerfile frontend/nginx.conf frontend/.dockerignore docker-compose.yml
git commit -m "feat(docker): add frontend/backend Dockerfiles, nginx config and compose orchestration"
git switch dev && git merge --no-ff feature/docker && git push origin dev && git branch -d feature/docker
```

---

### Task 14: README、最终验收与 dev → main PR

**Files:**
- Create: `README.md`（项目简介、架构、技术栈、本地开发步骤、Docker 部署、目录结构、gitflow 说明、环境变量表）

**Interfaces:**
- Consumes: 全部任务产物
- Produces: 远程 `main` 通过 PR 合入完整代码；`origin/dev` 为最新集成分支

- [ ] **Step 1: 建分支**

```bash
git switch dev && git pull origin dev && git switch -c feature/docs-readme
```

- [ ] **Step 2: 编写 `README.md` 并提交**

内容包含：项目名称与功能列表；架构图（文字版：浏览器 → nginx(frontend) → FastAPI(backend) → MySQL）；本地开发命令（`docker compose up -d mysql`、backend 虚拟环境 + `alembic upgrade head` + `uvicorn app.main:app --reload`、frontend `npm install && npm run dev`）；Docker 一键部署 `docker compose up -d --build` → `http://localhost:8080`；环境变量表（与设计文档 7.2 一致）；模型映射说明（`flash` → `deepseek-chat`，`v4 Pro` → `deepseek-reasoner`，`v4 Pro` 始终深度思考，无 Key 自动模拟模式）；测试命令 `cd backend && .venv/Scripts/python -m pytest -v`；gitflow 分支规范摘要。

```bash
git add README.md
git commit -m "docs: add README with setup, deployment and architecture notes"
```

- [ ] **Step 3: 全量验证**

Run: `cd backend && .venv/Scripts/python -m pytest -v`
Expected: 全部 passed
Run: `cd frontend && npm run build`
Expected: 退出码 0
Run: `docker compose up -d --build && docker compose ps`
Expected: 三容器 running/healthy；重复 Task 13 Step 4 的冒烟命令全部通过（含 `GET /api/conversations`、`PATCH` 重命名、`DELETE` 返回 204）
Run: `docker compose down`

- [ ] **Step 4: 合并回 dev 并推送**

```bash
git switch dev && git merge --no-ff feature/docs-readme && git push origin dev && git branch -d feature/docs-readme
```

- [ ] **Step 5: 创建 PR 并合并到 main**

```bash
gh pr create --base main --head dev --title "feat: DeepSeek 聊天页面（前后端 + Docker 部署）" --body "包含：登录注册、SSE 流式对话、会话管理、深度思考、联网搜索、Markdown 流式渲染、模型切换、Docker 三容器编排。"
gh pr view --json number --jq .number   # 得到 <PR号>
gh pr merge <PR号> --merge --admin      # 保留 dev 分支，不要加 --delete-branch
```

Expected: PR 状态 `MERGED`。

- [ ] **Step 6: 最终校验**

```bash
git fetch origin
git log origin/main --oneline -3
gh api repos/huangzhenfeng924/deepseek-chat/branches/main/protection --jq '{pr: .required_pull_request_reviews != null, force: .allow_force_pushes.enabled, del: .allow_deletions.enabled}'
```

Expected: `origin/main` 顶部为合并提交；保护输出 `{"pr":true,"force":false,"del":false}`；`gh pr list --state merged` 可见该 PR。
