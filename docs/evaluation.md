# Projektergebnis und AI-Einsatz: Evaluation (Phase 5)

## 1. Ziel und Bewertungsgrundlage

Diese Evaluation vergleicht den erreichten MVP mit dem geplanten Umfang und bewertet den AI-Einsatz in Requirements Engineering, Architektur, Implementierung und Qualitätssicherung. Sie stützt sich auf die dokumentierten Anforderungen, die AI-Einsatzprotokolle, Tests, Review-Befunde und den reproduzierbaren Testset-Lauf. Wo keine Zeit- oder Aufwandsmessung vorliegt, wird kein quantitativer Produktivitätsgewinn behauptet.

**Kurzfazit aus Entwicklersicht:** AI half besonders beim Strukturieren, beim Erzeugen eines ersten Implementierungsstands und beim Finden von Review- und Testansätzen. Das Ergebnis wurde aber nicht durch AI-Ausgaben allein verlässlich: Korrektheit entstand durch menschliche Scope-Entscheidungen, Ausführung, Randfalltests und das Verwerfen falscher oder unvollständiger Vorschläge. Der synthetische Testlauf ist ein positives Signal, kein Nachweis der Eignung für reale Rechnungen.

## 2. Projektziele und erreichter Umfang

Der MVP sollte den vollständigen Ablauf einer authentifizierten Text-PDF-Rechnung demonstrieren: Upload, asynchrone Verarbeitung, Statusabfrage, schema-validiertes Ergebnis und Löschen. Die Abgrenzung steht in [`mvp.md`](mvp.md), die Anforderungen in [`requirements.md`](requirements.md).

| Bereich | Geplant | Erreicht / Befund |
|---|---|---|
| MVP-Kernpfad | PDF-Rechnung hochladen, extrahieren, Ergebnis abrufen und löschen | Vollständig umgesetzt; der Ende-zu-Ende-Fall ist als Integrationstest dokumentiert. Das Compose-Setup unterstützt den manuellen Demo-Durchlauf. |
| Must-Umfang | Sechs Must-Stories, unter anderem Upload, Ergebnis, Status, Rechnungsextraktion, Authentifizierung und Löschen | Die Must-Funktionen sind umgesetzt und überwiegend automatisiert geprüft. Laut Testdokumentation sind 20 von 21 Must-Akzeptanzkriterien automatisiert; die Genauigkeit (US-04 AK1) wird separat gegen das echte Modell gemessen. |
| Genauigkeit | Mindestens 90 % über Pflichtfelder und mindestens 80 % je Pflichtfeld | Im synthetischen Testset in beiden dokumentierten Läufen 100 % für Pflichtfelder. Das Testset ist klein, sauber und wurde zur Prompt-Verbesserung verwendet; daher kein Beleg für Produktionsgenauigkeit. |
| Qualitätssicherung | Automatisierte Tests mit gemocktem LLM und CI | 103 Tests bestanden; 94 % Zeilen-/Branch-Abdeckung laut [`testing.md`](testing.md). 14 von 14 gezielten Mutationen wurden nach Ergänzung von Tests erkannt. |
| Bewusste MVP-Grenzen | Keine OCR/Scans, Belege, Rechnungspositionen, Webhooks oder Web-Oberfläche | Diese Punkte bleiben außerhalb des MVP, wie geplant. Es gibt keine Aussage, dass sie für produktive Nutzung bereits abgedeckt wären. |

Der End-to-End-MVP ist damit für synthetische Text-PDF-Rechnungen demonstrierbar. Eine externe Quickstart-Zeitmessung, reale Dokumente mit Ground Truth sowie eine produktionsnahe PostgreSQL-/Redis-Testautomatisierung sind nicht belegt.

## 3. Verwendete AI-Tools und Modelle

Die folgende Übersicht übernimmt die in [`ai-usage.md`](ai-usage.md) und [`testing.md`](testing.md) dokumentierten Angaben. API-Schlüssel werden hier nicht aufgeführt.

