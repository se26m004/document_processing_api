# AI-Code-Review und Fehlerbehebung (Phase 4)

## 1. Durchführung

**Werkzeug:** Claude Code. Das Review lief als eigener Subagent in einer frischen Sitzung, mit reinem Lesezugriff und ohne Kenntnis der Entstehung des Codes oder einer eigenen Einschätzung. So reproduziert das Review nicht einfach die Annahmen, mit denen der Code generiert wurde.

**Umfang:** `app/` und `scripts/`, Abgleich mit `docs/requirements.md`, außerdem fehlende Testfälle in `tests/`.

**Prompt (wörtlich):**

> Do a systematic code review (read-only, do NOT edit files) of the Python FastAPI project at … (app/ and scripts/; requirements in docs/requirements.md, user stories US-01..US-11 with acceptance criteria). Check, per category: (1) potential bugs & logic errors, (2) error handling & input validation, (3) security, (4) code quality & maintainability, (5) unnecessary complexity & duplication. Also list missing test cases / edge cases not covered by tests/. For each finding give: ID (R-01...), category, file:line, description, concrete failure scenario, severity (high/medium/low), suggested fix. Be concrete; don't pad with generic advice.

**Ergebnis:** 16 Befunde (0 hoch, 8 mittel, 8 niedrig) und 11 Vorschläge für fehlende Tests.

**Prüfung:** Jeder Befund wurde gegen Code, Anforderungen oder ein kleines Reproduktionsskript geprüft, bevor er übernommen oder verworfen wurde. Unabhängig davon lief eine eigene Edge-Case-Analyse: Extraktion und Fake-Provider wurden gezielt mit ungewöhnlichen Eingaben aufgerufen (NaN/Infinity, englische Rechnung mit Subtotal, leeres Dokument).

## 2. Befunde und Bewertung

