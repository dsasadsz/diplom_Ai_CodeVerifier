from ..config import ConfigurationError, Settings
from .ollama import OllamaProvider
from .openai import OpenAIProvider, OpenRouterProvider
from .provider import LLMProvider


def get_provider(settings: Settings) -> LLMProvider:
    timeout = settings.LLM_TIMEOUT_S
    if settings.LLM_PROVIDER == "openai":
        if settings.OPENAI_BACKEND == "openrouter":
            key = settings.OPENROUTER_API_KEY
            model = settings.OPENROUTER_MODEL.strip()
            if not key.get_secret_value().strip() or not model:
                raise ConfigurationError("Set OPENROUTER_API_KEY and OPENROUTER_MODEL in .env.")
            return OpenRouterProvider(model, timeout, key)
        if not settings.OPENAI_API_KEY.get_secret_value().strip() or not settings.OPENAI_MODEL.strip():
            raise ConfigurationError("Set OPENAI_API_KEY and OPENAI_MODEL in .env.")
        return OpenAIProvider(settings.OPENAI_MODEL, timeout, settings.OPENAI_API_KEY)

    if not settings.OLLAMA_MODEL.strip():
        raise ConfigurationError("Set OLLAMA_MODEL in .env.")
    return OllamaProvider(settings.OLLAMA_MODEL, timeout, str(settings.OLLAMA_BASE_URL))
