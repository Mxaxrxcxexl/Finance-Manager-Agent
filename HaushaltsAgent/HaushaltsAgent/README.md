# Finance Manager

Ein lokales Haushaltsbuch-Dashboard, das deine Kontoauszuege (CSV-Export deiner
Bank) automatisch einliest, Buchungen kategorisiert, Abos/wiederkehrende
Zahlungen erkennt und alles in einem interaktiven Dashboard im Browser
anzeigt - vollstaendig lokal auf deinem Rechner, ohne Online-Banking-Zugang.

## Inhaltsverzeichnis

1. [Voraussetzungen](#voraussetzungen)
2. [Welches KI-Modell passt zu mir?](#welches-ki-modell-passt-zu-mir)
3. [Erste Einrichtung](#erste-einrichtung)
4. [Starten](#starten)
5. [Kontoauszuege hinzufuegen](#kontoauszuege-hinzufuegen)
6. [Projektstruktur](#projektstruktur)
7. [Konfiguration](#konfiguration)
8. [Dashboard-Funktionen](#dashboard-funktionen)
9. [Empfehlungen-Tab (KI-Funktionen)](#empfehlungen-tab-ki-funktionen)
10. [Funktionsweise der Kategorisierung](#funktionsweise-der-kategorisierung)
11. [Abo-Erkennung](#abo-erkennung)
12. [Datenschutz & Sicherheit](#datenschutz--sicherheit)
13. [Fehlerbehebung](#fehlerbehebung)
14. [Erweiterungsideen](#erweiterungsideen)

## Voraussetzungen

- Windows, macOS oder Linux mit Python 3.10 oder neuer
  ([python.org](https://www.python.org/downloads/))
  - Windows: beim Installieren die Option "Add Python to PATH" aktivieren.
- Ein moderner Browser (Chrome, Edge, Firefox, Safari)
- Optional: ein API-Key fuer Anthropic (Claude), OpenAI (ChatGPT) oder
  Google Gemini, falls die automatische Kategorisierung sowie die
  KI-Funktionen im Tab "Empfehlungen" (Spar-Empfehlungen, Geldanlage-Hinweise,
  Finanz-Chat) genutzt werden sollen. Alternativ kann auch ein lokales Modell
  ueber [Ollama](https://ollama.com/) verwendet werden (kein API-Key noetig).
  Ohne API-Key/Ollama funktioniert das Programm trotzdem - dann greift bei
  der Kategorisierung die regelbasierte Zuordnung als Fallback, und der Tab
  "Empfehlungen" zeigt einen Hinweis statt der KI-Inhalte. Siehe
  [Welches KI-Modell passt zu mir?](#welches-ki-modell-passt-zu-mir) fuer
  eine Entscheidungshilfe.

## Welches KI-Modell passt zu mir?

Der Finance Manager funktioniert mit **jedem** der folgenden Anbieter - oder
ganz ohne KI. Welcher passt, haengt davon ab, welches Abo bzw. welchen
API-Key man bereits hat:

- **Anthropic (Claude)**: Falls bereits ein Claude-Abo/API-Key vorhanden ist.
  In `.env` `ANTHROPIC_API_KEY=...` eintragen und `LLM_PROVIDER=anthropic`
  setzen (bzw. `provider` in `config/llm_config.json` auf `"anthropic"`
  lassen - das ist die Standardeinstellung).
- **OpenAI (ChatGPT)**: Falls bereits ein OpenAI-API-Key vorhanden ist. In
  `.env` `OPENAI_API_KEY=...` eintragen und `LLM_PROVIDER=openai` setzen.
- **Google Gemini**: Falls bereits ein Google-AI-Studio/Gemini-API-Key
  vorhanden ist. In `.env` `GEMINI_API_KEY=...` eintragen und
  `LLM_PROVIDER=gemini` setzen.
- **Ollama (lokal, kostenlos, kein API-Key noetig)**: Falls man kein
  bezahltes Abo nutzen moechte/kann. [Ollama](https://ollama.com/) lokal
  installieren, ein Modell herunterladen (z.B. `ollama pull llama3.1`) und
  `LLM_PROVIDER=ollama` setzen - es ist kein Eintrag in `.env` noetig, da
  kein API-Key verwendet wird.

Ohne einen dieser Anbieter (`LLM_PROVIDER=none` bzw. kein Eintrag) laufen
alle Kern-Tabs (Übersicht, Verlauf, Abos & Vertraege, Buchungen, MyFinances)
weiterhin ganz normal - nur der Tab "Empfehlungen" zeigt dann einen Hinweis
statt KI-Inhalten an. Details zu allen Feldern siehe
[Konfiguration](#konfiguration).

## Erste Einrichtung

1. Ordner wie gewohnt an seinem Speicherort lassen (z.B.
   `Desktop\Studium\Data Science und KI\HaushaltsAgent\HaushaltsAgent`).
2. Falls die LLM-Kategorisierung genutzt werden soll:
   - Datei `.env.example` kopieren und in `.env` umbenennen.
   - In `.env` den eigenen API-Key eintragen, z.B.:
     ```
     ANTHROPIC_API_KEY=sk-ant-...
     ```
   - Die Datei `.env` wird nie an Git oder Cowork uebertragen (siehe
     `.gitignore`) und bleibt nur lokal auf diesem Rechner.
3. Eigene Kontoauszuege als CSV in den Ordner `data/kontoauszuege/` legen
   (siehe [Kontoauszuege hinzufuegen](#kontoauszuege-hinzufuegen)).

## Starten

**Windows**: Doppelklick auf `start.bat`.
**macOS**: Doppelklick auf `start.command` (oeffnet sich in Terminal.app).
**Linux**: `./start.sh` im Terminal ausfuehren (bzw. `start.command`, das
intern `start.sh` aufruft).

Das Skript:

- legt beim ersten Start eine virtuelle Python-Umgebung (`.venv`) an,
- installiert die benoetigten Pakete aus `requirements.txt`,
- startet den lokalen Server unter `http://127.0.0.1:8765/`,
- oeffnet das Dashboard automatisch im Standardbrowser.

Beim ersten Start ist die Datenbank noch leer. Auf **"Aktualisieren"**
klicken, um die Kontoauszuege aus `data/kontoauszuege/` einzulesen,
zu kategorisieren und Abos zu erkennen.

Zum Beenden im Konsolenfenster `Strg+C` druecken oder das Fenster schliessen.

## Kontoauszuege hinzufuegen

1. Im Online-Banking deiner Bank die Kontoumsaetze als **CSV** exportieren
   (z.B. bei Sparkassen: "Umsaetze" -> Export -> CSV-CAMT-Format).
2. Die exportierte Datei in den Ordner `data/kontoauszuege/` kopieren
   (Dateiname egal, Endung `.csv` oder `.CSV`).
3. Im Dashboard auf **"Aktualisieren"** klicken.

Der Importer erkennt automatisch:

- gaengige Spaltennamen verschiedener Banken (Buchungstag, Betrag,
  Verwendungszweck, Beguenstigter/Zahlungspflichtiger, IBAN, ...),
- deutsches Zahlenformat (`-1.234,56`) und Datumsformat (`TT.MM.JJ(JJ)`),
- ISO-8859-1/UTF-8-Kodierung,
- bereits importierte Buchungen (Duplikate werden automatisch
  uebersprungen, auch bei sich ueberlappenden Exporten),
- noch nicht final gebuchte ("vorgemerkte") Positionen, die uebersprungen
  werden, da sie spaeter erneut als gebuchte Position exportiert werden.

## Projektstruktur

```
HaushaltsAgent/
├── start.bat                  Startskript fuer Windows
├── start.sh                    Startskript fuer macOS/Linux
├── start.command               Doppelklick-Startskript fuer macOS (ruft start.sh auf)
├── server.py                  Lokaler HTTP-/API-Server
├── requirements.txt           Python-Abhaengigkeiten (LLM-Anbindung)
├── .env.example                Vorlage fuer API-Keys (-> .env, lokal)
├── .gitignore
├── agents/
│   ├── common.py               Gemeinsame Hilfsfunktionen, DB-Schema
│   ├── importer.py             CSV-Import & Deduplizierung
│   ├── categorizer.py          Kategorisierung (gelernt/LLM/Regeln)
│   ├── abo_detector.py         Erkennung wiederkehrender Buchungen
│   ├── analyzer.py             Aggregationen fuer das Dashboard
│   ├── llm_client.py           Modellagnostische LLM-Anbindung (Anthropic/OpenAI/Gemini/Ollama)
│   └── chatbot.py               Finanz-Chatbot mit Datenbank-Tool fuer den Tab "Empfehlungen"
├── config/
│   ├── categories.json         Kategorien & Farben
│   ├── budget.json              Monatsbudgets & Sparziel
│   └── llm_config.json          LLM-Anbieter/Modell (modellagnostisch)
├── prompts/
│   └── categorizer_prompt.md   System-Prompt fuer die LLM-Kategorisierung
├── data/
│   ├── kontoauszuege/           Hier eigene CSV-Exporte ablegen
│   ├── transaktionen.db         SQLite-Datenbank (wird automatisch erstellt)
│   ├── corrections.json         Gelernte manuelle Korrekturen
│   ├── abos.json                 Erkannte Abos/Vertraege
│   ├── abo_flags.json            "Kuendigen?"-Markierungen & Notizen
│   └── meta.json                 Zeitstempel der letzten Aktualisierung
└── web/
    ├── dashboard.html            Single-Page-Dashboard
    ├── style.css
    └── app.js
```

## Konfiguration

### `config/categories.json`

Liste der verfuegbaren Kategorien mit Anzeigefarbe und Typ
(`expense`, `income` oder `transfer`). Neue Kategorien koennen hier
ergaenzt werden - sie stehen danach automatisch in den Dropdowns des
Dashboards und im LLM-Prompt zur Verfuegung.

### `config/budget.json`

- `monthly_budgets`: Monatsbudget je Kategorie in Euro. `0` bedeutet
  "kein Budget gesetzt" (wird im Dashboard ohne Fortschrittsbalken-Vergleich
  angezeigt).
- `savings_goal`: Sparziel fuer den Tab "Sparziele". Der aktuelle Stand wird
  automatisch aus der Summe aller Buchungen in der Kategorie
  "Sparen & Anlage" berechnet (z.B. Ueberweisungen auf ein Tagesgeldkonto
  oder Sparplaene).

Aenderungen an dieser Datei wirken sich nach einem Neuladen des Dashboards
(F5) bzw. nach Klick auf "Aktualisieren" aus.

### `config/llm_config.json`

Steuert, welcher Anbieter fuer die automatische Kategorisierung **und** fuer
die KI-Funktionen im Tab "Empfehlungen" (Spar-Empfehlungen,
Geldanlage-Hinweise, Finanz-Chat) genutzt wird - das System ist bewusst
**modellagnostisch**: Alle LLM-Aufrufe laufen ueber `agents/llm_client.py`,
das fuer jeden Anbieter dieselbe Schnittstelle bereitstellt ("Prompt + Daten
rein, Text bzw. Tool-Aufruf raus").

```json
{
  "provider": "anthropic",
  "model": "claude-haiku-4-5-20251001",
  "api_key_env": "ANTHROPIC_API_KEY",
  "openai_model": "gpt-4o-mini",
  "openai_api_key_env": "OPENAI_API_KEY",
  "gemini_model": "gemini-1.5-flash",
  "gemini_api_key_env": "GEMINI_API_KEY",
  "ollama_base_url": "http://localhost:11434/v1",
  "ollama_model": "llama3.1",
  "chat_model": "claude-haiku-4-5-20251001",
  "batch_size": 25,
  "max_retries": 2,
  "timeout_seconds": 60,
  "use_llm": true,
  "fallback_to_rules_on_error": true,
  "recommendations_enabled": true,
  "chatbot_enabled": true
}
```

- `provider`: `"anthropic"`, `"openai"`, `"gemini"` (Google Gemini),
  `"ollama"` (lokales Modell ueber die OpenAI-kompatible Ollama-API, kein
  API-Key noetig) oder `"none"` (deaktiviert alle KI-Funktionen vollstaendig
  - Kategorisierung laeuft dann nur regelbasiert, und der Tab "Empfehlungen"
  zeigt einen Hinweis).
- `model` / `openai_model` / `gemini_model` / `ollama_model`: Modellname je
  Anbieter fuer Kategorisierung und Empfehlungen.
- `chat_model`: optionales eigenes Modell fuer den Finanz-Chat (z.B. ein
  staerkeres Modell fuer Tool Use). Leer lassen, um `model` /
  `openai_model` / `gemini_model` / `ollama_model` zu verwenden.
- `ollama_base_url`: Adresse der lokalen Ollama-Instanz (Standard:
  `http://localhost:11434/v1`).
- `use_llm`: auf `false` setzen, um ohne API-Aufrufe nur regelbasiert zu
  kategorisieren (z.B. wenn kein API-Key vorhanden ist).
- `api_key_env` / `openai_api_key_env` / `gemini_api_key_env`: Name der
  Umgebungsvariable, aus der der API-Key gelesen wird (gesetzt ueber `.env`).
  Es werden **nie** API-Keys im Code oder in JSON-Dateien gespeichert. Fuer
  `"ollama"` wird kein API-Key benoetigt.
- `fallback_to_rules_on_error`: Bei `true` greift bei einem fehlgeschlagenen
  LLM-Aufruf automatisch die regelbasierte Kategorisierung.
- `recommendations_enabled` / `chatbot_enabled`: Schalten die beiden
  KI-Bereiche im Tab "Empfehlungen" einzeln ein/aus (z.B. um den Chat zu
  deaktivieren, aber Spar-Empfehlungen weiter zu nutzen).

**Anbieter wechseln**: Entweder `"provider"` (und das zugehoerige Modell) in
`config/llm_config.json` aendern, oder - ohne diese Datei anzufassen - in
`.env` die Variable `LLM_PROVIDER=openai` (bzw. `anthropic`, `gemini`,
`ollama`, `none`) setzen. `LLM_PROVIDER` ueberschreibt `"provider"` zur
Laufzeit. Siehe auch
[Welches KI-Modell passt zu mir?](#welches-ki-modell-passt-zu-mir).

Ein neuer Anbieter kann ergaenzt werden, indem in `agents/llm_client.py`
Funktionen nach dem Vorbild der bestehenden Anthropic-/OpenAI-/Gemini-/
Ollama-Anbindung hinzugefuegt und in den Provider-Registries registriert
werden. Fuer die Kategorisierung gilt das analog fuer
`agents/categorizer.py` / `_PROVIDERS`.

## Dashboard-Funktionen

- **Übersicht**: Kennzahlen (Einnahmen, Ausgaben, Saldo, Anzahl Buchungen)
  fuer den gewaehlten Monat, Donut-Chart der Ausgaben nach Kategorie,
  Budget-Fortschrittsbalken je Kategorie, Top-5-Ausgaben.
- **Verlauf**: Liniendiagramm von Einnahmen/Ausgaben/Saldo ueber alle
  Monate, Jahresvergleich (Ausgaben pro Kalendermonat ueber mehrere Jahre)
  und eine Kalender-Heatmap der taeglichen Ausgaben.
- **Abos & Vertraege**: Tabelle aller erkannten wiederkehrenden Buchungen
  mit Rhythmus, Durchschnittsbetrag, geschaetzten Jahreskosten, naechstem
  erwarteten Termin sowie einer "Kuendigen?"-Markierung und Notizfeld.
- **Buchungen**: Durchsuchbare/filterbare Liste aller Buchungen (Suche,
  Kategorie- und Monatsfilter, Pagination). Die Kategorie jeder Buchung kann
  per Dropdown korrigiert werden - die Korrektur wird gespeichert
  (`data/corrections.json`) und automatisch auf alle bisherigen sowie
  zukuenftigen Buchungen desselben Empfaengers angewendet.
- **Sparziele**: Fortschrittsbalken zum in `config/budget.json` definierten
  Sparziel.

Der **"Aktualisieren"**-Button fuehrt Import, Kategorisierung und
Abo-Erkennung aus und laedt anschliessend alle Tabs neu, ohne dass die Seite
neu geladen werden muss. Oben rechts zeigt ein Zeitstempel an, wann zuletzt
aktualisiert wurde. Der Mond-/Sonne-Button schaltet zwischen hellem und
dunklem Design um (wird im Browser gespeichert).

## Empfehlungen-Tab (KI-Funktionen)

Der Tab **"Empfehlungen"** buendelt drei KI-gestuetzte Funktionen. Ist kein
LLM-Provider konfiguriert/erreichbar (`"provider": "none"`, kein API-Key,
Ollama nicht erreichbar etc.), zeigt der Tab oben den Hinweis "KI-Funktionen
aktuell nicht verfuegbar - bitte API-Key in der .env hinterlegen" - alle
anderen Tabs (Übersicht, Verlauf, Abos, Buchungen, MyFinances) funktionieren
in diesem Fall unveraendert weiter.

- **Deine Empfehlungen**: Per Klick auf "Empfehlungen aktualisieren" fasst
  `agents/analyzer.py::compute_recommendation_context()` die aktuellen
  Kategorie-Ausgaben, Budgets, Abos und den Verlauf der letzten Monate
  zusammen und schickt diese (anonymisierte, aggregierte) Zusammenfassung an
  den konfigurierten LLM-Provider (Endpunkt `/api/recommendations`). Das
  Modell liefert kurze Hinweise zu Budget-Ueberschreitungen, auffaelligen
  Abos (teuer, ueberschneidend), Ausgabentrends und groben Einordnungen
  gegenueber Faustregeln. Die Empfehlungen werden **nicht** dauerhaft
  gespeichert und erst bei Klick auf den Tab bzw. den Aktualisieren-Button
  neu erzeugt (jeder Klick = ein LLM-Aufruf).
- **Geldanlage - Grundlagen**: Allgemeine, statische Erklaerungen zu ETFs,
  Sparplaenen, Diversifikation und Risiko/Anlagehorizont - diese Inhalte sind
  fest im Dashboard hinterlegt und funktionieren auch **ohne** LLM. Zusaetzlich
  kann das Modell, basierend auf der monatlichen Sparrate aus dem
  MyFinances-Tab, eine grobe Groessenordnungs-Einordnung ergaenzen (Teil der
  `/api/recommendations`-Antwort). Dieser Bereich enthaelt **keine**
  konkreten Produkt-/ETF-Empfehlungen (keine ISINs, keine Fondsnamen) und
  immer den Hinweis: "Dies ist keine individuelle Finanz- oder
  Anlageberatung, sondern allgemeine Information. Fuer persoenliche
  Entscheidungen wende dich bitte an einen unabhaengigen Finanzberater."
- **Finanz-Chat**: Ein Chat-Fenster (Endpunkt `/api/chat`), in dem sowohl
  Fragen zu den eigenen Buchungen ("Wie viel habe ich im Mai fuer
  Lebensmittel ausgegeben?", "Zeig mir alle Buchungen von Netflix", "Wie
  hoch war mein Saldo im Februar?") als auch allgemeine Finanzfragen ("Was
  ist ein ETF?", "Was bedeutet Diversifikation?") gestellt werden koennen.
  Fuer Fragen zu eigenen Daten ruft das Modell ein Tool auf, das gezielt
  `data/transaktionen.db` durchsucht (`agents/chatbot.py`); die
  Konversation wird nur im Browser gehalten, nicht serverseitig
  gespeichert. Bei Anlage-/Finanzberatungsfragen antwortet das Modell mit
  demselben Disclaimer wie oben, ohne individuelle Empfehlung.

**Kosten**: Sowohl "Empfehlungen aktualisieren" als auch jede gesendete
Chat-Nachricht loesen einen LLM-Aufruf aus. Bei Anthropic Claude (z.B.
`claude-haiku-4-5-20251001`) liegen die Kosten pro Aufruf typischerweise im
Centbereich; bei Ollama (lokales Modell) entstehen keine API-Kosten.

## Funktionsweise der Kategorisierung

Jede neue Buchung durchlaeuft folgende Stufen (`agents/categorizer.py`):

1. **Gelernte Korrekturen**: Wurde fuer denselben (normalisierten)
   Empfaenger bereits manuell eine Kategorie im Dashboard gewaehlt, wird
   diese automatisch uebernommen.
2. **LLM-Kategorisierung**: Falls in `config/llm_config.json` aktiviert,
   werden Buchungen in Batches an das konfigurierte Modell geschickt
   (Prompt siehe `prompts/categorizer_prompt.md`).
3. **Regelbasierter Fallback**: Schluesselwort-basierte Zuordnung (z.B.
   "REWE" -> Lebensmittel, "Netflix" -> Abo & Mitgliedschaft) - greift,
   wenn kein LLM konfiguriert ist oder der Aufruf fehlschlaegt.
4. **Default**: Alles andere wird "Sonstiges" zugeordnet.

PayPal-Sammelbuchungen werden anhand des Verwendungszwecks dem eigentlichen
Haendler zugeordnet (z.B. "PayPal Europe..." mit "...PP.1234.PP/. Netflix"
im Verwendungszweck -> Empfaenger "Netflix").

## Abo-Erkennung

`agents/abo_detector.py` gruppiert alle Ausgaben nach normalisiertem
Empfaenger und prueft den zeitlichen Abstand zwischen den Buchungen. Liegt
der mittlere Abstand in einem typischen Rhythmus-Fenster (woechentlich,
zweiwoechentlich, monatlich, vierteljaehrlich, jaehrlich) und sind die
meisten Abstaende konsistent, gilt die Buchung als wiederkehrend. Daraus
werden Durchschnittsbetrag, geschaetzte Jahreskosten und der naechste
erwartete Termin berechnet. Unregelmaessige Ausgaben (z.B.
Supermarkteinkaeufe) fallen automatisch heraus.

Die "Kuendigen?"-Markierung und Notizen werden dauerhaft in
`data/abo_flags.json` gespeichert und bleiben auch nach dem naechsten
"Aktualisieren" erhalten.

## Datenschutz & Sicherheit

- Es findet **keine** Verbindung zu Online-Banking statt - alle Daten
  stammen aus manuell exportierten CSV-Dateien.
- Alle Daten (Buchungen, Kategorien, Abos) bleiben lokal in `data/` auf
  diesem Rechner.
- API-Keys stehen ausschliesslich in der lokalen `.env`-Datei (per
  `.gitignore` von Versionskontrolle ausgeschlossen) und werden nur fuer
  die Kategorisierung an den gewaehlten LLM-Anbieter uebertragen (dabei
  werden Empfaenger, Betrag, Buchungstext und Verwendungszweck der
  jeweiligen Buchung uebermittelt - keine Kontonummern oder IBANs).
- Mit `"provider": "none"` bzw. `"use_llm": false` laeuft die
  Kategorisierung komplett offline.
- **Empfehlungen-Tab**: "Empfehlungen aktualisieren" sendet eine aggregierte
  Zusammenfassung (Kategorie-Summen, Budgets, Abo-Namen/-Betraege,
  monatliche Sparrate - keine Einzelbuchungen, keine IBANs/Kontonummern) an
  den konfigurierten LLM-Anbieter. Der Finanz-Chat kann bei Fragen zu
  eigenen Buchungen gezielt einzelne Transaktionen (Datum, Empfaenger,
  Verwendungszweck, Betrag, Kategorie) als Tool-Ergebnis an den Anbieter
  uebermitteln, je nachdem, wonach gefragt wird. Mit `"provider": "ollama"`
  laeuft auch dies vollstaendig lokal (kein Datenversand an Dritte); mit
  `"provider": "none"` sind beide Funktionen deaktiviert.

### Projekt an andere Nutzer weitergeben

Der Ordner `data/` enthaelt alle persoenlichen Finanzdaten (importierte
Buchungen, erkannte Abos, Korrekturen, Kontostaende, MyFinances-Eintraege).
Bevor das Projekt an eine andere Person weitergegeben wird, sollte dieser
Ordner geleert bzw. zurueckgesetzt werden, damit die neue Person mit ihren
eigenen Daten startet:

- Inhalt von `data/` (z.B. `transaktionen.db`, `*.json` und der Unterordner
  `kontoauszuege/`) loeschen oder durch leere Standarddateien ersetzen.
- Die eigene `.env` mit den persoenlichen API-Keys **nicht** mitgeben - die
  andere Person legt sich eine eigene `.env` aus `.env.example` an (siehe
  [Erste Einrichtung](#erste-einrichtung) und
  [Welches KI-Modell passt zu mir?](#welches-ki-modell-passt-zu-mir)).
- Beim naechsten Start wird `data/` automatisch mit leeren Strukturen neu
  angelegt, sobald CSV-Dateien importiert werden.

## Fehlerbehebung

**"Python wurde nicht gefunden"**: Python von [python.org](https://www.python.org/downloads/)
installieren und beim Setup "Add Python to PATH" aktivieren.

**Dashboard zeigt keine Daten**: Pruefen, ob CSV-Dateien in
`data/kontoauszuege/` liegen, dann auf "Aktualisieren" klicken. Die
Konsole (das schwarze Fenster von `start.bat`) zeigt eventuelle
Fehlermeldungen an.

**LLM-Kategorisierung schlaegt fehl / alles landet in "Sonstiges"**:
- Pruefen, ob `.env` existiert und der API-Key korrekt eingetragen ist.
- Pruefen, ob `config/llm_config.json` -> `"use_llm": true` und
  `"provider"` korrekt gesetzt sind.
- Mit `"fallback_to_rules_on_error": true` greift bei API-Fehlern
  automatisch die Regel-Kategorisierung - die Konsole zeigt die
  Fehlermeldung des Anbieters an.

**Port 8765 bereits belegt**: `start.bat` bearbeiten oder
`python server.py --port 8800` direkt aufrufen.

## Erweiterungsideen

- PDF-Kontoauszuege (zusaetzlich zu CSV) unterstuetzen.
- Mehrere Konten/Banken parallel mit Konto-Filter im Dashboard.
- Export von Auswertungen als PDF/Excel.
- Push-/E-Mail-Erinnerung vor dem naechsten erwarteten Abo-Abbuchung.
- Automatische Backups von `data/transaktionen.db`.
