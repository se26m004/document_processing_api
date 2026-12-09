from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import init_db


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