| Tool / Modell | Einsatz | Nachweis bzw. Einschränkung |
|---|---|---|
| Claude Code, Claude Sonnet 5.5 | Requirements-Entwurf, Abgleich mit der Aufgabenstellung und Strukturierung der Deliverables | Für die erste Requirements-Phase dokumentiert. |
| Claude-Subagent, Modell Claude Sonnet 5.5 | Unabhängige, lesende Prüfung von Requirements und MVP | 12 Befunde; dieselbe Modellfamilie wie beim Entwurf, daher keine vollständig unabhängige Modellperspektive. |
| Claude Code, Claude Opus 5.5 | Schrittweise Implementierung, Fehleranalyse, Refactoring und Tests in Phase 3 | In der AI-Einsatzdokumentation benannt. |
| Claude Code / Claude-Subagent, Phase 4 | Testfallgenerierung, Edge-Case-Analyse und systematisches Code-Review | Das konkret verwendete Modell für diese Phase ist nicht protokolliert. Das wird nicht nachträglich geraten. |
| Anthropic API, `claude-sonnet-5-5` | Messung der echten Extraktion auf dem synthetischen Testset | Zwei Läufe mit `invoice-v2` und `invoice-v3`; Rohdaten liegen in `testset/results_invoice-v2.json` und `testset/results_invoice-v3.json`. |
| `FakeLLMClient` | Lokale Demo und automatisierte Integrationstests | Kein AI-Modell, sondern regelbasierter Regex-Ersatz. Seine Ergebnisse belegen keine Qualität des echten LLM. |

