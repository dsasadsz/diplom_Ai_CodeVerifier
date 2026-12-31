"""Offline Playwright checks. All generation/test/repair requests are intercepted."""
import argparse
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
LOCALE = json.loads((ROOT / "frontend/src/locales/ru.json").read_text(encoding="utf-8"))


def verify_workspace(browser, base, variant, viewport):
    page = browser.new_page(viewport=viewport, locale="ru-RU", is_mobile=viewport["width"] < 500,
                            has_touch=viewport["width"] < 500)
    errors = []
    requests = []
    replies = {}
    held = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())

    def intercept(route):
        url = route.request.url
        path = url.removeprefix(base).split("?")[0]
        if url.startswith(base + "/workspace/"):
            route.continue_()
        elif path in ("/generate", "/test", "/repair"):
            requests.append((path, route.request.post_data_json))
            reply = replies[path]
            if reply == "hold":
                held.append(route)
            elif reply == "abort":
                route.abort()
            else:
                route.fulfill(**reply)
        else:
            route.abort()

    page.route("**/*", intercept)

    def result(path, payload, status=200):
        replies[path] = {"status": status, "json": payload}

    def outcome(state, text=None):
        target = page.locator("#outcome")
        expect(target).to_have_attribute("data-status", state)
        expect(target).to_contain_text(text or LOCALE[state])
        expect(page.locator("#run")).to_be_enabled()
        expect(page.locator("#tests")).to_be_enabled()

    def no_overflow():
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), (
            variant, viewport, page.evaluate("document.documentElement.scrollWidth")
        )

    try:
        page.goto(f"{base}/workspace/?variant={variant}")
        expect(page.locator("#generate")).to_be_visible()
        page.locator("#generate").click()
        expect(page.locator("#validation")).to_be_visible()

        # Output is highlighted, copied exactly into the editor, and never rendered as HTML.
        inert = '# <img src=x>\ndef add(a, b):\n    return a + 2 # пример\n'
        result("/generate", {"language": "python", "code": inert, "provider": "openai"})
        page.locator("#task").fill("Пример")
        page.locator("#generate").click()
        source = page.locator("#source code")
        expect(source.locator(".token-keyword").first).to_have_text("def")
        expect(source.locator(".token-comment").first).to_have_text("# <img src=x>")
        expect(source.locator(".token-number")).to_have_text("2")
        assert source.text_content() == inert
        assert source.locator("img").count() == 0
        expect(page.locator(".notice")).to_contain_text(LOCALE["noRun"])
        page.locator("#useResult").click()
        expect(page.locator("#solution")).to_have_value(inert)
        expect(page.locator("#solution").locator("..").locator(".token-keyword").first).to_have_text("def")
        no_overflow()

        # Language switching, sample insertion, edit/scroll, and no page-wide overflow.
        page.locator("#checkLanguage").select_option("javascript")
        page.locator("#sample").click()
        sample = LOCALE["samples"]["javascript"]
        expect(page.locator("#solution")).to_have_value(sample["code"])
        mirror = page.locator("#tests").locator("..").locator("pre")
        expect(mirror.locator(".token-keyword").first).to_have_text("const")
        expect(mirror.locator(".token-string").first).to_have_text("'./solution'")
        long_code = "const a = 1;\n" * 40 + "// " + "x" * 300
        page.locator("#solution").fill(long_code)
        page.locator("#solution").evaluate("(el) => { el.scrollTop = 500; el.scrollLeft = 500; }")
        page.wait_for_function("""() => {
            const input = document.querySelector('#solution');
            const pre = input.previousElementSibling;
            return input.scrollTop > 0 && input.scrollLeft > 0 &&
                Math.abs(input.scrollTop - pre.scrollTop) <= 1 &&
                Math.abs(input.scrollLeft - pre.scrollLeft) <= 1;
        }""")
        no_overflow()
        page.locator("#solution").fill(sample["code"])

        # Verify pending state and exact submitted text without executing any source.
        replies["/test"] = "hold"
        page.locator("#run").click()
        expect(page.locator("#outcome")).to_have_attribute("data-status", "pending")
        expect(page.locator("#tests")).to_be_disabled()
        expect(page.locator("#repair")).to_be_disabled()
        assert requests[-1] == ("/test", {"language": "javascript", **sample})
        held.pop().fulfill(json={"status": "passed", "duration_ms": 12, "output": "1 passed"})
        outcome("passed")
        expect(page.locator(".run-status")).to_have_attribute("data-status", "passed")
        expect(page.locator("#report")).to_contain_text("1 passed")

        page.locator("#tests").fill(sample["tests"] + "\n// edit")
        expect(page.locator("#outcome")).to_be_hidden()
        expect(page.locator("#report")).to_be_hidden()
        output = "<script>inert</script>\nAssertionError"
        for status in ("failed", "timeout"):
            result("/test", {"status": status, "duration_ms": 23, "output": output})
            page.locator("#run").click()
            outcome(status)
            expect(page.locator("#report pre")).to_have_text(output)
            assert page.locator("#report script").count() == 0
            no_overflow()

        # Client validation, service failures and malformed responses never show a pass.
        page.locator("#tests").fill("")
        before = len(requests)
        page.locator("#run").click()
        outcome("error", LOCALE["check422"])
        assert len(requests) == before
        page.locator("#tests").fill(sample["tests"])
        for status in (422, 429, 502, 503, 504):
            result("/test", {"detail": "<img src=x>"}, status)
            page.locator("#run").click()
            outcome("error", LOCALE[f"check{status}"])
            expect(page.locator("#report")).to_be_hidden()
        for malformed in (None, {"status": "passed", "duration_ms": -1, "output": []}):
            result("/test", malformed)
            page.locator("#run").click()
            outcome("error", LOCALE["invalidResponse"])
        replies["/test"] = "abort"
        page.locator("#run").click()
        outcome("error", LOCALE["checkGeneric"])

        # Repair reports are ordered; original tests are retained, and restore refreshes highlighting.
        original = "const add = (a, b) => a - b;"
        fixed = "const add = (a, b) => a + b;"
        page.locator("#solution").fill(original)
        failed = {"status": "failed", "duration_ms": 20, "output": "Expected 5, got -1"}
        passed = {"status": "passed", "duration_ms": 24, "output": ""}
        valid = {"status": "passed", "reason": "passed", "repairs": 1, "runs": [failed, passed], "code": fixed}
        for status in (422, 429, 502, 503, 504):
            result("/repair", {"detail": "untrusted"}, status)
            page.locator("#repair").click()
            outcome("error", LOCALE[f"repair{status}"])
            expect(page.locator("#solution")).to_have_value(original)
        for malformed in (
            None,
            {**valid, "runs": [failed, {"status": "passed"}]},
            {**valid, "runs": [passed], "repairs": 0},
            {**valid, "code": original},
        ):
            replies["/repair"] = {"status": 200, "body": json.dumps(malformed), "content_type": "application/json"}
            page.locator("#repair").click()
            outcome("error", LOCALE["invalidResponse"])
            expect(page.locator("#solution")).to_have_value(original)
            expect(page.locator("#tests")).to_have_value(sample["tests"])
            expect(page.locator("#restore")).to_be_hidden()
            expect(page.locator("#report")).to_be_hidden()

        result("/repair", valid)
        page.locator("#repair").click()
        outcome("passed", LOCALE["repairPassed"])
        expect(page.locator("#solution")).to_have_value(fixed)
        expect(page.locator("#tests")).to_have_value(sample["tests"])
        assert page.locator(".run-status").evaluate_all("els => els.map(el => el.dataset.status)") == ["failed", "passed"]
        expect(page.locator("#report")).to_contain_text(LOCALE["noOutput"])
        expect(page.locator("#solution").locator("..").locator("pre code")).to_have_text(fixed)
        no_overflow()
        page.locator("#restore").click()
        expect(page.locator("#solution")).to_have_value(original)
        expect(page.locator("#outcome")).to_be_hidden()
        expect(page.locator("#solution").locator("..").locator("pre code")).to_have_text(original)

        for reason, run, state in [
            ("passed", passed, "passed"),
            ("timeout", {**failed, "status": "timeout"}, "failed"),
            ("limit", failed, "failed"),
            ("unchanged", failed, "failed"),
        ]:
            result("/repair", {"status": state, "reason": reason, "repairs": int(reason == "unchanged"),
                               "runs": [run], "code": original})
            page.locator("#repair").click()
            outcome(state)
            expect(page.locator("#restore")).to_be_hidden()

        # Generation errors/invalid JSON and JS highlighting, on both layouts.
        page.locator('[data-lang="javascript"]').click()
        result("/generate", {"language": "javascript", "code": "const value = 2; // <b>text</b>", "provider": "openai"})
        page.locator("#generate").click()
        expect(source.locator(".token-keyword")).to_have_text("const")
        expect(source.locator(".token-comment")).to_have_text("// <b>text</b>")
        for status in (422, 502, 503, 504):
            result("/generate", {"detail": "not displayed"}, status)
            page.locator("#generate").click()
            expect(page.locator("#message")).to_have_text(LOCALE[f"error{status}"])
            expect(page.locator("#source")).to_be_hidden()
        replies["/generate"] = {"status": 200, "body": "invalid JSON", "content_type": "application/json"}
        page.locator("#generate").click()
        expect(page.locator("#message")).to_have_text(LOCALE["invalidResponse"])
        no_overflow()
        assert not errors, errors
        print(f"PASS Workspace {variant.upper()} {viewport['width']}x{viewport['height']}")
    finally:
        page.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser-executable", help="Use an existing Chromium executable")
    args = parser.parse_args()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.workspace:app",
                               "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"], cwd=ROOT)
    try:
        for _ in range(100):
            try:
                with urlopen(base + "/workspace/", timeout=1) as response:
                    if response.status == 200:
                        break
            except (URLError, TimeoutError):
                if server.poll() is not None:
                    raise RuntimeError("Workspace server stopped")
                time.sleep(0.1)
        else:
            raise RuntimeError("Workspace server did not start")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=args.browser_executable)
            try:
                for variant in ("a", "b"):
                    for viewport in ({"width": 1440, "height": 900}, {"width": 320, "height": 720}):
                        verify_workspace(browser, base, variant, viewport)
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
