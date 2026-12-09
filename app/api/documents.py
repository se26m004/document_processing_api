import hashlib
import logging
from collections.abc import Callable

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app import storage
from app.auth import require_api_key
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import ApiKey, Document, Job
from app.queue import get_enqueuer
from app.schemas import UploadResponse
from app.services.pdf import validate_pdf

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
