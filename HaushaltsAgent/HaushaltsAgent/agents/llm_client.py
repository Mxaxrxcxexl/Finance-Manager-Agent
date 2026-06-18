"""Agent: llm_client

Modellagnostische Schnittstelle fuer alle KI-gestuetzten Funktionen des
Dashboards (Spar-Empfehlungen, Geldanlage-Bildungsbereich, Finanz-Chatbot).

Kapselt die Unterschiede zwischen den Anbietern hinter zwei Funktionen:

- complete_text(system_prompt, user_prompt, ...) -> str | None
    "Sende Prompt + Daten, erhalte Text zurueck" - fuer Empfehlungen und den
    Geldanlage-Bildungsbereich.
- chat(messages, system_prompt, tools=None, ...) -> dict
    "Sende Prompt + Tool-Definitionen, erhalte Tool-Aufruf oder Text zurueck"
    - fuer den Finanz-Chatbot mit Datenbankzugriff (Tool Use/Function
    Calling).

Anbieter werden ueber config/llm_config.json ("provider") bzw. die
Umgebungsvariable LLM_PROVIDER (.env, hat Vorrang) ausgewaehlt:
"anthropic", "openai", "gemini" (Google Gemini), "ollama" (lokales Modell
ueber die OpenAI-kompatible Ollama-API) oder "none" (= alle KI-Funktionen
deaktiviert, Dashboard funktioniert ohne Einschraenkung weiter - nur der
Reiter "Empfehlungen" zeigt dann einen Hinweis).

Neue Anbieter koennen ergaenzt werden, indem je eine Funktion
_complete_<anbieter>() und _chat_<anbieter>() nach dem Vorbild der
bestehenden Implementierungen hinzugefuegt und in _COMPLETE_PROVIDERS bzw.
_CHAT_PROVIDERS eingetragen werden - der Rest der App (server.py,
analyzer.py) muss dafuer nicht angepasst werden.

Kann sowohl als Modul als auch direkt zum Testen ausgefuehrt werden:
    python agents/llm_client.py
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

def _load_dotenv_simple(path: Path) -> None:
    """Liest eine .env-Datei (Zeilen der Form KEY=VALUE) und setzt die Werte
    in os.environ, sofern dort noch nicht gesetzt.

    Eigene, abhaengigkeitsfreie Implementierung als Fallback/Ergaenzung zu
    python-dotenv: so funktioniert das Laden der .env auch dann, wenn das
    Paket python-dotenv (noch) nicht in der virtuellen Umgebung installiert
    ist - z. B. weil .venv vor dem Hinzufuegen zu requirements.txt erstellt
    wurde."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


try:
    from dotenv import load_dotenv

    load_dotenv(common.ROOT / ".env")
except ImportError:  # pragma: no cover - dotenv ist optional
    pass

# Zusaetzlicher Fallback: ergaenzt Variablen, die load_dotenv aus irgendeinem
# Grund nicht gesetzt hat (Paket fehlt, anderer Arbeitsordner, etc.). Setzt
# nur Werte, die noch nicht in os.environ vorhanden sind, ueberschreibt also
# nichts.
_load_dotenv_simple(common.ROOT / ".env")


# ---------------------------------------------------------------------------
# Konfiguration
# ---------------------------------------------------------------------------

def get_config() -> dict:
    """Liefert die LLM-Konfiguration aus config/llm_config.json.

    Die Umgebungsvariable LLM_PROVIDER (gesetzt ueber .env) hat Vorrang vor
    dem "provider"-Eintrag in der Konfigurationsdatei, damit Nutzer den
    Anbieter wechseln koennen, ohne JSON-Dateien anzufassen."""
    config = common.load_llm_config()
    env_provider = os.environ.get("LLM_PROVIDER", "").strip()
    if env_provider:
        config = {**config, "provider": env_provider}
    return config


