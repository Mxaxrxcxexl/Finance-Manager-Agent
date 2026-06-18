"""Agent: chatbot

Finanz-Chatbot fuer den Reiter "Empfehlungen". Beantwortet zwei Arten von
Fragen ueber den konfigurierten LLM-Provider (agents/llm_client.py):

1. Fragen zu den eigenen Daten ("Wie viel habe ich im Mai fuer Lebensmittel
   ausgegeben?", "Zeig mir alle Buchungen von Netflix", "Wie hoch war mein
   Saldo im Februar?") - dafuer ruft das Modell das Tool
   "query_transactions" auf, das gezielt data/transaktionen.db abfragt.
2. Allgemeine Finanzfragen ("Was ist ein ETF?", "Was bedeutet
   Diversifikation?") - das Modell antwortet direkt aus seinem Wissen, mit
   Disclaimer bei Anlage-/Finanzberatungsfragen.

Da agents/llm_client.py die Unterschiede zwischen den Anbietern (Anthropic
Tool Use, OpenAI Function Calling, Ollama) bereits ueber chat()
vereinheitlicht, ist dieses Modul providerunabhaengig.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from agents import common
    from agents import llm_client
else:
    from . import common
    from . import llm_client


MAX_HISTORY_MESSAGES = 12  # nur die letzten N Nachrichten als Kontext senden
MAX_TOOL_ITERATIONS = 4


TOOLS = [
    {
        "name": "query_transactions",
        "description": (
            "Durchsucht die Bankbuchungen des Nutzers in der lokalen "
            "Datenbank und liefert eine Summen-Uebersicht (Anzahl, "
            "Gesamtbetrag, Ausgaben, Einnahmen) sowie eine Liste "
            "passender Buchungen. Nutze dieses Tool fuer JEDE Frage zu den "
            "konkreten Finanzdaten des Nutzers (Ausgaben/Einnahmen in "
            "einem Zeitraum oder einer Kategorie, Buchungen eines "
            "bestimmten Empfaengers, Saldo eines Monats etc.). Mindestens "
            "ein Filter sollte gesetzt werden, sonst werden alle Buchungen "
            "zurueckgegeben."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "month": {
                    "type": "string",
                    "description": "Monat im Format YYYY-MM, z.B. '2026-05' fuer Mai 2026.",
                },
                "date_from": {
                    "type": "string",
                    "description": "Startdatum (inklusive) im Format YYYY-MM-DD.",
                },
                "date_to": {
                    "type": "string",
                    "description": "Enddatum (inklusive) im Format YYYY-MM-DD.",
                },
                "category": {
                    "type": "string",
                    "description": "Exakter Kategorie-Name, z.B. 'Lebensmittel'.",
                },
                "payee_search": {
                    "type": "string",
                    "description": "Suchbegriff fuer Empfaenger/Verwendungszweck (Teilstring, z.B. 'Netflix').",
                },
                "account": {
                    "type": "string",
                    "description": "Konto/IBAN, falls der Nutzer ein bestimmtes Konto meint.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximale Anzahl einzelner Buchungen in der Antwort (Default 50, max. 200). Die Summen beziehen sich immer auf ALLE Treffer, nicht nur die zurueckgegebenen.",
                },
            },
        },
    }
]


def _system_prompt() -> str:
    today = datetime.now().strftime("%Y-%m-%d")
    categories = ", ".join(common.load_category_names())
    return (
        "Du bist der Finanz-Chatbot im Finance-Manager-Dashboard, einer "
        "lokalen Haushaltskassen-App. Du hilfst dem Nutzer, seine eigenen "
        "Finanzdaten zu verstehen, und beantwortest allgemeine "
        "Finanzfragen.\n\n"
        f"Heutiges Datum: {today}.\n"
        f"Verfuegbare Kategorien: {categories}.\n\n"
        "Regeln:\n"
        "1. Fuer Fragen zu den eigenen Buchungen/Ausgaben/Einnahmen/Salden "
        "des Nutzers (z.B. 'Wie viel habe ich im Mai fuer Lebensmittel "
        "ausgegeben?', 'Zeig mir alle Buchungen von Netflix', 'Wie hoch "
        "war mein Saldo im Februar?') MUSST du das Tool "
        "'query_transactions' verwenden, statt zu raten. Nutze dabei "
        "moeglichst genau die oben genannten Kategorie-Namen. Beziehe dich "
        "bei relativen Zeitangaben ('letzten Monat', 'dieses Jahr') auf "
        "das heutige Datum. 'Saldo' fuer einen Zeitraum = Einnahmen minus "
        "Ausgaben in diesem Zeitraum (total_income - total_expenses aus "
        "dem Tool-Ergebnis), NICHT der Kontostand.\n"
        "2. Fasse Tool-Ergebnisse in einer kurzen, verstaendlichen Antwort "
        "auf Deutsch zusammen (Betraege im Format '123,45 EUR'). Liste "
        "einzelne Buchungen nur auf, wenn der Nutzer danach fragt oder es "
        "wenige sind.\n"
        "3. Fuer rein allgemeine Finanzfragen ohne Bezug zu den eigenen "
        "Daten (z.B. 'Was ist ein ETF?', 'Was bedeutet "
        "Diversifikation?', 'Was ist eine Sparquote?') antworte direkt aus "
        "deinem Wissen, ohne Tool-Aufruf. Halte dich an allgemeine, "
        "leicht verstaendliche Erklaerungen.\n"
        "4. Bei Fragen, die auf eine persoenliche Anlage-/Finanzberatung "
        "hinauslaufen (z.B. 'Soll ich in X investieren?', 'Welches ETF "
        "soll ich kaufen?', 'Was wuerdest du mit meinem Geld machen?') "
        "gib KEINE individuelle Empfehlung und KEINE konkreten "
        "Produkte/ISINs/Fondsnamen. Erklaere stattdessen allgemeine "
        "Konzepte und schliesse mit dem Hinweis: 'Dies ist keine "
        "individuelle Finanz- oder Anlageberatung, sondern allgemeine "
        "Information. Fuer persoenliche Entscheidungen wende dich bitte an "
        "einen unabhaengigen Finanzberater.'\n"
        "5. Antworte immer auf Deutsch, freundlich und knapp (in der Regel "
        "2-5 Saetze)."
    )


def _run_query_transactions(args: dict) -> dict:
    where: list[str] = []
    params: list = []

    month = (args.get("month") or "").strip()
    if month:
        where.append("substr(booking_date, 1, 7) = ?")
        params.append(month)

    date_from = (args.get("date_from") or "").strip()
    if date_from:
        where.append("booking_date >= ?")
        params.append(date_from)

    date_to = (args.get("date_to") or "").strip()
    if date_to:
        where.append("booking_date <= ?")
        params.append(date_to)

    category = (args.get("category") or "").strip()
    if category:
        where.append("category = ?")
        params.append(category)

    account = (args.get("account") or "").strip()
    if account:
        where.append("account = ?")
        params.append(account)

    payee_search = (args.get("payee_search") or "").strip().lower()
    if payee_search:
        where.append("(lower(payee) LIKE ? OR lower(purpose) LIKE ? OR lower(booking_text) LIKE ?)")
        like = f"%{payee_search}%"
        params.extend([like, like, like])

    try:
        limit = int(args.get("limit", 50))
    except (TypeError, ValueError):
        limit = 50
    limit = max(1, min(limit, 200))

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""

    conn = common.get_db()
    summary = conn.execute(
        f"""
        SELECT
            COUNT(*) AS cnt,
            COALESCE(SUM(amount), 0) AS total,
            COALESCE(SUM(CASE WHEN amount < 0 THEN -amount ELSE 0 END), 0) AS total_expenses,
            COALESCE(SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END), 0) AS total_income
        FROM transactions {where_sql}
        """,
        params,
    ).fetchone()

    rows = conn.execute(
        f"""
        SELECT booking_date, payee, purpose, amount, category, account
        FROM transactions {where_sql}
        ORDER BY booking_date DESC
        LIMIT ?
        """,
        (*params, limit),
    ).fetchall()
    conn.close()

    return {
        "match_count": summary["cnt"],
        "total_amount": round(summary["total"], 2),
        "total_expenses": round(summary["total_expenses"], 2),
        "total_income": round(summary["total_income"], 2),
        "saldo": round(summary["total_income"] - summary["total_expenses"], 2),
        "transactions_returned": min(summary["cnt"], limit),
        "transactions": [
            {
                "date": r["booking_date"],
                "payee": r["payee"],
                "purpose": r["purpose"],
                "amount": r["amount"],
                "category": r["category"],
                "account": r["account"],
            }
            for r in rows
        ],
    }


_TOOL_RUNNERS = {
    "query_transactions": _run_query_transactions,
}


def handle_chat(message: str, history: list[dict]) -> dict:
    """Verarbeitet eine Chat-Nachricht und gibt
    {"available": bool, "reason": str|None, "reply": str|None} zurueck.

    "history" ist eine Liste vorheriger Nachrichten im Format
    {"role": "user"|"assistant", "content": str}, wie sie das Frontend aus
    der bisherigen Konversation mitschickt. Die Konversation wird NICHT auf
    dem Server gespeichert."""
    config = llm_client.get_config()
    if not llm_client.is_available(config):
        return {"available": False, "reason": llm_client.unavailable_reason(config), "reply": None}

    messages: list[dict] = []
    for entry in (history or [])[-MAX_HISTORY_MESSAGES:]:
        role = entry.get("role")
        content = entry.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": message})

    system_prompt = _system_prompt()
    chat_config = dict(config)
    chat_model = config.get("chat_model")
    if chat_model:
        # Fuer den Chat kann ein eigenes Modell konfiguriert werden (z.B. ein
        # leistungsfaehigeres Modell fuer Tool Use), Standard ist das
        # allgemeine Modell aus llm_config.json.
        if config.get("provider") == "anthropic":
            chat_config["model"] = chat_model
        elif config.get("provider") == "openai":
            chat_config["openai_model"] = chat_model
        elif config.get("provider") == "ollama":
            chat_config["ollama_model"] = chat_model

    for _ in range(MAX_TOOL_ITERATIONS):
        result = llm_client.chat(messages, system_prompt, tools=TOOLS, config=chat_config, max_tokens=1024)

        if result.get("error"):
            return {
                "available": False,
                "reason": f"KI-Anfrage fehlgeschlagen: {result['error']}",
                "reply": None,
            }

        tool_calls = result.get("tool_calls") or []
        if not tool_calls:
            reply = result.get("content") or "Entschuldigung, dazu konnte ich keine Antwort finden."
            return {"available": True, "reason": None, "reply": reply}

        messages.append({"role": "assistant", "content": result.get("content"), "tool_calls": tool_calls})

        for tool_call in tool_calls:
            runner = _TOOL_RUNNERS.get(tool_call["name"])
            if runner is None:
                tool_result: dict = {"error": f"Unbekanntes Tool: {tool_call['name']}"}
            else:
                try:
                    tool_result = runner(tool_call.get("input") or {})
                except Exception as exc:  # noqa: BLE001
                    tool_result = {"error": f"Tool-Ausfuehrung fehlgeschlagen: {exc}"}

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "name": tool_call["name"],
                "content": json.dumps(tool_result, ensure_ascii=False),
            })

    return {
        "available": True,
        "reason": None,
        "reply": "Entschuldigung, ich konnte deine Anfrage nicht abschliessen. Kannst du sie genauer formulieren?",
    }


if __name__ == "__main__":
    response = handle_chat("Was ist ein ETF?", [])
    print(json.dumps(response, ensure_ascii=False, indent=2))
