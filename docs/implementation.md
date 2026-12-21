# Implementierung – Document Processing API (Phase 3)

Umgesetzt ist der MVP aus [`mvp.md`](mvp.md) auf Basis der Architektur aus [`architecture.md`](architecture.md): Upload einer PDF-Rechnung, asynchrone Extraktion mit LLM, Abruf des schema-validierten Ergebnisses und Löschen. Setup und Start: [`README.md`](../README.md#setup-und-start). Der KI-Einsatz ist in [`ai-usage.md`](ai-usage.md#phase-3--implementierung) dokumentiert.

## 1. Überblick

| Baustein | Technologie | Aufgabe |
|---|---|---|
| API | FastAPI, Pydantic v2 | Authentifizierung, Upload-Prüfung, Status, Ergebnis, Löschen, OpenAPI unter `/docs` |
| Worker | Celery | Verarbeitung der Jobs außerhalb des Upload-Requests |
| Queue | Redis | Übergabe der Job-IDs von der API an den Worker |
| Datenbank | PostgreSQL, SQLAlchemy 2 | API-Keys, Dokumente, Jobs, Ergebnisse; führende Quelle für den Job-Status |
| Dateiablage | Docker-Volume | Original-PDFs, Dateiname = Dokument-ID |
| PDF | pypdf | Seitenzahl, Verschlüsselung, Textextraktion |
| LLM | Anthropic SDK hinter eigener Schnittstelle | Extraktion der Rechnungsfelder als JSON |

Laufzeit: 11 direkte Abhängigkeiten, alle gepinnt in `requirements.txt`. Für Tests kommen nur `pytest`, `httpx` und `pytest-cov` dazu.

## 2. Ablauf einer Anfrage

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant DB as PostgreSQL
    participant Q as Redis
    participant W as Worker
    participant L as LLM

    C->>A: POST /v1/documents (PDF, X-API-Key)
    A->>A: Größe, Magic Bytes, Lesbarkeit, Seiten, Textebene prüfen
    A->>DB: Document + Job (queued)
    A->>Q: Job-ID
    A-->>C: 202 document_id, job_id
    Q->>W: Job-ID
    W->>DB: Status processing
    W->>W: Text aus PDF
    W->>L: Text zwischen <document>-Tags + JSON-Schema
    L-->>W: JSON
    W->>W: Schema-Validierung (1 Korrekturversuch), Summenprüfung
    W->>DB: Ergebnis, Status done (oder failed + Code)
    C->>A: GET /v1/jobs/{id}, GET /v1/documents/{id}/result
    C->>A: DELETE /v1/documents/{id}
```

## 3. Code-Struktur

```
app/
├── main.py              App, Router, Middleware, Fehlerbehandlung
├── api/documents.py     POST /v1/documents, GET …/result, DELETE
├── api/jobs.py          GET /v1/jobs/{id}
├── services/
│   ├── pdf.py           PDF prüfen und Text extrahieren (DocumentError)
│   ├── documents.py     Dokument anlegen, nach Besitzer suchen, löschen
│   ├── extraction.py    Rechnungsschema, Prompt, Validierung, Korrektur, Retries, Summenprüfung
│   ├── processing.py    Job-Ablauf im Worker, Timeout-Behandlung
│   └── job_errors.py    Meldungen zu Fehlercodes
├── llm/
│   ├── base.py          Schnittstelle LLMClient und Fehlerklassen
│   ├── anthropic_provider.py
│   ├── fake.py          regelbasierter Ersatz für Demo und Tests
│   └── factory.py       Auswahl über LLM_PROVIDER
├── worker.py            Celery-App und Task
├── models.py, db.py     Datenmodell und Datenbankverbindung
├── auth.py              API-Key prüfen (SHA-256-Hash)
├── middleware.py        Upload-Größe vor dem Lesen des Bodys prüfen
├── errors.py            einheitliches Fehlerformat
├── config.py            Einstellungen aus Umgebung/.env
└── storage.py           Dateiablage
```

Die Router übersetzen nur zwischen HTTP und Service-Funktionen. Die Fachlogik (`services/`) ist ohne HTTP und ohne Celery testbar; der Worker ruft nur `run_job()` auf.

## 4. Wesentliche technische Entscheidungen

**Upload-Prüfung synchron, Extraktion asynchron.** Dateityp, Lesbarkeit, Seitenlimit und Textebene werden schon beim Upload geprüft. So bekommt der Client sofort `415`/`422` (US-01) statt eines Jobs, der später scheitert. Nur der teure LLM-Teil läuft im Worker.

**Größenlimit vor dem Lesen des Bodys.** FastAPI liest einen Multipart-Body vollständig ein, bevor der Endpunkt (und die Authentifizierung) läuft. Eine Middleware prüft deshalb `Content-Length` und antwortet bei mehr als 10 MB sofort mit `413`; Uploads ohne `Content-Length` bekommen `411`. Im Endpunkt wird zusätzlich höchstens bis zum Limit gelesen.

**Datenbank als führende Quelle für den Status.** Redis transportiert nur Job-IDs. Status, Fehlercode und Zeitstempel stehen in PostgreSQL. Der Worker bestätigt Aufträge erst nach Abschluss (`acks_late`), damit sie bei einem Absturz nicht verloren gehen (NFR-07).

**Timeout (US-03 AK3).** Zwei Mechanismen: Celerys Soft Time Limit (120 s) beendet einen laufenden Job mit `timeout`. Jobs, die nach einem Worker-Absturz in `processing` hängen bleiben, werden beim nächsten Statusabruf und beim Start des Workers auf `failed`/`timeout` gesetzt. Ein Ergebnis, das danach noch eintrifft, wird verworfen.

**Löschen während der Verarbeitung (US-11 AK3).** Bevor der Worker ein Ergebnis speichert, prüft er, ob das Dokument noch existiert und der Job noch `processing` ist. Sonst wird das Ergebnis verworfen.

**LLM hinter einer Schnittstelle.** `LLMClient.generate_json()` ist die einzige Stelle, die den Anbieter kennt. Über `LLM_PROVIDER` wird zwischen `anthropic` und `fake` gewählt. Der Fake-Provider liest die Felder mit regulären Ausdrücken aus und macht Demo und CI unabhängig von API-Key, Kosten und Netzwerk.

**Strukturierte Ausgabe plus eigene Validierung.** Das JSON-Schema wird aus dem Pydantic-Modell `InvoiceFields` erzeugt und als `output_config.format` an das Modell gegeben. Das Ergebnis wird trotzdem mit Pydantic validiert, weil die Validierung unabhängig vom Anbieter gelten soll (FR-08). Bei ungültiger Antwort gibt es einen Korrekturversuch mit der Fehlerliste, danach `extraction_invalid`.

**Zwei Arten von Wiederholung.** Technische Fehler (Verbindung, 5xx, Rate Limit, Timeout) werden bis zu zweimal mit Backoff wiederholt, danach `llm_unavailable` (NFR-07). Eine Ablehnung durch das Modell wird nicht wiederholt (`llm_refused`). Die eingebauten Retries des SDK sind abgeschaltet, damit sich die beiden Ebenen nicht multiplizieren.

**Prompt-Injection (NFR-14).** Der Dokumenttext steht zwischen `<document>`-Tags; der System-Prompt erklärt ihn ausdrücklich zu Daten und verbietet erfundene Werte (`null`, US-04 AK3). Das ist eine Abschwächung, kein vollständiger Schutz; ein Test mit präpariertem Dokument gegen das echte Modell steht noch aus (Phase 4).

**Summenprüfung mit `Decimal`.** Netto + Steuer = Brutto wird mit `Decimal` und Toleranz 0,01 geprüft, und nur wenn alle drei Beträge vorhanden sind (FR-24). Ein Steuerbetrag von 0 wird mitgeprüft.

**Reproduzierbarkeit (NFR-12).** Jedes Ergebnis enthält `model_version` = Modell-ID + Prompt-Version (z. B. `claude-opus-5-5+invoice-v2`).

**Sicherheit.**
- API-Keys werden nur als SHA-256-Hash gespeichert und per Skript angelegt/widerrufen.
- Dokumente fremder Keys liefern `404`, nicht `403`; so ist nicht erkennbar, ob eine fremde ID existiert.
- Dateinamen auf der Platte sind die generierte Dokument-ID, nie der Upload-Name (kein Path Traversal).
- Logs enthalten nur IDs, Status, Fehlercodes und Feldnamen, keine Dokumentinhalte (per Test mit Marker-Text geprüft).
- Unerwartete Fehler gehen mit Details ins Log; der Client bekommt nur `internal_error`.
- Container laufen nicht als root. Zugangsdaten kommen ausschließlich aus `.env`.

## 5. Abweichungen von der geplanten Architektur

| Geplant ([`architecture.md`](architecture.md)) | Umgesetzt | Grund |
|---|---|---|
| Dokumentenspeicher lokal oder MinIO | Nur Docker-Volume | Für den MVP reicht ein Volume; `storage.py` kapselt den Zugriff, ein Wechsel zu S3/MinIO betrifft nur diese Datei |
| Reverse Proxy (Nginx/Traefik) für TLS | Nicht im Compose-Setup | Lokal nicht nötig; TLS ist laut NFR-03 Aufgabe des Deployments |
| Redis für Queue, Status-Updates und Cache | Redis nur als Queue | Status liegt transaktionssicher in PostgreSQL; ein Cache wird im MVP nicht gebraucht |
| `Document.status`, `Document.deleted_at` | Entfallen; Status nur am Job, Löschen ist endgültig | Zwei Status-Felder wären redundant; US-11 verlangt echtes Löschen, kein Soft Delete |
| `Job.timeout_seconds` je Job | Eine globale Einstellung `JOB_TIMEOUT_SECONDS` | Alle Jobs haben dasselbe Limit (120 s) |
| – | Zusätzlich `Document.page_count`, `Job.created_at` | Seitenzahl wird beim Upload ohnehin ermittelt; Erstellzeit für Nachvollziehbarkeit |
| Migrationen nicht festgelegt | `create_all()` beim Start | Schema ist im MVP stabil; vor einer Änderung am Schema wird Alembic eingeführt |
| NFR-14: Temperature 0 | Nicht gesetzt | Laut Anbieter-Dokumentation lehnt das eingesetzte Modell `temperature` mit einem Fehler ab. Stabilität kommt über das JSON-Schema und die Validierung |
| NFR-14: LLM-Timeout 20 s | 60 s, über `LLM_TIMEOUT_SECONDS` einstellbar | 20 s sind für ein Modell mit Reasoning knapp. Nachteil: Mit 60 s passen Korrekturversuch und Wiederholungen im ungünstigsten Fall nicht mehr in das Job-Limit von 120 s, der Job endet dann mit `timeout`. Der Wert wird beim Messlauf (Phase 4) festgelegt |
| Extrahierter Text wird gespeichert (US-11 nennt ihn beim Löschen) | Text wird nicht gespeichert, nur im Worker im Speicher gehalten | Weniger personenbezogene Daten; beim Löschen bleibt nichts übrig |

Zusätzliche Fehlercodes gegenüber dem API-Design: `411 length_required`, `503 queue_unavailable`, `llm_refused`, `internal_error`. Zusätzliche Endpunkte: `GET /v1/health` und `GET /v1/whoami` (Key prüfen ohne Upload).

## 6. Fehlercodes

| HTTP | Code | Wann |
|---|---|---|
| 400 | `missing_file` | Feld `file` fehlt |
| 400 | `invalid_request` | Request passt nicht zur API (z. B. `file` ist keine Datei) |
| 401 | `unauthorized` | Key fehlt, ist ungültig oder widerrufen |
| 404 | `not_found` | Unbekannte oder fremde ID, unbekannter Pfad |
| 405 | `method_not_allowed` | Falsche HTTP-Methode |
| 409 | `result_not_ready` | Ergebnis abgefragt, Job ist `queued` oder `processing` (Feld `status` in der Antwort) |
| 409 | *Job-Fehlercode* | Ergebnis abgefragt, Job ist `failed` |
| 411 | `length_required` | Upload ohne `Content-Length` |
| 413 | `file_too_large` | Datei über 10 MB |
| 415 | `unsupported_media_type` | Datei beginnt nicht mit `%PDF-` |
| 422 | `unreadable_document` | Beschädigt oder passwortgeschützt |
| 422 | `too_many_pages` | Mehr als 5 Seiten |
| 422 | `no_text_layer` | Kein extrahierbarer Text (z. B. Scan) |
| 500 | `internal_error` | Unerwarteter Fehler |
| 503 | `queue_unavailable` | Redis nicht erreichbar, Upload wurde zurückgerollt |

Fehlercodes fehlgeschlagener Jobs (`GET /v1/jobs/{id}` → `error.code`): `extraction_invalid`, `llm_unavailable`, `llm_refused`, `timeout`, `unreadable_document`, `internal_error`.

## 7. Abdeckung der Must-Anforderungen

| Anforderung | Umsetzung | Test |
|---|---|---|
| FR-01 Upload ≤ 10 MB, Seitenlimit, Fehlercodes | `api/documents.py`, `services/pdf.py`, `middleware.py` | `tests/test_upload.py` |
| FR-02 asynchron, persistent, Timeout | `worker.py`, `services/processing.py` | `test_processing.py` (Timeout-Tests) |
| FR-03 Statusabfrage | `api/jobs.py` | `test_full_flow…`, `test_failed_job…` |
| FR-04 Ergebnis als JSON, 409 | `api/documents.py` | `test_full_flow…`, `test_result_of_queued_job…` |
| FR-05 Textextraktion | `services/pdf.py` | `test_pdf_without_text…`, Flow-Test |
| FR-06 LLM-Extraktion Rechnung | `services/extraction.py`, `llm/` | `tests/test_extraction.py`, `test_anthropic_provider.py` |
| FR-08 Schema-Validierung, 1 Korrekturversuch | `services/extraction.py` | `test_invalid_output…`, `test_second_invalid…` |
| FR-24 Summenprüfung | `check_sums()` | `test_sum_check` (6 Fälle) |
| FR-11 API-Key, Trennung je Key | `auth.py`, `services/documents.py` | `test_*api_key*`, `test_other_api_key…` |
| FR-12 Löschen | `services/documents.py` | `test_delete…`, `test_result_is_discarded…` |
| FR-20 Fehlerformat | `errors.py` | alle Fehlertests, `test_unknown_routes…` |
| NFR-03 keine Inhalte in Logs | Log-Aufrufe nur mit IDs | `test_document_text_is_not_logged` |
| NFR-08 CI, gemocktes LLM | `.github/workflows/ci.yml` | 42 Tests |
| NFR-09/13 OpenAPI, `/v1` | FastAPI `/docs` | – |

## 8. Bekannte Grenzen und offene Punkte

- **Echte LLM-Anbindung noch nicht gemessen.** Der Anthropic-Provider ist mit gemocktem SDK getestet; ein Lauf gegen die echte API steht aus (API-Key und Budget, U-6). Erst dann sind Genauigkeit (NFR-02), Dauer (NFR-01) und Kosten (NFR-11) messbar – geplant für Phase 4.
- **Fake-Provider ist kein Ersatz für das Modell.** Er erkennt nur einfache, deutsch/englisch beschriftete Rechnungen und dient Demo und Tests.
- **Kein Rate Limiting** (laut US-01 nicht Teil des MVP).
- **Prompt-Injection** ist nur durch Abgrenzung im Prompt und das feste Schema abgeschwächt.
- **Tests laufen mit SQLite**, Produktion mit PostgreSQL. Der komplette Ablauf wurde zusätzlich manuell im Compose-Stack mit PostgreSQL geprüft; Integrationstests gegen PostgreSQL sind auch nach Phase 4 offen (siehe [`testing.md`](testing.md#6-offene-punkte-und-grenzen)).
