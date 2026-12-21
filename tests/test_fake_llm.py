"""Unit-Tests für den regelbasierten Fake-Provider.

Der Fake ist Testdouble *und* Demo-Provider. Fehler darin verfälschen jeden Integrationstest,
deshalb wird er unabhängig gegen bekannte Rechnungstexte geprüft.
"""

import json

import pytest

from app.llm.fake import FakeLLMClient, _parse_amount, _parse_date
from app.services.extraction import InvoiceFields


def _extract(text: str) -> dict:
    raw = FakeLLMClient().generate_json("", [{"role": "user", "content": f"<document>\n{text}\n</document>"}], {})
    return json.loads(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("100,00", 100.0), ("1.234,56", 1234.56), ("1,234.56", 1234.56), ("119.", 119.0), ("0,5", 0.5), ("12", 12.0)],
)
def test_parse_amount_handles_de_and_en_formats(raw, expected):
    assert _parse_amount(raw) == expected


@pytest.mark.parametrize(("raw", "expected"), [("30.09.2026", "2026-09-30"), ("1.2.2026", "2026-02-01"), ("2026-01-05", "2026-01-05")])
def test_parse_date_returns_iso(raw, expected):
    assert _parse_date(raw) == expected


def test_english_invoice_with_subtotal_uses_total_as_gross():
    # Gefunden bei der Edge-Case-Analyse: "Total" steckt auch in "Subtotal".
    fields = _extract("ACME Ltd\nInvoice No: INV-7\nDate: 2026-03-01\nSubtotal: 100.00 USD\nVAT 20%: 20.00\nTotal: 120.00")
    assert fields["net_amount"] == 100.0
    assert fields["tax_amount"] == 20.0
    assert fields["gross_amount"] == 120.0
    assert fields["currency"] == "USD"
    assert fields["supplier"] == "ACME Ltd"


def test_output_always_matches_schema():
    InvoiceFields.model_validate_json(json.dumps(_extract("irgendein Text ohne Felder")))


def test_empty_document_gives_all_null():
    fields = _extract("")
    assert all(value is None for value in fields.values())
