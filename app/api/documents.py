from collections.abc import Callable

from fastapi import APIRouter, Depends, File, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.auth import require_api_key
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import ApiKey, JobStatus
from app.queue import get_enqueuer
from app.schemas import ResultResponse, UploadResponse
from app.services import documents
from app.services.job_errors import message_for
from app.services.pdf import validate_pdf
from app.services.processing import expire_if_stale

router = APIRouter(prefix="/v1/documents", tags=["documents"])

CHUNK_SIZE = 1024 * 1024


async def _read_limited(file: UploadFile, limit: int) -> bytes:
    """Zweite Absicherung zusätzlich zur Middleware: nie mehr als das Limit einlesen."""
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
    # PDF-Parsing und DB-Zugriff sind synchron: im Threadpool ausführen, sonst blockiert der Event-Loop (B-04).
    page_count = await run_in_threadpool(validate_pdf, data, settings.max_pages)
    job = await run_in_threadpool(
        documents.create_document, session, api_key, file.filename or "document.pdf", data, page_count, enqueue
    )
    return UploadResponse(document_id=job.document_id, job_id=job.id, status=job.status)


@router.get("/{document_id}/result", response_model=ResultResponse)
def get_result(
    document_id: str,
    api_key: ApiKey = Depends(require_api_key),
    session: Session = Depends(get_session),
) -> ResultResponse:
    document = documents.get_own_document(session, document_id, api_key)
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
    documents.delete_document(session, documents.get_own_document(session, document_id, api_key))
    return Response(status_code=204)
