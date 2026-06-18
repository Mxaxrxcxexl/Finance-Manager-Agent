# Bewerberpipeline

> Eine lokale, KI-gestützte Human-in-the-Loop-Pipeline für den gesamten Bewerbungsprozess: von der Stellensuche über individuelle Unterlagen und Versandkontrolle bis zum simulierten Bewerbungsgespräch.

## TL;DR

Die **Bewerberpipeline** bündelt alle Schritte einer Bewerbung in einer zentralen Weboberfläche. Agenten erledigen Recherche, Bewertung, Texterstellung, Vorbereitung und Simulation. Der Mensch behält an allen entscheidenden Stellen die Kontrolle.

Aktuell ist **Phase 1: Stellen finden** als funktionierender Prototyp umgesetzt. Die Pipeline ist nicht auf eine bestimmte Berufsgruppe, Branche oder Erfahrungsstufe beschränkt:

- Suchprofil direkt im Dashboard bearbeiten und als Markdown speichern
- offizielle Karriereportale und Unternehmensseiten durchsuchen
- Treffer deduplizieren, bewerten und auf einer Karte darstellen
- Stellen in die engere Wahl übernehmen oder dauerhaft verwerfen
- weitere Suchrunden per Button starten
- Entscheidungen und Suchergebnisse lokal und nachvollziehbar speichern

Die im Repository enthaltene Stellencheckliste und die vorhandenen Suchergebnisse dienen zunächst als Demo-Daten. Sie zeigen den Ablauf beispielhaft und können später durch ein beliebiges persönliches Such- und Bewerbungsprofil ersetzt werden.

Die finale Oberfläche soll alle sechs Phasen als Reiter enthalten. Dadurch wird die gesamte Pipeline über das Dashboard bedient, ohne für normale Arbeitsabläufe direkt in Codex oder einem Chat mit GPT-5.5 arbeiten zu müssen.

## Projektstatus

| Bereich | Status |
|---|---|
| Grundstruktur und Prozessvertrag | umgesetzt |
| Phase 1: Stellen finden | Prototyp funktionsfähig |
| Suchprofil als Markdown bearbeiten | umgesetzt |
| Suche in mehreren offiziellen Karrierequellen | umgesetzt |
| Scoring, Tabelle, Filter und Karte | umgesetzt |
| Engere Wahl und dauerhafte Ausschlüsse | umgesetzt |
| Wiederholbarer Suchlauf über das Dashboard | umgesetzt |
| Phase 2 bis Phase 6 | geplant |
| Geschützter GPT-5.5-Backend-Adapter | geplant |
| Versand- und E-Mail-Integration | geplant |

Das Projekt wird phasenweise entwickelt: Zuerst wird ein Agent erstellt, anschließend im Human-in-the-Loop getestet und verbessert. Erst nach ausdrücklicher Freigabe beginnt die nächste Phase.

Die vollständige Aufgaben- und Entwicklungscheckliste befindet sich in [`TODO.md`](TODO.md).

## Zielbild

Die finale `dashboard.html` bildet die vollständige Bewerbungspipeline in einer Oberfläche ab:

| Reiter | Phase | Aufgabe |
|---|---|---|
| 1 | Stellen finden | Stellen recherchieren, prüfen, deduplizieren und bewerten |
| 2 | Stellen auswählen | Treffer vergleichen, priorisieren, zurückstellen oder verwerfen |
| 3 | Unterlagen erstellen | Anschreiben und Bewerbungsunterlagen stellenspezifisch erstellen |
| 4 | Bewerbungen versenden | Empfänger, Nachricht und Anhänge prüfen und nach Freigabe versenden |
| 5 | Eingang prüfen | Versand, Eingangsbestätigung und Vollständigkeit nachverfolgen |
| 6 | Gespräch simulieren | Bewerbungsgespräche mit einer KI-Unternehmensrolle üben und verbessern |

Jeder Reiter besitzt einen eigenen Arbeitszustand, Agenten-Loop und Freigabepunkt. Ergebnisse einer Phase werden strukturiert an die nächste Phase übergeben.

## Funktionsweise

