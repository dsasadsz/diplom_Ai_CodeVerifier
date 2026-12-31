import asyncio
from html.parser import HTMLParser

import httpx
import pytest

from backend.app.api import generate
from backend.app.config import Settings, get_settings
from backend.workspace import api, app


class WorkspaceMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.keys = set()
        self.links = set()
        self.languages = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ("data-t", "data-label"):
            if key in attrs:
                self.keys.add(attrs[key])
        if tag == "a":
            self.links.add(attrs["href"])
        if "data-lang" in attrs:
            self.languages.add(attrs["data-lang"])


def request(method, path, **kwargs):
    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(send())


@pytest.mark.parametrize("variant", ["a", "b"])
def test_layout_and_locale(variant):
    page = request("GET", f"/workspace/?variant={variant}")
    assert page.status_code == 200
    markup = WorkspaceMarkup()
    markup.feed(page.text)
    assert markup.links == {"?variant=a", "?variant=b"}
    assert markup.languages == {"python", "javascript"}
    locale = request("GET", "/workspace/src/locales/ru.json").json()
    assert all(locale[key] for key in markup.keys | markup.languages)
    assert set(locale["files"]) == markup.languages
    assert set(locale["samples"]) == set(locale["instructions"]) == markup.languages
    for sample in locale["samples"].values():
        assert sample["code"] and sample["tests"]
    for key in ("passed", "failed", "timeout", "check422", "check429", "check502", "check503",
                "check504", "invalidResponse", "noOutput"):
        assert locale[key]
    for key in ("repair", "repairing", "repairNotice", "restore", "attempt", "initialPass",
                "repairPassed", "repairLimit", "repairTimeout", "repairRepeat", "repairCount"):
        assert locale[key]
    for status in (422, 429, 502, 503, 504):
        assert locale[f"repair{status}"]
    assert len(locale["exampleList"]) == 3
    for status in (422, 502, 503, 504):
        assert locale[f"error{status}"]


@pytest.mark.parametrize("asset", ["workspace.css", "workspace.js", "highlight.js", "tiles.svg"])
def test_preview_assets(asset):
    assert request("GET", f"/workspace/src/{asset}").status_code == 200


def test_preview_route_boundaries():
    routes = request("GET", "/openapi.json").json()["paths"]
    assert {"/generate", "/test", "/repair"} <= routes.keys()
    assert request("GET", "/workspace/README.md").status_code == 404
    assert request("GET", "/workspace/backend/app/main.py").status_code == 404


@pytest.mark.parametrize("language", ["python", "javascript"])
def test_same_origin_generate(monkeypatch, language):
    class FakeProvider:
        name = "ollama"

        async def generate(self, messages):
            assert messages[1]["content"] == "Пример"
            return "sample text"

    monkeypatch.setitem(api.dependency_overrides, get_settings, lambda: Settings())
    monkeypatch.setattr(generate, "get_provider", lambda settings: FakeProvider())
    response = request("POST", "/generate", json={"task": "Пример", "language": language})
    assert response.status_code == 200
    assert response.json() == {"language": language, "code": "sample text", "provider": "ollama"}
