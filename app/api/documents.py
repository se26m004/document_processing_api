import hashlib
import logging
from collections.abc import Callable

from fastapi import APIRouter, Depends, File, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import storage
from app.auth import require_api_key
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import ApiKey, Document, Job, JobStatus
from app.queue import get_enqueuer
from app.schemas import ResultResponse, UploadResponse
from app.services.job_errors import message_for
from app.services.pdf import validate_pdf
from app.services.processing import expire_if_stale

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/documents", tags=["documents"])

CHUNK_SIZE = 1024 * 1024


async def _read_limited(file: UploadFile, limit: int) -> bytes:
    data = bytearray()
    while chunk := await file.read(CHUNK_SIZE):
        data += chunk
        if len(data) > limit:
            raise ApiError(413, "file_too_large", f"The file exceeds the limit of {limit // (1024 * 1024)} MB.")
    return bytes(data)


@router.post("", status_code=202, response_model=UploadResponse)
async def upload_document(
    file: UploadFile | None = File(None, description="PDF-Datei (max. 10 MB, max. 5 Seiten)"),
    api_key: ApiKey = Depends(require_api_key),
    session: Session = Depends(get_session),
    enqueue: Callable[[str], None] = Depends(get_enqueuer),
) -> UploadResponse:
    settings = get_settings()
    if file is None:
        raise ApiError(400, "missing_file", "The multipart field 'file' is required.")

    data = await _read_limited(file, settings.max_upload_bytes)
    page_count = validate_pdf(data, settings.max_pages)

    document = Document(
        owner_api_key_id=api_key.id,
        file_name=(file.filename or "document.pdf")[:255],
        file_path="",
        checksum=hashlib.sha256(data).hexdigest(),
        page_count=page_count,
    )
    session.add(document)
    session.flush()  # vergibt die ID
    document.file_path = storage.save(document.id, data)
    job = Job(document_id=document.id)
    session.add(job)
    session.commit()

    try:
        enqueue(job.id)
    except Exception as exc:
        logger.error("enqueue failed job_id=%s", job.id)
        storage.delete(document.file_path)
        session.delete(document)
        session.commit()
        raise ApiError(503, "queue_unavailable", "The processing queue is not reachable, please retry.") from exc

    logger.info("document uploaded document_id=%s job_id=%s pages=%d", document.id, job.id, page_count)
    return UploadResponse(document_id=document.id, job_id=job.id, status=job.status)


def _get_own_document(session: Session, document_id: str, api_key: ApiKey) -> Document:
    """Fremde und unbekannte IDs liefern gleichermaßen 404 (US-10 AK2)."""
    document = session.scalar(
        select(Document).where(Document.id == document_id, Document.owner_api_key_id == api_key.id)
    )
    if document is None:
        raise ApiError(404, "not_found", "Document not found.")
    return document


@router.get("/{document_id}/result", response_model=ResultResponse)
def get_result(
    document_id: str,
    api_key: ApiKey = Depends(require_api_key),
    session: Session = Depends(get_session),
) -> ResultResponse:
    document = _get_own_document(session, document_id, api_key)
    job = document.job
    expire_if_stale(session, job)
    if job.status == JobStatus.FAILED:
        raise ApiError(409, job.error_code, message_for(job.error_code), status=job.status)
    if job.status != JobStatus.DONE or document.result is None:
        raise ApiError(409, "result_not_ready", "The document has not been processed yet.", status=job.status)

    result = document.result
    return ResultResponse(
        document_id=document.id,
        document_type=result.document_type,
        schema_version=result.schema_version,
        model_version=result.model_version,
        fields=result.fields,
        warnings=result.warnings,
    )


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: str,
    api_key: ApiKey = Depends(require_api_key),
    session: Session = Depends(get_session),
) -> Response:
    document = _get_own_document(session, document_id, api_key)
    file_path = document.file_path
    session.delete(document)  # löscht Job und Ergebnis mit (cascade)
    session.commit()
    storage.delete(file_path)
    logger.info("document deleted document_id=%s", document_id)
    return Response(status_code=204)
