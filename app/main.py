from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.api import documents, jobs
from app.auth import require_api_key
from app.config import get_settings
from app.db import init_db
from app.errors import register_error_handlers
from app.logging_config import setup_logging
from app.middleware import UploadSizeLimitMiddleware
from app.models import ApiKey


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    init_db()
    yield


app = FastAPI(
    title="Document Processing API",
    version="0.1.0",
    description="Extrahiert Rechnungsdaten aus PDF-Dokumenten als schema-validiertes JSON.",
    lifespan=lifespan,
)
register_error_handlers(app)
app.add_middleware(UploadSizeLimitMiddleware, max_bytes=get_settings().max_upload_bytes)
app.include_router(documents.router)
app.include_router(jobs.router)


@app.get("/v1/health", tags=["system"])
def health() -> dict:
    return {"status": "ok"}


@app.get("/v1/whoami", tags=["system"])
def whoami(api_key: ApiKey = Depends(require_api_key)) -> dict:
    """Prüft einen API-Key, ohne ein Dokument hochzuladen."""
    return {"key_id": api_key.id, "label": api_key.label}
