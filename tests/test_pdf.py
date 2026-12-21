"""Unit-Tests für die PDF-Prüfung (US-01 AK3–AK5) ohne HTTP-Schicht."""

import io

import pytest
from pypdf import PdfReader, PdfWriter

from app.services.pdf import DocumentError, extract_text, validate_pdf
from scripts.make_sample_invoice import SAMPLE_INVOICE, build_pdf


def _code(data: bytes, max_pages: int = 5) -> str:
    with pytest.raises(DocumentError) as exc:
        validate_pdf(data, max_pages)
    return exc.value.code


def test_valid_pdf_returns_page_count():
    assert validate_pdf(build_pdf([["a"], ["b"]]), max_pages=5) == 2


@pytest.mark.parametrize("data", [b"", b"%PD", b"PK\x03\x04 zip", b" %PDF-1.4 leading space"])
def test_wrong_magic_bytes_are_unsupported(data):
    assert _code(data) == "unsupported_media_type"


def test_truncated_pdf_is_unreadable():
    data = build_pdf([SAMPLE_INVOICE])
    assert _code(data[: len(data) // 3]) in {"unreadable_document", "no_text_layer"}


def test_password_protected_pdf_is_unreadable():
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(build_pdf([SAMPLE_INVOICE]))))
    writer.encrypt(user_password="secret", algorithm="RC4-128")
    buffer = io.BytesIO()
    writer.write(buffer)
    assert _code(buffer.getvalue()) == "unreadable_document"


@pytest.mark.parametrize(("pages", "limit", "ok"), [(5, 5, True), (6, 5, False), (1, 1, True), (2, 1, False)])
def test_page_limit_boundary(pages, limit, ok):
    data = build_pdf([["text"]] * pages)
    if ok:
        assert validate_pdf(data, limit) == pages
    else:
        assert _code(data, limit) == "too_many_pages"


def test_page_limit_is_checked_before_text_layer():
    # Reihenfolge laut US-01: zu viele leere Seiten → too_many_pages, nicht no_text_layer
    assert _code(build_pdf([[]] * 6)) == "too_many_pages"


def test_whitespace_only_text_counts_as_no_text_layer():
    assert _code(build_pdf([["   "]])) == "no_text_layer"


def test_extract_text_returns_all_pages_in_order():
    text = extract_text(build_pdf([["Seite eins"], ["Seite zwei"]]))
    assert text.index("Seite eins") < text.index("Seite zwei")
