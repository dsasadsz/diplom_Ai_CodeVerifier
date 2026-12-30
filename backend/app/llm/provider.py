import asyncio
from abc import ABC, abstractmethod
from typing import Literal

import httpx

Messages = list[dict[str, str]]


class ProviderError(Exception):
    pass


class GenerationTimeout(ProviderError):
    pass


class LLMProvider(ABC):
    name: Literal["openai", "ollama"]

    def __init__(self, model: str, timeout: float):
        self.model = model
        self.timeout = timeout

    @abstractmethod
    async def _chat(self, client: httpx.AsyncClient, messages: Messages) -> object:
        """Return the assistant message content from one non-streaming request."""

    async def generate(self, messages: Messages) -> str:
        try:
            async with asyncio.timeout(self.timeout):
                async with httpx.AsyncClient(timeout=self.timeout, trust_env=False) as client:
                    content = await self._chat(client, messages)
        except (TimeoutError, httpx.TimeoutException):
            raise GenerationTimeout("Generation timed out.") from None
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise ProviderError(f"Provider returned HTTP {status}. Check model and access.") from None
        except (httpx.RequestError, httpx.InvalidURL):
            raise ProviderError("Cannot reach the configured provider.") from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise ProviderError("Invalid response from provider.") from None

        if content is None:
            return ""
        if not isinstance(content, str):
            raise ProviderError("Invalid response from provider.")
        return content