```mermaid
flowchart LR
    A["Suchprofil und Kandidatenprofil"] --> B["Phase 1: Stellen finden"]
    B --> C["Phase 2: Auswahl"]
    C --> D["Phase 3: Unterlagen"]
    D --> E["Phase 4: Versand"]
    E --> F["Phase 5: Kontrolle"]
    F --> G["Phase 6: Interviewtraining"]

    H["Menschliche Prüfung"] --> B
    H --> C
    H --> D
    H --> E
    H --> F
    H --> G
```

Eine Phase durchläuft grundsätzlich diese Zustände:

```text
not_started -> collecting_input -> working -> awaiting_review -> revising -> approved
```

Der Agent darf Ergebnisse vorbereiten und eine Prüfung anfordern. Nur der Mensch darf eine Phase freigeben. Feedback kann ausschließlich für eine Stelle, für eine Runde oder dauerhaft für den Agenten gelten.

## Human-in-the-Loop

Die Pipeline automatisiert Arbeit, aber nicht die Verantwortung.

Pro Such- oder Bearbeitungsrunde kann der Nutzer:

- Vorschläge annehmen
- Änderungen verlangen
- Stellen zurückstellen
- Stellen dauerhaft verwerfen
- weitere Ergebnisse anfordern
- Kriterien ergänzen
- eine Phase ausdrücklich freigeben

Wiederkehrendes oder ausdrücklich dauerhaftes Feedback wird in `state/feedback.md` dokumentiert und kann Suchkriterien, Bewertung, Vorlagen oder Agentenanweisungen verbessern.

## Features

### Bereits umgesetzt

- lokales Web-Dashboard ohne externes Frontend-Framework
- zwei aktive Reiter für Stellencheckliste und Ergebnisse
- Speicherung der Checkliste in `Stellencheckliste.md`
- direkte Suche auf Unternehmens- und ATS-Karriereseiten
- Unterstützung für SuccessFactors, SmartRecruiters, Personio XML und Rexx
- konfigurierbare Liste offizieller Suchquellen
- kanonische URLs und Duplikaterkennung
- Ausschluss bereits verworfener Stellen bei späteren Suchläufen
- Begrenzung neuer automatischer Vorschläge pro Runde
- Kennzeichnung ungeprüfter Treffer als `vorläufig`
- Treffergenauigkeit zwischen 0 und 100 Prozent
- sichtbare Match-Gründe, Lücken und Unsicherheiten
- Statusfilter, Textsuche und Mindestscore
- farbliche Hervorhebung der Treffergenauigkeit
- responsive Standortkarte
- lokale Speicherung von Ergebnissen, Entscheidungen und Suchmetadaten
- einfacher Start per Doppelklick unter macOS

### Geplant

- gemeinsame Oberfläche mit allen sechs Phasen
- Kandidatenprofil und Dokumentenverwaltung im Dashboard
- detaillierte Vergleichsansicht für die engere Wahl
- stellenspezifische Lebenslauf- und Anschreibenvarianten
- Versionsvergleich und Freigabe einzelner Dokumente
- Ansprechpartner- und Kontaktprüfung
- Versandvorschau mit Empfänger, Betreff, Text und Anhängen
- E-Mail- oder Bewerbungsportal-Integration
- Zustell- und Eingangsstatus
- kontrollierte Follow-up-Vorschläge
- sprach- oder textbasiertes KI-Bewerbungsgespräch
- Auswertung von Antworten nach Inhalt, Struktur und Wirkung
- Lernschleifen und agentenspezifische Qualitätsmetriken
- optionaler Zeitplan für regelmäßige Suchläufe

## Web-Dashboard

Das Dashboard läuft lokal unter:

```text
http://127.0.0.1:8765
```

Die Oberfläche kommuniziert mit einem kleinen lokalen Python-Dienst. Dieser übernimmt Dateizugriffe, startet Agenten oder Suchskripte und liefert den aktuellen Zustand an das Frontend.

Wichtig: Eine statische HTML-Datei kann GPT-5.5 nicht direkt und sicher ausführen. Für die geplante Bedienung ohne Codex-Chat wird ein geschützter Backend-Adapter benötigt:

