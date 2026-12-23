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