| ID | Kategorie | Befund (Kurz) | AI-Schwere | Bewertung | Ergebnis |
|-|-|-|-|-|-|
| R-01 | Bug | Wettlauf: Statusabfrage markiert Job als `timeout`, obwohl der Worker gerade `done` gesetzt hat; das Ergebnis wäre dann nie mehr abrufbar | mittel | **Korrekt.** Mit Test reproduziert (zwei Sessions) | behoben → B-05 |
| R-02 | Bug | `expire_stale_jobs()` vergleicht auf SQLite Zeitstempel mit und ohne Zeitzone und finde daher nie etwas | mittel | **Falsch.** Reproduktionsskript: ein 500 s alter Job wird korrekt abgelaufen (`expired: 1`). SQLAlchemy speichert auf SQLite beide Werte im gleichen Textformat | verworfen; als Regressionstest `test_worker_startup_expires_only_stale_processing_jobs` festgehalten |
| R-03 | Fehlerbehandlung | `_open` fängt nur 4 Exception-Typen, Textextraktion außerhalb des `try` → präpariertes PDF ergibt `500` statt `422` | mittel | **Plausibel.** pypdf wirft je nach Defekt sehr unterschiedliche Fehler; kein konkretes Beispiel-PDF gefunden | behoben → B-03 |
| R-04 | Sicherheit/Performance | `async`-Upload-Endpunkt ruft synchron pypdf und DB auf und blockiert den Event-Loop | mittel | **Korrekt.** Ein großes PDF blockiert alle parallelen Requests | behoben → B-04 |
| R-05 | Sicherheit | Middleware prüft nur den deklarierten `Content-Length`; ein Client könne 1 KB deklarieren und 1 GB senden | mittel | **Falsch.** Uvicorn (h11) liest genau `Content-Length` Bytes, überzählige Bytes sind ein Protokollfehler. Requests ohne Länge (chunked) lehnt die Middleware bereits mit `411` ab. Zusätzlich begrenzt `_read_limited` | verworfen |
| R-06 | Validierung | Nicht-numerischer `Content-Length` → `413` statt `400`; `411` für alle POSTs | mittel | **Teilweise korrekt.** `400` ist richtig. `411` für alle POSTs ist unproblematisch, weil es nur einen POST-Endpunkt gibt | teilweise behoben → B-06 |
| R-07 | Logik | Bei Server-Fallback antwortet evtl. ein anderes Modell, `model_version` nennt aber das angefragte | mittel | **Korrekt.** Verletzt NFR-12 (Reproduzierbarkeit) | behoben → B-08 |
| R-08 | Konfiguration | Default `LLM_PROVIDER=fake`: fehlt die Variable in Produktion, kommen stillschweigend Regex-Ergebnisse | mittel | **Berechtigtes Risiko, aber bewusste Entscheidung** (Demo und Tests ohne Key, README). `model_version` weist `fake-regex-1` aus | nicht geändert, in Grenzen dokumentiert |
| R-09 | Fehlerbehandlung | Antwort ohne Text-Block → `StopIteration` → `internal_error` | niedrig | **Korrekt** | behoben → B-07 |
| R-10 | Zuverlässigkeit | Nach Worker-Absturz wird eine erneut zugestellte Task übersprungen (Status `processing`), es gibt keinen Retry | niedrig | **Korrekt**, entspricht aber der Anforderung: US-03 AK3 verlangt `timeout`, nicht Neustart | nicht geändert (bekannte Grenze) |
| R-11 | Datenschutz | Schlägt das Löschen der Datei nach dem Commit fehl, bleibt das PDF liegen; Löschen bricht den LLM-Aufruf nicht ab | niedrig | **Korrekt, aber selten.** Das Ergebnis wird verworfen (getestet), der laufende Aufruf nicht abgebrochen | nicht geändert, dokumentiert |
| R-12 | Robustheit | Schlägt `commit()` nach `storage.save` fehl, bleibt eine verwaiste Datei | niedrig | **Korrekt**, sehr unwahrscheinlich | nicht geändert |
| R-13 | Validierung | Beträge als float ohne Vorzeichenprüfung; Währung erlaubt beliebige 3 Großbuchstaben | niedrig | **Teilweise.** Negative Beträge sind gewollt (Gutschriften). Den eigentlichen Fehler (NaN/Infinity) hat das Review **nicht** erkannt | siehe B-01 |
| R-14 | Fake-Provider | `"1.234"` wird als 1,234 gelesen; „Tax ID“ und `$` irgendwo im Text werden falsch erkannt | niedrig | **Teilweise.** Mehrdeutigkeit von „1.234“ ist ohne Kontext unlösbar. Den gravierenderen Fehler (Subtotal → falscher Bruttobetrag) hat das Review **nicht** erkannt | siehe B-02 |
| R-15 | Wartbarkeit | MB-Meldung doppelt gebaut; `checksum`/`mime_type` ungenutzt; Engine bei Import erzeugt | niedrig | **Korrekt, kosmetisch.** `checksum` ist für spätere Duplikaterkennung vorgesehen | nicht geändert |
| R-16 | Validierung | `manage_keys` mit Label > 100 Zeichen wirft auf PostgreSQL einen Fehler (angegeben: „`scripts/manage_keys.py:1091`“) | niedrig | **Inhalt plausibel, Fundstelle erfunden:** die Datei hat 64 Zeilen | nicht geändert (Admin-Skript) |

**Vorgeschlagene fehlende Tests:** 9 von 11 übernommen (passwortgeschütztes PDF, `411` und `400`, Queue-Ausfall, `expire_stale_jobs`, Toleranzgrenze, `max_tokens` / leere Antwort / 429 / 529 / 400, Wettlauf, unbekannter Provider, `whoami`). Zwei waren falsch oder überflüssig:
- „Doppeltes Löschen → 404 und Job → 404 nach Löschen fehlen“: **Falsch.** Beides prüfte `test_delete_removes_document_result_and_file` schon in Phase 3.
- „Ergebnis gegen das veröffentlichte JSON-Schema validieren“: **Bereits vorhanden** (`InvoiceFields.model_validate` im Full-Flow-Test).

### Zusammenfassung der Bewertung

| | Anzahl |
|-|-|
| Korrekt und behoben | 6 (R-01, R-03, R-04, R-06 teilw., R-07, R-09) |
| Korrekt, bewusst nicht geändert | 6 (R-08, R-10, R-11, R-12, R-15, R-16) |
| Teilweise korrekt, eigentlichen Fehler verfehlt | 2 (R-13, R-14) |
| Falsch (False Positive) | 2 (R-02, R-05) |
| Halluzinierte Fundstelle | 1 (R-16) |
| Fehler, die das Review **nicht** gefunden hat | 2 (B-01, B-02) |

