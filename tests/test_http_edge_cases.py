"""Fehlerfälle der HTTP-Schicht, die in Phase 3 nicht getestet waren (Middleware, Queue-Ausfall, Fehlerformat)."""

import os

from app.db import SessionLocal
from app.main import app
from app.models import Document, Job
from app.queue import get_enqueuer
from tests.conftest import upload


def test_post_without_content_length_returns_411(client, auth):
    def body():
        yield b"chunked"

    response = client.post("/v1/documents", content=body(), headers={**auth, "Content-Type": "application/pdf"})
    assert response.status_code == 411
    assert response.json()["error"]["code"] == "length_required"


def test_non_numeric_content_length_returns_400(client, auth):
    response = client.post("/v1/documents", content=b"x", headers={**auth, "Content-Length": "abc"})
    assert response.status_code == 400


def test_queue_outage_returns_503_and_leaves_no_orphans(client, auth, invoice_pdf):
    def broken(_job_id):
        raise ConnectionError("redis down")

    files_before = set(os.listdir(os.environ["STORAGE_DIR"]))
    app.dependency_overrides[get_enqueuer] = lambda: broken
    response = upload(client, auth, invoice_pdf)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "queue_unavailable"
    with SessionLocal() as session:
        assert session.query(Document).count() == 0
        assert session.query(Job).count() == 0
    assert set(os.listdir(os.environ["STORAGE_DIR"])) == files_before  # PDF wieder entfernt


def test_error_bodies_never_contain_stack_traces(client, auth):
    response = client.get("/v1/jobs/" + "x" * 5000, headers=auth)
    assert response.status_code == 404
    assert set(response.json()) == {"error"}


def test_whoami_requires_and_identifies_key(client, auth):
    assert client.get("/v1/whoami").status_code == 401
    assert client.get("/v1/whoami", headers=auth).json()["label"] == "tests"


def test_all_paths_are_versioned(client):
    # NFR-13
    paths = client.get("/openapi.json").json()["paths"]
    assert paths and all(path.startswith("/v1/") for path in paths)


def test_oversized_content_length_is_rejected_before_body_is_read(client, auth):
    # Mutationstest M-13: Die Middleware muss allein anhand des Headers abweisen.
    # Der Body ist klein; nur die Middleware (nicht _read_limited) kann hier 413 liefern.
    response = client.post(
        "/v1/documents", content=b"%PDF-", headers={**auth, "Content-Length": str(50 * 1024 * 1024)}
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "file_too_large"
