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
