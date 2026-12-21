"""Genauigkeitsmessung gegen das echte LLM (NFR-02, NFR-01, NFR-11). Manuell starten, kostet Geld.

    python -m scripts.make_testset testset/
    python -m scripts.evaluate_accuracy testset/ [--limit 30]

Nutzt dieselbe Pipeline wie der Worker (PDF-Text → extract_invoice) mit dem in .env
konfigurierten Provider. Vergleich normalisiert laut NFR-02.
"""

import argparse
import json
import statistics
import time
from pathlib import Path

from app.config import get_settings
from app.llm.factory import get_llm_client
from app.services.extraction import PROMPT_VERSION, ExtractionError, extract_invoice
from app.services.pdf import extract_text

REQUIRED = ["invoice_number", "invoice_date", "supplier", "currency", "gross_amount"]
OPTIONAL = ["net_amount", "tax_amount"]
# USD je Mio. Tokens (Input, Output), Stand Preisliste platform.claude.com/docs/en/about-claude/pricing
PRICES = {"claude-sonnet-5-5": (2.0, 10.0), "claude-opus-5-5": (5.0, 25.0), "claude-haiku-5-5": (1.0, 5.0)}


def normalize(field: str, value):
    if value is None:
        return None
    if field.endswith("_amount"):
        return round(float(value), 2)
    return str(value).strip().casefold()


class UsageCounter:
    def __init__(self, llm):
        self.llm, self.input, self.output, self.calls = llm, 0, 0, 0
        self.model_version = llm.model_version

    def generate_json(self, system, messages, schema):
        self.calls += 1
        try:
            return self.llm.generate_json(system, messages, schema)
        finally:
            usage = getattr(self.llm, "last_usage", None)
            if usage is not None:
                self.input += usage.input_tokens
                self.output += usage.output_tokens
            self.model_version = self.llm.model_version


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("testset", type=Path)
    parser.add_argument("--limit", type=int, default=30, help="Obergrenze Dokumente je Lauf (Budget, NFR-11)")
    args = parser.parse_args()

    truth = json.loads((args.testset / "ground_truth.json").read_text())
    names = sorted(truth)[: args.limit]
    llm = UsageCounter(get_llm_client())
    fields = REQUIRED + OPTIONAL
    hits = {f: 0 for f in fields}
    durations, rows = [], []

    for name in names:
        expected = truth[name]["fields"]
        start = time.monotonic()
        try:
            got = extract_invoice(extract_text((args.testset / name).read_bytes()), llm)
            actual, warnings, error = got.fields, got.warnings, None
        except ExtractionError as exc:
            actual, warnings, error = {}, [], exc.code
        durations.append(time.monotonic() - start)
        wrong = [f for f in fields if normalize(f, actual.get(f)) != normalize(f, expected[f])] if not error else fields
        for f in fields:
            hits[f] += f not in wrong
        rows.append({"doc": name, "tags": truth[name]["tags"], "seconds": round(durations[-1], 1), "error": error,
                     "warnings": warnings, "wrong": {f: [expected[f], actual.get(f)] for f in wrong}})
        print(f"{name}  {durations[-1]:5.1f}s  {'OK' if not wrong else 'FEHLER ' + ', '.join(wrong)}", flush=True)

    n = len(names)
    model = get_settings().llm_model
    price_in, price_out = PRICES.get(model, (0, 0))
    cost = llm.input / 1e6 * price_in + llm.output / 1e6 * price_out
    summary = {
        "model_version": llm.model_version, "documents": n,
        "per_field": {f: round(hits[f] / n, 3) for f in fields},
        "required_micro": round(sum(hits[f] for f in REQUIRED) / (n * len(REQUIRED)), 3),
        "seconds_median": round(statistics.median(durations), 1), "seconds_max": round(max(durations), 1),
        "llm_calls": llm.calls, "tokens_in": llm.input, "tokens_out": llm.output,
        "cost_usd_total": round(cost, 4), "cost_usd_per_doc": round(cost / n, 5),
    }
    out = args.testset / f"results_{PROMPT_VERSION}.json"
    out.write_text(json.dumps({"summary": summary, "documents": rows}, indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
