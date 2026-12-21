# Document Processing API

Eine REST-API, die Dokumente entgegennimmt, analysiert und die enthaltenen Informationen als **strukturiertes JSON** zurückgibt – validiert gegen ein definiertes Schema. Die Langfristvision umfasst weitere Formate und Dokumenttypen; der MVP beschränkt sich auf PDF-Rechnungen.

> Status: MVP implementiert (Phase 3). Upload → asynchrone Extraktion → Ergebnis → Löschen läuft lokal mit Docker Compose. Schnellstart: [Setup und Start](#setup-und-start) · Implementierung: [`docs/implementation.md`](docs/implementation.md)

## Problemstellung

Unternehmen erhalten täglich Dokumente (Rechnungen, Belege, Verträge, Lebensläufe) in uneinheitlichen Formaten. Die relevanten Daten werden heute von Hand abgetippt – langsam, fehleranfällig und teuer. Klassische OCR liefert nur Rohtext, keine Struktur; regelbasierte Extraktion bricht bei jedem neuen Layout.

**Idee:** Eine einzige, gut dokumentierte API, die den Text eines Dokuments liest, mit Hilfe eines LLM die gewünschten Felder extrahiert und das Ergebnis gegen ein Schema prüft. Entwickler:innen integrieren sie in ihre eigene Software, statt Extraktionslogik selbst zu bauen.

## Projektziel und Mehrwert

**Ziel:** Im Semester entsteht eine lauffähige API, die PDF-Rechnungen entgegennimmt und die Kerndaten (Rechnungsnummer, Datum, Lieferant, Währung, Beträge) als schema-validiertes JSON liefert.

**Mehrwert:**
- Entwickler:innen sparen sich den Bau eigener Extraktionslogik und bekommen ein stabiles, dokumentiertes Ergebnisformat.
- Fachabteilungen müssen Rechnungsdaten nicht mehr abtippen. Plausibilitätsprüfungen (z. B. Netto + Steuer = Brutto) fangen offensichtliche Fehler ab.
- Messbar wird der Nutzen über die Genauigkeit der Pflichtfelder (Ziel ≥ 90 % auf dem Testset) und die Bearbeitungszeit je Dokument.

## Zielgruppe

| Gruppe | Bedarf |
|---|---|
| **Entwickler:innen** (Primärnutzer der API) | Dokumente per HTTP hochladen, verlässliches JSON zurückbekommen, klare Fehlermeldungen |
| **Fachabteilungen** (Buchhaltung, HR) – indirekt über deren Software | Weniger Abtippen, Fehler erkennen, unsichere Felder prüfen |
| **Betreiber / Admin** | Nutzung, Kosten und Fehlerquoten überwachen, Zugriffe verwalten |

## Wichtigste Anwendungsfälle

1. **Rechnung hochladen** → Lieferant, Rechnungsnummer, Datum, Währung, Summen als JSON (Positionen: spätere Ausbaustufe).
2. **Dokumenttyp automatisch erkennen** (Rechnung / Beleg / Vertrag / Lebenslauf / Sonstiges) – spätere Ausbaustufe.
3. **Eigenes Schema definieren** → Extraktion nur der gewünschten Felder – spätere Ausbaustufe.
4. **Asynchrone Verarbeitung** mit Statusabfrage (Webhook als spätere Ausbaustufe).
5. **Unsichere Felder markieren**, damit ein Mensch gezielt nachprüft – spätere Ausbaustufe.

## MVP in einem Satz

Authentifizierter Upload eines Text-PDFs → asynchrone Verarbeitung (LLM-Extraktion) → Abruf des schema-validierten JSON-Ergebnisses für den Typ **Rechnung** (Kopfdaten und Summen) → Löschen des Dokuments. Enthaltenes und Ausgeschlossenes: [`docs/mvp.md`](docs/mvp.md).

## Architektur

Modularer Monolith mit asynchronem Worker (siehe [`docs/architecture.md`](docs/architecture.md), [ADR-001](docs/adr/ADR-001-modular-monolith.md), [ADR-002](docs/adr/ADR-002-postgres-redis.md)):

```
Client ──HTTP──▶ API (FastAPI): Auth, Upload-Prüfung, Status, Ergebnis, Löschen
                  │            │
                  │            └─▶ Dateiablage (Docker-Volume)
                  ├─▶ PostgreSQL: API-Keys, Dokumente, Jobs, Ergebnisse
                  └─▶ Redis (Queue) ─▶ Worker (Celery): PDF-Text → LLM → Schema-Validierung → Summenprüfung
```

Umsetzung und Abweichungen von der geplanten Architektur: [`docs/implementation.md`](docs/implementation.md).

## Setup und Start

### Voraussetzungen

- Docker mit Docker Compose
- curl
- Python 3 (nur für das Skript, das eine Beispielrechnung erzeugt; keine Pakete nötig)

### 1. Konfiguration

```bash
cp .env.example .env
```

Die Standardwerte funktionieren direkt. `LLM_PROVIDER=fake` nutzt einen regelbasierten Ersatz für das LLM: Demo und Tests laufen damit ohne API-Key und ohne Kosten. Für die echte Extraktion mit Claude:

```bash
# in .env
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=<eigener Key>
```

Zugangsdaten stehen nur in `.env`, die nicht eingecheckt wird.

| Variable | Bedeutung | Standard |
|---|---|---|
| `LLM_PROVIDER` | `fake` oder `anthropic` | `fake` |
| `LLM_MODEL` | Modell-ID beim Anbieter | `claude-opus-5-5` |
| `LLM_TIMEOUT_SECONDS` | Timeout je LLM-Aufruf | `60` |
| `MAX_UPLOAD_BYTES` / `MAX_PAGES` | Grenzen für Uploads | 10 MB / 5 |
| `JOB_TIMEOUT_SECONDS` | danach endet ein Job mit `timeout` | `120` |
| `DATABASE_URL`, `REDIS_URL`, `POSTGRES_*` | Verbindungen der Compose-Services | siehe `.env.example` |

### 2. Starten

```bash
docker compose up -d --build
```

Startet API (Port 8000), Worker, PostgreSQL und Redis. Die interaktive API-Dokumentation (OpenAPI) liegt unter <http://localhost:8000/docs>.

### 3. API-Key anlegen

```bash
docker compose exec api python -m scripts.manage_keys create --label demo
export API_KEY=<ausgegebener Key>
```

Der Key wird nur einmal angezeigt; gespeichert wird nur sein Hash. Weitere Befehle: `list`, `revoke <key_id>`.

### 4. Demo-Durchlauf

```bash
# Beispielrechnung erzeugen (synthetisch, keine echten Daten)
python3 -m scripts.make_sample_invoice samples/invoice.pdf

# Hochladen → 202 mit document_id und job_id
curl -s -H "X-API-Key: $API_KEY" -F file=@samples/invoice.pdf http://localhost:8000/v1/documents

# Status abfragen (queued → processing → done | failed)
curl -s -H "X-API-Key: $API_KEY" http://localhost:8000/v1/jobs/<job_id>

# Ergebnis abrufen
curl -s -H "X-API-Key: $API_KEY" http://localhost:8000/v1/documents/<document_id>/result

# Löschen → 204, danach 404
curl -s -X DELETE -H "X-API-Key: $API_KEY" http://localhost:8000/v1/documents/<document_id>
```

Beispiel-Ergebnis:

```json
{
  "document_id": "…",
  "document_type": "invoice",
  "schema_version": "1.0",
  "model_version": "fake-regex-1+invoice-v2",
  "fields": {
    "invoice_number": "RE-2026-0042",
    "invoice_date": "2026-09-30",
    "supplier": "Muster GmbH",
    "currency": "EUR",
    "net_amount": 100.0,
    "tax_amount": 19.0,
    "gross_amount": 119.0
  },
  "warnings": []
}
```

### Endpunkte

| Methode | Pfad | Zweck |
|---|---|---|
| `POST` | `/v1/documents` | PDF hochladen (Feld `file`) |
| `GET` | `/v1/jobs/{job_id}` | Status eines Jobs |
| `GET` | `/v1/documents/{document_id}/result` | Ergebnis (409, solange nicht `done`) |
| `DELETE` | `/v1/documents/{document_id}` | Dokument, Job, Ergebnis und Datei löschen |
| `GET` | `/v1/health` | Lebenszeichen, ohne Key |
| `GET` | `/v1/whoami` | prüft einen API-Key |

Alle Fehler haben das Format `{"error": {"code": "...", "message": "..."}}`. Die Codes stehen in [`docs/implementation.md`](docs/implementation.md#fehlercodes).

### Stoppen

```bash
docker compose down        # Daten bleiben im Volume
docker compose down -v     # inklusive Datenbank und hochgeladener Dateien
```

## Entwicklung und Tests

```bash
python3 -m venv .venv          # Python 3.12 oder neuer
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
```

Die Tests laufen mit SQLite und gemocktem LLM, ohne Docker und ohne API-Key. Dieselben Tests laufen in GitHub Actions bei jedem Push (`.github/workflows/ci.yml`), inklusive Coverage-Messung (Mindestwert 90 %).

```bash
python -m pytest -m integration                                      # nur Integrationstests
python -m pytest --cov=app --cov=scripts --cov-branch --cov-report=term-missing
```

Teststrategie, Rückverfolgbarkeit und Metriken: [`docs/testing.md`](docs/testing.md) · AI-Code-Review und behobene Fehler: [`docs/review.md`](docs/review.md)

### Projektstruktur

```
app/
├── main.py            # FastAPI-App, Router, Fehlerbehandlung
├── api/               # HTTP-Endpunkte (documents, jobs)
├── services/          # Fachlogik: PDF-Prüfung, Extraktion, Verarbeitung, Dokumente
├── llm/               # LLM-Schnittstelle, Anthropic- und Fake-Provider
├── worker.py          # Celery-Worker
├── models.py, db.py   # Datenmodell (SQLAlchemy)
└── auth.py, errors.py, middleware.py, config.py, storage.py
scripts/               # API-Keys, Beispielrechnung, Testset und Genauigkeitsmessung
testset/               # 30 synthetische Rechnungen, Ground Truth, Messergebnisse
tests/                 # pytest: Unit- und API-Tests
└── integration/       # Integrationstests (echte Celery-Task, eager)
```

## Dokumentation

| Datei | Inhalt |
|---|---|
| [`docs/requirements.md`](docs/requirements.md) | User Stories mit Akzeptanzkriterien, funktionale und nichtfunktionale Anforderungen, Priorisierung, Abhängigkeiten, Konsistenzprüfung |
| [`docs/mvp.md`](docs/mvp.md) | MVP-Anwendungsfall, enthaltene und ausgeschlossene Funktionen, Erfolgskriterien |
| [`docs/architecture.md`](docs/architecture.md) | Architekturüberblick, Variantenvergleich, Technologieentscheidungen, Datenmodell, API-Design und AI-Review |
| [`docs/testing.md`](docs/testing.md) | Teststrategie, Rückverfolgbarkeit Anforderung → Test, Coverage, Mutationstest (Phase 4) |
| [`docs/review.md`](docs/review.md) | Systematisches AI-Code-Review, Bewertung der Befunde, behobene Fehler (Phase 4) |
| [`docs/hosting.md`](docs/hosting.md) | Hosting-Alternativen, Kostenvergleich und Handlungsempfehlung |
| [`docs/adr/ADR-001-modular-monolith.md`](docs/adr/ADR-001-modular-monolith.md) | ADR zur Entscheidung für den modularen Monolith |
| [`docs/adr/ADR-002-postgres-redis.md`](docs/adr/ADR-002-postgres-redis.md) | ADR zur Auswahl von PostgreSQL und Redis |
| [`docs/implementation.md`](docs/implementation.md) | Implementierung, technische Entscheidungen, Abweichungen von der Architektur, Fehlercodes |
| [`docs/ai-usage.md`](docs/ai-usage.md) | KI-Anwendungen, ausgewählte Prompts und Ergebnisse, kritische Bewertung, Reflexion (Phase 1 und Phase 3) |

## Team

Trajkoski Daniel
Pranjic Tom
Pramböck Victor