def is_available(config: dict | None = None) -> bool:
    """Prueft (ohne Netzwerk-Aufruf), ob ein LLM-Provider einsatzbereit ist:
    Paket installiert, "use_llm" aktiv und - sofern erforderlich - API-Key
    in der Umgebung vorhanden. Wird von /api/recommendations und /api/chat
    genutzt, um ohne Provider freundlich zu degradieren."""
    config = config or get_config()
    if not config.get("use_llm", False):
        return False

    provider = config.get("provider", "none")
    if provider == "anthropic":
        try:
            import anthropic  # noqa: F401
        except ImportError:
            return False
        return bool(os.environ.get(config.get("api_key_env", "ANTHROPIC_API_KEY"), ""))

    if provider == "openai":
        try:
            from openai import OpenAI  # noqa: F401
        except ImportError:
            return False
        return bool(os.environ.get(config.get("openai_api_key_env", "OPENAI_API_KEY"), ""))

    if provider == "gemini":
        try:
            import google.generativeai  # noqa: F401
        except ImportError:
            return False
        return bool(os.environ.get(config.get("gemini_api_key_env", "GEMINI_API_KEY"), ""))

    if provider == "ollama":
        try:
            from openai import OpenAI  # noqa: F401
        except ImportError:
            return False
        # Lokales Modell - kein API-Key noetig, Erreichbarkeit wird erst beim
        # tatsaechlichen Aufruf geprueft.
        return True

    return False


def unavailable_reason(config: dict | None = None) -> str:
    """Liefert einen kurzen, freundlichen Hinweistext, warum die KI-Funktionen
    aktuell nicht verfuegbar sind (fuer den Empfehlungen-Tab)."""
    config = config or get_config()
    provider = config.get("provider", "none")
    if provider == "none" or not config.get("use_llm", False):
        return (
            "KI-Funktionen aktuell nicht verfuegbar - bitte einen Anbieter in "
            "config/llm_config.json (\"provider\") bzw. ueber LLM_PROVIDER in "
            "der .env aktivieren."
        )
    if provider in ("anthropic", "openai", "gemini"):
        try:
            if provider == "anthropic":
                import anthropic  # noqa: F401
            elif provider == "gemini":
                import google.generativeai  # noqa: F401
            else:
                from openai import OpenAI  # noqa: F401
        except ImportError:
            return (
                f"KI-Funktionen aktuell nicht verfuegbar - das Paket fuer "
                f"Anbieter \"{provider}\" ist nicht installiert. "
                f"requirements.txt installieren (siehe start.bat)."
            )
        env_path = common.ROOT / ".env"
        if not env_path.exists():
            return (
                "KI-Funktionen aktuell nicht verfuegbar - es wurde keine .env-Datei "
                "gefunden. Bitte .env.example zu .env kopieren, API-Key eintragen "
                "und den Server neu starten."
            )
        return (
            "KI-Funktionen aktuell nicht verfuegbar - bitte API-Key in der "
            ".env hinterlegen und den Server neu starten."
        )
    if provider == "ollama":
        return (
            "KI-Funktionen aktuell nicht verfuegbar - das Paket \"openai\" "
            "wird auch fuer Ollama benoetigt (siehe requirements.txt)."
        )
    return "KI-Funktionen aktuell nicht verfuegbar - bitte API-Key in der .env hinterlegen."


# ---------------------------------------------------------------------------
# JSON-Hilfsfunktion fuer LLM-Antworten
# ---------------------------------------------------------------------------

_JSON_BLOCK_RE = re.compile(r"\{.*\}|\[.*\]", re.DOTALL)


def extract_json(text: str | None):
    """Extrahiert das erste JSON-Objekt/-Array aus einer (LLM-)Antwort, auch
    wenn diese zusaetzlichen Text oder Markdown-Codefences enthaelt."""
    if not text:
        return None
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


# ---------------------------------------------------------------------------
# Provider-Clients
# ---------------------------------------------------------------------------

def _anthropic_client(config: dict):
    import anthropic

    api_key = os.environ.get(config.get("api_key_env", "ANTHROPIC_API_KEY"), "")
    if not api_key:
        return None
    return anthropic.Anthropic(api_key=api_key)


def _openai_client(config: dict):
    from openai import OpenAI

    api_key = os.environ.get(config.get("openai_api_key_env", "OPENAI_API_KEY"), "")
    if not api_key:
        return None
    return OpenAI(api_key=api_key)


def _gemini_client(config: dict):
    import google.generativeai as genai

    api_key = os.environ.get(config.get("gemini_api_key_env", "GEMINI_API_KEY"), "")
    if not api_key:
        return None
    genai.configure(api_key=api_key)
    return genai


def _ollama_client(config: dict):
    from openai import OpenAI

    # Ollama stellt eine OpenAI-kompatible API bereit (siehe
    # https://github.com/ollama/ollama/blob/main/docs/openai.md). Ein API-Key
    # ist dafuer nicht erforderlich, der OpenAI-Client verlangt aber einen
    # nicht-leeren String.
    base_url = config.get("ollama_base_url", "http://localhost:11434/v1")
    return OpenAI(api_key="ollama", base_url=base_url)


