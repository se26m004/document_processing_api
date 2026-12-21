"""Verarbeitung eines Jobs: PDF-Text → LLM-Extraktion → Validierung → Ergebnis speichern."""

import logging
import time
from datetime import timedelta, timezone

from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy import update
from sqlalchemy.orm import Session

from app import storage
from app.config import get_settings
from app.db import SessionLocal
from app.llm.base import LLMClient
from app.models import Document, ExtractionResult, Job, JobStatus, utcnow
from app.services.extraction import SCHEMA_VERSION, ExtractionError, extract_invoice
from app.services.pdf import DocumentError, extract_text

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
    except SoftTimeLimitExceeded:
        logger.warning("job failed job_id=%s code=timeout", job_id)
        _finish(job_id, JobStatus.FAILED, "timeout")
        return
    except (ExtractionError, DocumentError) as exc:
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
        if document.job.status != JobStatus.PROCESSING:
            # Inzwischen als timeout markiert: kein spätes Ergebnis mehr annehmen.
            logger.info("result discarded, job status=%s job_id=%s", document.job.status, job_id)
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


def _as_utc(value):
    # SQLite liefert Zeitstempel ohne Zeitzone zurück, PostgreSQL mit.
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def expire_if_stale(session: Session, job: Job) -> None:
    """Markiert einen hängenden Job als timeout, z. B. nach einem Worker-Absturz (US-03 AK3)."""
    if job.status != JobStatus.PROCESSING or job.started_at is None:
        return
    limit = timedelta(seconds=get_settings().job_timeout_seconds)
    if utcnow() - _as_utc(job.started_at) <= limit:
        return
    # Bedingtes UPDATE statt Überschreiben: Hat der Worker inzwischen "done" gesetzt,
    # darf der Timeout das fertige Ergebnis nicht verdrängen (B-05).
    updated = session.execute(
        update(Job)
        .where(Job.id == job.id, Job.status == JobStatus.PROCESSING)
        .values(status=JobStatus.FAILED, error_code="timeout", finished_at=utcnow())
    ).rowcount
    session.commit()
    session.refresh(job)
    if updated:
        logger.warning("job expired job_id=%s code=timeout", job.id)


def expire_stale_jobs() -> int:
    """Wird beim Start des Workers aufgerufen und räumt alle hängenden Jobs auf."""
    cutoff = utcnow() - timedelta(seconds=get_settings().job_timeout_seconds)
    with SessionLocal() as session:
        result = session.execute(
            update(Job)
            .where(Job.status == JobStatus.PROCESSING, Job.started_at < cutoff)
            .values(status=JobStatus.FAILED, error_code="timeout", finished_at=utcnow())
        )
        session.commit()
        return result.rowcount
