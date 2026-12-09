from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.api import documents, jobs
from app.auth import require_api_key
from app.db import init_db
from app.errors import ApiError, api_error_handler
from app.models import ApiKey


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Document Processing API",
    version="0.1.0",
    description="Extrahiert Rechnungsdaten aus PDF-Dokumenten als schema-validiertes JSON.",
    lifespan=lifespan,
)


@app.get("/v1/health", tags=["system"])
def health() -> dict:
    return {"status": "ok"}

app.add_exception_handler(ApiError, api_error_handler)
app.include_router(documents.router)
app.include_router(jobs.router)


@app.get("/v1/whoami", tags=["system"])
def whoami(api_key: ApiKey = Depends(require_api_key)) -> dict:
    return {"key_id": api_key.id, "label": api_key.label}
