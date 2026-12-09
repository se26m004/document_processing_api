from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_api_key
from app.db import get_session
from app.models import ApiKey
from app.schemas import ErrorInfo, JobResponse
from app.services.documents import get_own_job
from app.services.job_errors import message_for
from app.services.processing import expire_if_stale

router = APIRouter(prefix="/v1/jobs", tags=["jobs"])


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: str,
    api_key: ApiKey = Depends(require_api_key),
    session: Session = Depends(get_session),
) -> JobResponse:
    job = get_own_job(session, job_id, api_key)
    expire_if_stale(session, job)
    error = ErrorInfo(code=job.error_code, message=message_for(job.error_code)) if job.error_code else None
    return JobResponse(job_id=job.id, document_id=job.document_id, status=job.status, error=error)
