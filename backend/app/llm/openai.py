import httpx
from pydantic import SecretStr

from .provider import LLMProvider, Messages


class OpenAIProvider(LLMProvider):
    name = "openai"
    url = "https://api.openai.com/v1/chat/completions"

    def __init__(self, model: str, timeout: float, key: SecretStr):
        super().__init__(model, timeout)
        self.key = key

    async def _chat(self, client: httpx.AsyncClient, messages: Messages) -> object:
        response = await client.post(
            self.url,
            headers={"Authorization": f"Bearer {self.key.get_secret_value()}"},
            json={"model": self.model, "messages": messages},
        )
        return response.raise_for_status().json()["choices"][0]["message"]["content"]


class OpenRouterProvider(OpenAIProvider):
    url = "https://openrouter.ai/api/v1/chat/completions"
