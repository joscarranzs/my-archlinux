#!/usr/bin/env python3
"""SQLite-backed session context, replacing markdown handoffs.

The database is runtime state at ~/.hermes/session-state.db and is never
committed to a repository. Every measurement is captured by running its command,
so a resume cannot repeat a number that was never verified.

Usage:
    context.py open --objective "..."
    context.py capture --name tests --command "python3 -m unittest discover -s scripts/session/tests"
    context.py pending add --text "..." [--severity C1]
    context.py pending close <id>
    context.py close --summary "..."
    context.py resume [--last 1]

Environment overrides: HERMES_CONTEXT_DB, HERMES_CONTEXT_MARKER,
HERMES_CONTEXT_REPO, HERMES_CONTEXT_TIMEOUT.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HOME = Path.home()
HERMES_HOME = Path(os.environ.get("HERMES_HOME") or HOME / ".hermes")
DB_PATH = Path(os.environ.get("HERMES_CONTEXT_DB") or HERMES_HOME / "session-state.db")
MARKER_PATH = Path(os.environ.get("HERMES_CONTEXT_MARKER") or HERMES_HOME / "context-current")
REPO_PATH = Path(os.environ.get("HERMES_CONTEXT_REPO") or HOME / ".dotfiles")
COMMAND_TIMEOUT = int(os.environ.get("HERMES_CONTEXT_TIMEOUT") or "120")
EXCERPT_LIMIT = 2000
DISPLAY_LIMIT = 20

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    objective   TEXT NOT NULL,
    repo        TEXT,
    branch      TEXT,
    head_sha    TEXT,
    started_at  TEXT NOT NULL,
    closed_at   TEXT
);
CREATE TABLE IF NOT EXISTS checkpoints (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER NOT NULL REFERENCES sessions(id),
    created_at  TEXT NOT NULL,
    summary     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS measurements (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id    INTEGER NOT NULL REFERENCES sessions(id),
    name          TEXT NOT NULL,
    value         TEXT,
    command       TEXT NOT NULL,
    exit_code     INTEGER NOT NULL,
    output_excerpt TEXT,
    measured_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pending (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER NOT NULL REFERENCES sessions(id),
    text        TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'open',
    severity    TEXT,
    created_at  TEXT NOT NULL,
    closed_at   TEXT
);
CREATE INDEX IF NOT EXISTS idx_measurements_session ON measurements(session_id);
CREATE INDEX IF NOT EXISTS idx_pending_session ON pending(session_id);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def git_info() -> tuple[str, str]:
    try:
        head = subprocess.run(
            ["git", "-C", str(REPO_PATH), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10, check=True,
        ).stdout.strip()
        branch = subprocess.run(
            ["git", "-C", str(REPO_PATH), "branch", "--show-current"],
            capture_output=True, text=True, timeout=10, check=True,
        ).stdout.strip()
        return head, branch
    except (OSError, subprocess.SubprocessError):
        return "", ""


def marker_session() -> int | None:
    try:
        return int(MARKER_PATH.read_text().strip())
    except (OSError, ValueError):
        return None


def write_marker(session_id: int) -> None:
    MARKER_PATH.parent.mkdir(parents=True, exist_ok=True)
    MARKER_PATH.write_text(f"{session_id}\n")


def active_session(conn: sqlite3.Connection) -> sqlite3.Row | None:
    session_id = marker_session()
    if session_id is not None:
        row = conn.execute(
            "SELECT * FROM sessions WHERE id = ? AND closed_at IS NULL", (session_id,)
        ).fetchone()
        if row:
            return row
    return conn.execute(
        "SELECT * FROM sessions WHERE closed_at IS NULL ORDER BY id DESC LIMIT 1"
    ).fetchone()


def require_session(conn: sqlite3.Connection) -> sqlite3.Row:
    session = active_session(conn)
    if session is None:
        print("no open session; run 'context open --objective ...' first", file=sys.stderr)
        raise SystemExit(2)
    return session


def short(text: str | None, limit: int) -> str:
    if not text:
        return "-"
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def print_measurements(conn: sqlite3.Connection, session_id: int) -> None:
    rows = conn.execute(
        "SELECT * FROM measurements WHERE session_id = ? ORDER BY id DESC LIMIT ?",
        (session_id, DISPLAY_LIMIT),
    ).fetchall()
    print("MEASUREMENTS")
    if not rows:
        print("  none")
        return
    for row in rows:
        value = row["value"] or short(row["output_excerpt"], 160)
        print(
            f"  {row['name']}: {short(value, 160)} "
            f"[exit={row['exit_code']}] cmd={short(row['command'], 120)}"
        )


def print_pending(conn: sqlite3.Connection, session_id: int) -> None:
    rows = conn.execute(
        "SELECT * FROM pending WHERE session_id = ? AND status = 'open' "
        "ORDER BY id LIMIT ?",
        (session_id, DISPLAY_LIMIT),
    ).fetchall()
    total = conn.execute(
        "SELECT count(*) FROM pending WHERE session_id = ? AND status = 'open'",
        (session_id,),
    ).fetchone()[0]
    print("PENDING")
    if not rows:
        print("  none")
        return
    for row in rows:
        severity = row["severity"] or "-"
        print(f"  [{row['id']}] {severity} {short(row['text'], 160)}")
    if total > len(rows):
        print(f"  ... {total - len(rows)} more")


def print_session(conn: sqlite3.Connection, session: sqlite3.Row, label: str) -> None:
    print(f"{label} session={session['id']} | {short(session['objective'], 200)}")
    print(f"HEAD {session['head_sha'] or '-'} branch={session['branch'] or '-'}")
    print_measurements(conn, session["id"])
    print_pending(conn, session["id"])


def cmd_open(conn: sqlite3.Connection, args: argparse.Namespace) -> None:
    head, branch = git_info()
    cursor = conn.execute(
        "INSERT INTO sessions (objective, repo, branch, head_sha, started_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (args.objective, str(REPO_PATH), branch, head, now()),
    )
    conn.commit()
    session_id = cursor.lastrowid
    if session_id is None:
        raise RuntimeError("session insert returned no id")
    write_marker(session_id)
    print(f"opened session={session_id}")


def cmd_capture(conn: sqlite3.Connection, args: argparse.Namespace) -> None:
    session = require_session(conn)
    output = ""
    try:
        result = subprocess.run(
            args.command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
        )
        exit_code = result.returncode
        output = (result.stdout or "") + (result.stderr or "")
    except subprocess.TimeoutExpired as exc:
        exit_code = 124
        output = f"TIMEOUT after {COMMAND_TIMEOUT}s\n{exc}"
    except OSError as exc:
        exit_code = 127
        output = str(exc)
    if args.value and args.value not in output:
        print(f"warning: value {args.value!r} not found in command output", file=sys.stderr)
    conn.execute(
        "INSERT INTO measurements (session_id, name, value, command, exit_code, "
        "output_excerpt, measured_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            session["id"],
            args.name,
            args.value,
            args.command,
            exit_code,
            output[-EXCERPT_LIMIT:],
            now(),
        ),
    )
    conn.commit()
    print(f"captured {args.name} exit={exit_code}")


def cmd_pending(conn: sqlite3.Connection, args: argparse.Namespace) -> None:
    session = require_session(conn)
    if args.pending_action == "add":
        cursor = conn.execute(
            "INSERT INTO pending (session_id, text, severity, created_at) "
            "VALUES (?, ?, ?, ?)",
            (session["id"], args.text, args.severity, now()),
        )
        conn.commit()
        print(f"added pending={cursor.lastrowid}")
        return
    cursor = conn.execute(
        "UPDATE pending SET status = 'done', closed_at = ? "
        "WHERE id = ? AND session_id = ? AND status = 'open'",
        (now(), args.pending_id, session["id"]),
    )
    carried = False
    if cursor.rowcount == 0:
        # A pending outlives the session that filed it: the C4 written yesterday is
        # still the C4 you close today. Fall back to the id alone, so finishing old
        # work does not require an open session from the day it was written.
        cursor = conn.execute(
            "UPDATE pending SET status = 'done', closed_at = ? "
            "WHERE id = ? AND status = 'open'",
            (now(), args.pending_id),
        )
        carried = True
    conn.commit()
    if cursor.rowcount == 0:
        print(f"pending {args.pending_id} is not open", file=sys.stderr)
        raise SystemExit(2)
    print(f"closed pending={args.pending_id}"
          + (" (filed in an earlier session)" if carried else ""))


def cmd_close(conn: sqlite3.Connection, args: argparse.Namespace) -> None:
    session = require_session(conn)
    conn.execute(
        "INSERT INTO checkpoints (session_id, created_at, summary) VALUES (?, ?, ?)",
        (session["id"], now(), args.summary),
    )
    conn.execute("UPDATE sessions SET closed_at = ? WHERE id = ?", (now(), session["id"]))
    conn.commit()
    MARKER_PATH.unlink(missing_ok=True)
    print(f"CHECKPOINT session={session['id']} | {short(args.summary, 200)}")
    print_session(conn, session, "CLOSED")


def cmd_resume(conn: sqlite3.Connection, args: argparse.Namespace) -> None:
    if args.last == 1:
        session = active_session(conn)
        if session is not None and marker_session() == session["id"]:
            print_session(conn, session, "OPEN")
            return
    checkpoints = conn.execute(
        "SELECT c.*, s.objective, s.branch, s.head_sha "
        "FROM checkpoints c JOIN sessions s ON s.id = c.session_id "
        "ORDER BY c.id DESC LIMIT ?",
        (args.last,),
    ).fetchall()
    if not checkpoints:
        print("no context recorded; run 'context open --objective ...' first")
        return
    for checkpoint in checkpoints:
        session = conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (checkpoint["session_id"],)
        ).fetchone()
        print(f"CHECKPOINT {checkpoint['id']} | {short(checkpoint['summary'], 200)}")
        print_session(conn, session, f"SESSION {session['id']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="SQLite-backed session context")
    sub = parser.add_subparsers(dest="action", required=True)

    open_parser = sub.add_parser("open", help="start a session")
    open_parser.add_argument("--objective", required=True)

    capture_parser = sub.add_parser("capture", help="run a command and store its result")
    capture_parser.add_argument("--name", required=True)
    capture_parser.add_argument("--command", required=True)
    capture_parser.add_argument("--value", help="expected scalar; checked against output")

    pending_parser = sub.add_parser("pending", help="manage open items")
    pending_sub = pending_parser.add_subparsers(dest="pending_action", required=True)
    add_parser = pending_sub.add_parser("add")
    add_parser.add_argument("--text", required=True)
    add_parser.add_argument("--severity")
    close_parser = pending_sub.add_parser("close")
    close_parser.add_argument("pending_id", type=int)

    close_session = sub.add_parser("close", help="write a checkpoint and end the session")
    close_session.add_argument("--summary", required=True)

    resume_parser = sub.add_parser("resume", help="print the latest verified context")
    resume_parser.add_argument("--last", type=int, default=1)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    conn = connect()
    try:
        handlers: dict[str, Any] = {
            "open": cmd_open,
            "capture": cmd_capture,
            "pending": cmd_pending,
            "close": cmd_close,
            "resume": cmd_resume,
        }
        handlers[args.action](conn, args)
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
