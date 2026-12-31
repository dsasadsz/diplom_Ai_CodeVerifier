"""Browser-to-FastAPI regression checks with both external boundaries simulated.

The real routes, schemas, OpenRouter adapter, prompts and repair controller run.
The fixtures only compare source strings; they never execute submitted code.
"""
import argparse
import json
import socket
import sys
import threading
import time
from collections import deque
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import httpx
import uvicorn
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import config
from backend.app.api import testing
from backend.app.api.schemas import RunResult
from backend.app.config import Settings, get_settings
from backend.app.sandbox.lifecycle import SandboxError
from backend.workspace import api, app

LOCALE = json.loads((ROOT / "frontend/src/locales/ru.json").read_text(encoding="utf-8"))
MODEL = "nvidia/nemotron-3.5-lightning:free"
TASK = "Return the sum of two numbers."
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class ScriptedBoundaries:
    def __init__(self):
        self.runs = deque()
        self.model_calls = deque()

    def expect_run(self, language, code, tests, status):
        self.runs.append((language, code, tests, status))

    def expect_model(self, language, answer, *, code=None, tests=None, http_status=200):
        self.model_calls.append((language, answer, code, tests, http_status))

    def runner(self, request):
        assert self.runs, "Unexpected sandbox request"
        language, code, tests, status = self.runs.popleft()
        assert (request.language, request.code, request.tests) == (language, code, tests)
        if status == "unavailable":
            raise SandboxError("Simulated unavailable sandbox")
        if status == "failed":
            output = "AssertionError\n<fixture-only> raw diagnostic"
        else:
            output = f"Simulated {status}"
        return RunResult(status=status, output=output, duration_ms=17)

    async def transport(self, request):
        assert str(request.url) == OPENROUTER_URL and request.method == "POST"
        assert self.model_calls, "Unexpected provider request"
        language, answer, code, tests, http_status = self.model_calls.popleft()
        payload = json.loads(request.content)
        assert payload["model"] == MODEL
        system, user = payload["messages"]
        assert language in system["content"]
        if code is None:
            assert user["content"] == TASK
            assert "Write a complete" in system["content"]
        else:
            assert "Repair only" in system["content"]
            assert json.loads(user["content"]) == {
                "task": TASK, "code": code, "tests": tests,
                "feedback": "Test failure: AssertionError",
            }
        if http_status != 200:
            return httpx.Response(http_status, json={"error": "simulated upstream failure"})
        return httpx.Response(200, json={"choices": [{"message": {"content": answer}}]})

    def assert_consumed(self):
        assert not self.runs, "An expected sandbox request was not made"
        assert not self.model_calls, "An expected provider request was not made"


@contextmanager
def fixture_server(boundaries):
    # The actual configuration loader is bypassed, so no private configuration is read.
    settings = Settings(LLM_PROVIDER="openai", OPENAI_BACKEND="openrouter",
                        OPENROUTER_API_KEY="fixture-not-a-real-key", OPENROUTER_MODEL=MODEL)
    # Patch the entire HTTP transport and the sole sandbox entry point before serving requests.
    async def transport(_transport, request):
        return await boundaries.transport(request)

    with patch.dict(api.dependency_overrides, {get_settings: lambda: settings}), \
            patch.object(config, "dotenv_values", side_effect=AssertionError("Private configuration must not be loaded")), \
            patch.object(httpx.AsyncHTTPTransport, "handle_async_request", transport), \
            patch.object(testing, "run_tests", boundaries.runner), socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port,
                                               log_level="warning", access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not thread.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("Fixture server did not start")
                time.sleep(0.05)
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            if thread.is_alive():
                raise RuntimeError("Fixture server did not stop")


