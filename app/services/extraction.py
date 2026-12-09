from dataclasses import dataclass, field
from datetime import date

from pydantic import BaseModel, ConfigDict

from app.llm.base import LLMClient

SCHEMA_VERSION = "1.0"


class InvoiceFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invoice_number: str | None
    invoice_date: date | None
    supplier: str | None
    currency: str | None
    net_amount: float | None
    tax_amount: float | None
    gross_amount: float | None


SYSTEM_PROMPT = "Extract the invoice header data from the document and answer with JSON."


@dataclass
class Extraction:
    fields: dict
    warnings: list[str] = field(default_factory=list)
    model_version: str = ""


def extract_invoice(text: str, llm: LLMClient) -> Extraction:
    raw = llm.generate_json(SYSTEM_PROMPT, [{"role": "user", "content": text}], InvoiceFields.model_json_schema())
    invoice = InvoiceFields.model_validate_json(raw)

    warnings = []
    if invoice.net_amount and invoice.tax_amount and invoice.gross_amount:
        if invoice.net_amount + invoice.tax_amount != invoice.gross_amount:
            warnings.append("sum_mismatch")
    return Extraction(fields=invoice.model_dump(mode="json"), warnings=warnings, model_version=llm.model_version)
