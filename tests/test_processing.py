"""US-02 (Ergebnis), US-03 (Status), US-11 (Löschen), Timeout und Mandantentrennung."""

import os
from datetime import timedelta
from unittest import mock

from celery.exceptions import SoftTimeLimitExceeded

from app.db import SessionLocal
from app.models import ExtractionResult, Job, utcnow
from app.services import processing
from app.services.extraction import ExtractionError, InvoiceFields
from tests.conftest import upload


def _upload_ok(client, auth, pdf) -> dict:
    response = upload(client, auth, pdf)
    assert response.status_code == 202
    return response.json()


def test_full_flow_returns_validated_result(client, auth, invoice_pdf):
    ids = _upload_ok(client, auth, invoice_pdf)

    job = client.get(f"/v1/jobs/{ids['job_id']}", headers=auth).json()
    assert job["status"] == "done"
    assert job["error"] is None

    result = client.get(f"/v1/documents/{ids['document_id']}/result", headers=auth).json()
    assert result["document_type"] == "invoice"
    assert result["schema_version"] == "1.0"
    assert result["warnings"] == []
    InvoiceFields.model_validate(result["fields"])  # US-02 AK3: Ergebnis passt zum Schema
    assert result["fields"] == {
        "invoice_number": "RE-2026-0042",
        "invoice_date": "2026-09-30",
        "supplier": "Muster GmbH",
        "currency": "EUR",
        "net_amount": 100.0,
        "tax_amount": 19.0,
        "gross_amount": 119.0,
    }


def test_result_of_queued_job_returns_409_with_status(client, auth, worker, invoice_pdf):
    worker.auto_run = False
    ids = _upload_ok(client, auth, invoice_pdf)

    response = client.get(f"/v1/documents/{ids['document_id']}/result", headers=auth)
    assert response.status_code == 409
    assert response.json()["status"] == "queued"
    assert "fields" not in response.json()


def test_failed_job_reports_error_code(client, auth, worker, invoice_pdf):
    worker.auto_run = False
    ids = _upload_ok(client, auth, invoice_pdf)
    with mock.patch.object(processing, "extract_invoice", side_effect=ExtractionError("extraction_invalid")):
        worker.run(ids["job_id"])

    job = client.get(f"/v1/jobs/{ids['job_id']}", headers=auth).json()
    assert job["status"] == "failed"
    assert job["error"]["code"] == "extraction_invalid"

    result = client.get(f"/v1/documents/{ids['document_id']}/result", headers=auth)
    assert result.status_code == 409
    assert result.json()["error"]["code"] == "extraction_invalid"


def test_unexpected_error_marks_job_failed(client, auth, worker, invoice_pdf):
    worker.auto_run = False
    ids = _upload_ok(client, auth, invoice_pdf)
    with mock.patch.object(processing, "extract_invoice", side_effect=RuntimeError("boom")):
        worker.run(ids["job_id"])
    assert client.get(f"/v1/jobs/{ids['job_id']}", headers=auth).json()["error"]["code"] == "internal_error"


def test_soft_time_limit_marks_job_as_timeout(client, auth, worker, invoice_pdf):
    worker.auto_run = False
    ids = _upload_ok(client, auth, invoice_pdf)
    with mock.patch.object(processing, "extract_invoice", side_effect=SoftTimeLimitExceeded()):
        worker.run(ids["job_id"])
    assert client.get(f"/v1/jobs/{ids['job_id']}", headers=auth).json()["error"]["code"] == "timeout"


def test_job_stuck_in_processing_expires_after_120_seconds(client, auth, worker, invoice_pdf):
    worker.auto_run = False
    ids = _upload_ok(client, auth, invoice_pdf)
    with SessionLocal() as session:
        job = session.get(Job, ids["job_id"])
        job.status = "processing"
        job.started_at = utcnow() - timedelta(seconds=121)
        session.commit()

    job = client.get(f"/v1/jobs/{ids['job_id']}", headers=auth).json()
    assert job["status"] == "failed"
    assert job["error"]["code"] == "timeout"


def test_job_within_timeout_is_not_expired(client, auth, worker, invoice_pdf):
    worker.auto_run = False
    ids = _upload_ok(client, auth, invoice_pdf)
    with SessionLocal() as session:
        job = session.get(Job, ids["job_id"])
        job.status = "processing"
        job.started_at = utcnow() - timedelta(seconds=30)
        session.commit()
    assert client.get(f"/v1/jobs/{ids['job_id']}", headers=auth).json()["status"] == "processing"


