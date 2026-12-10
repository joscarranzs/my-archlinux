"""Storage access for the handoff plugin, in one place.

A session minted straight into ``hermes_state.SessionDB`` gets a bare ``sessions`` row and no
creation receipt, so the owner refuses to attach it: ``hermes --resume <id>`` lands on
``error: not_found``. New sessions are therefore minted by the running gateway
(``session.create`` RPC, which writes the row, its route and its policy receipt together) and
only the seed message is appended here. Reads, deletes and the end marker keep using the
plugin-facing ``SessionDB`` surface, which moves to ``persistence_assembly.open_persistence``
in a later release; when it lands, only this module changes.
"""

from __future__ import annotations

import asyncio
import warnings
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


def create_session(*, title: str | None = None, cwd: str | None = None,
                   source: str = "cli") -> str:
    """Mint an attachable session through the owner's ``session.create`` RPC.

    The owner writes the row, its route and its creation receipt in one transaction, so the id
    it returns is resumable. Raising here means no gateway could serve the call (never a silent
    half-created session): the caller decides what to do instead.
    """
    from hermes_cli.gateway_client import connect_gateway

    async def _create() -> str:
        params: dict[str, Any] = {"source": source, "follow_profile_config": True}
        if cwd:
            params["cwd"] = cwd
        if title:
            # An explicit ``title: null`` is refused as invalid_params: omit the key instead.
            params["title"] = title
        async with connect_gateway() as client:
            result = await client.rpc("session.create", **params)
        return str(result.get("stored_session_id") or result.get("session_id") or "")

    session_id = asyncio.run(_create())
    if not session_id:
        raise RuntimeError("session.create returned no session id")
    return session_id


def create_seeded(summary: str, *, title: str | None = None, cwd: str | None = None,
                  source: str = "cli") -> str:
    """Create an attachable session whose first message is *summary*; returns its id.

    The title is set by ``session.create``, not here: the owner's row is the one the clients read.
    """
    session_id = create_session(title=title, cwd=cwd, source=source)
    db = _db()
    try:
        db.append_message(session_id, "user", summary)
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
