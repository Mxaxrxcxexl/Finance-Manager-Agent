# Pipeline & Architektur (technische Referenz)

Diese Datei beschreibt den internen Daten-/Kontrollfluss von Finance Manager.
Sie richtet sich an Entwickler (z.B. fuer Erweiterungen mit Claude Code) und
ergaenzt die nutzerorientierte `README.md`.

## Gesamtablauf

```
[CSV in data/kontoauszuege/]
        |
        v
  agents/importer.py  ---->  SQLite: transactions (category_source = 'none')
        |                     SQLite: import_log
        v
  agents/categorizer.py ---> SQLite: transactions.category / category_source
        |                     (learned -> llm -> rule -> default)
        v
  agents/abo_detector.py ---> data/abos.json (+ data/abo_flags.json)
        |
        v
  agents/analyzer.py  ----->  data/meta.json (Zeitstempel + Zusammenfassung)
        |
        v
  server.py (HTTP-API) <----> web/dashboard.html + app.js
```

`agents/analyzer.run_full_pipeline()` ruft Importer, Categorizer und
Abo-Detector in dieser Reihenfolge auf und wird ueber den Endpunkt
`POST /api/refresh` (Button "Aktualisieren") angestossen.

## Datenbankschema (`data/transaktionen.db`)

### Tabelle `transactions`

| Spalte             | Typ  | Bedeutung |
|--------------------|------|-----------|
| `id`               | TEXT | SHA256-Hash (24 Zeichen) aus account, booking_date, amount, booking_text, purpose, payee, iban, end_to_end_id, collective_id - dient der Deduplizierung |
| `account`          | TEXT | Kontobezeichnung/IBAN aus dem CSV-Header |
| `booking_date`     | TEXT | Buchungsdatum, ISO `YYYY-MM-DD` |
| `value_date`       | TEXT | Wertstellungsdatum, ISO `YYYY-MM-DD` |
| `booking_text`     | TEXT | Buchungstext/Vorgangsart |
| `purpose`          | TEXT | Verwendungszweck |
| `payee`            | TEXT | Beguenstigter/Zahlungspflichtiger (ggf. PayPal-Haendler extrahiert) |
| `payee_normalized` | TEXT | normalisierter Empfaenger fuer Gruppierung (siehe `common.normalize_payee`) |
| `iban`             | TEXT | IBAN des Beguenstigten/Zahlungspflichtigen |
| `amount`           | REAL | Betrag (negativ = Ausgabe, positiv = Einnahme) |
| `currency`         | TEXT | Waehrung, i.d.R. `EUR` |
| `status`           | TEXT | `gebucht` oder `vorgemerkt` (vorgemerkte Zeilen werden beim Import uebersprungen) |
| `category`         | TEXT | zugeordnete Kategorie |
| `category_source`  | TEXT | `none` \| `learned` \| `llm` \| `rule` \| `default` \| `manual` |
| `source_file`      | TEXT | Dateiname des urspruenglichen CSV-Exports |
| `imported_at`      | TEXT | ISO-Zeitstempel des Imports |

### Tabelle `import_log`

Ein Eintrag pro importierter CSV-Datei (`filename`, `imported_at`,
`rows_total`, `rows_new`, `rows_duplicate`, `rows_skipped_pending`) - dient
als Schutz davor, dieselbe Datei mehrfach komplett neu zu verarbeiten und
fuer die Anzeige im Dashboard, falls spaeter gewuenscht.

## JSON-Datendateien (`data/`)

- **`abos.json`**: `{"abos": [...], "total_estimated_yearly_cost": ...}`.
  Jeder Eintrag enthaelt `payee_normalized`, `display_name`, `category`,
  `rhythm`, `occurrences_per_year`, `avg_amount`, `estimated_yearly_cost`,
  `last_booking_date`, `next_expected_date`, `kuendigen`, `note`.
