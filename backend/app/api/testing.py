from threading import BoundedSemaphore

from fastapi import APIRouter, HTTPException

from ..sandbox.adapter import run_tests
from ..sandbox.lifecycle import SandboxError
from .schemas import ErrorResponse, RunRequest, RunResult

router = APIRouter()
slots = BoundedSemaphore(2)


@router.post(
    "/test",
    responses={
        422: {"model": ErrorResponse, "description": "Invalid submission"},
        429: {"model": ErrorResponse, "description": "All test slots are busy"},
        503: {"model": ErrorResponse, "description": "Sandbox unavailable or incomplete run"},
    },
)
def test_code(request: RunRequest) -> RunResult:
    return run_in_slot(request)


def run_in_slot(request: RunRequest) -> RunResult:
    """Share Docker capacity between /test and each /repair attempt."""
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "All test slots are busy. Try again shortly.")
    try:
        return run_tests(request)
    except SandboxError:
        raise HTTPException(503, "Sandbox unavailable or run incomplete. Check Docker and runner images.") from None
    finally:
        slots.release()
