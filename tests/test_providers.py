import asyncio
import json

import httpx
import pytest

from backend.app import config
from backend.app.config import Settings, get_settings
from backend.app.main import app


@pytest.fixture
def request_code(monkeypatch):
    def send(provider, handler, language="python", **options):
        settings = Settings.model_validate({"LLM_PROVIDER": provider, **options})
        app.dependency_overrides[get_settings] = lambda: settings
        # Every outgoing HTTP request goes through the fake transport.
        monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", handler)

        async def run():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.post("/generate", json={"task": "example", "language": language})

        return asyncio.run(run())

    yield send
    app.dependency_overrides.clear()


@pytest.mark.parametrize("provider", ["openai", "ollama"])
@pytest.mark.parametrize(("language", "code"), [("python", "print(1)"), ("javascript", "console.log(1)")])
def test_provider_wire_format(request_code, provider, language, code):
    async def handler(self, request):
        data = json.loads(request.content)
        assert data["messages"][1]["content"] == "example"
        assert "fixture-value" not in request.content.decode()
        assert request.extensions["timeout"]["read"] == 17
        assert language in data["messages"][0]["content"]
        message = {"content": code}
        if provider == "openai":
            assert str(request.url) == "https://api.openai.com/v1/chat/completions"
            assert request.headers["authorization"] == "Bearer fixture-value"
            assert data["model"] == "remote"
            return httpx.Response(200, json={"choices": [{"message": message}]})
        assert str(request.url) == "http://local.test/api/chat"
        assert "authorization" not in request.headers
        assert data["model"] == "local" and data["stream"] is False
        return httpx.Response(200, json={"message": message})

    response = request_code(
        provider, handler, language, OPENAI_API_KEY="fixture-value",
        OPENAI_MODEL="remote", OLLAMA_MODEL="local",
        OLLAMA_BASE_URL="http://local.test/", LLM_TIMEOUT_S=17,
    )
    assert response.status_code == 200
    assert response.json() == {"language": language, "code": code, "provider": provider}


def test_overall_deadline(request_code):
    async def stalled(self, request):
        await asyncio.sleep(1)
        pytest.fail("Deadline should interrupt the stalled request")

    assert request_code("ollama", stalled, LLM_TIMEOUT_S=0.05).status_code == 504


@pytest.mark.parametrize(("case", "status", "detail"), [
    ("timeout", 504, "timed out"), ("connection", 502, "Cannot reach"),
    ("bad", 502, "Invalid response"), ("empty", 502, "empty code"),
    ("http", 502, "HTTP 401"), ("null", 502, "empty code"),
])
def test_errors_are_sanitized(request_code, case, status, detail):
    async def handler(self, request):
        if case == "timeout":
            raise httpx.ReadTimeout("sensitive")
        if case == "connection":
            raise httpx.ConnectError("sensitive")
        if case == "http":
            return httpx.Response(401, text="sensitive")
        if case == "bad":
            return httpx.Response(200, text="sensitive")
        return httpx.Response(200, json={"message": {"content": None if case == "null" else "```py\n```"}})

    response = request_code("ollama", handler)
    assert response.status_code == status
    assert detail in response.json()["detail"]
    assert "sensitive" not in response.text


def test_missing_key(request_code):
    async def unexpected(self, request):
        pytest.fail("Should reject before requesting a completion")

    response = request_code("openai", unexpected)
    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.text


@pytest.mark.parametrize("values", [{"LLM_PROVIDER": "other"}, {"LLM_TIMEOUT_S": "0"}])
def test_invalid_settings(monkeypatch, values):
    monkeypatch.setattr(config, "dotenv_values", lambda *a, **kw: values)
    with pytest.raises(config.ConfigurationError):
        get_settings.__wrapped__()


def test_openrouter_backend(request_code):
    async def handler(self, request):
        assert str(request.url) == "https://openrouter.ai/api/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer mock"
        assert json.loads(request.content)["model"] == "nvidia/nemotron-3.5-lightning:free"
        message = {"content": "```python\nprint(1)\n```"}
        return httpx.Response(200, json={"choices": [{"message": message}]})

    response = request_code(
        "openai", handler, OPENAI_BACKEND="openrouter",
        OPENROUTER_API_KEY="mock", OPENAI_API_KEY="other",
    )
    assert response.status_code == 200
    assert response.json() == {"language": "python", "code": "print(1)", "provider": "openai"}


def test_openrouter_never_reuses_openai_key(request_code):
    async def unexpected(self, request):
        pytest.fail("Missing OpenRouter key must prevent outbound requests")

    response = request_code(
        "openai", unexpected, OPENAI_BACKEND="openrouter", OPENAI_API_KEY="other",
    )
    assert response.status_code == 503
    assert "OPENROUTER_API_KEY" in response.json()["detail"]