# ---------------------------------------------------------------------------
# Text-Completion ("Prompt + Daten -> Text")
# ---------------------------------------------------------------------------

def _complete_anthropic(system_prompt: str, user_prompt: str, config: dict) -> str | None:
    client = _anthropic_client(config)
    if client is None:
        return None
    response = client.messages.create(
        model=config.get("model", "claude-haiku-4-5-20251001"),
        max_tokens=config.get("max_tokens", 1500),
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
        timeout=config.get("timeout_seconds", 60),
    )
    parts = [block.text for block in response.content if getattr(block, "type", None) == "text"]
    return "\n".join(parts) if parts else None


def _complete_openai(system_prompt: str, user_prompt: str, config: dict) -> str | None:
    client = _openai_client(config)
    if client is None:
        return None
    response = client.chat.completions.create(
        model=config.get("openai_model", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        timeout=config.get("timeout_seconds", 60),
    )
    return response.choices[0].message.content


def _complete_gemini(system_prompt: str, user_prompt: str, config: dict) -> str | None:
    genai = _gemini_client(config)
    if genai is None:
        return None
    model = genai.GenerativeModel(
        config.get("gemini_model", "gemini-1.5-flash"),
        system_instruction=system_prompt,
    )
    response = model.generate_content(
        user_prompt,
        request_options={"timeout": config.get("timeout_seconds", 60)},
    )
    return response.text


def _complete_ollama(system_prompt: str, user_prompt: str, config: dict) -> str | None:
    client = _ollama_client(config)
    response = client.chat.completions.create(
        model=config.get("ollama_model", "llama3.1"),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        timeout=config.get("timeout_seconds", 60),
    )
    return response.choices[0].message.content


# Registry: Anbieter-Name (aus llm_config.json "provider"/LLM_PROVIDER) ->
# Aufruf-Funktion fuer einfache Text-Completions.
_COMPLETE_PROVIDERS = {
    "anthropic": _complete_anthropic,
    "openai": _complete_openai,
    "gemini": _complete_gemini,
    "ollama": _complete_ollama,
}


def complete_text(system_prompt: str, user_prompt: str, config: dict | None = None) -> str | None:
    """Sendet einen Prompt an den konfigurierten Provider und liefert die
    Textantwort zurueck (oder None, falls kein Provider konfiguriert ist
    oder der Aufruf trotz Wiederholungen fehlschlaegt)."""
    config = config or get_config()
    provider = config.get("provider", "none")
    call_fn = _COMPLETE_PROVIDERS.get(provider)
    if call_fn is None:
        return None

    last_error = None
    for _attempt in range(max(1, config.get("max_retries", 1))):
        try:
            result = call_fn(system_prompt, user_prompt, config)
            if result:
                return result
        except Exception as exc:  # noqa: BLE001 - robust gegen API-Fehler
            last_error = exc

    if last_error:
        print(f"[llm_client] complete_text ({provider}) fehlgeschlagen: {last_error}")
    return None


# ---------------------------------------------------------------------------
# Chat mit Tool Use / Function Calling ("Prompt + Tools -> Text oder
# Tool-Aufruf")
# ---------------------------------------------------------------------------
#
# Normalisiertes Nachrichtenformat (providerunabhaengig):
#   {"role": "user", "content": "..."}
#   {"role": "assistant", "content": "..." | None,
#    "tool_calls": [{"id": "...", "name": "...", "input": {...}}]}
#   {"role": "tool", "tool_call_id": "...", "name": "...", "content": "..."}
#
# Normalisierte Tool-Definition:
#   {"name": "...", "description": "...", "parameters": <JSON-Schema>}
#
# Rueckgabe von chat(): {"content": str|None, "tool_calls": [...], "error": str?}


def _chat_anthropic(messages: list[dict], system_prompt: str, tools: list[dict] | None, config: dict, max_tokens: int) -> dict:
    client = _anthropic_client(config)
    if client is None:
        return {"content": None, "tool_calls": [], "error": "Anthropic-Client nicht verfuegbar (API-Key fehlt?)."}

    anthropic_messages = []
    for m in messages:
        role = m["role"]
        if role == "tool":
            anthropic_messages.append({
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": m["tool_call_id"],
                    "content": m.get("content") or "",
                }],
            })
        elif role == "assistant" and m.get("tool_calls"):
            content = []
            if m.get("content"):
                content.append({"type": "text", "text": m["content"]})
            for tc in m["tool_calls"]:
                content.append({
                    "type": "tool_use",
                    "id": tc["id"],
                    "name": tc["name"],
                    "input": tc.get("input", {}),
                })
            anthropic_messages.append({"role": "assistant", "content": content})
        else:
            anthropic_messages.append({"role": role, "content": m.get("content") or ""})

    kwargs: dict = dict(
        model=config.get("model", "claude-haiku-4-5-20251001"),
        max_tokens=max_tokens,
        system=system_prompt,
        messages=anthropic_messages,
        timeout=config.get("timeout_seconds", 60),
    )
    if tools:
        kwargs["tools"] = [
            {
                "name": t["name"],
                "description": t.get("description", ""),
                "input_schema": t.get("parameters", {"type": "object", "properties": {}}),
            }
            for t in tools
        ]

    response = client.messages.create(**kwargs)

    text_parts = []
    tool_calls = []
    for block in response.content:
        btype = getattr(block, "type", None)
        if btype == "text":
            text_parts.append(block.text)
        elif btype == "tool_use":
            tool_calls.append({"id": block.id, "name": block.name, "input": block.input or {}})

    return {"content": "\n".join(text_parts) if text_parts else None, "tool_calls": tool_calls}


