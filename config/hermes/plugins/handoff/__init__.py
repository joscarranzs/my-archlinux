"""Session handoff: a rolling summary that survives ``/new``.

What it does, in order:

1. every ``HANDOFF_EVERY_TURNS`` turns (default 5) it asks the session's own model, through the
   ``post_llm_call`` lease, to rewrite ``<HERMES_HOME>/handoff.md``: goal, decisions, files, open
   threads, next step;
2. on session end it rewrites the same file deterministically from the transcript (no model
   call), so the note is never more than one turn stale;
3. that file is registered as a system prompt section, so every NEW session starts with it;
4. ``/rotate`` seeds a new session with the note as its first message and ends the old one;
5. ``hermes rotate`` does the same outside a session, deletes the old one and re-execs into the
   new chat.

It never touches the running session's transcript, model or prompt.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, Optional

from . import cli as _cli
from . import store

logger = logging.getLogger(__name__)

SECTION_ID = "handoff"
NOTE_NAME = "handoff.md"
STATE_NAME = "handoff-state.json"
MAX_NOTE_CHARS = 4000
EVERY_N_TURNS = max(1, int(os.environ.get("HANDOFF_EVERY_TURNS", "5") or 5))
SUMMARY_TIMEOUT = float(os.environ.get("HANDOFF_SUMMARY_TIMEOUT", "20"))
PENDING_TTL_SECONDS = float(os.environ.get("HANDOFF_PENDING_TTL_MINUTES", "30")) * 60

_PROMPT = """Rewrite the handoff note for this conversation. Return markdown only, no preamble,
under 3000 characters, with these sections and nothing else:

## Goal
## Decisions
## Files
## Open
## Next

