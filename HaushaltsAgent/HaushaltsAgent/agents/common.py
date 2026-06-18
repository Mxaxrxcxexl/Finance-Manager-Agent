"""Gemeinsame Hilfsfunktionen fuer alle Finance-Manager-Agenten.

Stellt zentrale Pfade, die SQLite-Datenbankverbindung, JSON-Hilfsfunktionen
und kleine Normalisierungs-Helfer bereit, damit importer.py, categorizer.py,
abo_detector.py und analyzer.py konsistent auf denselben Daten arbeiten.
"""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CONFIG_DIR = ROOT / "config"
STATEMENTS_DIR = DATA_DIR / "kontoauszuege"
DB_PATH = DATA_DIR / "transaktionen.db"

ABOS_PATH = DATA_DIR / "abos.json"
ABO_FLAGS_PATH = DATA_DIR / "abo_flags.json"
MANUAL_ABOS_PATH = DATA_DIR / "manual_abos.json"
CORRECTIONS_PATH = DATA_DIR / "corrections.json"
META_PATH = DATA_DIR / "meta.json"
ACCOUNT_BALANCES_PATH = DATA_DIR / "account_balances.json"
MYFINANCES_PATH = DATA_DIR / "my_finances.json"
USER_BUDGETS_PATH = DATA_DIR / "user_budgets.json"

CATEGORIES_PATH = CONFIG_DIR / "categories.json"
BUDGET_PATH = CONFIG_DIR / "budget.json"
LLM_CONFIG_PATH = CONFIG_DIR / "llm_config.json"

DEFAULT_CATEGORY = "Sonstiges"

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    account TEXT,
    booking_date TEXT,
    value_date TEXT,
    booking_text TEXT,
    purpose TEXT,
    payee TEXT,
    payee_normalized TEXT,
    iban TEXT,
    amount REAL,
    currency TEXT,
    status TEXT,
    category TEXT,
    category_source TEXT,
    source_file TEXT,
    imported_at TEXT
);

CREATE TABLE IF NOT EXISTS import_log (
    filename TEXT PRIMARY KEY,
    imported_at TEXT,
    rows_total INTEGER,
    rows_new INTEGER,
    rows_duplicate INTEGER,
    rows_skipped_pending INTEGER
);

CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(booking_date);
CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category);
CREATE INDEX IF NOT EXISTS idx_transactions_payee ON transactions(payee_normalized);
"""


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STATEMENTS_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def get_db() -> sqlite3.Connection:
    ensure_dirs()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_categories() -> list[dict]:
    data = read_json(CATEGORIES_PATH, {"categories": []})
    cats = data.get("categories", [])
    if not cats:
        cats = [{"name": DEFAULT_CATEGORY, "type": "expense", "color": "#64748b", "icon": "📦"}]
    return cats


def load_category_names() -> list[str]:
    return [c["name"] for c in load_categories()]


def load_budget_config() -> dict:
    return read_json(BUDGET_PATH, {"monthly_budgets": {}, "savings_goal": {}})


def load_user_budgets() -> dict:
    """Liefert die vom Nutzer im Dashboard ("Budget-Fortschritt") interaktiv
    gesetzten Monatsbudgets je Kategorie. Struktur: {"<kategorie>": <betrag>}.

    Im Gegensatz zu load_budget_config() handelt es sich nicht um eine
    Vorgabe aus der Konfigurationsdatei, sondern um vom Nutzer ueber das
    Dashboard eingegebene Werte."""
    return read_json(USER_BUDGETS_PATH, {})


def save_user_budget(category: str, amount: float) -> None:
    """Speichert das vom Nutzer fuer eine Kategorie gesetzte Monatsbudget.
    Ein Betrag <= 0 entfernt das Budget (= "kein Budget gesetzt")."""
    budgets = load_user_budgets()
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        amount = 0
    if amount > 0:
        budgets[category] = round(amount, 2)
    else:
        budgets.pop(category, None)
    write_json(USER_BUDGETS_PATH, budgets)


def load_account_balances() -> dict:
    """Liefert die vom Nutzer hinterlegten Kontostaende je Konto.

    Struktur: {"<konto>": {"balance": <float>, "as_of_date": "YYYY-MM-DD"}}
    """
    return read_json(ACCOUNT_BALANCES_PATH, {})


def save_account_balance(account: str, balance: float, as_of_date: str) -> None:
    """Speichert/aktualisiert den vom Nutzer eingegebenen Kontostand (Stichtag)
    fuer ein Konto."""
    balances = load_account_balances()
    balances[account] = {"balance": balance, "as_of_date": as_of_date}
    write_json(ACCOUNT_BALANCES_PATH, balances)


def default_myfinances() -> dict:
    """Liefert die Standardstruktur fuer die manuelle Haushaltsrechnung
    (Reiter "MyFinances")."""
    return {
        "income": {"gehalt": 0, "nebeneinkuenfte": 0, "sonstige_einnahmen": 0},
        "expenses": {"wohnen": 0, "lebenshaltung": 0, "mobilitaet": 0, "abos_sonstiges": 0},
        "savings": 0,
    }


def load_myfinances() -> dict:
    """Liefert die zuletzt gespeicherte manuelle Haushaltsrechnung. Fehlende
    Felder werden mit den Standardwerten aufgefuellt, damit das Frontend
    immer eine vollstaendige Struktur erhaelt."""
    data = read_json(MYFINANCES_PATH, {})
    defaults = default_myfinances()
    income = {**defaults["income"], **(data.get("income") or {})}
    expenses = {**defaults["expenses"], **(data.get("expenses") or {})}
    savings = data.get("savings", defaults["savings"])
    return {"income": income, "expenses": expenses, "savings": savings}


def save_myfinances(data: dict) -> None:
    """Speichert die manuelle Haushaltsrechnung (Reiter "MyFinances")."""
    defaults = default_myfinances()
    income = {**defaults["income"], **(data.get("income") or {})}
    expenses = {**defaults["expenses"], **(data.get("expenses") or {})}
    savings = data.get("savings", defaults["savings"])
    write_json(MYFINANCES_PATH, {"income": income, "expenses": expenses, "savings": savings})


def load_llm_config() -> dict:
    """Liefert die LLM-Konfiguration (config/llm_config.json).

    Steuert sowohl die Kategorisierung als auch die KI-Funktionen im Reiter
    "Empfehlungen" (Spar-Empfehlungen, Geldanlage-Hinweise, Chatbot). Der
    Provider kann zusaetzlich ueber die Umgebungsvariable LLM_PROVIDER (.env)
    ueberschrieben werden, siehe agents/llm_client.py::get_config()."""
    return read_json(
        LLM_CONFIG_PATH,
        {
            "provider": "none",
            "model": "",
            "api_key_env": "ANTHROPIC_API_KEY",
            "openai_model": "gpt-4o-mini",
            "openai_api_key_env": "OPENAI_API_KEY",
            "gemini_model": "gemini-1.5-flash",
            "gemini_api_key_env": "GEMINI_API_KEY",
            "ollama_base_url": "http://localhost:11434/v1",
            "ollama_model": "llama3.1",
            "chat_model": "",
            "use_llm": False,
            "fallback_to_rules_on_error": True,
            "batch_size": 25,
            "max_retries": 1,
            "timeout_seconds": 60,
            "recommendations_enabled": True,
            "chatbot_enabled": True,
        },
    )


_WS_RE = re.compile(r"\s+")
_NUMS_RE = re.compile(r"\d+")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9 ]")


_PAYPAL_MERCHANT_RE = re.compile(r"pp\.\d+\.pp/\.?\s*([^,]*),", re.IGNORECASE)


def extract_effective_payee(payee: str, purpose: str) -> str:
    """Ermittelt den fuer Gruppierung/Kategorisierung relevanten Empfaenger.

    Bei PayPal-Sammelbuchungen ("PayPal Europe S.a.r.l...") steht der
    eigentliche Haendler oft im Verwendungszweck (z.B. "...PP.8650.PP/.
    Netflix, Ihr Einkauf bei Netflix"). In diesem Fall wird der Haendlername
    aus dem Verwendungszweck extrahiert, damit Abo-Erkennung und
    Kategorisierung pro Haendler statt pauschal "PayPal" funktionieren.
    """
    payee_lower = (payee or "").lower()
    if "paypal" in payee_lower and purpose:
        match = _PAYPAL_MERCHANT_RE.search(purpose)
        if match:
            merchant = match.group(1).strip()
            if merchant:
                return merchant
    return payee or purpose


def normalize_payee(raw: str) -> str:
    """Normalisiert einen Empfaenger-/Zahlungspflichtigen-Namen fuer Gruppierung.

    Entfernt Adressbestandteile, Zahlen (Filialnummern, Belegnummern),
    Sonderzeichen und Mehrfach-Leerzeichen, damit z.B.
    "REWE SAGT DANKE. 45655922/Lise-Meitn/Herrenberg" und
    "REWE SAGT DANKE. 45655493/Rotebuehlp/Stuttgart" auf denselben
    Schluessel "rewe sagt danke" abgebildet werden.
    """
    if not raw:
        return ""
    text = raw.lower()
    # Adressteile nach dem ersten "/" abschneiden (Strasse/Ort/Land)
    text = text.split("/")[0]
    text = _NUMS_RE.sub(" ", text)
    text = _NON_ALNUM_RE.sub(" ", text)
    text = _WS_RE.sub(" ", text).strip()
    return text


def parse_amount(raw: str) -> float | None:
    """Wandelt deutsche Betragsformate ("-1.234,56") in float um."""
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    text = text.replace(".", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


# Faktor zur Umrechnung eines Betrags je Rhythmus auf einen
# monatsaequivalenten Wert (Vorkommen/Jahr geteilt durch 12), abgeleitet aus
# den Vorkommen/Jahr-Werten in agents/abo_detector.RHYTHM_RANGES.
RHYTHM_TO_MONTHLY_FACTOR = {
    "weekly": 52 / 12,
    "biweekly": 26 / 12,
    "monthly": 1.0,
    "quarterly": 4 / 12,
    "yearly": 1 / 12,
}


def monthly_equivalent(amount: float, rhythm: str) -> float:
    """Rechnet einen Betrag je nach Rhythmus auf einen monatsaequivalenten
    Wert um, z.B. fuer eine jaehrlich gezahlte Versicherung."""
    factor = RHYTHM_TO_MONTHLY_FACTOR.get(rhythm, 1.0)
    return amount * factor


def load_manual_abos() -> list[dict]:
    """Liefert die vom Nutzer manuell im Tab "Abos & Vertraege" angelegten
    Eintraege (data/manual_abos.json). Diese ergaenzen die automatisch aus
    den Kontoauszuegen erkannten Abos um Vertraege, die nicht ueber
    wiederkehrende Buchungen erkannt werden konnten (z.B. Bargeld-Zahlungen)."""
    data = read_json(MANUAL_ABOS_PATH, {"abos": []})
    return data.get("abos", [])


def save_manual_abos(abos: list[dict]) -> None:
    write_json(MANUAL_ABOS_PATH, {"abos": abos})


def add_manual_abo(entry: dict) -> dict:
    """Legt einen neuen manuellen Abo-/Vertrags-Eintrag an und gibt ihn
    (inkl. generierter id) zurueck."""
    abos = load_manual_abos()
    new_entry = {
        "id": uuid.uuid4().hex[:12],
        "display_name": entry.get("display_name", "").strip(),
        "category": entry.get("category", DEFAULT_CATEGORY),
        "rhythm": entry.get("rhythm", "monthly"),
        "amount": entry.get("amount", 0),
        "note": entry.get("note", ""),
        "kuendigen": bool(entry.get("kuendigen", False)),
        "manual": True,
    }
    abos.append(new_entry)
    save_manual_abos(abos)
    return new_entry


def update_manual_abo(abo_id: str, **fields: Any) -> dict | None:
    """Aktualisiert einzelne Felder (z.B. kuendigen, note) eines manuellen
    Abo-Eintrags. Gibt den aktualisierten Eintrag zurueck oder None, falls
    die id nicht gefunden wurde."""
    abos = load_manual_abos()
    for abo in abos:
        if abo.get("id") == abo_id:
            for key, value in fields.items():
                if value is not None:
                    abo[key] = value
            save_manual_abos(abos)
            return abo
    return None


def delete_manual_abo(abo_id: str) -> bool:
    """Entfernt einen manuellen Abo-Eintrag. Gibt True zurueck, falls ein
    Eintrag entfernt wurde."""
    abos = load_manual_abos()
    new_abos = [a for a in abos if a.get("id") != abo_id]
    if len(new_abos) == len(abos):
        return False
    save_manual_abos(new_abos)
    return True


def parse_german_date(raw: str) -> str | None:
    """Wandelt "TT.MM.JJ" oder "TT.MM.JJJJ" in ISO "YYYY-MM-DD" um."""
    if not raw:
        return None
    text = str(raw).strip()
    if not text:
        return None
    parts = text.split(".")
    if len(parts) != 3:
        return None
    day, month, year = parts
    try:
        day_i, month_i, year_i = int(day), int(month), int(year)
    except ValueError:
        return None
    if year_i < 100:
        # Zweistelliges Jahr: 00-79 -> 2000er, 80-99 -> 1900er
        year_i += 2000 if year_i < 80 else 1900
    try:
        return f"{year_i:04d}-{month_i:02d}-{day_i:02d}"
    except ValueError:
        return None
