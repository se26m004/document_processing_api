"""Lesbare Meldungen zu den Fehlercodes fehlgeschlagener Jobs (US-03 AK2)."""

MESSAGES = {
    "extraction_invalid": "The extracted data did not match the invoice schema.",
    "llm_unavailable": "The language model was not reachable.",
    "llm_refused": "The language model declined to process the document.",
    "timeout": "Processing took longer than the allowed time.",
    "unreadable_document": "The document could not be read.",
    "internal_error": "An unexpected error occurred during processing.",
}


def message_for(code: str) -> str:
    return MESSAGES.get(code, "Processing failed.")
