"""Erzeugt synthetische Text-PDFs für Demo und Tests (keine echten Kundendaten).

    python -m scripts.make_sample_invoice samples/invoice.pdf
"""

import sys
from pathlib import Path

SAMPLE_INVOICE = [
    "Muster GmbH",
    "Hauptstrasse 1, 1010 Wien",
    "",
    "RECHNUNG",
    "Rechnungsnummer: RE-2026-0042",
    "Rechnungsdatum: 30.09.2026",
    "",
    "Beratungsleistung September        100,00 EUR",
    "",
    "Nettobetrag:   100,00 EUR",
    "USt 19 %:       19,00 EUR",
    "Gesamtbetrag:  119,00 EUR",
]


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(pages: list[list[str]]) -> bytes:
    """Baut ein minimales, gültiges PDF mit einer Textzeile je Eintrag."""
    objects: list[bytes] = []
    page_ids = [3 + 2 * i for i in range(len(pages))]

    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode())
    font_id = 3 + 2 * len(pages)

    for i, lines in enumerate(pages):
        content = "BT /F1 11 Tf 14 TL 60 780 Td " + " ".join(f"({_escape(line)}) Tj T*" for line in lines) + " ET"
        stream = content.encode("latin-1")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {page_ids[i] + 1} 0 R >>".encode()
        )
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")

    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode()
    return bytes(out)


def main() -> None:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "samples/invoice.pdf")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(build_pdf([SAMPLE_INVOICE]))
    print(f"Beispielrechnung geschrieben: {target}")


if __name__ == "__main__":
    main()