## 3. Behobene Fehler

Für B-01 bis B-09 gibt es einen Regressionstest; B-10 wird über den Testset-Lauf geprüft. Bis auf B-03 und B-04 schlagen diese Tests gegen den Code aus Phase 3 nachweislich fehl.

### B-01 – NaN/Infinity als Betrag führt zum Absturz (eigene Analyse)
- **Symptom:** Liefert das LLM `"net_amount": NaN`, endet der Job mit `internal_error`. Mit `Infinity` wird er `done`, aber das gespeicherte Ergebnis ist kein gültiges JSON (`inf`).
- **Ursache:** Pydantic akzeptiert beim JSON-Parsen standardmäßig `NaN` und `Infinity` als float. `check_sums` wandelt in `Decimal` um, und `abs(Decimal("NaN")) > tol` wirft `InvalidOperation`. Die Schema-Validierung war damit schwächer als angenommen.
- **Fix:** `ConfigDict(allow_inf_nan=False)` in `InvoiceFields`. Der Wert wird so zu einem normalen Schemafehler, mit Korrekturversuch und danach `extraction_invalid` (FR-08). Ursache und Symptom liegen an derselben Stelle, deshalb wird nicht `check_sums` abgesichert, sondern die Eingabe.
- **Test:** `test_extraction::test_non_finite_amounts_are_rejected` (NaN, Infinity, -Infinity).

### B-02 – Fake-Provider liest „Subtotal“ als Bruttobetrag (eigene Analyse)
- **Symptom:** Englische Rechnung mit `Subtotal: 100.00 … Total: 120.00` ergibt `gross_amount = 100`. Ein leeres Dokument ergibt `supplier = "</document>"`.
- **Ursache:** Das Regex `Total` trifft auch innerhalb von „Sub**total**“, und `re.search` nimmt den ersten Treffer. Beim Lieferanten wurde nur am öffnenden Tag geteilt.
- **Relevanz:** Der Fake ist Demo-Provider und Testdouble für alle Ende-zu-Ende-Tests. Die Tests aus Phase 3 nutzten nur die deutsche Beispielrechnung, deshalb blieb der Fehler unsichtbar.
- **Fix:** Negativer Lookbehind `(?<!Sub)Total`; Text zwischen `<document>` und `</document>`.
- **Tests:** `test_fake_llm.py` (eigenständige Tests des Fakes), `integration::test_inconsistent_english_invoice_yields_sum_warning`.

### B-03 – Defekte PDFs können `500` statt `422` auslösen (R-03)
- **Ursache:** `_open` fing nur `PdfReadError`, `ValueError`, `KeyError` und `TypeError`; `extract_text()` lief ganz ohne Fehlerbehandlung.
- **Fix:** Jeder Fehler beim Parsen und bei der Textextraktion wird zu `unreadable_document`.
- **Test:** Kein reproduzierendes PDF gefunden. Gekürzte und passwortgeschützte PDFs werden getestet (`test_pdf.py`), lösen aber auch schon im alten Code den richtigen Fehler aus. Der Fix ist defensiv.

### B-04 – Upload blockiert den Event-Loop (R-04)
- **Ursache:** `upload_document` ist `async` (wegen `await file.read`), rief aber `validate_pdf` (pypdf, CPU-lastig) und die synchrone DB-Session direkt auf. Während ein großes PDF geprüft wird, bedient der Server keinen anderen Request.
- **Fix:** Beide Aufrufe laufen über `run_in_threadpool`.
- **Test:** Funktional durch alle Upload-Tests abgedeckt. Das Nicht-Blockieren selbst ist nicht automatisiert getestet, weil ein Lasttest dafür nicht zuverlässig reproduzierbar wäre.

### B-05 – Timeout überschreibt fertigen Job (R-01)
- **Ursache:** `expire_if_stale` lud den Job, prüfte den Status im Python-Objekt und schrieb dann. Setzt der Worker dazwischen `done`, gewinnt der veraltete Zustand der Statusabfrage. Das Ergebnis liegt dann in der DB, ist aber nie abrufbar.
- **Fix:** Bedingtes `UPDATE … WHERE status = 'processing'` (atomar in der DB), danach `refresh`.
- **Test:** `test_processing::test_timeout_check_does_not_overwrite_job_finished_meanwhile`.

