"""Optional same-origin preview for the PB-3 HTML prototypes."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .app.main import app as api

frontend = Path(__file__).resolve().parents[1] / "frontend"
app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
app.mount("/workspace", StaticFiles(directory=frontend, html=True), name="workspace")
app.mount("/", api)
