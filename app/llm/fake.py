"""Regelbasierter Ersatz für das LLM.

Erlaubt Demo und Tests ohne API-Key und ohne Kosten. Erkennt die gängigen
deutschen und englischen Beschriftungen auf einfachen Rechnungen.
"""

import json
import re

from app.llm.base import LLMClient

_LABELS = {
    "invoice_number": r"(?:Rechnungsnummer|Rechnungs-Nr\.?|Invoice (?:No\.?|Number))\s*:?\s*([A-Z0-9][\w\-/]*)",
    "invoice_date": r"(?:Rechnungsdatum|Datum|Invoice Date|Date)\s*:?\s*([0-9]{1,2}\.[0-9]{1,2}\.[0-9]{4}|[0-9]{4}-[0-9]{2}-[0-9]{2})",
    "net_amount": r"(?:Nettobetrag|Netto|Net amount|Subtotal)\s*:?\s*([0-9][0-9.,]*)",
    "tax_amount": r"(?:USt|MwSt|VAT|Tax)[^0-9\n]*(?:[0-9]+\s*%)?\s*:?\s*([0-9][0-9.,]*)",
    "gross_amount": r"(?:Gesamtbetrag|Bruttobetrag|(?<!Sub)Total|Gesamt)\s*:?\s*([0-9][0-9.,]*)",
}
_CURRENCIES = {"EUR": "EUR", "€": "EUR", "USD": "USD", "$": "USD", "CHF": "CHF", "GBP": "GBP"}


def _parse_amount(raw: str) -> float:
    raw = raw.rstrip(".,")
    if "," in raw and raw.rfind(",") > raw.rfind("."):  # 1.234,56
        raw = raw.replace(".", "").replace(",", ".")
    else:  # 1,234.56
        raw = raw.replace(",", "")
    return round(float(raw), 2)


def _parse_date(raw: str) -> str:
    if "." in raw:
        day, month, year = raw.split(".")
        return f"{year}-{int(month):02d}-{int(day):02d}"
    return raw


class FakeLLMClient(LLMClient):
    model_version = "fake-regex-1"

    def generate_json(self, system: str, messages: list[dict], schema: dict) -> str:
        text = messages[0]["content"]
        fields: dict = {name: None for name in _LABELS}
        for name, pattern in _LABELS.items():
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if not match:
                continue
            value = match.group(1)
            if name.endswith("_amount"):
                fields[name] = _parse_amount(value)
            elif name == "invoice_date":
                fields[name] = _parse_date(value)
            else:
                fields[name] = value

        document_lines = [line.strip() for line in text.split("<document>")[-1].split("</document>")[0].splitlines() if line.strip()]
        fields["supplier"] = document_lines[0] if document_lines else None
        fields["currency"] = next((code for token, code in _CURRENCIES.items() if token in text), None)
        return json.dumps(fields)
