from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

Language = Literal["python", "javascript"]


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    language: Language


class GenerateResponse(BaseModel):
    language: Language
    code: str
    provider: Literal["openai", "ollama"]


class ErrorResponse(BaseModel):
    detail: str