```mermaid
flowchart LR
    UI["dashboard.html"] --> API["Lokaler Pipeline-Server"]
    API --> AGENT["Phasen-Agent"]
    AGENT --> MODEL["GPT-5.5 / Modellanbieter"]
    AGENT --> FILES["Lokale Projektdateien"]
    AGENT --> TOOLS["Web, Dokumente, E-Mail"]
    FILES --> UI
```

API-Schlüssel und Zugangsdaten dürfen dabei niemals im HTML oder Browsercode liegen. Sie gehören in die lokale Laufzeit beziehungsweise in eine geschützte Serverkonfiguration.

## Phase 1: Stellensuche

Der aktuelle Prototyp enthält beispielhafte Suchergebnisse, anhand derer sich Auswahl, Bewertung, Filterung und wiederholte Suchläufe testen lassen. Diese Demo-Daten sind kein festes fachliches Profil des Projekts.

Die Pipeline kann beispielsweise für folgende Bereiche konfiguriert werden:

- Softwareentwicklung und IT
- kaufmännische und administrative Berufe
- Beratung und Projektmanagement
- Marketing, Vertrieb und Kommunikation
- technische und handwerkliche Berufe
- Forschung, Bildung und öffentlicher Dienst
- Berufseinstieg, Fachpositionen und Führungsrollen

Welche Stellen gesucht und wie sie bewertet werden, ergibt sich ausschließlich aus dem jeweils hinterlegten Kandidatenprofil, der Stellencheckliste und den Suchkriterien.

Der Suchagent:

1. liest das Suchprofil und vorhandene Entscheidungen,
2. fragt konfigurierte offizielle Karrierequellen ab,
3. erkennt Stellen, die zum konfigurierten Berufs- und Suchprofil passen,
4. entfernt bereits bekannte oder verworfene URLs,
5. bewertet neue Treffer heuristisch,
6. markiert neue Treffer zunächst als `vorläufig`,
7. speichert Ergebnisse und Suchprotokoll lokal.

Die Treffergenauigkeit berücksichtigt:

- Rollenpassung
- fachliche und technische Passung
- Region und Arbeitsmodell
- Entwicklungsmöglichkeiten
- Unternehmenspassung
- Qualität der verfügbaren Belege

Ein Score ist eine Entscheidungshilfe, keine Einstellungswahrscheinlichkeit und keine Garantie.

## Datenquellen

Die Suche kann unterschiedliche Quellen kombinieren:

- offizielle Karriereseiten von Unternehmen
- öffentliche Schnittstellen von Bewerbermanagementsystemen
- branchenspezifische Stellenbörsen
- allgemeine Stellenportale
- öffentliche Ausschreibungs- und Karriereportale
- gezielt hinterlegte Wunscharbeitgeber

Die Demo-Konfiguration enthält bereits einige beispielhafte Unternehmensquellen. Sie werden in `config/job_sources.json` verwaltet und können entfernt, ergänzt oder vollständig ersetzt werden. Direkte Unternehmensanzeigen und offizielle Primärquellen werden gegenüber aggregierten Suchtreffern bevorzugt.

Das Projekt:

- umgeht keine Logins, Paywalls oder CAPTCHAs,
- respektiert technische Einschränkungen der Quellseiten,
- bricht bei einem einzelnen Quellenfehler nicht den gesamten Suchlauf ab,
- kennzeichnet fehlende oder unsichere Angaben,
- erfindet keine Stellen, Gehälter, Ansprechpartner oder Anforderungen.

## Tools und Technologien

| Bereich | Technologie |
|---|---|
| Frontend | HTML5, CSS3, Vanilla JavaScript, SVG |
| Lokaler Dienst | Python 3, `http.server` |
| Websuche | Python Standardbibliothek, offizielle Karriere- und ATS-Endpunkte |
| Datenhaltung | JSON, YAML, CSV und Markdown |
| Agentendefinition | Markdown-Skills und OpenAI-Agentenkonfiguration |
| Statusmodell | YAML und Markdown |
| Karte | responsive SVG-Projektion |
| KI-Orchestrierung | aktuell über Codex, später über geschützten GPT-5.5-Backend-Adapter |
| Versionsverwaltung | für Git und GitHub vorbereitet |