def test_delete_removes_document_result_and_file(client, auth, invoice_pdf):
    ids = _upload_ok(client, auth, invoice_pdf)
    file_path = os.path.join(os.environ["STORAGE_DIR"], f"{ids['document_id']}.pdf")
    assert os.path.exists(file_path)

    assert client.delete(f"/v1/documents/{ids['document_id']}", headers=auth).status_code == 204
    assert client.get(f"/v1/documents/{ids['document_id']}/result", headers=auth).status_code == 404
    assert client.get(f"/v1/jobs/{ids['job_id']}", headers=auth).status_code == 404
    assert not os.path.exists(file_path)
    # US-11 AK2: erneutes Löschen
    assert client.delete(f"/v1/documents/{ids['document_id']}", headers=auth).status_code == 404


def test_result_is_discarded_when_document_deleted_during_processing(client, auth, worker, invoice_pdf):
    worker.auto_run = False
    ids = _upload_ok(client, auth, invoice_pdf)

    real_extract = processing.extract_invoice

    def delete_while_processing(text, llm):
        client.delete(f"/v1/documents/{ids['document_id']}", headers=auth)
        return real_extract(text, llm)

    with mock.patch.object(processing, "extract_invoice", side_effect=delete_while_processing):
        worker.run(ids["job_id"])

    with SessionLocal() as session:
        assert session.get(Job, ids["job_id"]) is None
        assert session.query(ExtractionResult).count() == 0  # spätes Ergebnis wurde verworfen


def test_other_api_key_cannot_see_or_delete_documents(client, auth, other_auth, invoice_pdf):
    ids = _upload_ok(client, auth, invoice_pdf)
    assert client.get(f"/v1/documents/{ids['document_id']}/result", headers=other_auth).status_code == 404
    assert client.get(f"/v1/jobs/{ids['job_id']}", headers=other_auth).status_code == 404
    assert client.delete(f"/v1/documents/{ids['document_id']}", headers=other_auth).status_code == 404
    assert client.get(f"/v1/documents/{ids['document_id']}/result", headers=auth).status_code == 200


def test_unknown_routes_use_error_format(client):
    response = client.get("/v1/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Not Found"}}


def test_document_text_is_not_logged(client, auth, caplog):
    # NFR-03: Marker-Text im Dokument darf nicht in den Logs auftauchen
    from scripts.make_sample_invoice import SAMPLE_INVOICE, build_pdf

    marker = "GEHEIM-MARKER-4711"
    upload(client, auth, build_pdf([SAMPLE_INVOICE + [marker]]))
    assert marker not in caplog.text


def test_timeout_check_does_not_overwrite_job_finished_meanwhile(client, auth, worker, invoice_pdf):
    # B-05: Statusabfrage hat den Job noch als "processing" geladen, der Worker setzt parallel "done".
    worker.auto_run = False
    ids = _upload_ok(client, auth, invoice_pdf)
    with SessionLocal() as session:
        job = session.get(Job, ids["job_id"])
        job.status = "processing"
        job.started_at = utcnow() - timedelta(seconds=121)
        session.commit()

    with SessionLocal() as polling_session:
        stale_view = polling_session.get(Job, ids["job_id"])
        assert stale_view.status == "processing"
        with SessionLocal() as worker_session:  # Worker wird fertig
            worker_session.get(Job, ids["job_id"]).status = "done"
            worker_session.commit()
        processing.expire_if_stale(polling_session, stale_view)
        assert stale_view.status == "done"

    with SessionLocal() as session:
        assert session.get(Job, ids["job_id"]).status == "done"


def test_late_result_after_timeout_is_discarded(client, auth, worker, invoice_pdf):
    # Mutationstest M-08: Job läuft in den Timeout, der Worker liefert danach noch ein Ergebnis.
    worker.auto_run = False
    ids = _upload_ok(client, auth, invoice_pdf)
    real_extract = processing.extract_invoice

    def time_out_while_processing(text, llm):
        with SessionLocal() as session:
            job = session.get(Job, ids["job_id"])
            job.status, job.error_code = "failed", "timeout"
            session.commit()
        return real_extract(text, llm)

    with mock.patch.object(processing, "extract_invoice", side_effect=time_out_while_processing):
        worker.run(ids["job_id"])

    assert client.get(f"/v1/jobs/{ids['job_id']}", headers=auth).json()["error"]["code"] == "timeout"
    with SessionLocal() as session:
        assert session.query(ExtractionResult).count() == 0
