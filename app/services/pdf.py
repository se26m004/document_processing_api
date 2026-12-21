import io

from pypdf import PdfReader

PDF_MAGIC = b"%PDF-"


class DocumentError(Exception):
    """Das hochgeladene Dokument kann nicht verarbeitet werden (Code siehe US-01)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _open(data: bytes) -> PdfReader:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise DocumentError("unreadable_document", "Password-protected PDFs are not supported.")
        _ = len(reader.pages)  # erzwingt das Parsen der Seitenstruktur
        return reader
    except DocumentError:
        raise
    except Exception as exc:  # pypdf wirft bei kaputten Dateien sehr unterschiedliche Fehler (B-03)
        raise DocumentError("unreadable_document", "The uploaded file could not be read as a valid PDF.") from exc


def _text_of(reader: PdfReader) -> str:
    try:
        return "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    except Exception as exc:
        raise DocumentError("unreadable_document", "The text of the PDF could not be extracted.") from exc


def extract_text(data: bytes) -> str:
    return _text_of(_open(data))


def validate_pdf(data: bytes, max_pages: int) -> int:
    """Prüft ein hochgeladenes PDF und gibt die Seitenzahl zurück.

    Reihenfolge entspricht US-01: Dateityp (Magic Bytes) → lesbar → Seitenlimit → Textebene.
    """
    if not data.startswith(PDF_MAGIC):
        raise DocumentError("unsupported_media_type", "Only PDF files are supported.")

    reader = _open(data)
    page_count = len(reader.pages)
    if page_count > max_pages:
        raise DocumentError("too_many_pages", f"The document has {page_count} pages, the limit is {max_pages}.")
    if not _text_of(reader):
        raise DocumentError("no_text_layer", "The PDF contains no extractable text (scanned documents are not supported).")
    return page_count