Der aktuelle Prototyp benötigt keine zusätzlichen Python-Pakete.

## Schnellstart

### macOS

`STELLENRADAR_STARTEN.command` doppelt anklicken.

Das Skript:

1. wechselt in den Projektordner,
2. startet den lokalen Dienst, falls er noch nicht läuft,
3. öffnet das Dashboard im Standardbrowser.

### Plattformunabhängig

Voraussetzung: Python 3.

```bash
python3 server.py
```

Danach im Browser öffnen:

```text
http://127.0.0.1:8765
```

Beenden mit `Ctrl+C` im Terminal.

## Bedienung

### Suchprofil pflegen

1. Reiter **Stellencheckliste** öffnen.
2. Anforderungen, Wünsche und Ausschlusskriterien ergänzen.
3. **Checkliste speichern** wählen.
4. Die Angaben werden direkt in `Stellencheckliste.md` geschrieben.

### Suchlauf starten

1. Reiter **Ergebnisse** öffnen.
2. **Suchagent neu starten** wählen.
3. Der Server prüft die konfigurierten Karrierequellen.
4. Neue passende Treffer werden ergänzt und als `vorläufig` markiert.

### Entscheidungen treffen

- Checkbox **auswählen**: Stelle in die engere Wahl übernehmen
- **Verwerfen**: Stelle aus der aktiven Ansicht entfernen
- Filter **Nur verworfene Treffer**: Entscheidungen prüfen oder zurückholen

Die Entscheidungen werden in `data/decisions.json` gespeichert und bleiben über neue Suchrunden hinweg erhalten.

## API-Endpunkte

Der lokale Dienst stellt aktuell folgende Endpunkte bereit:

| Methode | Endpunkt | Funktion |
|---|---|---|
| `GET` | `/api/state` | Checkliste, Stellen, Entscheidungen und Suchstatus laden |
| `POST` | `/api/checklist` | Markdown-Checkliste speichern |
| `POST` | `/api/decision` | Stelle öffnen, auswählen oder verwerfen |
| `POST` | `/api/search` | neuen Suchlauf starten |

Die API ist derzeit ausschließlich an `127.0.0.1` gebunden und damit nicht als öffentlicher Webdienst gedacht.

## Projektstruktur

```text
.
├── README.md
├── TODO.md
├── PIPELINE.md
├── Stellencheckliste.md
├── CHECKLISTE_PHASE_1.html
├── CHECKLISTE_PHASE_1.md
├── dashboard.html
├── server.py
├── STELLENRADAR_STARTEN.command
├── agents/
│   └── find-job-opportunities/
│       ├── SKILL.md
│       ├── agents/openai.yaml
│       └── references/scoring.md
├── config/
│   ├── job_sources.json
│   └── search-criteria.yaml
├── data/
│   ├── jobs.json
│   ├── jobs.csv
│   ├── decisions.json
│   └── search_meta.json
├── profile/
│   └── candidate-profile.md
├── scripts/
│   └── refresh_jobs.py
└── state/
    ├── pipeline.yaml
    └── feedback.md
```

### Zentrale Dateien

| Datei | Bedeutung |
|---|---|
| `dashboard.html` | zentrale Weboberfläche der aktuellen Stellensuche |
| `server.py` | lokaler API- und Dateiserver |
| `Stellencheckliste.md` | aktuell im Dashboard bearbeitetes Suchprofil |
| `scripts/refresh_jobs.py` | wiederholbarer Abruf offizieller Stellenquellen |
| `config/job_sources.json` | technische Konfiguration der Karrierequellen |
| `config/search-criteria.yaml` | strukturiertes Zielbild für Suche und Scoring |
| `data/jobs.json` | ausführliche Stellen- und Bewertungsdaten |
| `data/decisions.json` | persistente menschliche Auswahlentscheidungen |
| `data/search_meta.json` | Zeitpunkt, Status und Fehler eines Suchlaufs |
| `PIPELINE.md` | Prozessvertrag und Definition of Done je Phase |
| `state/pipeline.yaml` | aktueller Zustand der sechs Phasen |
| `state/feedback.md` | Lern- und Feedbackprotokoll |
| `agents/find-job-opportunities/` | Agentendefinition für Phase 1 |

