"""Anwendungslogik rund um Dokumente: anlegen, finden, löschen."""

import hashlib
import logging
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import storage
from app.errors import ApiError
from app.models import ApiKey, Document, Job

logger = logging.getLogger(__name__)


def create_document(
    session: Session,
    owner: ApiKey,
    file_name: str,
    data: bytes,
    page_count: int,
    enqueue: Callable[[str], None],
) -> Job:
    document = Document(
        owner_api_key_id=owner.id,
        file_name=file_name[:255],
        file_path="",
        checksum=hashlib.sha256(data).hexdigest(),
        page_count=page_count,
    )
    session.add(document)
    session.flush()  # vergibt die ID, die auch der Dateiname wird
    document.file_path = storage.save(document.id, data)
    job = Job(document_id=document.id)
    session.add(job)
    session.commit()

    try:
        enqueue(job.id)
    except Exception as exc:
        logger.error("enqueue failed job_id=%s", job.id)
        _remove(session, document)
        raise ApiError(503, "queue_unavailable", "The processing queue is not reachable, please retry.") from exc

    logger.info("document uploaded document_id=%s job_id=%s pages=%d", document.id, job.id, page_count)
    return job


def get_own_document(session: Session, document_id: str, owner: ApiKey) -> Document:
    """Fremde und unbekannte IDs liefern gleichermaßen 404 (US-10 AK2)."""
    document = session.scalar(
        select(Document).where(Document.id == document_id, Document.owner_api_key_id == owner.id)
    )
    if document is None:
        raise ApiError(404, "not_found", "Document not found.")
    return document


def get_own_job(session: Session, job_id: str, owner: ApiKey) -> Job:
    job = session.scalar(select(Job).join(Document).where(Job.id == job_id, Document.owner_api_key_id == owner.id))
    if job is None:
        raise ApiError(404, "not_found", "Job not found.")
    return job


def delete_document(session: Session, document: Document) -> None:
    document_id = document.id
    _remove(session, document)
    logger.info("document deleted document_id=%s", document_id)


def _remove(session: Session, document: Document) -> None:
    file_path = document.file_path
    session.delete(document)  # löscht Job und Ergebnis mit (cascade)
    session.commit()
    storage.delete(file_path)
