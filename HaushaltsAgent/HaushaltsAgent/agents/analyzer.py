"""Agent: analyzer

Berechnet aggregierte Kennzahlen aus data/transaktionen.db fuer das
Dashboard: Monatsuebersicht (Einnahmen/Ausgaben/Budget je Kategorie),
Verlauf ueber die Zeit, Kalender-Heatmap und Sparziel-Fortschritt.

Enthaelt ausserdem run_full_pipeline(), das Importer, Categorizer und
Abo-Detector nacheinander ausfuehrt und data/meta.json mit dem Zeitstempel
der letzten Aktualisierung schreibt. Dies ist der Einstiegspunkt fuer den
"Aktualisieren"-Button im Dashboard.

Kann sowohl als Modul als auch direkt ausgefuehrt werden:
    python agents/analyzer.py
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from agents import common
    from agents import importer
    from agents import categorizer
    from agents import abo_detector
else:
    from . import common
    from . import importer
    from . import categorizer
    from . import abo_detector


def _category_meta() -> dict[str, dict]:
    return {c["name"]: c for c in common.load_categories()}


def _current_month() -> str:
    return datetime.now().strftime("%Y-%m")


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _month_end(month: str) -> str:
    """Liefert den letzten Kalendertag eines Monats (Format "YYYY-MM-DD")."""
    year, mon = int(month[:4]), int(month[5:7])
    if mon == 12:
        next_month_start = datetime(year + 1, 1, 1)
    else:
        next_month_start = datetime(year, mon + 1, 1)
    last_day = next_month_start - timedelta(days=1)
    return last_day.strftime("%Y-%m-%d")


def _balance_target_date(month: str) -> str:
    """Liefert das Datum, zu dem der Kontostand berechnet werden soll: fuer
    den aktuellen Monat ("Aktuell") ist das heute, fuer vergangene Monate der
    jeweilige Monatsletzte."""
    if month == _current_month():
        return _today()
    return _month_end(month)


def _balance_for_account(account: str, entry: dict, target_date: str, conn) -> float:
    """Berechnet den Kontostand eines Kontos zu target_date ausgehend vom
    hinterlegten Referenz-Kontostand (entry: {"balance", "as_of_date"}) und
    den seitdem gebuchten Transaktionen."""
    ref_balance = entry.get("balance", 0.0)
    as_of_date = entry.get("as_of_date")
    if not as_of_date:
        return ref_balance

    if target_date >= as_of_date:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions "
            "WHERE account = ? AND booking_date > ? AND booking_date <= ?",
            (account, as_of_date, target_date),
        ).fetchone()
        delta = row["total"]
    else:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions "
            "WHERE account = ? AND booking_date > ? AND booking_date <= ?",
            (account, target_date, as_of_date),
        ).fetchone()
        delta = -row["total"]
    return ref_balance + delta


def _compute_kontostand(month: str, account: str | None) -> dict:
    """Liefert den (vom Nutzer hinterlegten und fortgeschriebenen) Kontostand
    fuer ein Konto bzw., wenn kein Konto angegeben ist, die Summe ueber alle
    Konten mit hinterlegtem Kontostand. Gibt {"balance", "as_of",
    "available"} zurueck; "available" ist False, wenn fuer das/die
    betroffenen Konten noch kein Kontostand eingegeben wurde."""
    target_date = _balance_target_date(month)
    balances = common.load_account_balances()

    conn = common.get_db()
    try:
        if account:
            entry = balances.get(account)
            if not entry:
                return {"balance": None, "as_of": target_date, "available": False}
            value = _balance_for_account(account, entry, target_date, conn)
            return {"balance": round(value, 2), "as_of": target_date, "available": True}

        if not balances:
            return {"balance": None, "as_of": target_date, "available": False}
        total = sum(
            _balance_for_account(acc, entry, target_date, conn)
            for acc, entry in balances.items()
        )
        return {"balance": round(total, 2), "as_of": target_date, "available": True}
    finally:
        conn.close()


def compute_overview(month: str | None = None, account: str | None = None) -> dict:
    """Liefert KPIs fuer einen Monat (Format "YYYY-MM"): Einnahmen, Ausgaben,
    Saldo (Kontostand), Kategorie-Aufschluesselung inkl. Budget sowie die
    fuenf groessten Ausgaben. Wird kein Monat oder "current" angegeben, wird
    der aktuelle Kalendermonat ("Aktuell") verwendet, mit den tatsaechlichen
    Summen seit Monatsbeginn bis heute. Wird ein Konto angegeben, werden nur
    dessen Buchungen beruecksichtigt."""
    if not month or month == "current":
        month = _current_month()

    conn = common.get_db()
    query = "SELECT * FROM transactions WHERE substr(booking_date, 1, 7) = ?"
    params: list = [month]
    if account:
        query += " AND account = ?"
        params.append(account)
    rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    conn.close()

    cat_meta = _category_meta()
    monthly_budgets = common.load_user_budgets()

    income = sum(r["amount"] for r in rows if r["amount"] > 0)
    expenses = sum(-r["amount"] for r in rows if r["amount"] < 0)

    spent_by_cat: dict[str, float] = defaultdict(float)
    received_by_cat: dict[str, float] = defaultdict(float)
    for r in rows:
        if r["amount"] < 0:
            spent_by_cat[r["category"] or common.DEFAULT_CATEGORY] += -r["amount"]
        elif r["amount"] > 0:
            received_by_cat[r["category"] or common.DEFAULT_CATEGORY] += r["amount"]

    categories = []
    # Alle Ausgaben-/Transfer-Kategorien anzeigen, damit der Nutzer fuer jede
    # Kategorie ein eigenes Budget setzen kann - auch wenn diesen Monat noch
    # nichts ausgegeben wurde.
    all_cat_names = (
        set(spent_by_cat)
        | set(monthly_budgets)
        | {name for name, meta in cat_meta.items() if meta.get("type") != "income"}
    )
    for name in all_cat_names:
        meta = cat_meta.get(name, {})
        if meta.get("type") == "income":
            continue
        categories.append(
            {
                "name": name,
                "spent": round(spent_by_cat.get(name, 0.0), 2),
                "budget": monthly_budgets.get(name, 0),
                "color": meta.get("color", "#64748b"),
                "icon": meta.get("icon", "📦"),
            }
        )
    categories.sort(key=lambda c: -c["spent"])

    income_categories = []
    for name, amount in received_by_cat.items():
        if amount <= 0:
            continue
        meta = cat_meta.get(name, {})
        income_categories.append(
            {
                "name": name,
                "amount": round(amount, 2),
                "color": meta.get("color", "#64748b"),
                "icon": meta.get("icon", "📥"),
            }
        )
    income_categories.sort(key=lambda c: -c["amount"])

    expense_rows = [r for r in rows if r["amount"] < 0]
    expense_rows.sort(key=lambda r: r["amount"])
    top_expenses = [
        {
            "id": r["id"],
            "date": r["booking_date"],
            "payee": r["payee"] or r["payee_normalized"],
            "amount": r["amount"],
            "category": r["category"] or common.DEFAULT_CATEGORY,
        }
        for r in expense_rows[:5]
    ]

    kontostand = _compute_kontostand(month, account)

    return {
        "month": month,
        "is_current": month == _current_month(),
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "balance": kontostand["balance"],
        "balance_as_of": kontostand["as_of"],
        "balance_available": kontostand["available"],
        "categories": categories,
        "income_categories": income_categories,
        "top_expenses": top_expenses,
        "transaction_count": len(rows),
    }


def compute_history(account: str | None = None) -> dict:
    """Liefert monatliche Summen (Einnahmen/Ausgaben/Saldo sowie Ausgaben je
    Kategorie) ueber den gesamten Datenbestand fuer Verlaufs-Diagramme und
    Jahresvergleiche. Wird ein Konto angegeben, werden nur dessen Buchungen
    beruecksichtigt."""
    conn = common.get_db()
    query = "SELECT * FROM transactions"
    params: list = []
    if account:
        query += " WHERE account = ?"
        params.append(account)
    query += " ORDER BY booking_date"
    rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    conn.close()

    months: dict[str, dict] = {}
    for r in rows:
        month = r["booking_date"][:7]
        entry = months.setdefault(
            month,
            {"month": month, "income": 0.0, "expenses": 0.0, "by_category": defaultdict(float)},
        )
        if r["amount"] > 0:
            entry["income"] += r["amount"]
        else:
            entry["expenses"] += -r["amount"]
            cat = r["category"] or common.DEFAULT_CATEGORY
            entry["by_category"][cat] += -r["amount"]

    monthly = []
    for month in sorted(months):
        entry = months[month]
        monthly.append(
            {
                "month": month,
                "income": round(entry["income"], 2),
                "expenses": round(entry["expenses"], 2),
                "balance": round(entry["income"] - entry["expenses"], 2),
                "by_category": {k: round(v, 2) for k, v in entry["by_category"].items()},
            }
        )

    return {"monthly": monthly}


def compute_calendar(year: str | None = None, account: str | None = None) -> dict:
    """Liefert taegliche Ausgabensummen fuer ein Jahr (Format "YYYY") fuer
    eine Kalender-Heatmap. Wird ein Konto angegeben, werden nur dessen
    Buchungen beruecksichtigt."""
    year = year or str(datetime.now().year)
    conn = common.get_db()
    query = "SELECT booking_date, amount FROM transactions WHERE substr(booking_date, 1, 4) = ? AND amount < 0"
    params: list = [year]
    if account:
        query += " AND account = ?"
        params.append(account)
    rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    conn.close()

    days: dict[str, float] = defaultdict(float)
    for r in rows:
        days[r["booking_date"]] += -r["amount"]

    return {"year": year, "days": {k: round(v, 2) for k, v in days.items()}}


def list_accounts() -> list[dict]:
    """Liefert alle in den Buchungen vorkommenden Konten (Kontonummern/IBANs)
    fuer die Konto-Auswahl im Dashboard, inkl. Anzahl der Buchungen je
    Konto."""
    conn = common.get_db()
    rows = conn.execute(
        """
        SELECT account, COUNT(*) AS cnt
        FROM transactions
        WHERE account IS NOT NULL AND account != ''
        GROUP BY account
        ORDER BY account
        """
    ).fetchall()
    conn.close()
    return [{"account": r["account"], "transaction_count": r["cnt"]} for r in rows]


def compute_recommendation_context(months: int = 4) -> dict:
    """Fasst die aktuellen Finanzdaten kompakt zusammen, damit der
    Empfehlungen-Tab daraus per LLM Spar-Hinweise ableiten kann.

    Enthaelt bewusst NUR aggregierte Summen je Kategorie/Monat (keine
    Einzelbuchungen, keine Empfaenger-Klarnamen ausser bei Abos), um die an
    den LLM-Provider gesendete Datenmenge klein und datensparsam zu halten:
    - aktuelle Kategorie-Ausgaben vs. gesetzte Budgets (data/user_budgets.json)
    - Verlauf je Kategorie ueber die letzten `months` Monate (fuer
      Budget-Ueberschreitungen und Trends)
    - Abo-Liste (Name, Kategorie, Betrag, Rhythmus, Kuendigen-Flag)
    - monatliche Sparquote aus dem MyFinances-Tab
    """
    history = compute_history()
    monthly = history["monthly"]
    recent = monthly[-months:] if len(monthly) > months else monthly

    user_budgets = common.load_user_budgets()
    current_overview = compute_overview()

    # Budget-Ist/Soll je Kategorie ueber die letzten Monate, fuer Kategorien
    # mit gesetztem Budget (sonst kann keine "Ueberschreitung" beurteilt
    # werden).
    budget_history = []
    for name, budget in user_budgets.items():
        if not budget or budget <= 0:
            continue
        per_month = [
            {"month": entry["month"], "spent": round(entry["by_category"].get(name, 0.0), 2)}
            for entry in recent
        ]
        budget_history.append({"category": name, "budget": budget, "history": per_month})

    # Ausgaben je Kategorie und Monat fuer Trend-Erkennung (alle Kategorien,
    # die in den letzten Monaten Ausgaben hatten).
    all_cats: set[str] = set()
    for entry in recent:
        all_cats |= set(entry["by_category"].keys())
    category_trends = []
    for name in sorted(all_cats):
        values = [round(entry["by_category"].get(name, 0.0), 2) for entry in recent]
        category_trends.append({"category": name, "months": [e["month"] for e in recent], "spent": values})

    # Abos kompakt (ohne IBANs/Konten)
    abos_data = common.read_json(common.ABOS_PATH, {"abos": [], "total_monthly_cost": 0})
    abos = [
        {
            "name": a.get("display_name") or a.get("payee_normalized"),
            "category": a.get("category"),
            "amount": round(abs(a.get("amount", 0)), 2),
            "rhythm": a.get("rhythm"),
            "estimated_yearly_cost": a.get("estimated_yearly_cost"),
            "kuendigen": a.get("kuendigen", False),
        }
        for a in abos_data.get("abos", [])
    ]

    myfinances = common.load_myfinances()

    return {
        "current_month": current_overview["month"],
        "current_income": current_overview["income"],
        "current_expenses": current_overview["expenses"],
        "current_categories": [
            {"category": c["name"], "spent": c["spent"], "budget": c["budget"]}
            for c in current_overview["categories"]
            if c["spent"] > 0 or c["budget"] > 0
        ],
        "budget_history": budget_history,
        "category_trends": category_trends,
        "abos": abos,
        "abos_total_monthly_cost": abos_data.get("total_monthly_cost", 0),
        "monthly_savings": myfinances.get("savings", 0),
    }


def compute_meta() -> dict:
    return common.read_json(common.META_PATH, {"last_updated": None, "last_run": {}})


def run_full_pipeline() -> dict:
    """Fuehrt Import, Kategorisierung und Abo-Erkennung nacheinander aus und
    schreibt einen Zeitstempel + Zusammenfassung nach data/meta.json. Dies
    ist der Einstiegspunkt fuer den "Aktualisieren"-Button im Dashboard."""
    import_summary = importer.run_import()
    categorize_summary = categorizer.run_categorization()
    abo_summary = abo_detector.run_abo_detection()

    meta = {
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "last_run": {
            "import": import_summary,
            "categorize": categorize_summary,
            "abos": abo_summary,
        },
    }
    common.write_json(common.META_PATH, meta)
    return meta


if __name__ == "__main__":
    result = run_full_pipeline()
    print(json.dumps(result, ensure_ascii=False, indent=2))
