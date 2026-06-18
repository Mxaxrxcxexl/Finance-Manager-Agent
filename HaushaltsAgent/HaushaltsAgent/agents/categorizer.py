"""Agent: categorizer

Ordnet jeder Buchung ohne Kategorie eine Kategorie aus config/categories.json
zu. Die Zuordnung erfolgt in dieser Prioritaet:

1. Gelernte Korrekturen (data/corrections.json) - Mapping
   payee_normalized -> Kategorie, das aus manuellen Korrekturen im Dashboard
   entsteht (siehe learn_correction()).
2. LLM-Kategorisierung ueber den in config/llm_config.json konfigurierten
   Anbieter (aktuell "anthropic", "openai" oder "gemini"; "none" deaktiviert
   die LLM-Stufe komplett). Die Implementierung ist bewusst modellagnostisch:
   neue Anbieter koennen ueber zusaetzliche _call_<provider>()-Funktionen
   ergaenzt werden, ohne den Rest des Agenten zu aendern.
3. Regelbasierte Keyword-Zuordnung (RULES) als Offline-Fallback, falls kein
   API-Key hinterlegt ist oder die LLM-Anfrage fehlschlaegt.
4. Default-Kategorie "Sonstiges".

Kann sowohl als Modul (run_categorization()) als auch direkt ausgefuehrt
werden:
    python agents/categorizer.py
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from agents import common
else:
    from . import common

try:
    from dotenv import load_dotenv

    load_dotenv(common.ROOT / ".env")
except ImportError:  # pragma: no cover - dotenv ist optional
    pass


# ---------------------------------------------------------------------------
# Regelbasierte Kategorisierung (Offline-Fallback)
# ---------------------------------------------------------------------------
# Liste von (Kategorie, [Schluesselwoerter]) - erster Treffer gewinnt.
# Reihenfolge: spezifischere/eindeutigere Kategorien zuerst, damit z.B.
# "kaufland" (Lebensmittel) nicht versehentlich von einer generischeren
# Shopping-Regel verschluckt wird.
RULES: list[tuple[str, list[str]]] = [
    (
        "Bargeld",
        [
            "bargeldauszahlung", "bargeldeinzahlung", "geldautomat",
            "sb-einzahlung", "sb einzahlung",
        ],
    ),
    (
        "Sparen & Anlage",
        [
            "trade republic", "tagesgeldkonto", "tagesgeld", "depot",
            "sparplan", "scalable capital", "comdirect depot",
        ],
    ),
    (
        "Versicherung",
        [
            "krankenkasse", "kkh ", "versicherung", "allianz", "huk-coburg",
            "huk24", "axa", "ergo", "barmer", "techniker krankenkasse",
            "debeka", "signal iduna",
        ],
    ),
    (
        "Abo & Mitgliedschaft",
        [
            "netflix", "spotify", "disney+", "disney plus", "amazon prime",
            "wellpass", "egym", "openai", "chatgpt", "igm ", "igm stuttgart",
            "fitnessstudio", "mcfit", "clever fit", "mitgliedsbeitrag",
            "gewerkschaft", "youtube premium", "apple.com/bill", "icloud",
        ],
    ),
    (
        "Mobilitaet",
        [
            "db vertrieb", "deutsche bahn", "bahn ag", "aral", "shell",
            " esso", "avia", "total service", "tankstelle", "parkhaus",
            "apcoa", "parken", " mvv", " vvs", "deutschlandticket",
            "flixbus", "fernbus",
        ],
    ),
    (
        "Lebensmittel",
        [
            "rewe", "edeka", "aldi", "lidl", "kaufland", "netto", "penny",
            "norma", "tegut", "mix markt", "vinzenz murr", "baeckerhaus",
            "baecker", "backerei", "studierendenwerk", "real sb",
        ],
    ),
    (
        "Gesundheit",
        [
            "apotheke", "dm drogerie", "dm-drogerie", "rossmann", "mueller",
            " arzt", "zahnarzt", "physiotherapie", "sanitaetshaus", "hering sanikonzept",
        ],
    ),
    (
        "Freizeit & Restaurants",
        [
            "mcdonald", "burger king", " bk sot", "cinemaxx", "kino",
            "restaurant", "kebap", "pizza", "osteria", "cafe", "bar ",
            "strandbar", "sumup", "aramark", "dream bowl", "automat",
            "deli food", "schwarze schaf", "booking.com", "booking com",
        ],
    ),
    (
        "Shopping",
        [
            "amazon", "zalando", "douglas", "sina shop", "only sons",
            "parfumdreams", "parfumerie", "breuningerland", "schilder schwab",
            "media markt", "saturn", "ikea", "h&m", "snuzone", "jd sports",
            "flaconi",
        ],
    ),
    (
        "Miete & Wohnen",
        [
            "miete", "hausverwaltung", "nebenkosten", "stadtwerke",
            "vermieter", "kaution", "wohnungsbau", "wohnung",
        ],
    ),
    (
        "Bildung",
        [
            "studiengebuehr", "semesterbeitrag", "universitaet", "toefl",
            "ets toefl", "buchhandlung", "thalia", "studierendensekretariat",
        ],
    ),
]


def _haystack(tx: dict) -> str:
    # Fuehrendes/abschliessendes Leerzeichen, damit Schluesselwoerter mit
    # Wortgrenzen (z.B. " esso") auch am Anfang/Ende treffen.
    return " " + " ".join(
        [
            (tx.get("payee_normalized") or ""),
            (tx.get("booking_text") or "").lower(),
            (tx.get("purpose") or "").lower(),
        ]
    ) + " "


# Schluesselwoerter fuer Nebeneinkuenfte (Erstattungen, Verkaeufe, Boni, ...)
NEBENEINKUENFTE_KEYWORDS = [
    "erstattung", "rueckzahlung", "rückzahlung", "cashback", "bonus",
    "verkauf", "ebay", "vinted", "kleinanzeigen", "rückerstattung",
    "ruckerstattung", "gutschrift", "trinkgeld",
]


def categorize_rule_based(tx: dict) -> str | None:
    """Ordnet eine Buchung anhand fester Schluesselwoerter einer Kategorie zu.

    Gibt None zurueck, wenn keine Regel passt (Aufrufer setzt dann den
    Default "Sonstiges")."""
    haystack = _haystack(tx)

    # Einnahmen (positive Betraege) werden immer einer Einnahme-Kategorie
    # zugeordnet, nie einer Ausgaben-Kategorie.
    if tx.get("amount", 0) > 0:
        if "lohn" in haystack or "gehalt" in haystack:
            return "Gehalt"
        for kw in NEBENEINKUENFTE_KEYWORDS:
            if kw in haystack:
                return "Nebeneinkünfte"
        return "Sonstige Einnahmen"

    for category, keywords in RULES:
        for kw in keywords:
            if kw in haystack:
                return category
    return None


# ---------------------------------------------------------------------------
# LLM-Kategorisierung (modellagnostisch ueber config/llm_config.json)
# ---------------------------------------------------------------------------

_JSON_BLOCK_RE = re.compile(r"\{.*\}|\[.*\]", re.DOTALL)


def _extract_json(text: str):
    """Extrahiert das erste JSON-Objekt/-Array aus einer (LLM-)Antwort."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = _JSON_BLOCK_RE.search(text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None
    return None


