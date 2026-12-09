from fastapi import FastAPI

app = FastAPI(
    title="Document Processing API",
    version="0.1.0",
    description="Extrahiert Rechnungsdaten aus PDF-Dokumenten als schema-validiertes JSON.",
)


@app.get("/v1/health", tags=["system"])
def health() -> dict:
    return {"status": "ok"}
