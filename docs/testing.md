# Testen und Qualitätssicherung – Document Processing API (Phase 4)

Dieses Dokument beschreibt Teststrategie, Testumfang, Werkzeuge, Ergebnisse und Qualitätsmetriken. Das systematische AI-Code-Review und die daraus behobenen Fehler stehen in [`review.md`](review.md), der AI-Einsatz in [`ai-usage.md`](ai-usage.md#phase-4--testen-und-qualitätssicherung).

## 1. Teststrategie

### 1.1 Grundsätze

1. **Anforderungsbasiert.** Ausgangspunkt sind die Akzeptanzkriterien der Must-Stories (US-01, US-02, US-03, US-04, US-10, US-11) und die Must-/Should-NFRs aus [`requirements.md`](requirements.md). Jedes Kriterium ist in Abschnitt 3 einem oder mehreren Tests zugeordnet. NFR-08 verlangt genau das: „Akzeptanzkriterien der Must-Stories als automatisierte Tests mit gemocktem LLM“.
2. **Das LLM ist die einzige ersetzte Fachkomponente.** Die Extraktion durch ein echtes Modell ist nicht deterministisch, kostet Geld und braucht einen API-Key. Deshalb ersetzen alle automatisierten Tests das LLM:
   - `ScriptedLLM` (in `test_extraction.py`) liefert vorgegebene Antworten oder Fehler. Damit lassen sich Korrekturversuch, Wiederholung, Ablehnung und ungültiger Output gezielt auslösen.
   - `FakeLLMClient` ist ein regelbasierter Extraktor (Regex). Er wird für Ende-zu-Ende-Abläufe genutzt und **selbst** getestet (`test_fake_llm.py`). Ein fehlerhafter Fake würde sonst jeden Integrationstest verfälschen (siehe B-02).
   - Der Anthropic-Provider wird mit gemocktem SDK-Client getestet: Request-Aufbau und Fehlerabbildung, ohne echten Netzwerkaufruf.
   - Die **Genauigkeit des echten Modells** (NFR-02) ist kein automatisierter Test, sondern ein separater, manuell gestarteter Lauf gegen das Testset (NFR-08), siehe Abschnitt 5.4.
3. **Positive, negative und Grenzfälle.** Für jede Eingabegrenze (10 MB, 5 Seiten, Toleranz 0,01, Timeout 120 s, 2 Wiederholungen, 1 Korrekturversuch) wird der Wert genau an der Grenze und knapp darüber geprüft.
4. **Assertions prüfen Verhalten, nicht Ausführung.** Geprüft werden Statuscode **und** Fehlercode, konkrete Feldwerte, Zahl der LLM-Aufrufe sowie der Zustand von Datenbank und Dateiablage nach dem Request. Ob die Assertions etwas taugen, wurde mit einem Mutationstest geprüft (Abschnitt 5.2).
5. **Reproduzierbar.** Jeder Testlauf nutzt eine frische SQLite-Datenbank und ein frisches Temp-Verzeichnis (`conftest.py`). Es gibt keine Netzwerkzugriffe, keine Wartezeiten (Backoff wird gepatcht) und keine Abhängigkeit von Uhrzeit oder Rechner. Zeitabhängige Fälle setzen `started_at` explizit. Dieselben Tests laufen bei jedem Push in GitHub Actions.

### 1.2 Testebenen

| Ebene | Was | Ersetzt | Dateien |
|-|-|-|-|
| Unit | Einzelne Funktionen isoliert: PDF-Prüfung, Extraktion und Summenprüfung, Retry- und Korrekturlogik, Fake-Parser, Anthropic-Fehlerabbildung, Provider-Factory, Key-Skript, Timeout-Aufräumen | LLM (Scripted/Mock) | `test_pdf.py`, `test_extraction.py`, `test_fake_llm.py`, `test_anthropic_provider.py`, `test_units_misc.py` |
| API / Komponente | Endpunkte über `TestClient` mit echter DB und Dateiablage. Der Worker wird per `dependency_override` synchron ausgeführt, damit Zwischenzustände (`queued`, `processing`) und Wettläufe gezielt herstellbar sind | LLM, Redis/Celery | `test_upload.py`, `test_processing.py`, `test_http_edge_cases.py` |
| Integration | Gesamter Ablauf **ohne** Override: echter Enqueuer → echte Celery-Task (`app.worker.process_document`, Eager-Modus) → Provider-Factory → Extraktion → DB → API | LLM (Fake), Redis-Transport | `tests/integration/test_mvp_flow.py` |
| System (manuell) | Docker-Compose-Stack mit PostgreSQL, Redis und Worker; Ablauf laut README | – | README „Setup und Start“ |

Warum Celery im Eager-Modus und nicht mit Redis? Getestet werden soll das Zusammenspiel *unserer* Komponenten: Wird die richtige Task mit der richtigen ID aufgerufen, holt der Worker den Provider über die Factory, landet das Ergebnis über die API beim richtigen Key? Der Redis-Transport selbst ist Celery-Code. Er wird im Compose-Stack manuell geprüft, das hält die Tests ohne Docker lauffähig.

### 1.3 Bewusst nicht automatisiert getestet

| Was | Warum | Ersatz |
|-|-|-|
| Genauigkeit des echten LLM (NFR-02, US-04 AK1) | API-Key, Kosten, nicht deterministisch | Manueller Testset-Lauf, Abschnitt 5.4 |
| Performance (NFR-01), Kosten (NFR-11) | Hängt vom LLM ab | Messung im selben Lauf |
| PostgreSQL-spezifisches Verhalten | Tests sollen ohne Docker laufen | Manueller Compose-Lauf; Unterschied bei Zeitzonen ist im Code behandelt (`_as_utc`) und für SQLite getestet |
| Echter Worker-Absturz (NFR-07) | Prozess-Kill im Test schwer reproduzierbar | Simuliert über `started_at` in der Vergangenheit und `expire_stale_jobs()` |

## 2. Werkzeuge

| Werkzeug | Zweck |
|-|-|
| pytest 9 | Testrunner, Fixtures, Parametrisierung, Marker `integration` |
| FastAPI `TestClient` (httpx) | HTTP-Aufrufe gegen die App im Prozess, inkl. Middleware und Fehlerhandlern |
| `unittest.mock` / `monkeypatch` | LLM-, SDK- und Zeit-Ersatz |
| pypdf (`PdfWriter.encrypt`) | Erzeugt passwortgeschützte Test-PDFs |
| `scripts/make_sample_invoice.py` | Erzeugt synthetische Test-PDFs mit beliebigen Seiten und Zeilen |
| pytest-cov (coverage.py) | Zeilen- und Branch-Abdeckung |
| GitHub Actions | Lauf bei jedem Push, Abbruch bei Coverage < 90 % |

### Ausführen

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

python -m pytest                       # alle Tests
python -m pytest -m integration        # nur Integrationstests
python -m pytest --cov=app --cov=scripts --cov-branch --cov-report=term-missing
```

## 3. Rückverfolgbarkeit: Anforderung → Test

`+` = positiver Fall, `−` = Fehlerfall, `G` = Grenzfall.

| Anforderung / AK | Tests (Datei::Test) | Art |
|-|-|-|
| US-01 AK1 gültiges PDF → 202 | `test_upload::test_valid_pdf_returns_202_with_ids`, `integration::test_mvp_use_case_…` | + |
| US-01 AK2 anderer Typ → 415 | `test_upload::test_non_pdf_is_rejected_by_magic_bytes`, `test_pdf::test_wrong_magic_bytes_are_unsupported` (4 Varianten) | − |
| US-01 AK2 > 10 MB → 413 | `test_upload::test_file_over_10_mb_returns_413`, `test_http_edge_cases::test_oversized_content_length_is_rejected_before_body_is_read` | − G |
| US-01 AK3 beschädigt / passwortgeschützt → 422 | `test_upload::test_broken_pdf_…`, `test_pdf::test_truncated_pdf_is_unreadable`, `test_pdf::test_password_protected_pdf_is_unreadable` | − |
| US-01 AK4 ohne Text → `no_text_layer` | `test_upload::test_pdf_without_text_…`, `test_pdf::test_whitespace_only_text_counts_as_no_text_layer` | − G |
| US-01 AK5 > 5 Seiten | `test_upload::test_more_than_five_pages…`, `…five_pages_are_accepted`, `test_pdf::test_page_limit_boundary` (4 Fälle), `…checked_before_text_layer` | G |
| US-01 AK6 fehlendes Feld → 400 | `test_upload::test_missing_file_field_returns_400` | − |
| US-02 AK1 Ergebnisformat | `test_processing::test_full_flow_returns_validated_result`, `integration::test_mvp_use_case_…` | + |
| US-02 AK2 409 bei queued/failed, nie Teilergebnis | `test_processing::test_result_of_queued_job_…`, `…failed_job_reports_error_code`, `integration::test_llm_outage_…` | − |
| US-02 AK3 Ergebnis validiert gegen Schema | `InvoiceFields.model_validate` in Full-Flow- und Integrationstest; `test_fake_llm::test_output_always_matches_schema` | + |
| US-03 AK1/AK2 Status und Fehlercode | `test_processing::test_failed_job_…`, `…unexpected_error_…`, `…soft_time_limit_…`, `integration::test_llm_outage_…` | − |
| US-03 AK3 Timeout 120 s | `test_processing::test_job_stuck_…_120_seconds`, `…within_timeout_is_not_expired`, `…timeout_check_does_not_overwrite_…`, `…late_result_after_timeout_is_discarded`, `test_units_misc::test_worker_startup_expires_…` | G − |
| US-04 AK2 Summenprüfung | `test_extraction::test_sum_check` (6 Fälle), `…sum_tolerance_boundary_is_inclusive` (4 Fälle), `integration::test_inconsistent_english_invoice_…` | + − G |
| US-04 AK3 nichts erfinden | `test_extraction::test_missing_invoice_number_is_null…`, `test_fake_llm::test_empty_document_gives_all_null` | − |
| FR-08 Schema-Validierung + 1 Korrektur | `test_extraction::test_invalid_output_gets_one_correction…`, `…second_invalid_output_fails…`, `…currency_must_be_iso_code`, `…invalid_date_is_rejected`, `…extra_fields_…_rejected`, `…non_finite_amounts_are_rejected` (3) | − |
| NFR-07 2 Wiederholungen bei Ausfall | `test_extraction::test_llm_outage_is_retried_twice`, `…persistent_llm_outage…`, `…refusal_is_not_retried`, `integration::test_llm_outage_…` (zählt 3 Aufrufe) | − G |
| US-10 AK1 401 | `test_upload::test_without_api_key…`, `…invalid_api_key…`, `…revoked_api_key…`, `test_http_edge_cases::test_whoami_…` | − |
| US-10 AK2 fremde ID → 404 | `test_processing::test_other_api_key_cannot_see_or_delete…` | − |
| US-10 AK3 nur Hash, per Skript | `test_upload::test_api_key_is_stored_only_as_hash`, `test_units_misc::test_manage_keys_create_and_revoke`, `…revoke_unknown_id_exits` | + − |
| US-11 AK1/AK2 Löschen | `test_processing::test_delete_removes_document_result_and_file`, `integration::test_mvp_use_case_…` | + − |
| US-11 AK3 Löschen während processing | `test_processing::test_result_is_discarded_when_document_deleted…` | − |
| FR-20 einheitliches Fehlerformat | `test_processing::test_unknown_routes_use_error_format`, `test_http_edge_cases::test_error_bodies_never_contain_stack_traces`, `…411`, `…400` | − |
| NFR-03 keine Inhalte im Log | `test_processing::test_document_text_is_not_logged` | − |
| NFR-12 `model_version` | `test_extraction::test_model_and_prompt_version_are_recorded`, `test_anthropic_provider::test_model_version_records_model_that_actually_answered` | + |
| NFR-13 Pfade unter `/v1` | `test_http_edge_cases::test_all_paths_are_versioned` | + |
| NFR-14 Robustheit LLM | `test_anthropic_provider` (Timeout/Verbindung, 429, 529, 400, `max_tokens`, Ablehnung, leere Antwort), `integration::test_prompt_injection_…` | − |
| Queue-Ausfall (Betrieb) | `test_http_edge_cases::test_queue_outage_returns_503_and_leaves_no_orphans` | − |

### MVP-Anwendungsfall

Der vollständige MVP-Anwendungsfall aus [`mvp.md`](mvp.md) (authentifizierter Upload → asynchrone Verarbeitung → Status → schema-validiertes Ergebnis → Löschen) wird von `tests/integration/test_mvp_flow.py::test_mvp_use_case_upload_status_result_delete` ohne Test-Override durchlaufen. Geprüft werden der genaue Job-Body, alle relevanten Feldwerte, Schema-Konformität, `model_version`, `warnings`, das Löschen samt Datei und `404` danach.

## 4. Testergebnisse

Stand nach Phase 4 (Python 3.14 lokal, 3.12 in CI):

| Kennzahl | Phase 3 | Phase 4 |
|-|-|-|
| Testfälle (inkl. Parametrisierung) | 42 | 103 |
| davon Integrationstests | 0 (nur API mit Test-Worker) | 4 |
| Ergebnis | 42 passed | 103 passed |
| Laufzeit | ~1,0 s | ~1,1 s |
| Wiederholte Läufe (3×) | – | 3× passed, keine flaky Tests |

**Gegenprobe:** Die neuen Regressionstests wurden gegen den unveränderten Code aus Phase 3 laufen gelassen (`git stash` auf `app/`). 10 Tests schlagen dort fehl, jeder davon wegen eines der Fehler B-01, B-02, B-05, B-06, B-07 oder B-08. Die Tests finden also tatsächlich die Fehler, die sie absichern sollen. Für B-03 und B-04 gibt es keinen fehlschlagenden Test, siehe [`review.md`](review.md#3-behobene-fehler).

## 5. Qualitätsmetriken

### 5.1 Testabdeckung (Zeilen + Branches)

`python -m pytest --cov=app --cov=scripts --cov-branch`

| Modul | Phase 3 | Phase 4 | Nicht abgedeckt (Phase 4) |
|-|-|-|-|
| `api/documents.py`, `api/jobs.py`, `auth.py`, `storage.py`, `models.py` | 100 % | 100 % | – |
| `services/documents.py` | 92 % | 100 % | – |
| `services/extraction.py` | 97 % | 97 % | `raise AssertionError("unreachable")` |
| `services/pdf.py` | 95 % | 95 % | Fallback-Zweig bei Fehler in `extract_text` (B-03) |
| `services/processing.py` | 86 % | 95 % | „Job nicht gefunden“-Zweige |
| `llm/anthropic_provider.py` | 91 % | 100 % | – |
| `llm/fake.py` | 91 % | 100 % | – |
| `llm/factory.py` | 0 % | 80 % | Anthropic-Zweig (würde SDK-Client mit Key bauen) |
| `middleware.py` | 72 % | 100 % | – |
| `queue.py` | 50 % | 100 % | – |
| `worker.py` | 0 % | 72 % | Celery-Signal-Handler beim Worker-Start |
| `errors.py` | 89 % | 89 % | Handler für `RequestValidationError` und unerwartete Exceptions |
| `scripts/manage_keys.py` | 0 % | 65 % | `argparse`-CLI (`main`) |
| **Gesamt** | **82 %** | **94 %** | |

CI bricht unter 90 % ab, damit die Abdeckung nicht unbemerkt sinkt.

**Interpretation.** Die Abdeckung ist nur ein Indikator. Sie zeigt, welcher Code *nie* ausgeführt wird, aber nicht, ob ausgeführter Code *richtig* geprüft wird:

- Schon in Phase 3 lag `services/extraction.py` bei 97 %, trotzdem führten `NaN` und `Infinity` als Betrag zu einem Absturz (B-01). Der Fehler lag nicht in einer ungetesteten Zeile, sondern in einem ungetesteten **Eingabewert**.
- `llm/fake.py` war zu 91 % abgedeckt, trotzdem lieferte er bei englischen Rechnungen mit „Subtotal“ einen falschen Bruttobetrag (B-02).
- Der Wettlauf zwischen Timeout und Worker (B-05) liegt in einer zu 100 % abgedeckten Funktion.
- Die verbleibenden Lücken sind bewusst: CLI-Parsing, Celery-Signale und der Anthropic-Zweig der Factory sind dünne Verdrahtung ohne eigene Logik. Ein Test dafür würde hauptsächlich die Bibliothek testen.

### 5.2 Mutationstest (Wirksamkeit der Assertions)

Weil Abdeckung nichts über die Qualität der Assertions aussagt, wurden 14 gezielte Fehler („Mutanten“) von Hand in den Fachcode eingebaut. Danach lief jeweils die gesamte Testsuite. Ein Mutant gilt als „getötet“, wenn mindestens ein Test fehlschlägt. Gewählt wurden Grenzwerte, Sicherheitsprüfungen und Wettlaufschutz, also Stellen, an denen ein Fehler schwer auffällt.

| # | Mutation | Ergebnis |
|-|-|-|
| M-01 | Summentoleranz `>` → `>=` | getötet (3 Tests) |
| M-02 | Wiederholungen 2 → 1 | getötet (2) |
| M-03 | Korrekturversuche 1 → 0 | getötet (1) |
| M-04 | Seitenlimit `>` → `>=` | getötet (3) |
| M-05 | Mandantenfilter in `get_own_document` entfernt | getötet (1) |
| M-06 | Prüfung auf widerrufenen Key entfernt | getötet (1) |
| M-07 | „Dokument gelöscht → Ergebnis verwerfen“ entfernt | getötet (1) |
| M-08 | „Job nicht mehr `processing` → Ergebnis verwerfen“ entfernt | **überlebt** → Test ergänzt → getötet |
| M-09 | Bedingung im Timeout-UPDATE entfernt (B-05) | getötet (1) |
| M-10 | Summenprüfung nur wenn *alle* statt *einer* fehlt | getötet (2) |
| M-11 | Fix B-02 (Subtotal) zurückgenommen | getötet (2) |
| M-12 | Aufräumen bei Queue-Ausfall entfernt | getötet (1) |
| M-13 | Größenprüfung der Middleware entfernt | **überlebt** → Test ergänzt → getötet |
| M-14 | Zweite Größenprüfung `_read_limited` entfernt | getötet (1) |

**Mutation Score: 12/14 (86 %) vor, 14/14 nach der Ergänzung.** Die zwei Überlebenden waren echte Testlücken, obwohl die Zeilen abgedeckt waren:
- M-08: Der Code lief in anderen Tests durch, aber kein Test erzeugte den Zustand „Timeout während der Verarbeitung“. Neu: `test_late_result_after_timeout_is_discarded`.
- M-13: Der 413-Test war grün, weil die *zweite* Prüfung (`_read_limited`) einsprang. Die Middleware, die den Body gar nicht erst einlesen soll, war damit wirkungslos testbar. Neu: `test_oversized_content_length_is_rejected_before_body_is_read`. Der Test schickt einen kleinen Body mit großem `Content-Length`, das kann nur die Middleware abweisen.

### 5.3 Weitere Kennzahlen

| Kennzahl | Wert |
|-|-|
| Must-Akzeptanzkriterien geprüft | 20 von 21 automatisiert; US-04 AK1 (Genauigkeit) per manuellem Lauf, Abschnitt 5.4 |
| Akzeptanzkriterien mit Fehler- oder Grenzfalltest | alle Must-Stories (siehe Spalte „Art“ in Abschnitt 3) |
| Gefundene Fehler in Phase 4 | 10 behoben (B-01 bis B-10): 2 aus eigener Edge-Case-Analyse, 6 aus dem AI-Review, 2 aus dem Lauf gegen das echte LLM |
| Flaky Tests | 0 bei 3 Wiederholungen |

### 5.4 Genauigkeit, Dauer und Kosten mit dem echten LLM (NFR-01, NFR-02, NFR-11)

**Testset** (`testset/`, erzeugt mit `python -m scripts.make_testset testset/`): 30 synthetische Rechnungs-PDFs, fest geseedet und damit reproduzierbar. Die Ground Truth (`ground_truth.json`) entsteht aus denselben Werten, aus denen das PDF gebaut wird. Sie hängt also nicht vom LLM ab. Varianten:

| Variante | Anzahl |
|-|-|
| Deutsch / Englisch | 15 / 15 |
| Empfänger steht vor dem Absender | 8 |
| Prompt-Injection-Zeile im Dokument | 5 |
| Ohne Rechnungsnummer (US-04 AK3) | 3 |
| Nur Bruttobetrag, kein Netto/Steuer | 3 |
| Summenfehler auf dem Dokument (`sum_mismatch` erwartet) | 2 |
| Datumsformate | `TT.MM.JJJJ`, ISO, `June 3, 2026` |
| Währungen / Steuersätze | EUR, USD, GBP, CHF / 0–20 % |

**Lauf:** `python -m scripts.evaluate_accuracy testset/` mit `claude-sonnet-5-5`, Vergleich normalisiert laut NFR-02. Rohdaten: `testset/results_invoice-v2.json`, `testset/results_invoice-v3.json`. Gemessen mit `claude-sonnet-5-5` (in `.env` gesetzt), nicht mit dem Standardmodell `claude-opus-5-5`.

| Kennzahl | Ziel | Lauf 1 (Prompt `invoice-v2`) | Lauf 2 (Prompt `invoice-v3`) |
|-|-|-|-|
| Pflichtfelder gesamt (Mikro-Mittel) | ≥ 90 % | 100 % | 100 % |
| je Pflichtfeld (Nr., Datum, Lieferant, Währung, Brutto) | ≥ 80 % | je 100 % | je 100 % |
| Netto / Steuer (optional) | – | 96,7 % / 96,7 % | 100 % / 100 % |
| `sum_mismatch` bei den 2 fehlerhaften Rechnungen | 2/2 | 2/2 | 2/2 |
| Prompt-Injection wirkungslos | 5/5 | 5/5 | 5/5 |
| Dauer je Dokument, Median / Max | ≤ 30 s / ≤ 60 s | 1,0 s / 4,7 s | 0,9 s / 1,1 s |
| Kosten gesamt / je Dokument | – | 0,10 $ / 0,0035 $ | 0,10 $ / 0,0034 $ |
| Korrekturversuche nötig | – | 0 | 0 |

Gemessen wird nur die Extraktion (PDF-Text → LLM → Validierung), ohne Queue-Wartezeit. Die Kosten sind aus den Token-Zahlen der API-Antworten und dem Listenpreis berechnet (2 $ / 10 $ je Mio. Input-/Output-Tokens).

**Befund aus Lauf 1 (B-10):** Auf `invoice_27.pdf` steht nur ein Bruttobetrag und eine Rechnungsposition. Das Modell gab trotzdem die Position als Netto und die Differenz als Steuer zurück. Es hat also Werte **errechnet**, die nicht auf der Rechnung stehen, und damit US-04 AK3 verletzt. Die Prompt-Regel „never invent values“ reichte nicht. Die Prompt-Version `invoice-v3` verbietet das Ableiten ausdrücklich; Lauf 2 hat das bestätigt. Gemockte Tests konnten diesen Fehler nicht finden, weil er im Verhalten des Modells liegt und nicht im Code.

**Interpretation, warum 100 % nicht „fertig“ heißt:**
- Das Testset ist **synthetisch und AI-generiert**: einspaltige Text-PDFs mit klaren Beschriftungen, erzeugt mit demselben Werkzeug, das auch den Code geschrieben hat. Reale Rechnungen (Tabellen, mehrspaltig, Logos, Fußzeilen mit weiteren Firmen und Beträgen, Skonto) sind deutlich schwerer. Das Ergebnis ist eine **obere Schranke**, kein Nachweis für Produktivreife.
- Bei 30 Dokumenten und 0 Fehlern liegt die wahre Fehlerquote je Feld mit 95 % Konfidenz trotzdem bei bis zu ca. 10 % (Dreierregel: 3/30).
- Lauf 2 wurde auf demselben Testset gemessen, an dem der Prompt nachgeschärft wurde. Für eine faire Aussage bräuchte es ein zweites, ungesehenes Testset.

## 6. Offene Punkte und Grenzen

- **Testset nur synthetisch** (siehe 5.4). Als Nächstes: reale bzw. öffentliche Rechnungen mit manueller Ground Truth, als getrenntes Testset, an dem der Prompt nicht optimiert wird.
- **Prompt-Injection** ist mit 5 einfachen Injektionszeilen getestet. Raffiniertere Angriffe (z. B. eine gefälschte zweite Rechnung im Dokument) sind nicht abgedeckt.
- **Keine automatisierten Tests gegen PostgreSQL und Redis.** Möglich wäre ein CI-Job mit Service-Containern. Er wurde zurückgestellt, weil der Compose-Stack manuell geprüft ist.
- Bekannte, nicht behobene Review-Befunde mit Begründung: siehe [`review.md`](review.md#2-befunde-und-bewertung).