def _build_prompt(batch: list[dict], categories: list[str]) -> tuple[str, str]:
    """Baut System- und User-Prompt fuer die LLM-Kategorisierung.

    Liest die System-Prompt-Vorlage aus prompts/categorizer_prompt.md, falls
    vorhanden, sonst wird ein eingebauter Standardtext verwendet."""
    template_path = common.ROOT / "prompts" / "categorizer_prompt.md"
    if template_path.exists():
        system_template = template_path.read_text(encoding="utf-8")
    else:
        system_template = (
            "Du bist ein Assistent, der Bankbuchungen in vorgegebene Kategorien "
            "einordnet. Antworte ausschliesslich mit einem JSON-Array."
        )

    system_prompt = system_template.replace(
        "{categories}", ", ".join(f'"{c}"' for c in categories)
    )

    items = []
    for tx in batch:
        items.append(
            {
                "id": tx["id"],
                "payee": tx.get("payee") or tx.get("payee_normalized") or "",
                "betrag": tx.get("amount"),
                "buchungstext": tx.get("booking_text") or "",
                "verwendungszweck": (tx.get("purpose") or "")[:160],
            }
        )
    user_prompt = (
        "Ordne jeder der folgenden Buchungen genau eine Kategorie aus der "
        "erlaubten Liste zu. Antworte als JSON-Array von Objekten mit den "
        'Feldern "id" und "category", ohne weiteren Text.\n\n'
        f"Buchungen:\n{json.dumps(items, ensure_ascii=False, indent=2)}"
    )
    return system_prompt, user_prompt


