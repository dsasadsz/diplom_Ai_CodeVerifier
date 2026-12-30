import httpx

from .provider import LLMProvider, Messages


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, model: str, timeout: float, base_url: str):
        super().__init__(model, timeout)
        self.url = base_url.rstrip("/") + "/api/chat"

    async def _chat(self, client: httpx.AsyncClient, messages: Messages) -> object:
        response = await client.post(
            self.url,
            json={"model": self.model, "messages": messages, "stream": False},
        )
        return response.raise_for_status().json()["message"]["content"]