Kosten-/Tokenbefunde und Testset-Messungen sind in [`testing.md`, Abschnitt 5.4](testing.md#54-genauigkeit-dauer-und-kosten-mit-dem-echten-llm-nfr-01-nfr-02-nfr-11) beschrieben. Angaben zu persönlichem AI-Abonnement oder Gesamtkosten über alle Entwicklungsphasen liegen nicht vor.

## 4. AI-Einsatz nach Entwicklungsphase

| Phase | Unterstützende Tätigkeiten | Kritische Bewertung |
|---|---|---|
| Requirements Engineering | Problemdefinition und User Stories entwerfen, Anforderungen priorisieren, Aufgabenstellung abgleichen, Widersprüche suchen | Schneller strukturierter Erstentwurf. Die erste Fassung war zu groß (11 Must-Anforderungen) und ließ ein Deliverable aus. Umfang, Messziele und offene Produktfragen mussten vom Team bestätigt oder geändert werden. |
| Architektur | Vorschläge und Anforderungen zu Komponenten, Schnittstellen, Fehlerfällen und MVP-Schnitt prüfen | AI lieferte Diskussionsgrundlagen; Technologie-, Datenschutz-, Kosten- und Scope-Entscheidungen waren nicht aus dem Modell ableitbar und wurden als Teamentscheidungen bzw. offene Punkte dokumentiert. |
| Implementierung | Endpunkte und Datenmodell schrittweise erzeugen, Fehler analysieren, refaktorieren und Tests ergänzen | Der Code war im Normalfall oft schnell lauffähig. Randfälle, Schichtengrenzen und das Laufzeitverhalten im Docker-Stack erforderten Ausführung und manuelle Korrekturen. |
| Testing / Review | Testideen, Edge Cases, Review-Befunde, Mutationstest und synthetisches Testset erzeugen | Nützliche Befunde und Tests, aber auch falsche Befunde, übersehene Fehler und schwache Assertions. Tests gegen Anforderungen und konkrete Gegenproben waren entscheidend. |

### Intensität und Eigenleistung

Rückblickende Einschätzung aus Entwicklersicht: **Etwa 80 % der Implementierung wurden zunächst von AI generiert; rund 20 % wurden im Rahmen der Qualitätssicherung manuell nachgebaut oder substanziell überarbeitet.** Die Quote beschreibt grob die Herkunft der Implementierung, nicht den Anteil an Arbeitsstunden oder exakt gezählte Codezeilen. Sie ist nicht während der Entwicklung systematisch erfasst worden. Außerdem wurden auch AI-generierte Teile geprüft und korrigiert; die Grenze zwischen „generiert“ und „nachgebaut“ ist daher nicht scharf.

Das Vorgehen war iterativ: 14 Implementierungsschritte mit konkretem Ziel, direkter Ausführung, Review gegen Anforderungen und Korrekturen vor dem nächsten Schritt. In der Praxis bestand die Entwicklerarbeit damit nicht nur aus dem Schreiben des nicht-AI-generierten Anteils, sondern auch aus Prüfen, Debuggen und Nachbauen der generierten Lösung.

Für ein Folgeteam: pro Arbeitspaket AI-Anteil (Entwurf/Code/Test), manuelle Änderungszeit, Review-/Debugging-Zeit und Ergebnisstatus knapp protokollieren. Die hier genannte 80/20-Aufteilung ist eine ehrliche retrospektive Schätzung, aber kein gemessener Produktivitätswert.

## 5. Wesentliche AI-Interaktionen

Die Beispiele wurden ausgewählt, weil sie unterschiedliche Phasen abdecken und sowohl hilfreiche als auch problematische Ergebnisse enthalten. Prompttexte sind als **sinngemäße Zusammenfassungen** gekennzeichnet, sofern die Projektdokumentation sie nicht wörtlich enthält.

### 5.1 Requirements-Review: nützlich, aber kein Ersatz für Priorisierung

- **Context:** Der erste Requirements-Entwurf sollte gegen die detaillierte Aufgabenbeschreibung und Semestergröße geprüft werden.
- **Tool & Model:** Claude Code; Claude Sonnet 5.5 laut [`ai-usage.md`](ai-usage.md).
- **Prompt:** Wörtlich dokumentiert: „schaue ob alles davon umgesetzt ist, wenn nicht dann füge den rest hinzu“, zusammen mit der Aufgabenbeschreibung.
- **Result:** Fehlendes MVP-Dokument, zu viele Must-Anforderungen, fehlende Kosten-/Abhängigkeitsbetrachtung und unklare Messbarkeit wurden sichtbar. Der MVP wurde auf Rechnungen reduziert; weitere Funktionen wurden zurückgestuft.
- **Evaluation:** Hilfreich als Abdeckungscheck, nicht als autonome Produktentscheidung. Die erste, umfangreiche AI-Fassung hatte selbst 11 Must-Anforderungen und war für ein Semester zu groß.
- **Human intervention:** Das Team entschied den Umfang, priorisierte Anforderungen und ließ offene Fragen (z. B. Anbieter und Budget) ausdrücklich offen.
- **Lesson learned:** Anforderungen zuerst mit Teamkapazität, Nutzerbedarf und überprüfbaren Kriterien kontextualisieren; eine vollständige-looking Liste ist kein Beleg für einen realistischen Plan.

### 5.2 Implementierung der Extraktion: gute Iteration, fehlerhafter Erstvorschlag

- **Context:** Rechnungsfelder aus PDF-Text extrahieren, Ausgabe validieren und Netto-/Steuer-/Bruttosumme prüfen.
- **Tool & Model:** Claude Code, Claude Opus 5.5.
- **Prompt:** Sinngemäß: `extract_invoice` mit JSON-Schema und Pydantic-Validierung implementieren; Summen prüfen; LLM hinter einer Schnittstelle halten, damit Tests ohne API-Key laufen.
- **Result:** Der erste Codepfad funktionierte mit der Beispielrechnung, verwendete aber Float-Gleichheit und Wahrheitswertprüfungen für Beträge. Bei `1.10 + 2.20` konnte die Summe fälschlich abweichen; ein Steuerbetrag von `0.0` übersprang die Prüfung. Korrekturversuch und technische Retries fehlten zunächst.
- **Evaluation:** Der Vorschlag war als Startpunkt brauchbar, aber der Normalfalltest verdeckte fachliche und numerische Fehler.
- **Human intervention:** Gezielte Randfallausführung führte zu `Decimal`, Toleranz 0,01, expliziten `None`-Prüfungen, einem Korrekturversuch und begrenzten technischen Retries. Die SDK-Retries wurden deaktiviert, um verschachtelte Wiederholungen zu vermeiden. Die Anpassungen sind in Tests festgehalten.
- **Lesson learned:** Fachliche Invarianten und Grenzwerte müssen vor bzw. parallel zur Generierung in Tests übersetzt werden. „Läuft mit dem Beispiel“ reicht nicht.

### 5.3 AI-Code-Review: echte Befunde und überzeugende Fehlalarme

- **Context:** Code und Tests unabhängig von ihrer Entstehung auf Bugs, Validierung, Sicherheit, Wartbarkeit und fehlende Edge Cases prüfen.
- **Tool & Model:** Claude Code Subagent in einer frischen, lesenden Sitzung. Das genaue Phase-4-Modell wurde nicht protokolliert.
- **Prompt:** Wörtlich dokumentiert in [`review.md`](review.md#1-durchführung): systematisches Review von `app/` und `scripts/`, mit Anforderungen und konkreten Fehlerszenarien, Schweregrad und Fixvorschlag.
- **Result:** 16 Befunde und 11 Testvorschläge. Korrekt waren unter anderem der Timeout-Wettlauf und der blockierende Upload-Endpunkt. Andere Befunde waren falsch: SQLite-Zeitstempelverhalten und ein angeblich möglicher 1-GB-Body trotz kleinem `Content-Length`. Eine Fundstelle verwies auf Zeile 1091 in einer nur 64 Zeilen langen Datei.
- **Evaluation:** Mehrere nützliche Fehler wurden behoben und getestet. Das Review übersah zugleich `NaN`/`Infinity` und den schwerwiegenderen `Subtotal`-Fehler im Fake-Provider. Zwei bereits existierende Testfälle wurden als fehlend gemeldet. Die detaillierte Bewertung ist in [`review.md`](review.md) nachlesbar.
- **Human intervention:** Befunde wurden mit Code, Reproduktion oder Tests geprüft. Falsche Vorschläge wurden verworfen; richtige wurden nur nach Prüfung und mit Regressionstests übernommen.
- **Lesson learned:** AI-Reviews als Hypothesenliste behandeln. Fundstellen, Protokollannahmen, Severity und vorgeschlagene Tests unabhängig verifizieren; konkrete Ausführung fand Fehler, die das Review verfehlte.

### 5.4 Echte LLM-Ausgabe: ein unvollständiger Prompt mit messbarer Korrektur

- **Context:** Extraktion eines Testdokuments, auf dem nur ein Bruttobetrag und eine Rechnungsposition standen.
- **Tool & Model:** Anthropic API, `claude-sonnet-5-5`.
- **Prompt:** Die vorherige Regel in `invoice-v2` lautete sinngemäß „Never guess or invent values“.
- **Result:** Das Modell leitete aus der Rechnungsposition Netto und Steuer ab, obwohl diese Werte nicht auf dem Dokument standen. Damit wurde die Anforderung „fehlende Werte nicht erfinden“ verletzt (B-10).
- **Evaluation:** Problematisches, reproduzierbares Ergebnis des echten Modells; Pydantic-Schema-Validierung allein konnte semantisch plausible, aber unbelegte Werte nicht erkennen.
- **Human intervention:** Prompt auf `invoice-v3` präzisiert: Werte nicht aus Positionen oder anderen Beträgen ableiten. Im erneuten Lauf wurden auf denselben 30 Dokumenten 5/5 einfache Prompt-Injection-Fälle abgewehrt und die Pflichtfelder erneut mit 100 % gemessen.
- **Lesson learned:** Regeln müssen die konkrete unerwünschte Schlussfolgerung benennen. Der erneute Lauf am gleichen Datensatz ist eine Regression-/Optimierungsprüfung, keine unabhängige Validierung; ein separates, ungesehenes Testset bleibt nötig.

## 6. Erfolgreiche und problematische Ergebnisse im Vergleich

| AI-Ergebnis | Beobachtung | Umgang / Aussage |
|---|---|---|
| Requirements-Abgleich | Fand Scope- und Deliverable-Lücken, aber die Ausgangsfassung war überladen. | Nützlich für Vollständigkeitsprüfung; Priorisierung blieb menschliche Aufgabe. |
| Root-Cause-Analyse des Worker-Starts | Statt `packaging` isoliert nachzuinstallieren, wurde die fehlende Celery-Redis-Abhängigkeit erkannt. `celery[redis]` startete den Worker im Container; `pip check` blieb konfliktfrei. | Erfolgreiches Beispiel für Ursachenanalyse über lokale Umgebung und Laufzeitkontext hinweg. |
| Systematisches Code-Review | Fand echte Fehler, produzierte aber auch falsche Befunde und eine halluzinierte Zeilennummer. | Jeder Befund wurde verifiziert; unbestätigte AI-Vorschläge wurden nicht ungeprüft umgesetzt. |
| Generierte Tests | Zahlreiche Tests ergänzten die Suite; einzelne Assertions waren zu schwach oder nahmen falsche Annahmen an. | Mutationstest und Gegenprobe gegen alten Code machten Testlücken sichtbar. Nachbesserung führte zu 14/14 erkannten Mutationen. |
| `invoice-v2` Extraktion | AI-Modell leitete nicht belegte Werte aus einer Rechnungsposition ab. | Prompt konkretisiert und erneut gemessen; externe Dokumente bleiben nötig, um Generalisierung zu prüfen. |

Die Interaktionen zeigen: Geschwindigkeit bei der Erzeugung ist nicht gleich Qualität des Endergebnisses. Fehlerkosten entstehen durch Review, Reproduktion, Korrektur und zusätzliche Tests; genau diese Zeiten wurden nicht separat gemessen.

## 7. Typische Fehler beim AI-Einsatz aus Entwicklersicht

Die folgenden Fehlerklassen sind keine abstrakten Warnungen: Sie traten in diesem Projekt bei Requirements, Implementierung, Review oder Tests auf.

| Typischer Fehler | Konkretes Projektbeispiel | Auswirkung auf die Entwicklung | Qualitätssicherung |
|---|---|---|---|
| **Normalfall wird mit Korrektheit verwechselt** | Die erste Summenprüfung funktionierte mit der Beispielrechnung, scheiterte aber an Float-Rundung und übersprang die Prüfung bei Steuer `0.0`. | Fehler blieben im Happy Path verborgen und hätten falsche oder fehlende Warnungen erzeugt. | Grenzwerte und fachliche Invarianten als Tests formulieren; auch Nullwerte und ungewöhnliche Beträge ausführen. |
| **Plausible Logik ist fachlich falsch** | Der Fake-Provider interpretierte `Subtotal` als Bruttosumme. Das echte Modell leitete Netto und Steuer aus einer Rechnungsposition ab, obwohl die Werte nicht auf dem Beleg standen. | Schema-valide Ausgaben können trotzdem falsche Fachwerte enthalten. Der Fix erfordert oft eine konkretere Regel und eine erneute Modellmessung. | Werte gegen Dokumentinhalt und Ground Truth prüfen; Formatvalidierung nicht mit fachlicher Korrektheit gleichsetzen. |
| **Unvollständige oder falsche Review-Befunde** | Das Review meldete einen SQLite-Zeitstempelfehler und einen angeblich möglichen 1-GB-Body trotz kleinem `Content-Length`; beide Befunde waren falsch. Gleichzeitig übersah es `NaN`/`Infinity` und den `Subtotal`-Fehler. | Ungeprüfte Vorschläge können unnötige Änderungen und neue Risiken verursachen; relevante Fehler können trotz ausführlichem Review bestehen bleiben. | Jeden Befund mit Code, Protokollwissen, Reproduktion oder gezieltem Test bestätigen oder verwerfen. |
| **Halluzinierte Fundstellen und Details** | Ein Review verwies auf `manage_keys.py:1091`, obwohl die Datei 64 Zeilen hatte. | Entwickler:innen verlieren Zeit bei der Suche; Vertrauen in den restlichen Befund sinkt. | Datei und Zeile immer nachschlagen; die Plausibilität des Inhalts getrennt von der Fundstelle bewerten. |
| **Tests bestätigen den Ist-Zustand statt die Anforderung** | Ein generierter Test akzeptierte sowohl `400` als auch `413`; ein weiterer Queue-Ausfalltest nahm ein gemeinsam genutztes Ablageverzeichnis an. | Tests können grün sein, obwohl der falsche Fehlercode oder ein nicht isolierter Test geprüft wird. | Erwartungswerte aus Requirements ableiten, Fixtures auf Isolation prüfen und gezielte Mutationen bzw. Gegenproben einsetzen. |
| **Generierter Test bringt versteckte Umgebungsabhängigkeit mit** | Der vorgeschlagene AES-Test für verschlüsselte PDFs benötigte `cryptography`, das nicht als Abhängigkeit installiert war. | Tests laufen nur auf einzelnen Entwicklerrechnern oder schlagen in CI fehl. | Neue Testabhängigkeiten explizit prüfen; Tests in der vorgesehenen Minimalumgebung und CI ausführen. |
| **Umfang und Zielwerte wirken objektiv, obwohl sie Annahmen sind** | Der erste Requirements-Entwurf enthielt 11 Must-Anforderungen und frei gewählte Zielwerte, obwohl das Semesterteam diese noch nicht validiert hatte. | Das Team kann ein übergroßes oder nicht nutzervalidiertes Produkt bauen. | AI-Vorschläge als Hypothesen markieren; Scope, Messwerte, Budget und Nutzerbedarf vom Team entscheiden lassen. |
| **Testdaten und Lösung teilen dieselben blinden Flecken** | AI unterstützte sowohl die Erzeugung des synthetischen Testsets als auch Code und Prompt. Die Dokumente sind sauberer als viele reale Rechnungen. | Gute Messwerte können die Generalisierung überschätzen und bekannte Muster statt reale Vielfalt abdecken. | Ein separates, ungesehenes Set sowie unabhängige oder reale/öffentliche Daten mit manueller Ground Truth nutzen. |

**Entwicklerregel:** AI-Ausgaben sind Entwürfe und Hypothesen. Vor dem Merge müssen Verhalten, Fehlerfälle, Abhängigkeiten und fachliche Bedeutung unabhängig geprüft werden. Der Review-Aufwand ist Teil der Implementierung und darf nicht als kostenloser Nachgang behandelt werden.

## 8. Produktivität, Qualität und Ressourcen

### Produktivität und Entwicklungszeit

- **Gemessen:** Testlaufzeit Phase 4 ca. 1,1 Sekunden; drei Wiederholungen ohne Flaky Tests. Echte Modellläufe: Median 1,0 s (v2) bzw. 0,9 s (v3) je Dokument; Kosten 0,10 USD gesamt pro Lauf bzw. ungefähr 0,0035 / 0,0034 USD je Dokument. Gemessen wurde die Extraktion ohne Queue-Wartezeit.
- **Nicht gemessen:** Entwicklungsstunden, Prompting, Review, Debugging, Korrekturen und Vergleich gegen eine vollständig manuelle Umsetzung.
- **Einschätzung aus dem Arbeitsprotokoll:** AI beschleunigte den ersten Entwurf von Gerüst, Datenmodell, Endpunkten und Tests. Ein erheblicher Teil der Arbeit floss in Prüfen und Nachschärfen. Diese Aussage ist qualitativ, keine gemessene Zeitersparnis.
- **Schluss:** Es gibt Belege für schnelle Modellantworten und rasche Erstgenerierung, aber keinen belastbaren Netto-Produktivitätsgewinn in Stunden. Der zusätzliche Aufwand war besonders sichtbar bei Randfällen, Runtime-Fehlern und Review-Fehlalarmen.

### Qualität

- **Positiv:** 103 Tests bestanden; 94 % Coverage; nach Nachbesserung 14/14 gezielte Mutationen getötet; das synthetische Testset erfüllte in beiden Läufen die gesetzten Pflichtfeld-Ziele.
- **Einschränkung:** Coverage misst keine Richtigkeit. In bereits abgedeckten Zeilen lagen dennoch `NaN`/`Infinity`, die falsche `Subtotal`-Zuordnung und ein Timeout-Wettlauf. Generierte Assertions konnten zunächst den Ist-Zustand statt die Anforderung prüfen.
- **LLM-Qualität:** Der Testset-Lauf fand einen semantischen Fehler, den gemockte Tests nicht zeigen konnten. 30 sauber formatierte, synthetische Dokumente, die mit AI-Unterstützung erstellt wurden, sind keine repräsentative Stichprobe realer Eingänge. Zwei Läufe auf demselben, zur Prompt-Verbesserung genutzten Set überschätzen daher wahrscheinlich die Generalisierbarkeit.
- **Wartbarkeit:** Die Schichtung in Services, Provider-Schnittstelle, Fehlercodes und Regressionstests ist nachvollziehbar dokumentiert. Dem gegenüber stehen bewusst begrenzter Funktionsumfang und fehlende automatisierte Tests gegen PostgreSQL/Redis.

### Kosten und Datenschutz

Der dokumentierte Testlauf kostete nach Tokenzählung und angesetztem Listenpreis etwa 0,10 USD für 30 Dokumente. Dies ist keine Vollkostenrechnung für Entwicklung oder zukünftigen Betrieb. Im MVP werden synthetische/öffentliche Dokumente verwendet; Dokumenttext wird an den externen Anbieter übertragen und dessen Aufbewahrung ist nicht durch die API kontrollierbar. Vor Echtdatenbetrieb sind Datenschutzbedingungen, Aufbewahrung und Kostenlimit zu klären (siehe [`requirements.md`](requirements.md)).

## 9. Risiken und Grenzen

1. **Halluzination und unbelegte Ableitung:** Schema-valides JSON kann fachlich falsch sein. Die Summen- und Feldvalidierung erkennt nicht alle plausiblen, aber unbelegten Werte.
2. **Kontext- und Promptabhängigkeit:** Das Verhalten hängt von Modell, Prompt, Dokumentlayout und Instruktionen ab. Promptänderungen können Qualität verändern; Versionierung (`model_version`) hilft bei Nachvollziehbarkeit, garantiert aber keine Reproduzierbarkeit.
3. **Review-Fehlalarme und Auslassungen:** AI kann plausible falsche Befunde oder Fundstellen liefern und relevante Fehler übersehen. Ein frischer Subagent reduziert Bestätigungsfehler, beseitigt gemeinsame Modellblindstellen aber nicht.
4. **Synthetische Testdaten:** Saubere, generierte PDFs decken reale Layoutvielfalt, Tabellen, Logos und widersprüchliche Fußzeilen nicht ausreichend ab. 100 % auf 30 Dokumenten bedeutet keine 100 % in der Praxis.
5. **Prompt Injection:** Die Dokumentdaten werden abgegrenzt und Instruktionen setzen Grenzen; fünf einfache Injektionsfälle bestanden. Das ist keine Garantie gegen raffiniertere Dokumentinhalte.
6. **Datenschutz und Anbieterabhängigkeit:** Übertragene Inhalte können außerhalb der eigenen Löschkontrolle liegen; Verfügbarkeit, Rate Limits und Anbieterbedingungen liegen außerhalb des Anwendungscodes.
7. **Fake-Provider-Verwechslung:** Der Regex-Fake ist für lokale Demo und Tests nützlich, ist aber kein Ersatz für das echte Modell. Bei falscher Produktionskonfiguration kann er stillschweigend Ergebnisse mit deutlich geringerer Aussagekraft liefern.
8. **Nicht quantifizierter Entwicklungsaufwand:** Ohne Zeitaufschreibung lässt sich AI-generierter Code nicht fair gegen manuelle Entwicklung vergleichen; Review und Nacharbeit dürfen nicht als kostenlos behandelt werden.

## 10. Lessons Learned und nächste Verbesserungen

1. **AI als Beschleuniger für Entwürfe und Suchräume nutzen, nicht als Abnahmeinstanz.** Anforderungen, Code-Review-Befunde und Testerwartungen müssen mit Quellen, Laufzeitverhalten oder Tests belegt sein.
2. **Früh kleine, prüfbare Schritte wählen.** Ziel/Anforderung, Änderung, Randfallausführung und Review pro Arbeitspaket halten Fehler klein und leichter zuzuordnen.
3. **Anforderungen in Tests übersetzen, bevor generierter Code als fertig gilt.** Tests müssen den geforderten Wert prüfen, nicht bloß den vorhandenen Code bestätigen. Mutationstests und Gegenproben sind dafür hilfreich.
4. **Echtes Modellverhalten getrennt von Codeverhalten evaluieren.** Gemockte Tests sichern die Anwendung; ein unverändertes, ungesehenes Testset und manuelle Ground Truth prüfen die Extraktionsqualität.
5. **Produktivität vollständig erfassen.** Für zukünftige Aufgaben Bearbeitungszeit getrennt nach Prompting, Generierung, Review, Debugging und manueller Implementierung notieren. Nur vergleichbare Aufgaben und gleiche Qualitätskriterien erlauben einen fairen Vergleich.
6. **Produktionsreife nicht aus MVP-Metriken ableiten.** Vor Echtdatenbetrieb reale bzw. öffentliche Rechnungen, Datenschutz- und Retention-Prüfung, Budgetgrenze sowie PostgreSQL-/Redis-Integrationstests ergänzen.
7. **AI-Anteile und Modelle reproduzierbar dokumentieren.** Bei jeder wesentlichen Interaktion Tool, Modellversion (falls bekannt), Prompt/Ziel, Änderung, Prüfschritte und verworfene Vorschläge erfassen. Unbekannte Angaben klar als unbekannt markieren.

## 11. Präsentation und Live-Demo

Dieser Abschnitt ist ein Ablaufvorschlag zur Vorbereitung; er behauptet nicht, dass Präsentation oder Live-Demo bereits stattgefunden haben.

### Präsentationsstruktur (ca. 6 Folien)

1. **Problem und MVP:** Rechnungstext-PDF → asynchrone API → validiertes JSON; Scope und bewusst ausgeschlossene Features.
2. **Architektur:** FastAPI, PostgreSQL, Redis/Celery, Dateiablage und LLM-Provider; Fake- und Anthropic-Modus unterscheiden.
3. **Ergebnis gegen Anforderungen:** Must-Umfang, Teststatus und synthetische Genauigkeitsmessung samt Einschränkungen.
4. **AI-Einsatz:** Modelle/Tools und Einsatz in Requirements, Architektur, Implementierung und Tests; die retrospektive 80/20-Schätzung als solche kennzeichnen und erklären, dass sie nicht zeitlich oder anhand von Codezeilen gemessen wurde.
5. **Erfolge und Probleme:** Root-Cause-Analyse bzw. iterative Extraktion gegenüber falschen Review-Befunden und `invoice-v2`-Fehler.
6. **Fazit und nächste Schritte:** Wo AI half, wo menschliche Prüfung entscheidend war, sowie ungesehene Testdaten, Datenschutz und Zeitmessung.

### Live-Demo: nachvollziehbarer MVP-Fall

1. Demo-Stack starten und `LLM_PROVIDER=fake` verwenden, damit die Vorführung ohne externe LLM-API und Modellkosten reproduzierbar ist (Setup siehe [`README.md`](../README.md#setup-und-start)).
2. API-Key anlegen und synthetische Beispielrechnung erzeugen.
3. Rechnung authentifiziert hochladen; `202` sowie Dokument- und Job-ID zeigen.
4. Jobstatus bis `done` abfragen und danach das JSON-Ergebnis mit Schema-Version, Feldern, Warnungen und `model_version` zeigen.
5. Dokument löschen; `204` und anschließend `404` beim erneuten Abruf demonstrieren.
6. Optional einen negativen Fall ergänzen (z. B. Nicht-PDF oder fehlender API-Key), um Fehlerformat und Eingabevalidierung zu zeigen.

**Vorbereitung:** Stack und API-Key vor der Präsentation prüfen, Beispiel-PDF lokal bereithalten, Ausgaben ohne echte Zugangsdaten zeigen und einen Screenshot bzw. vorbereiteten Ablauf als Fallback bereithalten. Falls die echte Anthropic-Integration demonstriert wird, API-Key nicht teilen und externe Latenz/Kosten als Abhängigkeit benennen.
