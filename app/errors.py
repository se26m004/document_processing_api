from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    """Fachlicher Fehler, der als {"error": {"code", "message"}} beim Client ankommt."""

    def __init__(self, status_code: int, code: str, message: str, **extra):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.extra = extra


def error_body(code: str, message: str, **extra) -> dict:
    return {"error": {"code": code, "message": message}, **extra}


async def api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=error_body(exc.code, exc.message, **exc.extra))
