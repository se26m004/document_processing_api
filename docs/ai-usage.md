# AI-Einsatz und Reflexion

## 1. Eingesetzte Werkzeuge

| Werkzeug | Zweck |
|---|---|
| Claude Code (Claude Sonnet 5.5) | Anforderungsanalyse, Entwurf der Deliverables, Abgleich mit der Aufgabenbeschreibung |
| Claude-Subagent (separate Sitzung) | Unabhängige Prüfung auf Widersprüche und Lücken |

## 2. KI-Anwendungen im Überblick

| Nr. | Anwendung | Werkzeug | Ergebnis |
|---|---|---|---|
| A1 | **Generierung** von Problemdefinition, Personas, User Stories, Anforderungen, Priorisierung und MVP aus der groben Idee | Claude Code (Hauptsitzung) | Erstentwurf von `README.md`, `requirements.md` |
| A2 | **Abgleich** des Entwurfs mit den Detail-Vorgaben der Aufgabe (Checkliste: Deliverables, Mindestanzahlen, Qualitätsanforderungen) | Claude Code (Hauptsitzung) | Lücken gefunden: `mvp.md` fehlte, zu viele Must-Anforderungen, keine Abhängigkeiten/Kosten, Messbarkeit unklar → Überarbeitung |
| A3 | **Unabhängige Prüfung** auf Widersprüche, Lücken, Unklarheiten und Realismus durch eine getrennte KI-Instanz ohne Kenntnis der Entstehung | Claude-Subagent (frische Sitzung, nur Lesezugriff) | 12 Befunde, siehe Abschnitt 4 |

A3 wurde bewusst als eigene Instanz ausgeführt, weil die Prüfung des eigenen Entwurfs durch dieselbe Sitzung blinde Flecken hat.

## 3. Ausgewählte Prompts und Ergebnisse

### A1 – Generierung (Prompt wörtlich, Nutzer)

> Ich habe einen Ordner mit github gecloned, wir haben folgendes Thema: Document Processing API – Dokumente hochladen, analysieren und strukturierte Daten extrahieren und wir müssen folgendes machen: *Ziel:* Aus einer groben Idee eine strukturierte und umsetzbare Produktspezifikation entwickeln. *TODOs:* Projektidee und Problemstellung definieren · Zielgruppe und wichtigste Anwendungsfälle identifizieren · AI zur Anforderungsanalyse einsetzen · Mindestens 8–10 User Stories erstellen · Funktionale und nichtfunktionale Anforderungen definieren · Anforderungen priorisieren (Must/Should/Could) · MVP-Scope festlegen · Anforderungen auf Widersprüche und Unklarheiten prüfen. *Deliverables:* README.md, docs/requirements.md, docs/ai-usage.md

**Ergebnis (Kurzfassung):** 15 User Stories, 20 FR, 13 NFR, MVP mit Rechnung und Beleg, 6 Widersprüche, 8 offene Fragen. Der Entwurf hatte 11 Must-Anforderungen und war für ein Semester zu groß.

### A2 – Abgleich mit den Detail-Vorgaben (Prompt wörtlich, Nutzer)

> schaue ob alles davon umgesetzt ist, wenn nicht dann füge den rest hinzu

(zusammen mit dem eingefügten Text der Aufgabenbeschreibung)

**Ergebnis:** `docs/mvp.md` angelegt; MVP von Rechnung+Beleg auf Rechnung reduziert; Beleg, Scans/OCR, Confidence, Webhooks auf Should; Abschnitt „Abhängigkeiten, Kosten und Risiken", Glossar und Beispiel-JSON ergänzt; Prüfmethode je NFR; Akzeptanzkriterien für alle Must-Stories.

### A3 – Unabhängige Prüfung (Prompt wörtlich)

