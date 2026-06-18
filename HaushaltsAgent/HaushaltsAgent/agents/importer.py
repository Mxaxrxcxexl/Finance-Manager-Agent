"""Agent: importer

Liest alle Kontoauszug-CSV-Dateien aus data/kontoauszuege/, normalisiert die
Spalten auf ein einheitliches Schema und speichert die Buchungen dedupliziert
in data/transaktionen.db (SQLite).

Unterstuetzt die ueblichen Spaltennamen deutscher Banken-CSV-Exporte
(Sparkasse, Volksbank/VR, etc., semikolon-getrennt, ISO-8859-1 oder UTF-8,
deutsches Zahlenformat "-1.234,56").

Kann sowohl als Modul (run_import()) als auch direkt ausgefuehrt werden:
    python agents/importer.py
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from agents import common
else:
    from . import common


# Mapping von (kleingeschriebenen) CSV-Spaltennamen auf unser einheitliches Schema.
# Deckt die gaengigsten Varianten deutscher Bank-Exporte ab. Unbekannte Spalten
# werden ignoriert, fehlende Felder bleiben leer.
COLUMN_ALIASES: dict[str, str] = {
    "auftragskonto": "account",
    "konto": "account",
    "iban auftragskonto": "account",
    "buchungstag": "booking_date",
    "buchungsdatum": "booking_date",
    "valutadatum": "value_date",
    "wertstellung": "value_date",
    "wertstellungsdatum": "value_date",
    "buchungstext": "booking_text",
    "vorgang": "booking_text",
    "buchungsart": "booking_text",
    "verwendungszweck": "purpose",
    "verwendungszweck/buchungstext": "purpose",
    "beguenstigter/zahlungspflichtiger": "payee",
    "begünstigter/zahlungspflichtiger": "payee",
    "zahlungsempfaenger*in": "payee",
    "zahlungsempfänger*in": "payee",
    "name zahlungsbeteiligter": "payee",
    "auftraggeber/empfaenger": "payee",
    "auftraggeber/empfänger": "payee",
    "beguenstigter": "payee",
    "begünstigter": "payee",
    "kontonummer/iban": "iban",
    "iban": "iban",
    "betrag": "amount",
    "betrag (eur)": "amount",
    "umsatz": "amount",
    "waehrung": "currency",
    "währung": "currency",
    "waehrung (eur)": "currency",
    "info": "status",
    "buchungsstatus": "status",
    "kundenreferenz (end-to-end)": "end_to_end_id",
    "sammlerreferenz": "collective_id",
}

# Statuswerte, die auf eine vorgemerkte (noch nicht final gebuchte) Position
# hindeuten. Solche Zeilen werden uebersprungen, da sie i.d.R. spaeter erneut
# als "Umsatz gebucht" mit vollstaendigen Daten exportiert werden und sonst zu
# doppelt gezaehlten Buchungen fuehren wuerden.
PENDING_MARKERS = ("vorgemerkt",)

ENCODINGS_TO_TRY = ("utf-8-sig", "cp1252", "latin-1")


def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ENCODINGS_TO_TRY:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def _detect_dialect(sample: str) -> str:
    for delim in (";", ",", "\t"):
        if sample.split("\n", 1)[0].count(delim) >= 3:
            return delim
    return ";"


def _normalize_header(name: str) -> str:
    return name.strip().strip('"').strip().lower()


def _row_to_record(row: dict[str, str], source_file: str) -> dict | None:
    mapped: dict[str, str] = {}
    for key, value in row.items():
        if key is None:
            continue
        canonical = COLUMN_ALIASES.get(_normalize_header(key))
        if canonical:
            mapped[canonical] = (value or "").strip().strip('"')

    booking_date = common.parse_german_date(mapped.get("booking_date", ""))
    if not booking_date:
        return None

    amount = common.parse_amount(mapped.get("amount", ""))
    if amount is None:
        return None

    status_raw = (mapped.get("status") or "").lower()
    if any(marker in status_raw for marker in PENDING_MARKERS):
        return {"_pending": True}

    value_date = common.parse_german_date(mapped.get("value_date", "")) or booking_date
    payee = mapped.get("payee", "")
    purpose = mapped.get("purpose", "")
    effective_payee = common.extract_effective_payee(payee, purpose)
    booking_text = mapped.get("booking_text", "")
    iban = mapped.get("iban", "")
    account = mapped.get("account", "")
    currency = mapped.get("currency", "EUR") or "EUR"
    end_to_end = mapped.get("end_to_end_id", "")
    collective = mapped.get("collective_id", "")

    hash_input = "|".join(
        [
            account,
            booking_date,
            f"{amount:.2f}",
            booking_text.lower(),
            purpose.strip().lower(),
            payee.strip().lower(),
            iban,
            end_to_end,
            collective,
        ]
    )
    record_id = hashlib.sha256(hash_input.encode("utf-8")).hexdigest()[:24]

    return {
        "id": record_id,
        "account": account,
        "booking_date": booking_date,
        "value_date": value_date,
        "booking_text": booking_text,
        "purpose": purpose,
        "payee": payee,
        "payee_normalized": common.normalize_payee(effective_payee),
        "iban": iban,
        "amount": amount,
        "currency": currency,
        "status": "gebucht",
        "category": None,
        "category_source": "none",
        "source_file": source_file,
        "imported_at": datetime.now(timezone.utc).isoformat(),
    }


def _parse_csv_file(path: Path) -> list[dict]:
    text = _read_text(path)
    if not text.strip():
        return []
    delimiter = _detect_dialect(text)
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    records: list[dict] = []
    for row in reader:
        rec = _row_to_record(row, path.name)
        if rec is not None:
            records.append(rec)
    return records


def run_import() -> dict:
    """Verarbeitet alle CSV-Dateien in data/kontoauszuege/ und schreibt neue
    Buchungen in die SQLite-Datenbank. Gibt eine Zusammenfassung zurueck."""
    common.ensure_dirs()
    conn = common.get_db()

    files = sorted(common.STATEMENTS_DIR.glob("*.csv")) + sorted(common.STATEMENTS_DIR.glob("*.CSV"))
    files = sorted(set(files))

    summary = {
        "files_found": len(files),
        "files": [],
        "rows_total": 0,
        "rows_new": 0,
        "rows_duplicate": 0,
        "rows_skipped_pending": 0,
        "rows_skipped_invalid": 0,
        "errors": [],
    }

    for path in files:
        try:
            raw_text = _read_text(path)
            if not raw_text.strip():
                continue
            delimiter = _detect_dialect(raw_text)
            reader = csv.DictReader(io.StringIO(raw_text), delimiter=delimiter)

            file_total = 0
            file_new = 0
            file_dup = 0
            file_pending = 0
            file_invalid = 0

            for row in reader:
                file_total += 1
                rec = _row_to_record(row, path.name)
                if rec is None:
                    file_invalid += 1
                    continue
                if rec.get("_pending"):
                    file_pending += 1
                    continue

                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO transactions (
                        id, account, booking_date, value_date, booking_text,
                        purpose, payee, payee_normalized, iban, amount,
                        currency, status, category, category_source,
                        source_file, imported_at
                    ) VALUES (
                        :id, :account, :booking_date, :value_date, :booking_text,
                        :purpose, :payee, :payee_normalized, :iban, :amount,
                        :currency, :status, :category, :category_source,
                        :source_file, :imported_at
                    )
                    """,
                    rec,
                )
                if cursor.rowcount:
                    file_new += 1
                else:
                    file_dup += 1

            conn.execute(
                """
                INSERT INTO import_log (
                    filename, imported_at, rows_total, rows_new,
                    rows_duplicate, rows_skipped_pending
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(filename) DO UPDATE SET
                    imported_at=excluded.imported_at,
                    rows_total=excluded.rows_total,
                    rows_new=excluded.rows_new,
                    rows_duplicate=excluded.rows_duplicate,
                    rows_skipped_pending=excluded.rows_skipped_pending
                """,
                (
                    path.name,
                    datetime.now(timezone.utc).isoformat(),
                    file_total,
                    file_new,
                    file_dup,
                    file_pending,
                ),
            )

            summary["files"].append(
                {
                    "filename": path.name,
                    "rows_total": file_total,
                    "rows_new": file_new,
                    "rows_duplicate": file_dup,
                    "rows_skipped_pending": file_pending,
                    "rows_skipped_invalid": file_invalid,
                }
            )
            summary["rows_total"] += file_total
            summary["rows_new"] += file_new
            summary["rows_duplicate"] += file_dup
            summary["rows_skipped_pending"] += file_pending
            summary["rows_skipped_invalid"] += file_invalid

        except Exception as exc:  # noqa: BLE001 - robust gegen einzelne defekte Dateien
            summary["errors"].append({"filename": path.name, "error": str(exc)})

    conn.commit()
    conn.close()
    return summary


if __name__ == "__main__":
    result = run_import()
    print(json.dumps(result, ensure_ascii=False, indent=2))
