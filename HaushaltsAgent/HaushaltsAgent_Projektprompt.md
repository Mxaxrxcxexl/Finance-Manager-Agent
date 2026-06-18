# Projekt-Prompt für das neue Projekt: HaushaltsAgent (FinanzDashboard)

> Diesen Text kannst du als ersten Prompt in deinem neuen Projekt einfügen,
> damit Claude direkt weiß, was zu tun ist.

---

## Auftrag

Ich möchte im Rahmen meines Hochschulmoduls "Data Science & KI" einen
**HaushaltsAgenten** bauen – einen KI-gestützten Agenten, der meine
Kontoauszüge automatisch auswertet, Ausgaben kategorisiert, Abos erkennt
und mein Budget im Blick behält. Das Ergebnis soll ein **lokales,
interaktives HTML-Dashboard** sein, das ich im Browser öffne und über
einen "Aktualisieren"-Button mit neuen Daten füttern kann.

Bitte baue das komplette Projekt (Ordnerstruktur, Python-Code, lokaler
Server, Dashboard) hier in Cowork direkt in meinem Projektordner auf –
ich möchte die Dateien nicht manuell anlegen. Das Endergebnis soll aber
ein **eigenständiges, lokal lauffähiges Programm** sein und Modellagnostisch gehen (Python-Server +
HTML-Dashboard), das ich später einmal kurz in VS Code öffne, starte und
ggf. mit Claude Code weiterentwickle (Prüfungsvorgabe: VS Code + Claude Code).

Als strukturelle Orientierung kannst du den Aufbau des mitgelieferten
Projekts `BewerbungenDemo` nutzen (lokaler Python-Server `server.py` +
`dashboard.html` als Single-Page-Oberfläche, die per `fetch()` mit
`/api/...`-Endpunkten kommuniziert, Daten in JSON/CSV-Dateien, Agenten als
einzelne Skripte/Skills, ein `.command`/`.bat`-Starter zum Doppelklicken,
ein `README.md` mit Schnellstart-Anleitung). Das gleiche Grundprinzip soll
für den HaushaltsAgenten verwendet werden – nur eben mit Finanzdaten statt
Bewerbungen.

---

## Kernfunktionen (Must-Have)

1. **Datenimport**: Kontoauszüge (CSV, optional PDF) aus einem festen
   Ordner (`Kontoauszüge`) einlesen. Beliebig viele Dateien,
   auch ältere Monate/Jahre, dürfen dort liegen – Duplikate (gleiche
   Buchung in mehreren Exporten) werden automatisch erkannt und nicht
   doppelt gezählt.
2. **Automatische Kategorisierung**: Jede Buchung wird über die
   Anthropic Claude API einer Kategorie zugeordnet (z. B. Miete,
   Lebensmittel, Freizeit, Mobilität, Versicherung, Abo, Sonstiges).
3. **Abo-/Vertragserkennung**: Wiederkehrende, gleich hohe Buchungen
   (z. B. monatlich) werden automatisch als Abo/Vertrag erkannt und in
   einer eigenen Übersicht aufgelistet (Name, Betrag, Rhythmus, geschätzte
   Jahreskosten).
4. **Budget-Tracking**: Der Nutzer kann pro Kategorie ein monatliches
   Budget hinterlegen (z. B. in einer Konfigurationsdatei). Das Dashboard
   zeigt, wie viel vom Budget bereits ausgegeben wurde.
5. **Historie & Vergleiche**: Da alle Buchungen zentral gespeichert
   werden (z. B. SQLite oder JSON/CSV), können Monate und Jahre
   miteinander verglichen werden (z. B. "Januar 2026 vs. Januar 2025").
6. **Aktualisieren-Button**: Im Dashboard löst ein Button die erneute
   Verarbeitung neuer Dateien im Datenordner aus – die Diagramme und
   Kacheln aktualisieren sich, ohne dass die Seite komplett neu geladen
   werden muss.
7. **Modellagnostik**: Der Kategorisierungsschritt soll so gebaut werden,
   dass das verwendete Modell/der Anbieter (z. B. Anthropic, OpenAI)
   über eine Konfigurationsdatei austauschbar ist – auch wenn wir
   anfangs mit Claude arbeiten.
8. **Datenschutz/Sicherheit**: Keine Online-Banking-Anbindung, keine
   Zugangsdaten/API-Keys im Code – alles über `.env` und manuellen
   CSV-Export aus dem Online-Banking.

---

## Vorschläge für das HTML-Dashboard (Features, gerne kreativ erweitern)

Das Dashboard sollte mehrere Reiter/Bereiche haben, ähnlich wie bei
`BewerbungenDemo`. Hier ein paar konkrete, "coole" Ideen:

### Tab "Übersicht"
- **KPI-Kacheln** ganz oben: verfügbares Budget diesen Monat,
  Gesamtausgaben diesen Monat, Einnahmen, Sparquote in %