`CHECKLISTE_PHASE_1.html` und `CHECKLISTE_PHASE_1.md` sind frühe Prototypen. Das aktive Dashboard verwendet `Stellencheckliste.md`.

## Sicherheit und Freigaben

Besonders Phase 4 benötigt harte Schutzregeln:

- keine Bewerbung ohne unmittelbare Vorschau
- keine Kontaktaufnahme ohne ausdrückliche Freigabe
- Empfänger, Betreff, Nachricht und Anhänge vor jedem Versand anzeigen
- keine erfundenen Erfahrungen oder Qualifikationen
- kein automatisches Hochladen persönlicher Dokumente ohne Bestätigung
- Versandzeitpunkt und Nachweis protokollieren
- Follow-ups nur nach Freigabe versenden
- Geheimnisse und API-Schlüssel nicht im Repository speichern

Bei öffentlich sichtbaren GitHub-Repositories sollten persönliche Profile, Lebensläufe, Kontaktdaten, Gehaltsangaben und Bewerbungsunterlagen über `.gitignore` ausgeschlossen oder durch Beispieldateien ersetzt werden.

## Grenzen des aktuellen Prototyps

- Phase 2 bis Phase 6 besitzen noch keine aktive Oberfläche.
- Die aktuelle Suche deckt konfigurierte Quellen ab, aber nicht automatisch das gesamte Web.
- Manche Karriereportale können ihre Struktur oder Schnittstellen ändern.
- Automatisch entdeckte Treffer benötigen eine redaktionelle Detailprüfung.
- Gehalt, Aktualität und Arbeitsmodell sind nicht in jeder Anzeige angegeben.
- Die Karte nutzt gespeicherte beziehungsweise abgeleitete Koordinaten und keinen externen Kartendienst.
- Ein sicherer GPT-5.5-Aufruf aus dem Dashboard ist noch nicht implementiert.
- Versand und Posteingangsprüfung sind noch nicht mit einem E-Mail-Konto verbunden.

## Roadmap

1. Phase 1 im Dashboard weiter stabilisieren und Feedbackmodell anbinden.
2. Phase 2 als Vergleichs- und Freigabeansicht ergänzen.
3. Kandidatenprofil und Nachweisbibliothek für Phase 3 strukturieren.
4. Dokumentgenerator mit Quellenprüfung und Einzelpaket-Freigabe bauen.
5. Sicheren Versandadapter mit zwingender Vorschau implementieren.
6. Eingangs- und Follow-up-Tracking ergänzen.
7. Interviewagent mit Rollenprofil, Bewertung und Wiederholungsloop entwickeln.
8. Alle Phasen in einer gemeinsamen Navigation und Zustandsmaschine verbinden.
9. Geschützten Modelladapter integrieren, damit Agenten direkt aus dem Dashboard gestartet werden können.
10. Tests, Beispielkonfiguration, `.gitignore`, Lizenz und Deployment-Dokumentation ergänzen.

## Entwicklungsprinzipien

- primäre und direkte Quellen bevorzugen
- menschliche Entscheidungen erhalten
- Annahmen und Unsicherheiten sichtbar machen
- kleine, überprüfbare Agenten-Loops verwenden
- keine Phase automatisch freigeben
- Daten lokal und nachvollziehbar speichern
- dauerhafte Optimierungen aus dokumentiertem Feedback ableiten
- externe Aktionen nur mit expliziter Freigabe ausführen

## Autor

**Matmax**

Konzept, Workflow und Produktentwicklung der Bewerberpipeline.

## Hinweis

Dieses Projekt unterstützt bei Recherche, Organisation und Vorbereitung. Es ersetzt weder die eigene Prüfung einer Stellenanzeige noch die bewusste Entscheidung über Inhalt und Versand einer Bewerbung.
