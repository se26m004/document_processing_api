"""Verarbeitung eines Jobs: PDF-Text → LLM-Extraktion → Validierung → Ergebnis speichern."""

import logging
import time

from app import storage
from app.db import SessionLocal
from app.llm.base import LLMClient
from app.models import Document, ExtractionResult, Job, JobStatus, utcnow
from app.services.extraction import SCHEMA_VERSION, ExtractionError, extract_invoice
from app.services.pdf import extract_text

logger = logging.getLogger(__name__)


def _finish(job_id: str, status: JobStatus, error_code: str | None = None) -> None:
    with SessionLocal() as session:
        job = session.get(Job, job_id)
        if job is None:  # Dokument wurde inzwischen gelöscht
            return
        job.status = status
        job.error_code = error_code
        job.finished_at = utcnow()
        session.commit()


def run_job(job_id: str, llm: LLMClient) -> None:
    started = time.monotonic()
    with SessionLocal() as session:
        job = session.get(Job, job_id)
        if job is None or job.status != JobStatus.QUEUED:
            logger.info("job skipped job_id=%s", job_id)
            return
        job.status = JobStatus.PROCESSING
        job.started_at = utcnow()
        job.attempts += 1
        file_path = job.document.file_path
        document_id = job.document_id
        session.commit()

    logger.info("job started job_id=%s document_id=%s", job_id, document_id)
    try:
        text = extract_text(storage.load(file_path))
        extraction = extract_invoice(text, llm)
    except ExtractionError as exc:
        logger.warning("job failed job_id=%s code=%s", job_id, exc.code)
        _finish(job_id, JobStatus.FAILED, exc.code)
        return
    except Exception:
        logger.exception("job failed job_id=%s code=internal_error", job_id)
        _finish(job_id, JobStatus.FAILED, "internal_error")
        return

    with SessionLocal() as session:
        document = session.get(Document, document_id)
        if document is None:
            # Während der Verarbeitung gelöscht (US-11 AK3): Ergebnis verwerfen.
            logger.info("result discarded, document deleted job_id=%s", job_id)
            return
        session.add(
            ExtractionResult(
                document_id=document_id,
                schema_version=SCHEMA_VERSION,
                document_type="invoice",
                fields=extraction.fields,
                warnings=extraction.warnings,
                model_version=extraction.model_version,
            )
        )
        document.job.status = JobStatus.DONE
        document.job.finished_at = utcnow()
        session.commit()

    logger.info("job done job_id=%s duration_s=%.1f warnings=%s", job_id, time.monotonic() - started, extraction.warnings)