def _call_anthropic(system_prompt: str, user_prompt: str, llm_config: dict) -> str | None:
    try:
        import anthropic
    except ImportError:
        return None

    api_key = os.environ.get(llm_config.get("api_key_env", "ANTHROPIC_API_KEY"), "")
    if not api_key:
        return None

    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model=llm_config.get("model", "claude-haiku-4-5-20251001"),
        max_tokens=2048,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
        timeout=llm_config.get("timeout_seconds", 60),
    )
    parts = []
    for block in response.content:
        if getattr(block, "type", None) == "text":
            parts.append(block.text)
    return "\n".join(parts) if parts else None


def _call_openai(system_prompt: str, user_prompt: str, llm_config: dict) -> str | None:
    try:
        from openai import OpenAI
    except ImportError:
        return None

    api_key = os.environ.get(llm_config.get("openai_api_key_env", "OPENAI_API_KEY"), "")
    if not api_key:
        return None

    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=llm_config.get("openai_model", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        timeout=llm_config.get("timeout_seconds", 60),
    )
    return response.choices[0].message.content


def _call_gemini(system_prompt: str, user_prompt: str, llm_config: dict) -> str | None:
    try:
        import google.generativeai as genai
    except ImportError:
        return None

    api_key = os.environ.get(llm_config.get("gemini_api_key_env", "GEMINI_API_KEY"), "")
    if not api_key:
        return None

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        llm_config.get("gemini_model", "gemini-1.5-flash"),
        system_instruction=system_prompt,
    )
    response = model.generate_content(
        user_prompt,
        request_options={"timeout": llm_config.get("timeout_seconds", 60)},
    )
    return response.text


# Registry: Anbieter-Name (aus llm_config.json "provider") -> Aufruf-Funktion.
# Neue Anbieter koennen hier einfach ergaenzt werden, um die App
# modellagnostisch zu erweitern.
_PROVIDERS = {
    "anthropic": _call_anthropic,
    "openai": _call_openai,
    "gemini": _call_gemini,
}


def _categorize_batch_with_llm(batch: list[dict], categories: list[str], llm_config: dict) -> dict[str, str]:
    """Kategorisiert einen Batch von Buchungen per LLM.

    Gibt ein Mapping id -> Kategorie zurueck (kann leer sein, wenn der
    Aufruf fehlschlaegt oder kein Anbieter konfiguriert ist)."""
    provider = llm_config.get("provider", "none")
    call_fn = _PROVIDERS.get(provider)
    if call_fn is None:
        return {}

    system_prompt, user_prompt = _build_prompt(batch, categories)

    raw_response = None
    last_error = None
    for _attempt in range(max(1, llm_config.get("max_retries", 1))):
        try:
            raw_response = call_fn(system_prompt, user_prompt, llm_config)
            if raw_response:
                break
        except Exception as exc:  # noqa: BLE001 - robust gegen API-Fehler
            last_error = exc
            raw_response = None

    if not raw_response:
        if last_error:
            print(f"[categorizer] LLM-Aufruf ({provider}) fehlgeschlagen: {last_error}")
        return {}

    parsed = _extract_json(raw_response)
    if not isinstance(parsed, list):
        return {}

    result: dict[str, str] = {}
    valid_categories = set(categories)
    for entry in parsed:
        if not isinstance(entry, dict):
            continue
        tx_id = entry.get("id")
        category = entry.get("category")
        if tx_id and category in valid_categories:
            result[tx_id] = category
    return result


# ---------------------------------------------------------------------------
# Gelernte Korrekturen
# ---------------------------------------------------------------------------

def load_corrections() -> dict[str, str]:
    return common.read_json(common.CORRECTIONS_PATH, {})