- **`abo_flags.json`**: Mapping `payee_normalized -> {kuendigen, note}` -
  wird unabhaengig von `abos.json` persistiert und bei jeder
  Abo-Erkennung wieder eingemischt.
- **`corrections.json`**: Mapping `payee_normalized -> Kategorie` aus
  manuellen Korrekturen im Tab "Buchungen".
- **`meta.json`**: `{"last_updated": ISO-Zeitstempel, "last_run": {"import": {...}, "categorize": {...}, "abos": {...}}}`.

## Konfigurationsdateien (`config/`)

- **`categories.json`**: `{"categories": [{"name", "type", "color"}, ...]}`.
  `type` ist `expense`, `income` oder `transfer` und steuert, ob eine
  Kategorie in der Ausgaben-Aufschluesselung der Uebersicht auftaucht.
- **`budget.json`**: `monthly_budgets` (Kategorie -> EUR/Monat) und
  `savings_goal` (Sparziel-Definition, siehe README).
- **`llm_config.json`**: siehe README, Abschnitt "Konfiguration".

## HTTP-API (`server.py`)

| Methode | Pfad | Beschreibung |
|---------|------|--------------|
| GET | `/api/meta` | Inhalt von `data/meta.json` |
| GET | `/api/overview?month=YYYY-MM` | KPIs, Kategorie-Aufschluesselung, Top-5-Ausgaben fuer einen Monat |
| GET | `/api/history` | Monatsweise Einnahmen/Ausgaben/Saldo + Kategorie-Aufschluesselung, ueber alle Monate |
| GET | `/api/calendar?year=YYYY` | Tageswerte der Ausgaben fuer die Heatmap |
| GET | `/api/savings` | Fortschritt zum Sparziel |
| GET | `/api/categories` | Liste der konfigurierten Kategorien |
| GET | `/api/budget` | Inhalt von `config/budget.json` |
| GET | `/api/abos` | Inhalt von `data/abos.json` |
| GET | `/api/transactions?search=&category=&month=&limit=&offset=` | Paginierte, gefilterte Buchungsliste |
| POST | `/api/refresh` | Fuehrt `analyzer.run_full_pipeline()` aus |
| POST | `/api/abos/flag` | Body `{payee_normalized, kuendigen?, note?}` - setzt Abo-Flags |
| POST | `/api/transactions/category` | Body `{id, category, learn?}` - manuelle Korrektur, optional `learn_correction()` |

Statische Dateien aus `web/` werden fuer alle uebrigen Pfade ausgeliefert
(`/` -> `dashboard.html`).

## Erweiterung um neue LLM-Anbieter

1. In `agents/categorizer.py` eine Funktion `_call_<provider>(system_prompt,
   user_prompt, llm_config) -> str | None` nach dem Vorbild von
   `_call_anthropic`/`_call_openai` ergaenzen.
2. Funktion in `_PROVIDERS` unter dem gewuenschten `provider`-Namen
   registrieren.
3. In `config/llm_config.json` `"provider"` auf den neuen Namen setzen und
   ggf. zusaetzliche Konfigurationsfelder (Modellname, API-Key-Env-Variable)
   ergaenzen - diese werden 1:1 als `llm_config` an die Funktion
   durchgereicht.

## Erweiterung um neue Kategorien

1. Eintrag in `config/categories.json` ergaenzen (`name`, `type`, `color`).
2. Optional: Schluesselwort-Regel in `agents/categorizer.py` (`RULES`)
   ergaenzen, damit die Kategorie auch ohne LLM erkannt wird.
3. Optional: Budget in `config/budget.json` -> `monthly_budgets` setzen.

Der LLM-Prompt (`prompts/categorizer_prompt.md`) liest die erlaubten
Kategorien dynamisch aus `config/categories.json` (Platzhalter
`{categories}`) - hier muss bei neuen Kategorien nur die
Beschreibung/Einordnungshilfe ergaenzt werden, falls gewuenscht.
