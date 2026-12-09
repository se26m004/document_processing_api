import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.services.pdf import DocumentError

logger = logging.getLogger(__name__)

_HTTP_CODES = {404: "not_found", 405: "method_not_allowed", 413: "file_too_large"}


class ApiError(Exception):
    """Fachlicher Fehler, der als {"error": {"code", "message"}} beim Client ankommt."""

    def __init__(self, status_code: int, code: str, message: str, **extra):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.extra = extra


def error_response(status_code: int, code: str, message: str, **extra) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": {"code": code, "message": message}, **extra})


async def _api_error(_: Request, exc: ApiError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.message, **exc.extra)


# HTTP-Status je Dokumentfehler (US-01); alles andere ist 422.
_DOCUMENT_ERROR_STATUS = {"unsupported_media_type": 415}


async def _document_error(_: Request, exc: DocumentError) -> JSONResponse:
    return error_response(_DOCUMENT_ERROR_STATUS.get(exc.code, 422), exc.code, exc.message)


async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = _HTTP_CODES.get(exc.status_code, "http_error")
    return error_response(exc.status_code, code, str(exc.detail))


async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    fields = ", ".join(".".join(str(part) for part in err["loc"]) for err in exc.errors())
    return error_response(400, "invalid_request", f"Invalid request parameters: {fields}.")


async def _unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    # Details nur ins Log, nie an den Client.
    logger.exception("unhandled error")
    return error_response(500, "internal_error", "An unexpected error occurred.")


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error)
    app.add_exception_handler(DocumentError, _document_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(Exception, _unexpected_error)
