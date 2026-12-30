from fastapi import APIRouter, Depends, HTTPException

from ..config import Settings, get_settings
from ..llm.factory import get_provider
from ..llm.provider import GenerationTimeout, ProviderError
from ..services.generation import generate_code
from .schemas import ErrorResponse, GenerateRequest, GenerateResponse

router = APIRouter()


@router.post(
    "/generate",
    responses={
        422: {"model": ErrorResponse, "description": "Invalid task or language"},
        502: {"model": ErrorResponse, "description": "Provider failure or empty or malformed response"},
        503: {"model": ErrorResponse, "description": "Invalid provider configuration"},
        504: {"model": ErrorResponse, "description": "Generation timed out"},
    },
)
async def generate(
    request: GenerateRequest, settings: Settings = Depends(get_settings)
) -> GenerateResponse:
    try:
        provider = get_provider(settings)
        code = await generate_code(provider, request.task, request.language)
    except GenerationTimeout as exc:
        raise HTTPException(504, str(exc)) from None
    except ProviderError as exc:
        raise HTTPException(502, str(exc)) from None
    return GenerateResponse(language=request.language, code=code, provider=provider.name)
