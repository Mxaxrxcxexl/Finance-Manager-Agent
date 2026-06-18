"""Agent: abo_detector

Erkennt wiederkehrende Buchungen (Abos, Mitgliedschaften, Versicherungen,
Sparplaene, Vertraege) anhand von Empfaenger und zeitlichem Abstand der
Buchungen. Schreibt das Ergebnis nach data/abos.json.

Heuristik:
- Buchungen werden nach payee_normalized gruppiert (nur Ausgaben, amount < 0).
- Innerhalb einer Gruppe werden die Abstaende zwischen aufeinanderfolgenden
  Buchungsdaten berechnet.
- Liegt der Median dieser Abstaende in einem der bekannten Rhythmus-Fenster
  (woechentlich/monatlich/quartalsweise/jaehrlich) und sind die meisten
  Abstaende konsistent damit, gilt die Gruppe als wiederkehrende Buchung.
- Unregelmaessige Gruppen (z.B. Supermarkt-Einkaeufe) fallen aus dem Raster
  und werden nicht als Abo gefuehrt.

Kann sowohl als Modul (run_abo_detection()) als auch direkt ausgefuehrt
werden:
    python agents/abo_detector.py
"""

from __future__ import annotations

import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from agents import common
else:
    from . import common


# (Name, min_tage, max_tage, Vorkommen pro Jahr)
RHYTHM_RANGES: list[tuple[str, int, int, float]] = [
    ("weekly", 6, 8, 52),
    ("biweekly", 12, 16, 26),
    ("monthly", 27, 32, 12),
    ("quarterly", 85, 100, 4),
    ("yearly", 350, 380, 1),
]

MIN_OCCURRENCES = 3
# Anteil der Intervalle, die innerhalb der Toleranz um den Median liegen
# muessen, damit eine Gruppe als regelmaessig gilt.
MIN_REGULAR_FRACTION = 0.6

# Nur wirklich monatlich wiederkehrende Buchungen gelten als Abo/Vertrag.
# Andere Rhythmen (woechentlich, vierteljaehrlich, jaehrlich, ...) werden
# absichtlich nicht in die Liste aufgenommen, da sie haeufig normale
# Zahlungen (z.B. Tankfuellungen) sind, die nur zufaellig regelmaessig wirken.
ALLOWED_RHYTHMS = {"monthly"}


def _interval_days(sorted_dates: list[str]) -> list[int]:
    parsed = [date.fromisoformat(d) for d in sorted_dates]
    return [(parsed[i + 1] - parsed[i]).days for i in range(len(parsed) - 1)]


def _classify_rhythm(intervals: list[int]) -> tuple[str | None, float | None, float | None]:
    """Gibt (rhythmus, vorkommen_pro_jahr, median_intervall) zurueck oder
    (None, None, None), wenn die Intervalle keinem bekannten Rhythmus
    entsprechen."""
    if not intervals:
        return None, None, None
    median = statistics.median(intervals)
    for name, lo, hi, per_year in RHYTHM_RANGES:
        if lo <= median <= hi:
            tolerance = max(3, 0.25 * median)
            regular = sum(1 for iv in intervals if abs(iv - median) <= tolerance)
            if regular / len(intervals) >= MIN_REGULAR_FRACTION:
                return name, per_year, median
    return None, None, None


def _estimate_next_date(last_date: str, median_interval: float) -> str:
    days = max(1, round(median_interval))
    return (date.fromisoformat(last_date) + timedelta(days=days)).isoformat()


_ADDRESS_NOISE = {
    "gmbh", "se", "ag", "kg", "cokg", "co", "llc", "sca", "sarl", "sce",
}


def _display_name(payee_normalized: str, sample_payee: str) -> str:
    """Erzeugt einen lesbaren Anzeigenamen aus dem normalisierten
    Empfaenger. Nutzt die ersten Woerter und entfernt typische
    Rechtsform-/Adress-Reste am Ende."""
    words = payee_normalized.split()
    # Trailing-Woerter entfernen, die wie Rechtsformen/Adressreste aussehen,
    # aber mindestens ein Wort behalten.
    while len(words) > 1 and words[-1] in _ADDRESS_NOISE:
        words = words[:-1]
    words = words[:4]
    name = " ".join(words).title()
    return name or (sample_payee or payee_normalized).strip()


