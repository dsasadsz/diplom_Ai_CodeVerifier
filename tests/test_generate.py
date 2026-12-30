import asyncio
from unittest.mock import AsyncMock

import httpx
import pytest

from backend.app.config import ConfigurationError, Settings, get_settings
from backend.app.main import app
from backend.app.services.generation import extract_code


@pytest.fixture
def post(monkeypatch):
    # Replace the network boundary and bypass the real dotenv file.
    mock = AsyncMock(return_value="answer")
    monkeypatch.setattr("backend.app.llm.ollama.OllamaProvider.generate", mock)
    app.dependency_overrides[get_settings] = lambda: Settings()

    async def submit(data):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.post("/generate", json=data)

    yield lambda data: asyncio.run(submit(data)), mock
    app.dependency_overrides.clear()


@pytest.mark.parametrize("language", ["python", "javascript"])
def test_response(post, language):
    submit, mock = post
    code = "raise Exception()" if language == "python" else "throw Error()"
    mock.return_value = f"Here is the result:\n```{language}\n{code}\n```\n"
    response = submit({"task": "  Пример  ", "language": language})
    assert response.status_code == 200
    assert response.json() == {"language": language, "code": code, "provider": "ollama"}
    messages = mock.await_args.args[0]
    assert language in messages[0]["content"]
    assert messages[1] == {"role": "user", "content": "Пример"}


@pytest.mark.parametrize("data", [
    {}, {"task": "  ", "language": "python"}, {"task": 42, "language": "python"},
    {"task": "x", "language": "java"},
    {"task": "x", "language": "python", "extra": "sensitive"},
])
def test_validation(post, data):
    submit, mock = post
    response = submit(data)
    assert response.status_code == 422
    assert "sensitive" not in response.text
    mock.assert_not_awaited()


def test_bad_config(post):
    submit, mock = post

    def invalid():
        raise ConfigurationError("Check configuration.")

    app.dependency_overrides[get_settings] = invalid
    assert submit({"task": "x", "language": "python"}).status_code == 503
    mock.assert_not_awaited()


def test_openapi_documents_error_details():
    schema = app.openapi()
    responses = schema["paths"]["/generate"]["post"]["responses"]
    for status in ("422", "502", "503", "504"):
        body = responses[status]["content"]["application/json"]["schema"]
        model = schema["components"]["schemas"][body["$ref"].split("/")[-1]]
        assert model["required"] == ["detail"]
        assert model["properties"]["detail"]["type"] == "string"


def test_preserve_indentation():
    assert extract_code("```py\r\ndef f():\r\n    pass\r\n```") == "def f():\r\n    pass"
