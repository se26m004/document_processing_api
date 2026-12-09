import io

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.errors import ApiError

PDF_MAGIC = b"%PDF-"


def _open(data: bytes) -> PdfReader:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ApiError(422, "unreadable_document", "Password-protected PDFs are not supported.")
        _ = len(reader.pages)  # erzwingt das Parsen der Seitenstruktur
        return reader
    except (PdfReadError, ValueError, KeyError, TypeError) as exc:
        raise ApiError(422, "unreadable_document", "The uploaded file could not be read as a valid PDF.") from exc


def extract_text(data: bytes) -> str:
    reader = _open(data)
    return "\n".join((page.extract_text() or "") for page in reader.pages).strip()


def validate_pdf(data: bytes, max_pages: int) -> int:
    """Prüft ein hochgeladenes PDF und gibt die Seitenzahl zurück.

    Reihenfolge entspricht US-01: Dateityp (Magic Bytes) → lesbar → Seitenlimit → Textebene.
    """
    if not data.startswith(PDF_MAGIC):
        raise ApiError(415, "unsupported_media_type", "Only PDF files are supported.")

    reader = _open(data)
    page_count = len(reader.pages)
    if page_count > max_pages:
        raise ApiError(422, "too_many_pages", f"The document has {page_count} pages, the limit is {max_pages}.")

    if not extract_text(data):
        raise ApiError(422, "no_text_layer", "The PDF contains no extractable text (scanned documents are not supported).")
    return page_count
