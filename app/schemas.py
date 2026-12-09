from pydantic import BaseModel


class UploadResponse(BaseModel):
    document_id: str
    job_id: str
    status: str