def _chat_openai_compatible(client, model: str, messages: list[dict], system_prompt: str, tools: list[dict] | None, config: dict, max_tokens: int) -> dict:
    openai_messages: list[dict] = [{"role": "system", "content": system_prompt}]
    for m in messages:
        role = m["role"]
        if role == "tool":
            openai_messages.append({
                "role": "tool",
                "tool_call_id": m["tool_call_id"],
                "content": m.get("content") or "",
            })
        elif role == "assistant" and m.get("tool_calls"):
            openai_messages.append({
                "role": "assistant",
                "content": m.get("content"),
                "tool_calls": [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": json.dumps(tc.get("input", {}), ensure_ascii=False),
                        },
                    }
                    for tc in m["tool_calls"]
                ],
            })
        else:
            openai_messages.append({"role": role, "content": m.get("content") or ""})

    kwargs: dict = dict(
        model=model,
        messages=openai_messages,
        timeout=config.get("timeout_seconds", 60),
    )
    if tools:
        kwargs["tools"] = [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "parameters": t.get("parameters", {"type": "object", "properties": {}}),
                },
            }
            for t in tools
        ]

    response = client.chat.completions.create(**kwargs)
    choice = response.choices[0].message

    tool_calls = []
    for tc in (choice.tool_calls or []):
        try:
            args = json.loads(tc.function.arguments or "{}")
        except json.JSONDecodeError:
            args = {}
        tool_calls.append({"id": tc.id, "name": tc.function.name, "input": args})

    return {"content": choice.content, "tool_calls": tool_calls}


def _chat_openai(messages: list[dict], system_prompt: str, tools: list[dict] | None, config: dict, max_tokens: int) -> dict:
    client = _openai_client(config)
    if client is None:
        return {"content": None, "tool_calls": [], "error": "OpenAI-Client nicht verfuegbar (API-Key fehlt?)."}
    model = config.get("openai_model", "gpt-4o-mini")
    return _chat_openai_compatible(client, model, messages, system_prompt, tools, config, max_tokens)


def _chat_ollama(messages: list[dict], system_prompt: str, tools: list[dict] | None, config: dict, max_tokens: int) -> dict:
    client = _ollama_client(config)
    model = config.get("ollama_model", "llama3.1")
    return _chat_openai_compatible(client, model, messages, system_prompt, tools, config, max_tokens)


# JSON-Schema-Typnamen (klein, von Anthropic/OpenAI verwendet) -> von der
# Gemini-API erwartete Typnamen (gross, OpenAPI-Stil).
_JSON_TO_GEMINI_TYPE = {
    "object": "OBJECT",
    "string": "STRING",
    "number": "NUMBER",
    "integer": "INTEGER",
    "boolean": "BOOLEAN",
    "array": "ARRAY",
}


def _to_gemini_schema(schema: dict) -> dict:
    """Wandelt ein JSON-Schema (wie von den Tool-Definitionen verwendet) in
    das von der Gemini-API erwartete Format um: Typnamen in Grossbuchstaben,
    rekursiv fuer "properties" und "items"."""
    if not isinstance(schema, dict):
        return schema
    result: dict = {}
    for key, value in schema.items():
        if key == "type" and isinstance(value, str):
            result[key] = _JSON_TO_GEMINI_TYPE.get(value.lower(), value.upper())
        elif key == "properties" and isinstance(value, dict):
            result[key] = {k: _to_gemini_schema(v) for k, v in value.items()}
        elif key == "items" and isinstance(value, dict):
            result[key] = _to_gemini_schema(value)
        elif key == "additionalProperties":
            continue  # von Gemini nicht unterstuetzt
        else:
            result[key] = value
    return result


