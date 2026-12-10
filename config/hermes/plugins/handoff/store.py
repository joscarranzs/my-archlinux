"""Storage access for the handoff plugin, in one place.

``hermes_state.SessionDB`` is the plugin-facing surface until v0.27 (it then moves to
``persistence_assembly.open_persistence``); when that lands, only this module changes.
"""

from __future__ import annotations

import warnings
import uuid
from datetime import datetime
from typing import Any


def _db(read_only: bool = False):
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    from hermes_state import SessionDB

    return SessionDB(read_only=read_only)


def transcript_tail(session_id: str, limit: int = 80) -> list[dict[str, Any]]:
    """The last *limit* rows of a session, oldest first; [] when unreadable."""
    if not session_id:
        return []
    db = _db(read_only=True)
    try:
        return db.get_messages(session_id, latest=True, limit=limit) or []
    except Exception:
        return []
    finally:
        db.close()


def create_seeded(summary: str, *, title: str | None = None, cwd: str | None = None,
                  model: str | None = None) -> str:
    """Create a local session whose first message is *summary*; returns its id.

    The id shape (``YYYYMMDD_HHMMSS_<6 hex>``) is the one every interactive surface mints;
    ``hermes_cli/session_lost_and_found.py`` classifies salvage rows by it, so it is reproduced
    here instead of importing the private minter.
    """
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    session_id = f"{stamp}_{uuid.uuid4().hex[:6]}"
    db = _db()
    try:
        db.create_session(session_id, "local", model=model, cwd=cwd,
                          display_name=(title or None))
        db.append_message(session_id, "user", summary)
        if title:
            try:
                db.set_session_title(session_id, title)
            except Exception:
                pass
    finally:
        db.close()
    return session_id


def end(session_id: str, reason: str = "handoff") -> None:
    if not session_id:
        return
    db = _db()
    try:
        db.end_session(session_id, reason)
    finally:
        db.close()


def delete(session_id: str) -> bool:
    """Delete a session and its messages; False when it is guarded or already gone."""
    if not session_id:
        return False
    db = _db()
    try:
        return bool(db.delete_session(session_id, exclude_active_write_guards=True))
    except Exception:
        return False
    finally:
        db.close()


def exists(session_id: str) -> bool:
    if not session_id:
        return False
    db = _db(read_only=True)
    try:
        return db.get_session(session_id) is not None
    except Exception:
        return False
    finally:
        db.close()