- **Donut-/Tortendiagramm**: Ausgabenverteilung nach Kategorie
  (anklickbar -> filtert die Buchungstabelle darunter)
- **Fortschrittsbalken pro Kategorie**: "Lebensmittel: 180 € von 250 €
  Budget verbraucht" – farbliche Warnung (grün/gelb/rot), wenn ein
  Budget überschritten wird
- **Top-5-Liste**: größte Einzelausgaben des Monats

### Tab "Verlauf"
- **Liniendiagramm**: monatliche Ausgaben über die Zeit, pro Kategorie
  ein- und ausblendbar
- **Jahresvergleich**: gleicher Monat über mehrere Jahre
  nebeneinander (Balkendiagramm)
- **Kalender-Heatmap**: an welchen Tagen wurde besonders viel
  ausgegeben (Farbintensität = Höhe der Ausgaben)

### Tab "Abos & Verträge"
- Tabelle aller erkannten Abos: Name, Betrag, Rhythmus
  (monatlich/jährlich), geschätzte Jahreskosten
- **Gesamtsumme aller Abos pro Monat/Jahr** als Kachel
- Sortierbar nach Kosten, mit kleinem Hinweis "teuerstes Abo"
- Optional: Markierung "ungenutzt?" für Abos, die der Nutzer manuell
  als "kündigen?" markieren kann (wird lokal gespeichert)

### Tab "Buchungen" (Detailansicht)
- Durchsuchbare/filterbare Tabelle aller Buchungen
  (Datum, Beschreibung, Betrag, Kategorie)
- Manuelle Korrektur der Kategorie möglich (Dropdown), Korrektur wird
  gespeichert und kann zukünftige Kategorisierungen verbessern

### Tab "Sparziele" (optional, "nice to have")
- Nutzer kann ein Sparziel definieren (z. B. "1000 € bis Dezember")
- Fortschrittsbalken zeigt aktuellen Stand basierend auf
  Einnahmen/Ausgaben

### Allgemein
- **"Aktualisieren"-Button** oben rechts (mit kleinem Lade-Spinner
  während der Verarbeitung)
- Anzeige "Letzte Aktualisierung: TT.MM.JJJJ, HH:MM"
- Responsive Design, freundliche Farben, evtl. Dark-Mode-Toggle

---

## Geplante Architektur (analog BewerbungenDemo)

```text
haushalts-agent/
├── README.md
├── PIPELINE.md            # Prozessbeschreibung / Ablauf
├── start.bat               # Doppelklick-Starter (Windows)
├── server.py                # lokaler Python-Server (http.server o. Flask)
├── dashboard.html            # Single-Page-Dashboard (HTML/CSS/JS, Chart.js)
├── config/
│   ├── budget.json            # Budgets pro Kategorie
│   └── llm_config.json        # Modell/Provider-Einstellungen
├── data/
│   ├── kontoauszuege/          # hier legt der Nutzer CSV/PDF-Dateien ab
│   ├── transaktionen.db        # zentrale Datenbasis (SQLite)
│   └── abos.json                # erkannte Abos
├── agents/
│   ├── importer.py              # liest Kontoauszüge ein, normalisiert
│   ├── categorizer.py           # Kategorisierung via Claude API
│   ├── abo_detector.py          # erkennt wiederkehrende Buchungen
│   └── analyzer.py               # Budget-/Verlaufsberechnungen
├── prompts/
│   └── categorizer_prompt.md
└── .env                          # ANTHROPIC_API_KEY (lokal, nicht teilen)
```

---

## Nutzungsablauf (für den Endnutzer)

1. Einmalig: Projekt in VS Code öffnen, Pakete installieren, `.env` mit
   eigenem API-Key befüllen.
2. `start.bat` doppelklicken -> lokaler Server startet, Dashboard öffnet
   sich automatisch im Browser unter `http://127.0.0.1:8765`.
3. Kontoauszug-Datei(en) aus dem Online-Banking exportieren und in
   `data/kontoauszuege/` ablegen (per Explorer, kein Code nötig).
4. Im Dashboard auf **"Aktualisieren"** klicken.
5. Der Server verarbeitet neue Dateien (Kategorisierung über Claude API),
   aktualisiert die Datenbasis, das Dashboard zeigt neue Diagramme,
   Kacheln und die Abo-Übersicht.
6. Bei Bedarf: Kategorien manuell korrigieren, Budgets in `config/budget.json`
   anpassen.

---

## Hinweis zur Prüfungsleistung

Bitte denke bei der Umsetzung mit, dass am Ende auch eine **10-seitige
Word-Dokumentation** über den gesamten Entwicklungsprozess erstellt
werden soll (Architektur, Multi-Agenten-Design, Prompt-Engineering,
Implementierungsschritte, Ausgabeformat) – ähnlich wie beim
vorherigen BewerbungsAgent-Projekt. Die Doku kann am Ende des Projekts
erstellt werden, sobald der Agent funktioniert.
