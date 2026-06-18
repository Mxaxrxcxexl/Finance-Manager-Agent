"""Finance Manager - lokaler HTTP-Server.

Stellt das Dashboard (statische Dateien aus web/) sowie eine kleine JSON-API
unter /api/... bereit. Startet ohne externe Abhaengigkeiten (nur
Python-Standardbibliothek fuer den Server selbst; agents/categorizer.py nutzt
optional die Pakete aus requirements.txt fuer die LLM-Anbindung).

Start:
    python server.py [--port 8765]

Danach im Browser oeffnen: http://127.0.0.1:8765/
"""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"

sys.path.insert(0, str(ROOT))
from agents import common, analyzer, abo_detector, categorizer, llm_client  # noqa: E402
from agents import chatbot  # noqa: E402


CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
}


def _json_default(obj):
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


class Handler(BaseHTTPRequestHandler):
    server_version = "FinanceManager/1.0"

    # -- Hilfsfunktionen ----------------------------------------------------

    def _send_json(self, payload, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=_json_default).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, message: str, status: int = 400) -> None:
        self._send_json({"error": message}, status=status)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        if not raw:
            return {}
        return json.loads(raw.decode("utf-8"))

    def _serve_static(self, path: str) -> None:
        if path == "/":
            path = "/dashboard.html"
        rel_path = path.lstrip("/")
        file_path = (WEB_DIR / rel_path).resolve()

        if WEB_DIR not in file_path.parents and file_path != WEB_DIR:
            self._send_error_json("Not found", 404)
            return
        if not file_path.is_file():
            self._send_error_json("Not found", 404)
            return

        content_type = CONTENT_TYPES.get(file_path.suffix.lower(), "application/octet-stream")
        body = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # noqa: A003 - leiseres Logging
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # -- Routing --------------------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        try:
            if path == "/api/meta":
                self._send_json(analyzer.compute_meta())
            elif path == "/api/accounts":
                self._send_json({"accounts": analyzer.list_accounts()})
            elif path == "/api/overview":
                month = (query.get("month") or [None])[0]
                account = (query.get("account") or [None])[0]
                self._send_json(analyzer.compute_overview(month, account))
            elif path == "/api/history":
                account = (query.get("account") or [None])[0]
                self._send_json(analyzer.compute_history(account))
            elif path == "/api/calendar":
                year = (query.get("year") or [None])[0]
                account = (query.get("account") or [None])[0]
                self._send_json(analyzer.compute_calendar(year, account))
            elif path == "/api/myfinances":
                self._send_json(common.load_myfinances())
            elif path == "/api/categories":
                self._send_json({"categories": common.load_categories()})
            elif path == "/api/balance":
                account = (query.get("account") or [""])[0].strip()
                balances = common.load_account_balances()
                if account:
                    self._send_json(balances.get(account, {}))
                else:
                    self._send_json(balances)
            elif path == "/api/budget":
                self._send_json(common.load_budget_config())
            elif path == "/api/user-budgets":
                self._send_json(common.load_user_budgets())
            elif path == "/api/abos":
                self._send_json(self._list_abos(query))
            elif path == "/api/transactions":
                self._send_json(self._list_transactions(query))
            elif path == "/api/recommendations":
                self._send_json(self._get_recommendations())
            else:
                self._serve_static(path)
        except Exception as exc:  # noqa: BLE001
            self._send_error_json(str(exc), 500)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            if path == "/api/refresh":
                meta = analyzer.run_full_pipeline()
                self._send_json(meta)
            elif path == "/api/abos/flag":
                body = self._read_json_body()
                payee = body.get("payee_normalized")
                if not payee:
                    self._send_error_json("payee_normalized fehlt", 400)
                    return
                abo_detector.set_abo_flag(
                    payee,
                    kuendigen=body.get("kuendigen"),
                    note=body.get("note"),
                )
                self._send_json({"ok": True})
            elif path == "/api/abos/manual":
                body = self._read_json_body()
                self._send_json(self._add_manual_abo(body))
            elif path == "/api/abos/manual/update":
                body = self._read_json_body()
                self._send_json(self._update_manual_abo(body))
            elif path == "/api/abos/manual/delete":
                body = self._read_json_body()
                self._send_json(self._delete_manual_abo(body))
            elif path == "/api/transactions/category":
                body = self._read_json_body()
                self._send_json(self._update_transaction_category(body))
            elif path == "/api/balance":
                body = self._read_json_body()
                self._send_json(self._set_account_balance(body))
            elif path == "/api/myfinances":
                body = self._read_json_body()
                common.save_myfinances(body)
                self._send_json({"ok": True})
            elif path == "/api/user-budgets":
                body = self._read_json_body()
                category = (body.get("category") or "").strip()
                if not category:
                    self._send_error_json("category ist erforderlich", 400)
                    return
                common.save_user_budget(category, body.get("amount", 0))
                self._send_json({"ok": True})
            elif path == "/api/chat":
                body = self._read_json_body()
                self._send_json(self._chat(body))
            else:
                self._send_error_json("Not found", 404)
        except Exception as exc:  # noqa: BLE001
            self._send_error_json(str(exc), 500)

    # -- Endpunkt-Implementierungen -------------------------------------------

    def _list_abos(self, query: dict) -> dict:
        data = common.read_json(common.ABOS_PATH, {"abos": [], "total_monthly_cost": 0})
        account = (query.get("account") or [""])[0].strip()
        detected = data.get("abos", [])
        if account:
            detected = [a for a in detected if account in (a.get("accounts") or [])]

        # Manuell angelegte Eintraege sind nicht an ein Konto gebunden und
        # werden daher unabhaengig vom Konto-Filter immer angezeigt.
        manual = common.load_manual_abos()

        total_monthly = sum(abs(a.get("amount", 0)) for a in detected)
        total_monthly += sum(
            abs(common.monthly_equivalent(a.get("amount", 0), a.get("rhythm", "monthly")))
            for a in manual
        )

        return {
            "abos": detected + manual,
            "total_monthly_cost": round(total_monthly, 2),
        }

    def _add_manual_abo(self, body: dict) -> dict:
        display_name = (body.get("display_name") or "").strip()
        if not display_name:
            return {"error": "display_name ist erforderlich"}

        category = body.get("category") or common.DEFAULT_CATEGORY
        valid_categories = set(common.load_category_names())
        if category not in valid_categories:
            return {"error": f"Unbekannte Kategorie: {category}"}

        rhythm = body.get("rhythm") or "monthly"
        if rhythm not in common.RHYTHM_TO_MONTHLY_FACTOR:
            return {"error": f"Unbekannter Rhythmus: {rhythm}"}

        try:
            amount = float(body.get("amount", 0))
        except (TypeError, ValueError):
            return {"error": "amount muss eine Zahl sein"}
        # Abos/Vertraege werden intern als negativer Betrag (Ausgabe)
        # gespeichert, analog zu den automatisch erkannten Abos.
        amount = -abs(amount)

        entry = common.add_manual_abo({
            "display_name": display_name,
            "category": category,
            "rhythm": rhythm,
            "amount": amount,
            "note": (body.get("note") or "").strip(),
            "kuendigen": bool(body.get("kuendigen", False)),
        })
        return {"ok": True, "abo": entry}

    def _update_manual_abo(self, body: dict) -> dict:
        abo_id = body.get("id")
        if not abo_id:
            return {"error": "id ist erforderlich"}

        fields: dict = {}
        if "kuendigen" in body:
            fields["kuendigen"] = bool(body.get("kuendigen"))
        if "note" in body:
            fields["note"] = (body.get("note") or "").strip()

        updated = common.update_manual_abo(abo_id, **fields)
        if updated is None:
            return {"error": "Eintrag nicht gefunden"}
        return {"ok": True, "abo": updated}

    def _delete_manual_abo(self, body: dict) -> dict:
        abo_id = body.get("id")
        if not abo_id:
            return {"error": "id ist erforderlich"}
        if not common.delete_manual_abo(abo_id):
            return {"error": "Eintrag nicht gefunden"}
        return {"ok": True}

    def _list_transactions(self, query: dict) -> dict:
        search = (query.get("search") or [""])[0].strip().lower()
        category = (query.get("category") or [""])[0].strip()
        month = (query.get("month") or [""])[0].strip()
        account = (query.get("account") or [""])[0].strip()
        try:
            limit = int((query.get("limit") or ["50"])[0])
        except ValueError:
            limit = 50
        try:
            offset = int((query.get("offset") or ["0"])[0])
        except ValueError:
            offset = 0
        limit = max(1, min(limit, 1000))
        offset = max(0, offset)

        where = []
        params: list = []
        if category:
            where.append("category = ?")
            params.append(category)
        if month:
            where.append("substr(booking_date, 1, 7) = ?")
            params.append(month)
        if account:
            where.append("account = ?")
            params.append(account)
        if search:
            where.append("(lower(payee) LIKE ? OR lower(purpose) LIKE ? OR lower(booking_text) LIKE ?)")
            like = f"%{search}%"
            params.extend([like, like, like])

        where_sql = f"WHERE {' AND '.join(where)}" if where else ""

        conn = common.get_db()
        total = conn.execute(f"SELECT COUNT(*) AS c FROM transactions {where_sql}", params).fetchone()["c"]
        rows = conn.execute(
            f"""
            SELECT id, booking_date, payee, payee_normalized, purpose, booking_text,
                   amount, category, category_source
            FROM transactions
            {where_sql}
            ORDER BY booking_date DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (*params, limit, offset),
        ).fetchall()
        conn.close()

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "transactions": [dict(r) for r in rows],
        }

    def _set_account_balance(self, body: dict) -> dict:
        account = (body.get("account") or "").strip()
        if not account:
            return {"error": "account ist erforderlich"}

        try:
            balance = float(body.get("balance"))
        except (TypeError, ValueError):
            return {"error": "balance muss eine Zahl sein"}

        as_of_date = (body.get("as_of_date") or "").strip()
        if not as_of_date:
            return {"error": "as_of_date ist erforderlich"}

        common.save_account_balance(account, balance, as_of_date)
        return {"ok": True}

    def _update_transaction_category(self, body: dict) -> dict:
        tx_id = body.get("id")
        category = body.get("category")
        learn = bool(body.get("learn", True))
        if not tx_id or not category:
            return {"error": "id und category sind erforderlich"}

        valid_categories = set(common.load_category_names())
        if category not in valid_categories:
            return {"error": f"Unbekannte Kategorie: {category}"}

        conn = common.get_db()
        row = conn.execute("SELECT payee_normalized FROM transactions WHERE id = ?", (tx_id,)).fetchone()
        if not row:
            conn.close()
            return {"error": "Buchung nicht gefunden"}
        payee_normalized = row["payee_normalized"]

        conn.execute(
            "UPDATE transactions SET category = ?, category_source = 'manual' WHERE id = ?",
            (category, tx_id),
        )
        conn.commit()
        conn.close()

        updated_existing = 0
        if learn and payee_normalized:
            updated_existing = categorizer.learn_correction(payee_normalized, category, apply_to_existing=True)
            # Die manuell bearbeitete Buchung bleibt als "manual" markiert,
            # auch wenn learn_correction() andere Buchungen auf "learned" setzt.
            conn = common.get_db()
            conn.execute("UPDATE transactions SET category_source = 'manual' WHERE id = ?", (tx_id,))
            conn.commit()
            conn.close()

        return {"ok": True, "updated_existing": updated_existing}

    def _get_recommendations(self) -> dict:
        """Erstellt KI-gestuetzte Spar-Empfehlungen sowie eine allgemeine
        Geldanlage-Einordnung auf Basis der aktuellen Finanzdaten.

        Wenn kein LLM-Provider konfiguriert/erreichbar ist, wird
        "available": False mit einem freundlichen Hinweistext
        zurueckgegeben - das uebrige Dashboard funktioniert in diesem Fall
        unveraendert weiter, nur der Empfehlungen-Tab zeigt den Hinweis."""
        config = llm_client.get_config()
        if not llm_client.is_available(config):
            return {
                "available": False,
                "reason": llm_client.unavailable_reason(config),
                "recommendations": [],
                "investment_note": None,
                "monthly_savings": common.load_myfinances().get("savings", 0),
            }

        context = analyzer.compute_recommendation_context()

        system_prompt = (
            "Du bist ein hilfreicher Finanzassistent fuer eine private "
            "Haushaltskasse (Finance Manager). Du bekommst eine "
            "JSON-Zusammenfassung der aktuellen Finanzdaten eines Haushalts "
            "(Kategorie-Ausgaben vs. Budgets, Verlauf der letzten Monate je "
            "Kategorie, Abos, monatliche Sparquote).\n\n"
            "Antworte AUSSCHLIESSLICH mit einem JSON-Objekt (kein Markdown, "
            "keine Erklaerungen ausserhalb des JSON) in genau diesem "
            "Format:\n"
            "{\n"
            '  "recommendations": [\n'
            '    {"icon": "<ein passendes Emoji>", "title": "<kurzer Titel, '
            'max. 6 Woerter>", "text": "<1-2 freundliche Saetze>"}\n'
            "  ],\n"
            '  "investment_note": "<1-2 Saetze>"\n'
            "}\n\n"
            "Erstelle maximal 5 Empfehlungen, nur wenn sie durch die Daten "
            "begruendet sind:\n"
            "- Budget-Ueberschreitungen: Kategorien aus budget_history, "
            "deren Budget in mindestens 2 der letzten Monate ueberschritten "
            "wurde - nenne die ungefaehre durchschnittliche Ueberschreitung "
            "in Prozent.\n"
            "- Abo-Analyse: teure Abos, mehrere Abos in derselben Kategorie "
            "(z.B. mehrere Streaming-Dienste) oder als 'kuendigen' "
            "markierte Abos - schlage vor, diese zu pruefen/zu kuendigen.\n"
            "- Trends: Kategorien aus category_trends mit deutlichem "
            "Anstieg gegenueber den Vormonaten.\n"
            "- Faustregel-Einordnung: grobe Einordnung von "
            "current_categories anhand allgemeiner Richtwerte (z.B. Wohnen "
            "typischerweise nicht mehr als 35-40% des Einkommens), sofern "
            "current_income > 0.\n\n"
            "Wenn nichts auffaellig ist, gib eine kurze positive "
            "Rueckmeldung als einzige Empfehlung zurueck (z.B. 'Du liegst "
            "aktuell in allen Kategorien im Rahmen deines Budgets - weiter "
            "so!').\n\n"
            "Fuer 'investment_note': Ordne 'monthly_savings' grob ein (z.B. "
            "'Bei einer monatlichen Sparrate von X EUR koennten breit "
            "gestreute ETF-Sparplaene ein gaengiger Baustein sein'). Nenne "
            "KEINE konkreten Produkte, ISINs oder Fondsnamen und gib KEINE "
            "individuelle Anlageberatung. Ist monthly_savings <= 0, weise "
            "freundlich darauf hin, dass aktuell wenig Spielraum zum Sparen "
            "besteht, ohne das zu kritisieren.\n\n"
            "Antworte ausschliesslich auf Deutsch."
        )
        user_prompt = json.dumps(context, ensure_ascii=False, indent=2)

        raw = llm_client.complete_text(system_prompt, user_prompt, config)
        parsed = llm_client.extract_json(raw) if raw else None

        recommendations = []
        investment_note = None
        if isinstance(parsed, dict):
            for item in parsed.get("recommendations", []) or []:
                if isinstance(item, dict) and item.get("text"):
                    recommendations.append({
                        "icon": item.get("icon") or "💡",
                        "title": item.get("title") or "",
                        "text": item.get("text") or "",
                    })
            note = parsed.get("investment_note")
            if isinstance(note, str) and note.strip():
                investment_note = note.strip()

        if not recommendations and not investment_note:
            return {
                "available": False,
                "reason": "Die KI-Antwort konnte nicht ausgewertet werden. Bitte spaeter erneut versuchen.",
                "recommendations": [],
                "investment_note": None,
                "monthly_savings": context["monthly_savings"],
            }

        return {
            "available": True,
            "reason": None,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "recommendations": recommendations,
            "investment_note": investment_note,
            "monthly_savings": context["monthly_savings"],
        }

    def _chat(self, body: dict) -> dict:
        message = (body.get("message") or "").strip()
        history = body.get("history") or []
        if not message:
            return {"error": "message ist erforderlich"}
        if not isinstance(history, list):
            history = []
        return chatbot.handle_chat(message, history)


def main() -> None:
    parser = argparse.ArgumentParser(description="Finance Manager Server")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="Browser nicht automatisch oeffnen")
    args = parser.parse_args()

    common.ensure_dirs()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Finance Manager laeuft auf {url}")
    print("Zum Beenden: Strg+C")

    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
