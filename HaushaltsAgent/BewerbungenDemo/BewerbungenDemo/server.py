#!/usr/bin/env python3
"""Local dashboard service for the application pipeline."""

from __future__ import annotations

import json
import mimetypes
import subprocess
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8765


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path: Path, value) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "Bewerbungspipeline/1.0"

    def log_message(self, fmt, *args):
        sys.stdout.write(f"[dashboard] {fmt % args}\n")

    def send_json(self, value, status=HTTPStatus.OK):
        payload = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def read_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(length).decode("utf-8") or "{}")

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/state":
            self.send_json({
                "checklist": (ROOT / "Stellencheckliste.md").read_text(encoding="utf-8"),
                "jobs": read_json(ROOT / "data" / "jobs.json", []),
                "decisions": read_json(ROOT / "data" / "decisions.json", {}),
                "search_meta": read_json(ROOT / "data" / "search_meta.json", {}),
            })
            return

        path = unquote(parsed.path)
        if path in ("/", "/dashboard"):
            path = "/dashboard.html"
        candidate = (ROOT / path.lstrip("/")).resolve()
        if ROOT not in candidate.parents or not candidate.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        payload = candidate.read_bytes()
        content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript", "application/json"):
            content_type += "; charset=utf-8"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        try:
            body = self.read_body()
            if self.path == "/api/checklist":
                markdown = body.get("markdown")
                if not isinstance(markdown, str) or not markdown.strip():
                    self.send_json({"error": "Checkliste ist leer."}, HTTPStatus.BAD_REQUEST)
                    return
                (ROOT / "Stellencheckliste.md").write_text(markdown.rstrip() + "\n", encoding="utf-8")
                self.send_json({"ok": True, "path": "Stellencheckliste.md"})
                return

            if self.path == "/api/decision":
                job_id = body.get("job_id")
                status = body.get("status")
                if not job_id or status not in ("open", "shortlist", "rejected"):
                    self.send_json({"error": "Ungültige Entscheidung."}, HTTPStatus.BAD_REQUEST)
                    return
                decisions_path = ROOT / "data" / "decisions.json"
                decisions = read_json(decisions_path, {})
                decisions[job_id] = status
                write_json(decisions_path, decisions)
                self.send_json({"ok": True, "job_id": job_id, "status": status})
                return

            if self.path == "/api/search":
                result = subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "refresh_jobs.py")],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    timeout=150,
                    check=False,
                )
                if result.returncode:
                    self.send_json({
                        "error": "Der Suchlauf ist fehlgeschlagen.",
                        "details": result.stderr[-2000:],
                    }, HTTPStatus.INTERNAL_SERVER_ERROR)
                    return
                self.send_json({"ok": True, "result": json.loads(result.stdout.strip() or "{}")})
                return

            self.send_error(HTTPStatus.NOT_FOUND)
        except subprocess.TimeoutExpired:
            self.send_json({"error": "Der Suchlauf hat zu lange gedauert."}, HTTPStatus.GATEWAY_TIMEOUT)
        except Exception as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)


if __name__ == "__main__":
    print(f"Dashboard: http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
