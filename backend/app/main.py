from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .api.generate import router
from .api.repair import router as repair_router
from .api.testing import router as testing_router
from .config import ConfigurationError

app = FastAPI(title="AI-CodeVerifier")
app.include_router(router)
app.include_router(testing_router)
app.include_router(repair_router)


@app.exception_handler(ConfigurationError)
async def configuration_error(request: Request, exc: ConfigurationError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    if request.url.path.endswith("/repair"):
        return JSONResponse(status_code=422, content={
            "detail": "Provide language, code and tests, and optionally a task up to 8192 characters."
        })
    if request.url.path.endswith("/test"):
        return JSONResponse(status_code=422, content={
            "detail": "Provide language (python or javascript), code and tests (1–65536 characters each)."
        })
    # Avoid echoing user input, including accidentally submitted credentials.
    return JSONResponse(
        status_code=422,
        content={"detail": "Provide only a non-empty task and language (python or javascript)."},
    )