def _chat_gemini(messages: list[dict], system_prompt: str, tools: list[dict] | None, config: dict, max_tokens: int) -> dict:
    genai = _gemini_client(config)
    if genai is None:
        return {"content": None, "tool_calls": [], "error": "Gemini-Client nicht verfuegbar (API-Key fehlt?)."}

    gemini_messages = []
    for m in messages:
        role = m["role"]
        if role == "tool":
            gemini_messages.append({
                "role": "function",
                "parts": [{
                    "function_response": {
                        "name": m.get("name", ""),
                        "response": {"content": m.get("content") or ""},
                    },
                }],
            })
        elif role == "assistant" and m.get("tool_calls"):
            parts = []
            if m.get("content"):
                parts.append({"text": m["content"]})
            for tc in m["tool_calls"]:
                parts.append({"function_call": {"name": tc["name"], "args": tc.get("input", {})}})
            gemini_messages.append({"role": "model", "parts": parts})
        else:
            gemini_role = "model" if role == "assistant" else "user"
            gemini_messages.append({"role": gemini_role, "parts": [{"text": m.get("content") or ""}]})

    model_kwargs: dict = dict(
        model_name=config.get("gemini_model", "gemini-1.5-flash"),
        system_instruction=system_prompt,
    )
    if tools:
        model_kwargs["tools"] = [{
            "function_declarations": [
                {
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "parameters": _to_gemini_schema(t.get("parameters", {"type": "object", "properties": {}})),
                }
                for t in tools
            ],
        }]

    model = genai.GenerativeModel(**model_kwargs)
    response = model.generate_content(
        gemini_messages,
        generation_config={"max_output_tokens": max_tokens},
        request_options={"timeout": config.get("timeout_seconds", 60)},
    )

    text_parts = []
    tool_calls = []
    for candidate in (response.candidates or []):
        for part in candidate.content.parts:
            if getattr(part, "text", ""):
                text_parts.append(part.text)
            fc = getattr(part, "function_call", None)
            if fc and getattr(fc, "name", ""):
                tool_calls.append({
                    "id": f"{fc.name}_{len(tool_calls)}",
                    "name": fc.name,
                    "input": dict(fc.args) if fc.args else {},
                })

    return {"content": "\n".join(text_parts) if text_parts else None, "tool_calls": tool_calls}


# Registry: Anbieter-Name -> Aufruf-Funktion fuer Chat mit Tool Use. Neue
# Anbieter koennen hier ergaenzt werden, um die App modellagnostisch zu
# erweitern (siehe Modul-Docstring).
_CHAT_PROVIDERS = {
    "anthropic": _chat_anthropic,
    "openai": _chat_openai,
    "gemini": _chat_gemini,
    "ollama": _chat_ollama,
}


def chat(messages: list[dict], system_prompt: str, tools: list[dict] | None = None, config: dict | None = None, max_tokens: int = 1024) -> dict:
    """Fuehrt eine Chat-Runde mit dem konfigurierten Provider aus.

    Gibt {"content": str|None, "tool_calls": [...]} zurueck. "content" ist
    der Antworttext (kann zusammen mit Tool-Aufrufen auftreten), "tool_calls"
    ist eine Liste von {"id", "name", "input"} - leer, wenn das Modell keine
    Tools aufruft. Bei Fehlern oder fehlendem Provider wird zusaetzlich
    "error" gesetzt und "content"/"tool_calls" sind leer."""
    config = config or get_config()
    provider = config.get("provider", "none")
    call_fn = _CHAT_PROVIDERS.get(provider)
    if call_fn is None:
        return {"content": None, "tool_calls": [], "error": "Kein LLM-Provider konfiguriert."}

    try:
        return call_fn(messages, system_prompt, tools, config, max_tokens)
    except Exception as exc:  # noqa: BLE001 - robust gegen API-Fehler
        print(f"[llm_client] chat ({provider}) fehlgeschlagen: {exc}")
        return {"content": None, "tool_calls": [], "error": str(exc)}


if __name__ == "__main__":
    cfg = get_config()
    print("Provider:", cfg.get("provider"))
    print("Verfuegbar:", is_available(cfg))
    if not is_available(cfg):
        print("Hinweis:", unavailable_reason(cfg))
    else:
        print(complete_text("Antworte mit einem Wort.", "Sag 'Hallo'.", cfg))
