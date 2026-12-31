"""Test each candidate once and keep the submitted tests fixed."""

import asyncio
import re
from collections.abc import Callable

from pydantic import ValidationError

from ..api.schemas import RepairRequest, RepairResult, RunRequest, RunResult
from ..config import Settings
from ..llm.factory import get_provider
from ..llm.prompts import repair_prompt
from ..llm.provider import ProviderError
from .generation import extract_code

# Project diagnostics onto a small vocabulary rather than forwarding log lines.
_SIGNAL = re.compile(
    r"\b(?:test_solution\.py|solution\.py|solution\.test\.js|solution\.js):[1-9]\d{0,4}\b"
    r"|\b(?:AssertionError|SyntaxError|IndentationError|TypeError|ReferenceError|"
    r"ValueError|KeyError|IndexError|NameError|AttributeError|ImportError|"
    r"ModuleNotFoundError|ZeroDivisionError|RangeError|RecursionError|"
    r"toBe|toEqual|toStrictEqual|toThrow|toHaveLength)\b"
)
_CREDENTIAL = re.compile(
    r"(?i)-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:sk-|gh[pousr]_|github_pat_)[\w-]{12,}"
    r"|\bBearer\s+\S+|://[^\s/]+:[^\s/]+@"
    r"""|(?:password|api[_-]?key|secret|token)["']?\s*[:=]\s*["']?[^\s"']{4,}"""
)


class SensitiveInput(Exception):
    """The request must not be submitted to a provider."""


def failure_summary(output: str) -> str:
    signals = dict.fromkeys(match.group() for match in _SIGNAL.finditer(output))
    return ("Test failure: " + ", ".join(list(signals)[:12]))[:512] if signals else "Tests failed."


async def run_with_repair(
    request: RepairRequest, settings: Settings, run: Callable[[RunRequest], RunResult]
) -> RepairResult:
    current = RunRequest(language=request.language, code=request.code, tests=request.tests)
    runs: list[RunResult] = []
    repairs = 0
    seen = {current.code.strip()}
    provider = None

    def finish(reason: str) -> RepairResult:
        return RepairResult(
            status="passed" if reason == "passed" else "failed",
            reason=reason, code=current.code, runs=runs, repairs=repairs,
        )

    while True:
        # Share the /test admission limit and Docker cleanup path. Infrastructure
        # errors propagate immediately instead of becoming model feedback.
        result = await asyncio.to_thread(run, current)
        runs.append(result)
        if result.status == "passed":
            return finish("passed")
        if result.status == "timeout":
            return finish("timeout")
        if len(runs) >= settings.REPAIR_MAX_RUNS or repairs >= settings.REPAIR_MAX_REPAIRS:
            return finish("limit")

        if any(_CREDENTIAL.search(value) for value in (request.task, current.code, request.tests)):
            raise SensitiveInput
        if provider is None:
            provider = get_provider(settings)
        messages = repair_prompt(
            request.language, request.task, current.code, request.tests,
            failure_summary(result.output),
        )
        candidate = extract_code(await provider.generate(messages))
        repairs += 1
        if candidate in seen:
            return finish("unchanged")
        seen.add(candidate)
        try:
            current = RunRequest(language=request.language, code=candidate, tests=request.tests)
        except ValidationError:
            raise ProviderError("The proposed solution is invalid or too long.") from None
