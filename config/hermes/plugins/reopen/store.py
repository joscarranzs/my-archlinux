"""Storage access for the reopen plugin, in one place.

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
from contextlib import contextmanager
from typing import Any, Iterator


@contextmanager
def _session(read_only: bool = False) -> Iterator[Any]:
    """Open a SessionDB inside a warning scope so deprecation noise stays local."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        from hermes_state import SessionDB

        db = SessionDB(read_only=read_only)
        try:
            yield db
        finally:
            db.close()


def transcript_tail(session_id: str, limit: int = 80) -> list[dict[str, Any]]:
    """The last *limit* rows of a session, oldest first; [] when unreadable."""
    if not session_id:
        return []
    try:
        with _session(read_only=True) as db:
            return db.get_messages(session_id, latest=True, limit=limit) or []
    except Exception:
        return []


def transcript(session_id: str, max_rows: int = 3000) -> list[dict[str, Any]]:
    """Every row of a session, oldest first; [] when unreadable.

    A note built from the tail alone reports the last exchange and forgets the rest of the
    session, so the whole transcript is read here. Very long sessions keep the opening turns
    and the recent tail and drop the middle, which still shows where the work started and
    where it ended.
    """
    if not session_id:
        return []
    try:
        with _session(read_only=True) as db:
            try:
                # DISPLAY (include_compacted): live rows plus the rows a compaction archived. The
                # default ACTIVE view hides them, so a compressed session would hand the note a
                # summary of its early turns instead of the turns themselves.
                rows = db.get_messages(session_id, limit=None, include_compacted=True) or []
            except TypeError:  # older store without the flag
                rows = db.get_messages(session_id, limit=None) or []
    except Exception:
        return []
    if len(rows) > max_rows:
        head = max_rows // 6
        rows = rows[:head] + rows[-(max_rows - head):]
    return rows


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
    with _session() as db:
        db.append_message(session_id, "user", summary)
    return session_id


def end(session_id: str, reason: str = "reopen") -> None:
    if not session_id:
        return
    with _session() as db:
        db.end_session(session_id, reason)


def delete(session_id: str) -> bool:
    """Delete a session and its messages; False when it is guarded or already gone."""
    if not session_id:
        return False
    try:
        with _session() as db:
            return bool(db.delete_session(session_id, exclude_active_write_guards=True))
    except Exception:
        return False


def exists(session_id: str) -> bool:
    if not session_id:
        return False
    try:
        with _session(read_only=True) as db:
            return db.get_session(session_id) is not None
    except Exception:
        return False