### B-06 – Nicht-numerischer `Content-Length` → 413 (R-06)
- **Fix:** `400 invalid_request`. Ein fehlerhafter Header ist eine ungültige Anfrage, keine zu große Datei.
- **Test:** `test_http_edge_cases::test_non_numeric_content_length_returns_400`.

### B-07 – Antwort ohne Text-Block → `internal_error` (R-09)
- **Fix:** `LLMUnavailableError`, der Fall läuft damit in die normale Wiederholungslogik (NFR-07).
- **Test:** `test_anthropic_provider::test_response_without_text_block_is_unavailable`.

### B-08 – `model_version` nennt das angefragte statt des antwortenden Modells (R-07)
- **Fix:** Das Modell wird aus `response.model` übernommen, sonst das konfigurierte.
- **Test:** `test_anthropic_provider::test_model_version_records_model_that_actually_answered`.

### B-09 – API-Key aus `.env` erreicht das SDK nicht (Lauf gegen das echte LLM)
- **Symptom:** Lokaler Start außerhalb von Docker, Key in `.env` → `TypeError: Could not resolve authentication method`.
- **Ursache:** `pydantic-settings` liest `.env` nur in das `Settings`-Objekt, nicht in die Umgebungsvariablen. Das Anthropic-SDK sucht den Key aber nur in `ANTHROPIC_API_KEY` der Umgebung. Im Docker-Stack fiel das nicht auf, weil Compose `env_file` als Umgebungsvariablen setzt. Alle Tests mocken den SDK-Client und konnten den Fehler deshalb nicht sehen.
- **Fix:** `Settings.anthropic_api_key` wird von der Factory explizit an den Client übergeben.
- **Test:** `test_units_misc::test_factory_passes_api_key_from_settings`.

### B-10 – Modell errechnet Netto und Steuer, die nicht auf der Rechnung stehen (Lauf gegen das echte LLM)
- Details in [`testing.md`](testing.md#54-genauigkeit-dauer-und-kosten-mit-dem-echten-llm-nfr-01-nfr-02-nfr-11). Behoben durch eine ausdrückliche Prompt-Regel (`invoice-v3`), geprüft durch den erneuten Lauf über alle 30 Rechnungen.

## 4. Lehren aus dem AI-Review

1. **Das Review war nützlich, aber nicht vollständig.** Die zwei Fehler mit der größten Wirkung auf das Ergebnis (B-01 Absturz, B-02 falscher Betrag) hat es nicht gefunden. Es streifte genau die richtigen Stellen (R-13 Beträge, R-14 Fake-Parser), blieb dort aber bei allgemeinen Hinweisen. Gefunden wurden beide Fehler erst durch tatsächliches Ausführen mit ungewöhnlichen Eingaben.
2. **Klingt plausibel ≠ ist richtig.** R-02 und R-05 sind sauber formuliert, enthalten konkrete Fehlerszenarien und sind trotzdem falsch. R-02 widerlegte ein 15-zeiliges Skript, R-05 das Wissen über das HTTP-Protokoll. Ohne Prüfung wären zwei unnötige „Fixes“ entstanden, R-05 mit eigenem ASGI-Byte-Zähler sogar mit neuem Fehlerrisiko.
3. **Fundstellen prüfen.** R-16 nennt Zeile 1091 in einer 64-Zeilen-Datei. Das Modell hat offenbar Zeilennummern aus mehreren Dateien vermischt.
4. **Schweregrade sind Vorschläge.** Die AI stufte R-05 (falsch) und R-08 (bewusste Entscheidung) als „mittel“ ein, aber R-09 (echter Fehler mit falschem Fehlercode) nur als „niedrig“.
5. **Testvorschläge der AI** überschätzten teils die Lücken (zwei vorgeschlagene Tests existierten bereits). Die übrigen waren brauchbar und haben die Abdeckung von `middleware.py`, `queue.py` und `factory.py` deutlich erhöht.
