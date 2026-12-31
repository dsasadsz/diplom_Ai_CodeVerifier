from fastapi import APIRouter, Depends, HTTPException

from ..config import Settings, get_settings
from ..llm.provider import GenerationTimeout, ProviderError
from ..services.repair import SensitiveInput, run_with_repair
from .schemas import ErrorResponse, RepairRequest, RepairResult
from .testing import run_in_slot

router = APIRouter()


@router.post(
    "/repair",
    responses={
        422: {"model": ErrorResponse, "description": "Invalid input or suspected credentials"},
        429: {"model": ErrorResponse, "description": "All test slots are busy"},
        502: {"model": ErrorResponse, "description": "Provider error or invalid solution"},
        503: {"model": ErrorResponse, "description": "Sandbox or configuration unavailable"},
        504: {"model": ErrorResponse, "description": "Repair provider timed out"},
    },
)
async def repair(
    request: RepairRequest, settings: Settings = Depends(get_settings)
) -> RepairResult:
    try:
        return await run_with_repair(request, settings, run_in_slot)
    except SensitiveInput:
        raise HTTPException(422, "Remove possible credentials before sending code to the model.") from None
    except GenerationTimeout:
        raise HTTPException(504, "Repair model timed out. No new solution was tested.") from None
    except ProviderError as exc:
        raise HTTPException(502, str(exc)) from None
