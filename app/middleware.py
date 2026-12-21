from starlette.types import ASGIApp, Receive, Scope, Send

from app.errors import error_response

# Spielraum für Multipart-Header und Boundary zusätzlich zur eigentlichen Datei.
MULTIPART_OVERHEAD = 64 * 1024


class UploadSizeLimitMiddleware:
    """Weist zu große Uploads ab, bevor der Body gelesen wird.

    FastAPI liest einen Multipart-Body vollständig (Temp-Datei), bevor der Endpunkt
    oder die Authentifizierung läuft. Ohne diese Prüfung könnte jeder Client beliebig
    große Dateien schicken. Requests ohne Content-Length werden für Uploads abgelehnt.
    """

    def __init__(self, app: ASGIApp, max_bytes: int):
        self.app = app
        self.max_body = max_bytes + MULTIPART_OVERHEAD

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] == "POST":
            headers = dict(scope["headers"])
            length = headers.get(b"content-length")
            if length is None:
                response = error_response(411, "length_required", "Content-Length header is required.")
                return await response(scope, receive, send)
            if not length.isdigit():
                response = error_response(400, "invalid_request", "Content-Length header is malformed.")
                return await response(scope, receive, send)
            if int(length) > self.max_body:
                limit_mb = (self.max_body - MULTIPART_OVERHEAD) // (1024 * 1024)
                response = error_response(413, "file_too_large", f"The file exceeds the limit of {limit_mb} MB.")
                return await response(scope, receive, send)
        await self.app(scope, receive, send)