> Du bist ein kritischer Requirements-Engineering-Reviewer. Lies docs/requirements.md und docs/mvp.md (nur lesen, nichts ändern). Es geht um eine "Document Processing API" (Dokumente hochladen, per LLM strukturierte Daten extrahieren), umzusetzen in einem Studiensemester von einem kleinen Team.
>
> Suche gezielt nach: (1) Widersprüchen zwischen Stories, Anforderungen, NFRs und MVP-Dokument (IDs, Prioritäten, Zahlen), (2) nicht überprüfbaren oder mehrdeutigen Formulierungen, (3) fehlenden Anforderungen/Randfällen, (4) Must-Anforderungen, die nicht wirklich unverzichtbar sind oder für ein Semester unrealistisch, (5) Stellen, an denen ein Entwickler Rückfragen hätte. Keine Stilkritik.
>
> Antworte auf Deutsch als nummerierte Liste, je Befund: Fundstelle (Datei, ID), Problem, konkreter Verbesserungsvorschlag. Maximal 12 Befunde, wichtigste zuerst. Keine Einleitung.

**Ergebnis:** 12 Befunde. Der Prompt enthielt bewusst keine eigene Einschätzung des Entwurfs, um kein bestätigendes Ergebnis zu provozieren.

## 4. Kritische Bewertung und Entscheidungen

### 4.1 Umgang mit den 12 Befunden aus A3

| # | Befund (Kurz) | Entscheidung | Begründung / Abweichung |
|---|---|---|---|
| 1 | 90 %-Metrik uneinheitlich, Testset zu klein | **Übernommen** | Mikro-Mittel ≥ 90 % plus ≥ 80 % je Feld, Testset ≥ 30; Abnahme = dokumentierte Messung. Der Hinweis, Währung sei trivial, wurde nicht umgesetzt, weil das je-Feld-Minimum das Problem abfängt |
| 2 | Summenprüfung an drei Stellen unterschiedlich eingeordnet | **Übernommen** | Eigene Anforderung FR-24 (Must); Fallback-Satz im MVP gestrichen |
| 3 | Pflichtfelder vs. Netto/Steuer unklar | **Übernommen** | Netto/Steuer optional, Summenprüfung nur wenn alle drei Beträge vorhanden |
| 4 | Verhalten bei `failed`, Retry-Semantik | **Übernommen** | `/result` liefert bei `failed` `409`; Korrekturversuch (1×) und technische Wiederholung (2×) getrennt |
| 5 | Persistenz der Queue, hängende Jobs | **Übernommen** | Jobs persistent in DB, Timeout 120 s |
| 6 | NFR-01 mit p95 bei 20 Werten nicht prüfbar; Mehrseiter nicht durchgesetzt | **Übernommen** | Max. 60 s / Median 30 s über das Testset; Seitenlimit 5 (`too_many_pages`) |
| 7 | Upload-Randfälle | **Teilweise** | Magic Bytes, `no_text_layer`, `400`, Rate Limit ausgeschlossen. Duplikate und ID-Format bewusst nicht geregelt (für den Demo-Fall irrelevant) |
| 8 | Key-Verwaltung, TLS, Log-Test | **Übernommen** | Keys gehasht, per Skript; TLS über Reverse Proxy außerhalb des MVP-Codes; Log-Test mit Marker-Text |
| 9 | Löschumfang undefiniert | **Übernommen** | Löschumfang aufgelistet, Verhalten bei `processing`, Hinweis auf LLM-Anbieter |
| 10 | Traceability, NFR-12/13 | **Teilweise** | NFR-13 → Must. `model_version` aus US-02 entfernt und als NFR-12 (Should) belassen, statt NFR-12 komplett auf Must zu heben (sonst mehr Must) |
| 11 | CI/Tests, Quickstart-Test | **Übernommen** | NFR-08 → Must mit gemocktem LLM; Messlauf separat; Quickstart-Voraussetzungen beschrieben |
| 12 | Kosten/Anbieter offen, Injection, Timeout | **Teilweise** | NFR-14 (Should) für Timeout, Temperature 0, Injection-Test. Kostenlimit bleibt Should; U-6 als „vor Projektstart zu klären" markiert. Entscheidung über Anbieter und Budget liegt beim Team, nicht bei der KI |

