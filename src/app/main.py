"""FastAPI app: a simple web page at /, JSON under /api, probes at /healthz."""

import socket
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, get_settings

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="poc-template")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/healthz", include_in_schema=False)
def healthz() -> dict[str, str]:
    """Readiness and liveness probe. Keep it cheap: no calls to other services."""
    return {"status": "ok"}


@app.get("/version")
def version(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, str]:
    return {"app": settings.app_name, "version": settings.app_version, "pod": socket.gethostname()}


@app.get("/api/hello")
def hello(name: str = "world") -> dict[str, str]:
    """Example endpoint the web page calls. Replace with the POC's own API."""
    return {"message": f"Hello, {name}!"}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