Be specific: file paths, commands, versions, names. Drop anything the next session does not
need in order to continue the work. If something is verified, say how; if something is pending,
say what blocks it."""


# --- files -----------------------------------------------------------------------------------

def _home() -> Path:
    from hermes_constants import get_hermes_home

    return Path(get_hermes_home())


def note_path() -> Path:
    return _home() / NOTE_NAME


def state_path() -> Path:
    return _home() / STATE_NAME


def read_note() -> str:
    try:
        return note_path().read_text(encoding="utf-8")[:MAX_NOTE_CHARS]
    except OSError:
        return ""


def _strip_comments(text: str) -> str:
    """Drop leading HTML comments so provenance headers never stack."""
    return re.sub(r"^(?:\s*<!--.*?-->\s*)+", "", text or "", flags=re.S).strip()


def write_note(text: str) -> None:
    text = _strip_comments(text)
    if not text:
        return
    stamp = time.strftime("%Y-%m-%d %H:%M")
    body = f"<!-- session handoff, {stamp} -->\n\n{text[:MAX_NOTE_CHARS]}\n"
    tmp = note_path().with_suffix(".md.tmp")
    tmp.write_text(body, encoding="utf-8")
    tmp.replace(note_path())


def _state() -> dict[str, Any]:
    try:
        return json.loads(state_path().read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_state(**fields: Any) -> None:
    state = _state()
    state.update(fields)
    state["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    tmp = state_path().with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp.replace(state_path())


# --- summarising -----------------------------------------------------------------------------

def _text_of(value: Any) -> str:
    if isinstance(value, str):
        return value
    if value is None:
        return ""
    try:
        return json.dumps(value, ensure_ascii=False)
    except Exception:
        return str(value)


def fallback_summary(session_id: str) -> str:
    """A deterministic note from the transcript: no model call, no cost."""
    rows = store.transcript_tail(session_id, limit=80)
    if not rows:
        return ""
    asked: list[str] = []
    files: list[str] = []
    tools = 0
    last_reply = ""
    for row in rows:
        role = str(row.get("role") or "")
        text = _text_of(row.get("content")).strip()
        if role == "user" and text:
            line = text.splitlines()[0][:160]
            if line and (not asked or asked[-1] != line):
                asked.append(line)
        elif role == "assistant" and text:
            last_reply = text[-600:]
        calls = row.get("tool_calls")
        for call in calls if isinstance(calls, list) else []:
            tools += 1
            try:
                args = json.loads((call.get("function") or {}).get("arguments") or "{}")
            except Exception:
                continue
            path = args.get("path") or args.get("file_path")
            if isinstance(path, str) and path not in files:
                files.append(path)

    parts = []
    if asked:
        parts += ["## Goal", *[f"- {item}" for item in asked[-6:]], ""]
    if files:
        parts += ["## Files", *[f"- `{item}`" for item in files[-12:]], ""]
    if last_reply:
        parts += ["## Next", "- Last thing said in the session:", "", "```text",
                  last_reply.strip()[:600], "```", ""]
    parts += ["## Open", f"- {tools} tool call(s) this tail; verify the state before continuing.", ""]
    note = "\n".join(parts)
    return note[:MAX_NOTE_CHARS]


def _summarize(ctx, session_id: str, token: Optional[str]) -> str:
    """Model summary when the lease allows it, deterministic transcript note otherwise."""
    text = ""
    if token:
        try:
            text = ctx.side_question(token, _PROMPT, timeout=SUMMARY_TIMEOUT) or ""
        except Exception as exc:  # a failed courtesy call must not break the turn
            logger.debug("handoff: side_question failed: %s", exc)
    if not text.strip():
        text = fallback_summary(session_id)
    if text.strip():
        write_note(text)
    return text


# --- /rotate ---------------------------------------------------------------------------------

def rotate(ctx, raw_args: str = "", session_id: str = "", token: Optional[str] = None) -> str:
    state = _state()
    pending = _pending_session(state)
    if pending:
        return (f"Ya hay una sesión preparada sin usar: {pending}\n"
                f"Entra con: /resume {pending}\n"
                f"(o `hermes rotate`, que entra en ella en vez de crear otra)")

    title = (raw_args or "").strip() or None
    note = _summarize(ctx, session_id, token) or read_note()
    if not note.strip():
        return "No hay nada que entregar todavía: habla un par de turnos primero."

    body = f"<!-- handoff from {session_id or state.get('session_id') or 'previous session'} -->\n\n{_strip_comments(note)}"
    new_id = store.create_seeded(body, title=title, cwd=state.get("cwd") or os.getcwd(),
                                 model=state.get("model"))
    _save_state(pending_id=new_id, pending_at=time.time(), pending_source=session_id)
    if session_id:
        try:
            store.end(session_id)
        except Exception as exc:
            logger.debug("handoff: could not end %s: %s", session_id, exc)
    return (f"Sesión nueva: {new_id}\n"
            f"Entra con: /resume {new_id}\n"
            f"Nota: {note_path()}")


# --- hermes rotate ---------------------------------------------------------------------------

def _pending_session(state: dict[str, Any]) -> Optional[str]:
    """A session `/rotate` already seeded and nobody entered yet, if it is still fresh."""
    session_id = str(state.get("pending_id") or "")
    if not session_id:
        return None
    try:
        created = float(state.get("pending_at") or 0)
    except (TypeError, ValueError):
        created = 0.0
    if time.time() - created > PENDING_TTL_SECONDS:
        return None
    if not store.exists(session_id):
        return None
    return session_id if len(store.transcript_tail(session_id, limit=2)) <= 1 else None


def rotate_cli(args) -> int:
    state = _state()
    old = str(state.get("session_id") or "")
    pending = _pending_session(state)

    if pending:
        new_id = pending
        print(f"reusing the session /rotate already created: {new_id}")
        _save_state(pending_id=None, pending_at=0)
    else:
        note = read_note() or fallback_summary(old)
        if not note.strip():
            print("No handoff note yet: use a session for a few turns, then run this again.")
            return 1
        new_id = store.create_seeded(
            f"<!-- handoff from {old or 'previous session'} -->\n\n{_strip_comments(note)}",
            title=getattr(args, "name", None) or None,
            cwd=state.get("cwd") or os.getcwd(),
            model=state.get("model"),
        )
        print(f"new session: {new_id}")
        _save_state(pending_id=new_id, pending_at=time.time(), pending_source=old)

    if old and not getattr(args, "no_delete", False):
        if store.delete(old):
            print(f"old session deleted: {old}")
        else:
            print(f"old session kept (guarded or already gone): {old}")

    if getattr(args, "no_exec", False):
        print(f"open it with: hermes --resume {new_id}")
        return 0

    hermes = shutil.which("hermes") or "hermes"
    print(f"opening {new_id} ...", flush=True)
    os.execvp(hermes, [hermes, "--resume", new_id])
    return 0  # not reached


# --- registration ----------------------------------------------------------------------------

def register(ctx) -> None:
    def section(_info: Any = None) -> str:
        return read_note()

    try:
        ctx.register_system_prompt_section(SECTION_ID, section, position="after_memory",
                                           max_chars=MAX_NOTE_CHARS)
    except Exception as exc:
        logger.warning("handoff: system prompt section not registered: %s", exc)

    def on_post_llm(session_id: str = "", model: str = "", platform: str = "",
                    side_question_token: Optional[str] = None, **_kw: Any) -> None:
        state = _state()
        turns = (int(state.get("turns") or 0) + 1) if state.get("session_id") == session_id else 1
        _save_state(session_id=session_id, model=model, platform=platform, turns=turns,
                    cwd=os.getcwd())
        if turns % EVERY_N_TURNS:
            return
        _summarize(ctx, session_id, side_question_token)

    def on_session_end(session_id: str = "", **_kw: Any) -> None:
        text = fallback_summary(session_id)
        if text:
            write_note(text)

    ctx.register_hook("post_llm_call", on_post_llm)
    ctx.register_hook("on_session_end", on_session_end)

    def rotate_command(raw_args: str = "", session_id: str = "",
                       side_question_token: Optional[str] = None, **_kw: Any) -> str:
        return rotate(ctx, raw_args, session_id, side_question_token)

    ctx.register_command("rotate", rotate_command,
                         description="Crea una sesión nueva con la nota de handoff",
                         args_hint="[título]")

    ctx.register_cli_command(
        "rotate",
        help="Seed a fresh session with the handoff note, delete the old one, and open it",
        setup_fn=_cli.setup,
        handler_fn=_cli.run,
    )