Beobachtung zur Qualität von A3: Die Befunde waren überwiegend konkret und belegbar. In Befund 11 enthielt der Text allerdings eine selbstkorrigierende, verwirrende Zählpassage („5 Must-Stories … ergibt 6 – korrekt"); der Teil wurde nicht verwendet und die Zählung manuell geprüft (6 Must-Stories).

### 4.2 Annahmen der KI, die das Team bestätigen muss

| Annahme | Risiko |
|---|---|
| Zielwerte (90 % / 80 %, 60 s, 10 MB, 5 Seiten, 120 s Timeout, 30 Rechnungen) | Frei gewählt, ohne Messung oder Kundengespräch |
| MVP = Rechnung, Text-PDF, nur Kopfdaten und Summen | Plausibel, aber nicht aus Nutzerdaten abgeleitet |
| Zielgruppe „Entwickler:innen" als Primärnutzer | Annahme zu B2B-Integration |
| LLM-Anbieter, Budget, Hosting | Offen (U-6) |

### 4.3 Allgemeine Schwächen KI-gestützter Anforderungsanalyse

- **Plausibel statt geprüft:** Die KI kennt weder Budget, Team noch Kunden; Zahlen und Scope sind Vorschläge.
- **Vollständigkeitsillusion:** Eine lange Liste wirkt vollständig. Die erste Fassung hatte trotz Länge zu viele Must-Anforderungen und kein `mvp.md`; erst der Abgleich mit der Aufgabenbeschreibung (A2) hat das sichtbar gemacht.
- **Gleiche Familie von Modellen:** A3 war eine unabhängige Sitzung, aber dasselbe Modell wie A1/A2. Gemeinsame blinde Flecken bleiben möglich; ein Review durch das Team ist weiterhin nötig.

## 5. Reflexion

1. **Übernommen / geändert / verworfen:** Übernommen wurde der Gesamtaufbau und der Großteil der Befunde der unabhängigen Prüfung (9 von 12 vollständig, 3 teilweise, siehe 4.1). Geändert wurde vor allem der Umfang: Der Erstentwurf war für ein Semester zu groß und wurde auf einen Rechnungs-Anwendungsfall reduziert.
2. **Gefundene und übersehene Lücken:** Die unabhängige Prüfung fand konkrete Lücken, die im Erstentwurf fehlten, etwa die widersprüchliche Einordnung der Summenprüfung, das undefinierte Verhalten bei `failed`-Jobs und einen unklaren Löschumfang. Der Abgleich mit der Aufgabenbeschreibung deckte ein fehlendes Deliverable (`mvp.md`) und zu viele Must-Anforderungen auf.
3. **Hilfreich / generisch:** Hilfreich war die schnelle Struktur und die Formulierung testbarer Akzeptanzkriterien. Generisch sind Teile der nichtfunktionalen Anforderungen .
4. **Wirkung präziserer Prompts:** Der erste Prompt war die Aufgabenstellung und lieferte einen breiten, aber zu großen Entwurf. Der Prüf-Prompt (A3) war enger formuliert und lieferte deutlich konkretere, umsetzbare Befunde.
5. **Beim nächsten Mal anders:** Erst Kontext liefern, bevor die KI Zahlen vorschlägt.

---

## Phase 3 – Implementierung

### P3.1 Vorgehen

| Werkzeug | Zweck |
|---|---|
| Claude Code (Claude Opus 5.5) | Implementierung in einzelnen Schritten, Fehleranalyse, Refactoring, Tests |

Die Implementierung ist **nicht** mit einem einzigen Prompt entstanden. Ausgehend von der Aufgabenstellung der Phase wurde zuerst ein Plan mit 14 Schritten erstellt (Gerüst → Datenmodell → Auth → Upload → Extraktion → Worker → Endpunkte → Fehlerformat → Timeout → Refactoring → Tests → Demo → Doku), den die KI anschließend Schritt für Schritt abgearbeitet hat. Für jeden Schritt galt:

1. Schrittziel mit Verweis auf die konkreten Anforderungen (Story, Akzeptanzkriterien, Architekturabschnitt).
2. Ergebnis **sofort ausführen**: Endpunkt aufrufen, Fehlerfälle durchspielen, später im Docker-Stack mit PostgreSQL und Redis.
3. Review gegen Anforderungen, Sicherheit und Abhängigkeiten. Befunde werden behoben, bevor der nächste Schritt beginnt.
4. Ein Commit je Schritt. Der Verlauf ist mit `git log` nachvollziehbar; die Hashes unten verweisen darauf.

### P3.2 KI-Anwendungsfälle im Überblick

| Nr. | Anwendungsfall | Art | Commit(s) |
|---|---|---|---|
| P3-A1 | Generierung der Endpunkte und des Datenmodells, Schritt für Schritt nach den Akzeptanzkriterien | Generierung | `dd730b2` … `9c86d50` |
| P3-A2 | Iterative Entwicklung der Rechnungsextraktion (komplexere Funktion) | Generierung + Review + Korrektur | `5524fa5` → `cad6cdf` → `000b1a6` |
| P3-A3 | Analyse eines Absturzes des Workers im Docker-Container | Fehleranalyse | `a557d49` |
| P3-A4 | Sicherheitsreview des Uploads (Größenlimit) | Review + Korrektur | `99ae4ab` |
| P3-A5 | Refactoring in eine Service-Schicht | Refactoring | `65401d2` |
| P3-A6 | Tests aus den Akzeptanzkriterien, inkl. Prüfung eines zu schwachen Tests | Testgenerierung + Review | `86c1746` |

### P3.3 Ausgewählte Schritte und Ergebnisse

Die zitierten Schrittziele sind sinngemäß aus dem Implementierungsplan wiedergegeben, keine wörtlich eingegebenen Prompts. Wörtlich übernommen sind Code-Auszüge, Fehlermeldungen und Messwerte.

#### P3-A1 – Upload-Endpunkt (Generierung)

**Schrittziel (sinngemäß, aus dem Implementierungsplan):**

> Implementiere `POST /v1/documents` nach US-01 AK1–AK6 aus `docs/requirements.md`: PDF ≤ 10 MB, Erkennung über Magic Bytes, `unreadable_document` bei beschädigten/verschlüsselten PDFs, `no_text_layer`, `too_many_pages` ab 6 Seiten, 400 bei fehlendem Feld. Fehlerformat wie in `docs/architecture.md` 6.2. Datei unter der generierten ID speichern, nicht unter dem Upload-Namen.

**Ergebnis:** Endpunkt, PDF-Prüfung mit pypdf und ein Generator für synthetische Test-PDFs ohne zusätzliche Bibliothek. Geprüft wurden alle sieben Fälle (202, 415, 422 ×3, 413, 400); alle lieferten den erwarteten Code. Der Größencheck erwies sich später als unzureichend (P3-A4).

#### P3-A2 – Rechnungsextraktion in drei Iterationen

**Iteration 1 – Schrittziel (sinngemäß, aus dem Implementierungsplan):**

> Schreibe `extract_invoice(text, llm)`: ruft das LLM mit dem JSON-Schema der Rechnung auf, validiert die Antwort mit Pydantic und prüft Netto + Steuer = Brutto (`sum_mismatch`). Das LLM liegt hinter einer Schnittstelle, damit Tests ohne API-Key laufen.

**KI-Vorschlag (Auszug, Commit `5524fa5`):**

```python
raw = llm.generate_json(SYSTEM_PROMPT, [{"role": "user", "content": text}], InvoiceFields.model_json_schema())
invoice = InvoiceFields.model_validate_json(raw)

warnings = []
if invoice.net_amount and invoice.tax_amount and invoice.gross_amount:
    if invoice.net_amount + invoice.tax_amount != invoice.gross_amount:
        warnings.append("sum_mismatch")
```

Der Normalfall (Beispielrechnung) funktionierte. Das Review mit gezielten Randfällen fand vier Fehler:

| # | Befund | Nachweis |
|---|---|---|
| 1 | Gleitkomma-Vergleich ohne Toleranz | 1,10 + 2,20 = 3,30 wurde als `sum_mismatch` gemeldet (`3.3000000000000003`) |
| 2 | `and` prüft Wahrheitswerte statt `None` | Steuer `0.0`: Prüfung entfällt, 100 + 0 ≠ 150 blieb unentdeckt |
| 3 | Kein Korrekturversuch, keine Wiederholung | Ungültige Antwort → unbehandelte `ValidationError` (FR-08, NFR-07 nicht erfüllt) |
| 4 | Dokumenttext ungeschützt als Prompt, keine Regel gegen erfundene Werte | NFR-14, US-04 AK3 |

**Iteration 2 – Schrittziel (sinngemäß):**

> Behebe die vier Befunde: Summenprüfung mit Decimal und Toleranz 0,01, nur wenn alle drei Beträge nicht None sind. Ein Korrekturversuch mit der Fehlerliste (ohne Dokumentinhalt im Log), danach `extraction_invalid`. Technische Fehler bis zu 2× wiederholen, danach `llm_unavailable`. Dokumenttext zwischen `<document>`-Tags, im System-Prompt als Daten kennzeichnen, fehlende Werte als null.

**Finale Implementierung (Auszug, Commit `cad6cdf`):**

```python
def check_sums(invoice: InvoiceFields) -> list[str]:
    amounts = (invoice.net_amount, invoice.tax_amount, invoice.gross_amount)
    if any(value is None for value in amounts):
        return []
    net, tax, gross = (Decimal(str(value)) for value in amounts)
    return ["sum_mismatch"] if abs(net + tax - gross) > SUM_TOLERANCE else []
```

Dazu `_call_llm()` mit Backoff und die Schleife mit genau einem Korrekturversuch. Alle Befunde wurden mit denselben Randfällen erneut geprüft; sie sind heute als Tests festgehalten (`test_sum_check`, `test_invalid_output_gets_one_correction_attempt`, `test_llm_outage_is_retried_twice`).

Eine weitere Entscheidung in dieser Iteration: Das Anthropic-SDK wiederholt fehlgeschlagene Anfragen selbst zweimal. Zusammen mit den eigenen zwei Wiederholungen wären es bis zu 9 Aufrufe je Versuch geworden. Die SDK-Retries wurden deshalb abgeschaltet (`max_retries=0`), die Logik liegt nur noch an einer Stelle.

**Iteration 3 (Commit `000b1a6`):** Beim Prüfen des Schemas, das an das Modell geht, fiel auf, dass der deutsche Docstring der Klasse `InvoiceFields` als `description` im JSON-Schema landete – also in jedem Prompt. Der Docstring wurde durch einen Kommentar ersetzt.

#### P3-A3 – Fehleranalyse: Worker startet nicht

Lokal liefen alle Schritte. Im Docker-Stack brach der Worker beim Start ab:

```
File ".../kombu/transport/redis.py", line 119, in <module>
    from packaging.version import Version
ModuleNotFoundError: No module named 'packaging'
```

**Schrittziel (sinngemäß, aus dem Implementierungsplan):**

> Analysiere den Traceback. Warum fehlt das Modul nur im Container, und was ist die Ursache – nicht nur das Symptom?

**Ergebnis:** Der naheliegende Fix wäre `packaging` in `requirements.txt` gewesen. Die Analyse ergab aber: Celery war ohne das Extra `redis` installiert, das die Abhängigkeiten des Redis-Transports mitbringt. Lokal war `packaging` nur zufällig vorhanden (über pip in der venv). Umgesetzt wurde `celery[redis]==5.7.0`; danach startete der Worker, `pip check` im Container meldete keine Konflikte, und der Demo-Durchlauf lief durch.

#### P3-A4 – Sicherheitsreview: Größenlimit

**Schrittziel (sinngemäß, aus dem Implementierungsplan):**

> Prüfe, ob das 10-MB-Limit tatsächlich greift, bevor die Datei angenommen wird – auch ohne gültigen API-Key.

**Ergebnis:** Ein Upload von 200 MB wurde vollständig übertragen und erst danach mit `413` abgelehnt, ohne Key ebenso (`401` nach 200 MB). Ursache: FastAPI liest Multipart-Bodys komplett in eine Temp-Datei, bevor Endpunkt und Authentifizierung laufen. Die chunkweise Prüfung im Endpunkt (aus P3-A1) schützte also nur den Arbeitsspeicher, nicht Netz und Platte.

Lösung: eine Middleware prüft `Content-Length` vor dem Lesen und antwortet sofort mit `413`, ohne `Content-Length` mit `411`. Nachher: 200 MB → `413` bei 0 übertragenen Bytes; Dateien knapp unter 10 MB werden weiter angenommen.

#### P3-A5 – Refactoring

**Schrittziel (sinngemäß, aus dem Implementierungsplan):**

> Refaktoriere ohne Verhaltensänderung: (1) `services/pdf.py` soll keine HTTP-Fehler werfen, (2) Upload- und Löschlogik und die doppelte Besitzer-Abfrage aus den Routern in eine Service-Schicht, (3) Logging nicht als Nebeneffekt eines Imports konfigurieren.

**Ergebnis:**
- `DocumentError` ersetzt `ApiError` in der PDF-Prüfung; der Statuscode wird in `errors.py` zugeordnet. Dabei zeigte sich ein echter Fehler: Im Worker endete ein unlesbares PDF bisher als `internal_error` statt `unreadable_document`.
- `services/documents.py` enthält Anlegen, Suchen nach Besitzer und Löschen; die Router sind dadurch deutlich kürzer.
- Das Logging der API funktionierte vorher nur, weil der erste Upload `app.worker` importierte (dort stand `logging.basicConfig`). Jetzt wird es in API und Worker explizit eingerichtet.

Die Verhaltensgleichheit wurde mit dem vollständigen curl-Durchlauf und allen Fehlerfällen im Docker-Stack geprüft.

#### P3-A6 – Tests und ein zu schwacher Test

**Schrittziel (sinngemäß, aus dem Implementierungsplan):**

> Schreibe pytest-Tests mit gemocktem LLM, die die Akzeptanzkriterien der sechs Must-Stories abdecken. Kein Test darf einen echten API-Aufruf machen.

**Ergebnis:** 42 Tests, alle grün auf Python 3.12 und 3.14. Beim Review fiel ein Test auf, der nichts beweist: „Löschen während der Verarbeitung verwirft das Ergebnis" prüfte nur, dass der Job weg ist – das gilt nach dem Löschen immer, auch ohne Schutz im Worker. Der Test prüft jetzt zusätzlich, dass kein Ergebnis gespeichert wurde. Gegenprobe: Mit entferntem Schutz im Worker schlägt der Test fehl, mit Schutz ist er grün.

### P3.4 Unterschiede zwischen KI-Vorschlag und finaler Implementierung

| Stelle | KI-Vorschlag | Final | Warum |
|---|---|---|---|
| Summenprüfung | `float`-Vergleich mit `!=`, Prüfung über Wahrheitswerte | `Decimal`, Toleranz 0,01, `is None` | Falsche Warnungen bzw. übersehene Fehler (P3-A2) |
| LLM-Antwort | Einmal validieren, Fehler unbehandelt | 1 Korrekturversuch, 2 technische Wiederholungen, eigene Fehlercodes | FR-08, NFR-07 |
| Prompt | Dokumenttext direkt als Nachricht | Abgegrenzt in `<document>`, Regeln zu Daten und `null` | NFR-14, US-04 AK3 |
| Abhängigkeit | `celery` | `celery[redis]` | Ursache statt Symptom beheben (P3-A3) |
| Größenlimit | Prüfung im Endpunkt | Zusätzlich Middleware vor dem Lesen | Body wurde vorher komplett angenommen (P3-A4) |
| PDF-Fehler | `ApiError` (HTTP) in der Fachlogik | `DocumentError`, HTTP-Zuordnung in `errors.py` | Schichtentrennung; falscher Code im Worker (P3-A5) |
| Test „Löschen während Verarbeitung" | Prüfte nur, dass der Job fehlt | Prüft, dass kein Ergebnis gespeichert wurde | Test war ohne Aussagekraft (P3-A6) |
| Schema-Beschreibung | Docstring der Klasse | Kommentar | Entwicklernotiz ging in jeden Prompt (P3-A2, Iteration 3) |

### P3.5 Abhängigkeiten

Jede Bibliothek wurde vor der Aufnahme geprüft, ob sie durch die Architektur gedeckt ist und ob es ohne sie ginge:

- Laufzeit: 11 direkte Abhängigkeiten, alle gepinnt; jedes entspricht einem Baustein aus `architecture.md` (FastAPI/uvicorn/python-multipart, Pydantic/pydantic-settings, SQLAlchemy/psycopg, Celery/redis, pypdf, anthropic).
- Bewusst **nicht** aufgenommen: eine PDF-Bibliothek zum Erzeugen von Test-PDFs (das kleine Skript `scripts/make_sample_invoice.py` reicht), Alembic (Schema im MVP stabil), ein separates Logging- oder Retry-Paket.
- Der naheliegende Fix, `packaging` einzeln nachzuinstallieren, wurde verworfen; stattdessen wird das vorgesehene Extra `celery[redis]` verwendet (P3-A3).

### P3.6 Reflexion

1. **Wo hat die KI beschleunigt?** Gerüst, Datenmodell, Endpunkte und Tests entstanden schnell und waren im Normalfall sofort lauffähig. Der Großteil der Zeit floss in Prüfen und Nachschärfen, nicht ins Schreiben.
2. **Wo lag sie falsch?** Die Fehler lagen fast nie im Normalfall, sondern in Randfällen und im Zusammenspiel: Gleitkomma-Summen, Steuer 0, Body-Parsing vor der Authentifizierung, eine fehlende Abhängigkeit, die nur im Container auffiel. Keiner dieser Fehler wäre beim einmaligen Ausprobieren mit der Beispielrechnung sichtbar geworden.
3. **Was hat geholfen?** Kleine Schritte mit sofortiger Ausführung, Randfälle gezielt durchspielen statt nur den Normalfall, und der Docker-Stack als zweite Umgebung neben der lokalen venv. Bei Fehlern zuerst nach der Ursache fragen statt nach einem Fix.
4. **Grenzen:** Generierte Tests können grün sein, ohne etwas zu beweisen (P3-A6). Eine Gegenprobe mit absichtlich entferntem Schutz ist ein einfacher Weg, das zu prüfen.
5. **Offen für Phase 4:** Lauf gegen die echte LLM-API mit Testset (Genauigkeit, Dauer, Kosten), Prompt-Injection-Test mit präpariertem Dokument, Integrationstests gegen PostgreSQL.

## Phase 4 – Testen und Qualitätssicherung

Details: [`testing.md`](testing.md) (Strategie, Metriken) und [`review.md`](review.md) (Code-Review, Fehler).

### P4.1 KI-Anwendungsfälle im Überblick

| Nr. | Anwendung | Werkzeug | Ergebnis |
|-|-|-|-|
| P4-A1 | **Testfallgenerierung:** Lücken aus Anforderungen und Coverage-Bericht ableiten, Tests schreiben | Claude Code (Hauptsitzung) | 60 neue Testfälle (42 → 102), 4 Integrationstests |
| P4-A2 | **Edge-Case-Analyse:** Extraktion und Fake-Provider gezielt mit ungewöhnlichen Eingaben ausführen | Claude Code (Hauptsitzung) | 2 Fehler gefunden (B-01, B-02) |
| P4-A3 | **Systematisches Code-Review** in 5 Kategorien | Claude-Subagent (frische Sitzung, nur Lesezugriff) | 16 Befunde + 11 Testvorschläge, Bewertung in `review.md` |
| P4-A4 | **Mutationstest** zur Prüfung der Assertions | Claude Code (Skript) | 2 von 14 Mutanten überlebten → 2 Tests ergänzt |
| P4-A5 | **Testset-Generierung** (30 Rechnungen + Ground Truth) und Auswertungsskript | Claude Code | Lauf gegen Claude Sonnet 5.5: B-09, B-10 gefunden |

### P4.2 Fehlerhafte oder unvollständige KI-Ergebnisse

| # | KI-Ergebnis | Problem | Wie erkannt | Konsequenz |
|-|-|-|-|-|
| F1 | Review R-02: Startup-Aufräumen findet auf SQLite nie etwas | **Falsch** | Reproduktionsskript (`expired: 1`) | Verworfen; Regressionstest statt „Fix“ |
| F2 | Review R-05: 1 GB Body trotz kleinem `Content-Length` | **Falsch** (HTTP/h11 erzwingt die Länge) | Fachwissen, Abgleich mit vorhandener 411-Prüfung | Verworfen, kein unnötiger ASGI-Umbau |
| F3 | Review R-16: Fundstelle `manage_keys.py:1091` | **Halluzinierte Zeilennummer** (Datei hat 64 Zeilen) | Fundstelle nachgeschlagen | Inhalt bewertet, Fundstelle ignoriert |
| F4 | Review: „Test für doppeltes Löschen fehlt“ | **Falsch**, Test existierte seit Phase 3 | Abgleich mit `tests/` | Nicht doppelt angelegt |
| F5 | Review R-13/R-14 | **Unvollständig:** richtige Stellen, aber die eigentlichen Fehler (NaN/Infinity, Subtotal) nicht erkannt | Eigene Ausführung mit Grenzwerten | B-01, B-02 behoben |
| F6 | Generierter Test `test_non_numeric_content_length` mit `assert status in {400, 413}` | **Schwache Assertion:** übernahm das vorhandene Verhalten, statt das richtige (400) zu fordern | Eigenes Review der generierten Tests | Assertion verschärft → deckte B-06 auf, Code korrigiert (nicht der Test) |
| F7 | Generierter Test für Queue-Ausfall prüfte „Ablage leer“ | **Falsche Annahme:** Das Verzeichnis wird von allen Tests geteilt, der Test schlug wegen anderer Tests fehl | Testlauf | Vorher-/Nachher-Vergleich der Dateien |
| F8 | Generierter Test für verschlüsselte PDFs mit AES | Brauchte das nicht installierte Paket `cryptography`, wäre also nur auf manchen Rechnern lauffähig | Testlauf | RC4 (ohne Zusatzpaket) |
| F10 | Prompt `invoice-v2` (Phase 3, AI-generiert): „Never guess or invent values“ | **Unvollständig:** Das Modell hielt Ausrechnen nicht für Erfinden (B-10) | Lauf gegen das echte LLM | Prompt `invoice-v3` |
| F11 | Testset (P4-A5) | **Systematische Schwäche:** Dieselbe AI erzeugt Testdaten und Code; die Rechnungen sind sauberer als reale | Kritische Bewertung | Ergebnis als obere Schranke dokumentiert |
| F9 | 413-Test aus Phase 3 | **Grün aus falschem Grund:** Die zweite Prüfung sprang ein, die Middleware war wirkungslos testbar | Mutationstest M-13 | Gezielter Test mit kleinem Body und großem Header |

### P4.3 Reflexion

1. **Unabhängigkeit ist nötig, reicht aber nicht.** Das Review in einer frischen Sitzung fand echte Fehler (Wettlauf, blockierender Endpunkt), die beim Generieren übersehen wurden. Die zwei folgenreichsten Fehler fand es nicht. Diese fand erst das tatsächliche Ausführen mit ungewöhnlichen Eingaben.
2. **Generierte Tests bestätigen gern den Ist-Zustand** (F6). Bei jeder Assertion half die Frage: Steht der erwartete Wert in der Anforderung oder nur im Code?
3. **Coverage hätte keinen der Fehler gezeigt.** Alle lagen in bereits ausgeführten Zeilen. Der Mutationstest war die wirksamere Kontrolle der Testqualität.
4. **Gegenprobe:** Neue Regressionstests gegen den alten Code laufen lassen (10 schlagen fehl). Damit ist belegt, dass die Tests die Fehler erkennen und nicht nur nachträglich grün sind.