def learn_correction(payee_normalized: str, category: str, apply_to_existing: bool = True) -> int:
    """Speichert eine manuelle Kategorie-Korrektur fuer zukuenftige
    Importe und wendet sie optional auf bereits vorhandene Buchungen mit
    demselben payee_normalized an (ausser auf bereits manuell korrigierte).

    Gibt die Anzahl der retroaktiv aktualisierten Buchungen zurueck."""
    if not payee_normalized:
        return 0
    corrections = load_corrections()
    corrections[payee_normalized] = category
    common.write_json(common.CORRECTIONS_PATH, corrections)

    if not apply_to_existing:
        return 0

    conn = common.get_db()
    cursor = conn.execute(
        """
        UPDATE transactions
        SET category = ?, category_source = 'learned'
        WHERE payee_normalized = ? AND category_source != 'manual'
        """,
        (category, payee_normalized),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


# ---------------------------------------------------------------------------
# Hauptfunktion
# ---------------------------------------------------------------------------

def run_categorization(limit: int | None = None) -> dict:
    """Kategorisiert alle Buchungen mit category_source = 'none'.

    Gibt eine Zusammenfassung der verwendeten Quellen zurueck."""
    common.ensure_dirs()
    conn = common.get_db()
    categories = common.load_category_names()
    llm_config = common.load_llm_config()
    corrections = load_corrections()

    summary = {
        "processed": 0,
        "by_source": {"learned": 0, "llm": 0, "rule": 0, "default": 0},
        "errors": [],
    }

    query = "SELECT * FROM transactions WHERE category_source = 'none' OR category IS NULL ORDER BY booking_date"
    if limit:
        query += f" LIMIT {int(limit)}"
    rows = [dict(r) for r in conn.execute(query).fetchall()]

    if not rows:
        conn.close()
        return summary

    remaining: list[dict] = []
    for tx in rows:
        pn = tx.get("payee_normalized") or ""
        if pn in corrections:
            conn.execute(
                "UPDATE transactions SET category = ?, category_source = 'learned' WHERE id = ?",
                (corrections[pn], tx["id"]),
            )
            summary["by_source"]["learned"] += 1
            summary["processed"] += 1
        else:
            remaining.append(tx)

    use_llm = llm_config.get("use_llm", False) and llm_config.get("provider", "none") != "none"
    fallback_on_error = llm_config.get("fallback_to_rules_on_error", True)
    batch_size = max(1, llm_config.get("batch_size", 25))

    still_remaining: list[dict] = []
    if use_llm and remaining:
        for i in range(0, len(remaining), batch_size):
            batch = remaining[i : i + batch_size]
            try:
                results = _categorize_batch_with_llm(batch, categories, llm_config)
            except Exception as exc:  # noqa: BLE001
                summary["errors"].append(str(exc))
                results = {}

            for tx in batch:
                category = results.get(tx["id"])
                if category:
                    conn.execute(
                        "UPDATE transactions SET category = ?, category_source = 'llm' WHERE id = ?",
                        (category, tx["id"]),
                    )
                    summary["by_source"]["llm"] += 1
                    summary["processed"] += 1
                else:
                    if fallback_on_error:
                        still_remaining.append(tx)
                    else:
                        conn.execute(
                            "UPDATE transactions SET category = ?, category_source = 'default' WHERE id = ?",
                            (common.DEFAULT_CATEGORY, tx["id"]),
                        )
                        summary["by_source"]["default"] += 1
                        summary["processed"] += 1
    else:
        still_remaining = remaining

    for tx in still_remaining:
        category = categorize_rule_based(tx)
        if category:
            conn.execute(
                "UPDATE transactions SET category = ?, category_source = 'rule' WHERE id = ?",
                (category, tx["id"]),
            )
            summary["by_source"]["rule"] += 1
        else:
            conn.execute(
                "UPDATE transactions SET category = ?, category_source = 'default' WHERE id = ?",
                (common.DEFAULT_CATEGORY, tx["id"]),
            )
            summary["by_source"]["default"] += 1
        summary["processed"] += 1

    conn.commit()
    conn.close()
    return summary


if __name__ == "__main__":
    result = run_categorization()
    print(json.dumps(result, ensure_ascii=False, indent=2))
