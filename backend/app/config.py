from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import AnyHttpUrl, BaseModel, Field, SecretStr, ValidationError


class Settings(BaseModel):
    LLM_PROVIDER: Literal["openai", "ollama"] = "ollama"
    OLLAMA_BASE_URL: AnyHttpUrl = AnyHttpUrl("http://localhost:11434")
    OLLAMA_MODEL: str = "qwen2.5-coder"
    OPENAI_API_KEY: SecretStr = SecretStr("")
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BACKEND: Literal["openai", "openrouter"] = "openai"
    OPENROUTER_API_KEY: SecretStr = SecretStr("")
    OPENROUTER_MODEL: str = "nvidia/nemotron-3.5-lightning:free"
    LLM_TIMEOUT_S: float = Field(default=60, gt=0, allow_inf_nan=False)
    REPAIR_MAX_RUNS: int = Field(default=3, ge=1, le=3)
    REPAIR_MAX_REPAIRS: int = Field(default=2, ge=0, le=2)


@lru_cache
def get_settings() -> Settings:
    path = Path(__file__).resolve().parents[2] / ".env"
    try:
        return Settings.model_validate(dotenv_values(path, interpolate=False))
    except (ValidationError, OSError, UnicodeError):
        raise ConfigurationError("Check provider, URL, timeout and repair limits in .env.") from None


class ConfigurationError(Exception):
    pass
