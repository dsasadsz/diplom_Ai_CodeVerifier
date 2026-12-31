from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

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


Source = Annotated[str, StringConstraints(min_length=1, max_length=65536)]


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Language
    code: Source
    tests: Source

    @field_validator("code", "tests")
    @classmethod
    def validate_source(cls, value: str) -> str:
        if not value.strip() or "\x00" in value:
            raise ValueError("Expected non-empty source text")
        return value


class RunResult(BaseModel):
    status: Literal["passed", "failed", "timeout"]
    output: str
    duration_ms: int


class RepairRequest(RunRequest):
    task: Annotated[str, StringConstraints(max_length=8192)] = ""


class RepairResult(BaseModel):
    status: Literal["passed", "failed"]
    reason: Literal["passed", "limit", "timeout", "unchanged"]
    code: str
    runs: list[RunResult]
    repairs: int
