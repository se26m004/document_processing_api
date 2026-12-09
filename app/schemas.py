from pydantic import BaseModel


class UploadResponse(BaseModel):
    document_id: str
    job_id: str
    status: str


class ErrorInfo(BaseModel):
    code: str
    message: str


class JobResponse(BaseModel):
    job_id: str
    document_id: str
    status: str
    error: ErrorInfo | None = None


class ResultResponse(BaseModel):
    document_id: str
    document_type: str
    schema_version: str
    model_version: str
    fields: dict
    warnings: list[str]
