import re

from ..llm.prompts import generation_prompt
from ..llm.provider import LLMProvider, ProviderError


def extract_code(answer: str) -> str:
    fenced = re.search(r"(?ms)^[ \t]*```[^\r\n]*\r?\n(.*?)^[ \t]*```[ \t]*\r?$", answer)
    code = (fenced.group(1) if fenced else answer).strip()
    if not code:
        raise ProviderError("Provider returned empty code.")
    return code


async def generate_code(provider: LLMProvider, task: str, language: str) -> str:
    answer = await provider.generate(generation_prompt(task, language))
    return extract_code(answer)