def verify(browser, base, boundaries, variant, language):
    width, height = (1440, 900) if variant == "a" else (320, 720)
    page = browser.new_page(viewport={"width": width, "height": height},
                            locale="ru-RU", is_mobile=variant == "b", has_touch=variant == "b")
    page.route("**/*", lambda route: route.continue_()
               if route.request.url.startswith(base + "/") else route.abort())
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    sample = LOCALE["samples"][language]
    fixed = sample["code"]
    original = fixed.replace("a + b", "a - b")
    tests = sample["tests"]
    assert original != fixed

    def click_api(button, endpoint, expected_http=200):
        # No local API requests are fulfilled by Playwright; the response comes from FastAPI.
        with page.expect_response(lambda response: response.url == base + endpoint and
                                  response.request.method == "POST") as event:
            page.locator(button).click()
        response = event.value
        assert response.status == expected_http
        return response.json()

    def outcome(status):
        expect(page.locator("#outcome")).to_have_attribute("data-status", status)
        expect(page.locator("#run")).to_be_enabled()
        expect(page.locator("#tests")).to_be_enabled()
        boundaries.assert_consumed()

    try:
        page.goto(f"{base}/workspace/?variant={variant}")
        page.locator(f'[data-lang="{language}"]').click()
        page.locator("#task").fill(TASK)
        # Real API validation rejects invalid submissions before either external boundary.
        invalid = page.request.post(base + "/test", data={"language": language, "code": "", "tests": tests})
        assert invalid.status == 422
        boundaries.assert_consumed()

        boundaries.expect_model(language, "", http_status=503)
        click_api("#generate", "/generate", 502)
        expect(page.locator("#message")).to_have_text(LOCALE["error502"])
        expect(page.locator("#generate")).to_be_enabled()
        boundaries.assert_consumed()

        boundaries.expect_model(language, f"```{language}\n{original}\n```")
        generated = click_api("#generate", "/generate")
        assert generated == {"language": language, "code": original, "provider": "openai"}
        expect(page.locator("#source code")).to_have_text(original)
        if language == "python":
            expect(page.locator("#source .token-keyword").first).to_be_visible()
        boundaries.assert_consumed()  # Generation has not invoked the sandbox.
        page.locator("#useResult").click()
        expect(page.locator("#checkLanguage")).to_have_value(language)
        expect(page.locator("#solution")).to_have_value(original)
        page.locator("#tests").fill(tests)

        boundaries.expect_run(language, original, tests, "failed")
        assert click_api("#run", "/test")["status"] == "failed"
        outcome("failed")
        expect(page.locator("#report pre")).to_contain_text("raw diagnostic")

        boundaries.expect_run(language, original, tests, "failed")
        boundaries.expect_model(language, fixed, code=original, tests=tests)
        boundaries.expect_run(language, fixed, tests, "passed")
        result = click_api("#repair", "/repair")
        assert result["repairs"] == 1 and result["reason"] == "passed"
        assert [run["status"] for run in result["runs"]] == ["failed", "passed"]
        outcome("passed")
        expect(page.locator("#solution")).to_have_value(fixed)
        expect(page.locator("#tests")).to_have_value(tests)
        expect(page.locator(".run-status")).to_have_count(2)

        boundaries.expect_run(language, fixed, tests, "passed")
        assert click_api("#repair", "/repair")["repairs"] == 0
        outcome("passed")
        expect(page.locator("#outcome")).to_contain_text(LOCALE["initialPass"])
        page.locator("#restore").click()
        expect(page.locator("#solution")).to_have_value(original)
        expect(page.locator("#report")).to_be_hidden()

        boundaries.expect_run(language, original, tests, "failed")
        boundaries.expect_model(language, original, code=original, tests=tests)
        result = click_api("#repair", "/repair")
        assert result["reason"] == "unchanged" and result["repairs"] == 1
        outcome("failed")
        expect(page.locator("#outcome")).to_contain_text(LOCALE["repairRepeat"])

        # Exhaust the default three-run/two-repair budget and display the last tested code.
        comment = "#" if language == "python" else "//"
        second = original + f"\n{comment} fixture candidate two"
        third = original + f"\n{comment} fixture candidate three"
        boundaries.expect_run(language, original, tests, "failed")
        boundaries.expect_model(language, second, code=original, tests=tests)
        boundaries.expect_run(language, second, tests, "failed")
        boundaries.expect_model(language, third, code=second, tests=tests)
        boundaries.expect_run(language, third, tests, "failed")
        result = click_api("#repair", "/repair")
        assert result["reason"] == "limit" and result["repairs"] == 2 and len(result["runs"]) == 3
        outcome("failed")
        expect(page.locator("#outcome")).to_contain_text(LOCALE["repairLimit"])
        expect(page.locator("#solution")).to_have_value(third)
        expect(page.locator(".run-status")).to_have_count(3)
        page.locator("#restore").click()
        expect(page.locator("#solution")).to_have_value(original)

        boundaries.expect_run(language, original, tests, "timeout")
        assert click_api("#repair", "/repair")["reason"] == "timeout"
        outcome("failed")
        expect(page.locator(".run-status")).to_have_attribute("data-status", "timeout")

        boundaries.expect_run(language, original, tests, "failed")
        boundaries.expect_model(language, "", code=original, tests=tests, http_status=503)
        click_api("#repair", "/repair", 502)
        outcome("error")
        expect(page.locator("#outcome")).to_contain_text(LOCALE["repair502"])
        expect(page.locator("#solution")).to_have_value(original)
        expect(page.locator("#tests")).to_have_value(tests)

        boundaries.expect_run(language, original, tests, "unavailable")
        click_api("#run", "/test", 503)
        outcome("error")
        expect(page.locator("#outcome")).to_contain_text(LOCALE["check503"])
        expect(page.locator("#report")).to_be_hidden()

        page.locator("#solution").fill(fixed)
        boundaries.expect_run(language, fixed, tests, "passed")
        assert click_api("#run", "/test")["status"] == "passed"
        outcome("passed")
        expect(page.locator("#tests")).to_have_value(tests)
        assert not errors, errors
        print(f"PASS Workspace {variant.upper()} {language} {width}x{height}: real API, simulated boundaries")
    finally:
        page.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser-executable", help="Use an existing Chromium executable")
    args = parser.parse_args()
    boundaries = ScriptedBoundaries()
    with fixture_server(boundaries) as base, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.browser_executable)
        try:
            for variant in ("a", "b"):
                for language in ("python", "javascript"):
                    verify(browser, base, boundaries, variant, language)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
