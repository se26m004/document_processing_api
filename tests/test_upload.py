"""US-01 (Upload) und US-10 (Authentifizierung)."""

from datetime import datetime, timezone

from app.db import SessionLocal
from app.models import ApiKey
from scripts.make_sample_invoice import build_pdf
from tests.conftest import upload


def test_valid_pdf_returns_202_with_ids(client, auth, invoice_pdf):
    response = upload(client, auth, invoice_pdf)
    assert response.status_code == 202
    body = response.json()
    assert body["document_id"] and body["job_id"]
    assert body["status"] == "queued"


def test_non_pdf_is_rejected_by_magic_bytes(client, auth):
    # Endung .pdf allein reicht nicht (US-01 AK3)
    response = upload(client, auth, b"just text", name="fake.pdf")
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_media_type"


def test_file_over_10_mb_returns_413(client, auth):
    response = upload(client, auth, b"%PDF-" + b"0" * (10 * 1024 * 1024 + 1))
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "file_too_large"


def test_broken_pdf_returns_unreadable_document(client, auth):
    response = upload(client, auth, b"%PDF-1.4\nnot really a pdf")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "unreadable_document"


def test_pdf_without_text_returns_no_text_layer(client, auth):
    response = upload(client, auth, build_pdf([[]]))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "no_text_layer"


def test_more_than_five_pages_returns_too_many_pages(client, auth):
    response = upload(client, auth, build_pdf([["page"]] * 6))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "too_many_pages"


def test_five_pages_are_accepted(client, auth):
    assert upload(client, auth, build_pdf([["page"]] * 5)).status_code == 202


def test_missing_file_field_returns_400(client, auth):
    response = client.post("/v1/documents", headers=auth)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "missing_file"


def test_without_api_key_returns_401(client, invoice_pdf):
    response = upload(client, {}, invoice_pdf)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_invalid_api_key_returns_401(client, invoice_pdf):
    assert upload(client, {"X-API-Key": "dpa_wrong"}, invoice_pdf).status_code == 401


def test_revoked_api_key_returns_401(client, auth, invoice_pdf):
    with SessionLocal() as session:
        session.query(ApiKey).update({ApiKey.revoked_at: datetime.now(timezone.utc)})
        session.commit()
    assert upload(client, auth, invoice_pdf).status_code == 401


def test_api_key_is_stored_only_as_hash(auth):
    with SessionLocal() as session:
        stored = session.query(ApiKey).one()
    assert stored.key_hash != auth["X-API-Key"]
    assert len(stored.key_hash) == 64