def run_abo_detection() -> dict:
    """Analysiert alle Ausgaben-Buchungen auf wiederkehrende Muster und
    schreibt das Ergebnis nach data/abos.json. Gibt eine Zusammenfassung
    zurueck."""
    common.ensure_dirs()
    conn = common.get_db()
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM transactions WHERE amount < 0 ORDER BY booking_date"
    ).fetchall()]
    conn.close()

    groups: dict[str, list[dict]] = defaultdict(list)
    for tx in rows:
        key = tx.get("payee_normalized") or tx.get("payee") or ""
        if not key:
            continue
        groups[key].append(tx)

    flags = common.read_json(common.ABO_FLAGS_PATH, {})

    abos = []
    for payee, txs in groups.items():
        if len(txs) < MIN_OCCURRENCES:
            continue

        dates = sorted(t["booking_date"] for t in txs)
        intervals = _interval_days(dates)
        rhythm, per_year, median_interval = _classify_rhythm(intervals)
        if not rhythm or rhythm not in ALLOWED_RHYTHMS:
            continue

        amounts = [t["amount"] for t in txs]
        avg_amount = sum(amounts) / len(amounts)

        cats = Counter(t["category"] for t in txs if t.get("category"))
        category = cats.most_common(1)[0][0] if cats else common.DEFAULT_CATEGORY

        accounts = sorted({t.get("account") for t in txs if t.get("account")})

        sample_payee = txs[-1].get("payee") or ""
        flag = flags.get(payee, {})

        abos.append(
            {
                "payee_normalized": payee,
                "display_name": _display_name(payee, sample_payee),
                "category": category,
                "rhythm": rhythm,
                "amount": round(avg_amount, 2),
                "occurrences": len(txs),
                "first_date": dates[0],
                "last_date": dates[-1],
                "median_interval_days": round(median_interval, 1),
                "estimated_yearly_cost": round(abs(avg_amount) * per_year, 2),
                "next_expected_date": _estimate_next_date(dates[-1], median_interval),
                "kuendigen": bool(flag.get("kuendigen", False)),
                "note": flag.get("note", ""),
                "accounts": accounts,
            }
        )

    abos.sort(key=lambda a: -abs(a["amount"]))

    total_monthly = round(sum(abs(a["amount"]) for a in abos), 2)
    common.write_json(common.ABOS_PATH, {"abos": abos, "total_monthly_cost": total_monthly})

    return {
        "abos_found": len(abos),
        "total_monthly_cost": total_monthly,
    }


def set_abo_flag(payee_normalized: str, kuendigen: bool | None = None, note: str | None = None) -> None:
    """Speichert eine Nutzer-Markierung (z.B. 'kuendigen?'-Haekchen oder
    Notiz) fuer ein Abo dauerhaft in data/abo_flags.json und aktualisiert
    data/abos.json, falls bereits vorhanden."""
    flags = common.read_json(common.ABO_FLAGS_PATH, {})
    entry = flags.get(payee_normalized, {})
    if kuendigen is not None:
        entry["kuendigen"] = bool(kuendigen)
    if note is not None:
        entry["note"] = note
    flags[payee_normalized] = entry
    common.write_json(common.ABO_FLAGS_PATH, flags)

    data = common.read_json(common.ABOS_PATH, {"abos": [], "total_monthly_cost": 0})
    for abo in data.get("abos", []):
        if abo.get("payee_normalized") == payee_normalized:
            if kuendigen is not None:
                abo["kuendigen"] = bool(kuendigen)
            if note is not None:
                abo["note"] = note
    common.write_json(common.ABOS_PATH, data)


if __name__ == "__main__":
    result = run_abo_detection()
    print(json.dumps(result, ensure_ascii=False, indent=2))
