"""saver-tokens — cut what the model reads, never what it knows.

Three seams, one promise: the bytes that reach the model cost less than the
bytes the tool produced, and every dropped byte is recoverable.

1. ``transform_tool_result`` — every tool result, before it enters context.
   Wraps the engine in :mod:`compress` and stamps a provenance note.
2. ``transform_terminal_output`` — the terminal/process seam, which also covers
   background ``process_manage`` polls that never reach the tool hook.
3. ``pre_llm_call`` — a ~150-token cost-discipline block, injected once per
   session (not per turn: every turn would pay for it again, and every API call
   re-reads it).

Design rules that outrank savings:

* **Fail open.** Any exception, unknown shape or thin win ships the original
  bytes. The plugin is never the reason a result is missing.
* **Payload is verbatim.** The engine copies error lines, paths, counts, test
  summaries and diff lines; it never paraphrases, rounds or invents.
* **The note is honest.** A path in the note is a file that exists. If the copy
  cannot be written, the note says so and says how to recover instead.
* **No context tax.** No tool schemas are registered (a schema rides every
  request forever), the rule block is injected once, and reporting is a slash
  command you invoke only when you want it.
"""

from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path
from typing import Any

try:  # imported as part of the plugin package by Hermes
    from . import compress as C
except ImportError:  # imported as a bare module (unit tests, bench)
    import compress as C  # type: ignore[no-redef]

logger = logging.getLogger(__name__)

# Marks the injected rule block. Also the "already injected?" probe: it only
# ever appears in an injected user message.
MARKER = "[saver-tokens]"

# Marks a result this plugin already compacted, so the two hooks cannot
# compress the same text twice.
STAMP = "[saver-tokens:"

BLOCK = f"""{MARKER}
Cost discipline. It shapes how you work, not what you answer. Language stays the user's.

- Hard cap: 450-600 characters per reply, characters counted. Over that, cut detail, never the verdict.
- First line is the verdict: fixed, not fixed, or blocked on X. Anything still broken goes there, not at the end.
- Only what changes his next move. No preamble, no recap of what you did, no closing offer, no "next steps" nobody asked for.
- Keep the numbers, paths and error lines that prove the verdict, exactly. Drop the rest of the evidence.
- Never paste a file body, a log or a JSON dump. Name the path and the line.
- A `{STAMP} ...]` note means the output was compacted, not lost: decisive lines are verbatim. Get the rest with a narrower command, not by repeating the same one.
- A block he has to copy (a command, a diff) rides on top of the cap; the prose around it stays under 200 characters.
- One short list beats prose, and one list beats two.
"""

SPILL_MAX_AGE_S = 7 * 24 * 3600
SPILL_MAX_FILES = 200
LEDGER_MAX_BYTES = 2_000_000

_CTX: Any = None


# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #


def _home() -> Path:
    root = os.environ.get("HERMES_HOME", "").strip()
    return Path(root) if root else Path.home() / ".hermes"


def _cache_dir() -> Path:
    return _home() / "cache" / "saver-tokens"


def _ledger_path() -> Path:
    return _cache_dir() / "stats.jsonl"


# --------------------------------------------------------------------------- #
# Spill: the recovery copy behind every note
# --------------------------------------------------------------------------- #


def spill(original: str, kind: str) -> Path | None:
    """Park the untouched text on disk. Return its path, or None on failure.

    The note promises a real file: if this returns None the caller says the text
    was not saved instead of pointing at nothing. Never raises.
    """
    try:
        if C.byte_len(original) > C.SPILL_MAX_BYTES:
            return None
        directory = _cache_dir()
        directory.mkdir(parents=True, exist_ok=True)
        try:
            cutoff = time.time() - SPILL_MAX_AGE_S
            old = sorted(directory.glob("*.txt"), key=lambda p: p.stat().st_mtime)
            for path in old:
                if path.stat().st_mtime < cutoff:
                    path.unlink()
            if len(old) > SPILL_MAX_FILES:
                for path in old[: len(old) - SPILL_MAX_FILES]:
                    path.unlink()
        except OSError:
            pass
        safe_kind = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in kind)[:40]
        path = directory / f"{int(time.time())}-{os.getpid()}-{safe_kind}.txt"
        path.write_text(original, encoding="utf-8", errors="replace")
        return path
    except Exception:
        return None


# --------------------------------------------------------------------------- #
# Ledger: proof, not vibes
# --------------------------------------------------------------------------- #


def _record(tool: str, kind: str, before: int, after: int) -> None:
    try:
        path = _ledger_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if path.stat().st_size > LEDGER_MAX_BYTES:
                path.replace(path.with_suffix(".jsonl.1"))
        except OSError:
            pass
        row = {"ts": round(time.time()), "tool": tool, "kind": kind, "b": before, "a": after}
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, separators=(",", ":")) + "\n")
    except Exception:
        pass


def read_ledger(window_s: int | None = None) -> dict:
    """Aggregate the ledger. ``window_s`` limits to the recent past."""
    totals = {"calls": 0, "before": 0, "after": 0}
    kinds: dict[str, dict] = {}
    tools: dict[str, dict] = {}
    cutoff = time.time() - window_s if window_s else 0
    try:
        with _ledger_path().open(encoding="utf-8") as handle:
            for line in handle:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("ts", 0) < cutoff:
                    continue
                before, after = int(row.get("b", 0)), int(row.get("a", 0))
                totals["calls"] += 1
                totals["before"] += before
                totals["after"] += after
                for bucket, key in ((kinds, row.get("kind")), (tools, row.get("tool"))):
                    entry = bucket.setdefault(str(key), {"calls": 0, "before": 0, "after": 0})
                    entry["calls"] += 1
                    entry["before"] += before
                    entry["after"] += after
    except OSError:
        pass
    return {"totals": totals, "kinds": kinds, "tools": tools}


def _pct(before: int, after: int) -> str:
    if not before:
        return "0%"
    return f"{100 * (before - after) / before:.1f}%"


def report(window_s: int | None = None, label: str = "") -> str:
    """Human-readable ledger summary for /saver."""
    data = read_ledger(window_s)
    totals = data["totals"]
    if not totals["calls"]:
        return "saver-tokens: no compressions recorded yet. Nothing to report."
    saved = totals["before"] - totals["after"]
    lines = [
        f"saver-tokens — {label or 'last 24h'}",
        f"compressions: {totals['calls']}",
        f"tool output:  {C.fmt_bytes(totals['before'])} -> {C.fmt_bytes(totals['after'])} bytes"
        f"  (saved {C.fmt_bytes(saved)}, {_pct(totals['before'], totals['after'])})",
        f"estimated:    ~{totals['before'] // 4:,} -> ~{totals['after'] // 4:,} tokens"
        f"  (at ~{C.BYTES_PER_TOKEN} bytes/token)",
    ]
    if data["kinds"]:
        lines.append("")
        lines.append("by shape:")
        for kind, entry in sorted(data["kinds"].items(), key=lambda kv: -kv[1]["before"])[:8]:
            lines.append(
                f"  {kind:<22} {entry['calls']:>4}x  {C.fmt_bytes(entry['before']):>8}"
                f" -> {C.fmt_bytes(entry['after']):<8} {_pct(entry['before'], entry['after'])}"
            )
    if data["tools"]:
        lines.append("")
        lines.append("by tool:")
        for tool, entry in sorted(data["tools"].items(), key=lambda kv: -kv[1]["before"])[:8]:
            lines.append(
                f"  {tool:<22} {entry['calls']:>4}x  {C.fmt_bytes(entry['before']):>8}"
                f" -> {C.fmt_bytes(entry['after']):<8} {_pct(entry['before'], entry['after'])}"
            )
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Decoration: the note the model reads
# --------------------------------------------------------------------------- #


def _note(kind: str, before: int, after: int, spill_path: Path | None, recovery: str) -> str:
    """The provenance stamp. Short on purpose: it rides every compacted result.

    The percentage is the whole claim; byte counts and a token estimate said the
    same thing three times, at ~90 bytes per result.
    """
    saved = _pct(before, after)
    text = f"{STAMP} {kind} -{saved.lstrip('-')}"
    if spill_path:
        text += f" · full: {spill_path}"
    else:
        text += f" · {recovery}"
    return text + "]"


def _recovery_hint(tool: str) -> str:
    if tool in ("terminal", "process_manage"):
        return "re-run narrower"
    if tool == "read_file":
        return "re-read with offset/limit"
    return "re-run tighter"


def _decorate(shrink: C.Shrink, original: str, tool: str, spill_path: Path | None) -> str:
    """Attach the note. Inside the JSON when the result is an envelope.

    Appending text after a JSON result breaks every ``json.loads`` consumer
    downstream, and tool results are JSON far more often than not — so the note
    rides a ``_saver`` key there instead of a trailing line.
    """
    before = C.byte_len(original)
    after = C.byte_len(shrink.text)
    note = _note(shrink.kind, before, after, spill_path, _recovery_hint(tool))

    if shrink.text.lstrip()[:1] == "{":
        try:
            data = json.loads(shrink.text)
        except (ValueError, TypeError):
            data = None
        if isinstance(data, dict) and C.is_envelope(data):
            existing = data.get("_saver")
            data["_saver"] = note[1:-1] + (f"; {existing}" if existing else "")
            return json.dumps(data, ensure_ascii=False)
    return shrink.text + "\n\n" + note


def _already_compact(output: str) -> bool:
    """True when this plugin already reduced this text.

    The stamp can sit deep inside a large JSON envelope (the ``_saver`` key), so
    the cheap window check is backed by a real parse before deciding to skip —
    otherwise an already-compressed wrapper gets a second, pointless pass.
    """
    if STAMP in output[:2000] or STAMP in output[-600:]:
        return True
    if output.lstrip()[:1] == "{":
        try:
            data = json.loads(output)
        except (ValueError, TypeError):
            return False
        return isinstance(data, dict) and "_saver" in data
    return False


# --------------------------------------------------------------------------- #
# Hooks
# --------------------------------------------------------------------------- #


def _enabled() -> bool:
    try:
        return bool(_CTX.get_config("compress.enabled", True)) if _CTX else True
    except Exception:
        return True


def on_tool_result(tool_name: str = "", args: dict | None = None, result: Any = None, **kwargs):
    """transform_tool_result: compact a tool result before it enters context."""
    try:
        if not _enabled() or not isinstance(result, str):
            return None
        if _already_compact(result):
            return None
        shrink = C.compress(result, tool=tool_name, args=args or {})
        if shrink is None:
            return None
        full = None
        if bool(_CTX.get_config("compress.spill", True)) and C.byte_len(result) >= C.SPILL_MIN_BYTES:
            full = spill(result, shrink.kind)
        decorated = _decorate(shrink, result, tool_name, full)
        _record(tool_name or "?", shrink.kind, C.byte_len(result), C.byte_len(decorated))
        logger.debug("saver-tokens: %s %s %d -> %d bytes",
                     tool_name, shrink.kind, C.byte_len(result), C.byte_len(decorated))
        return decorated
    except Exception as exc:  # never break a tool result
        logger.debug("saver-tokens declined %s: %s", tool_name, exc)
        return None


def on_terminal_output(command: str = "", output: str = "", returncode: Any = None, **kwargs):
    """transform_terminal_output: the seam for background process output too."""
    try:
        if not _enabled() or not isinstance(output, str) or not output:
            return None
        if returncode not in (None, 0) and C.byte_len(output) < C.MIN_BYTES * 4:
            # A short failure is the answer: never touch it.
            return None
        if _already_compact(output):
            return None
        shrink = C.compress(output, tool="terminal", command=command)
        if shrink is None:
            return None
        full = None
        if bool(_CTX.get_config("compress.spill", True)) and C.byte_len(output) >= C.SPILL_MIN_BYTES:
            full = spill(output, shrink.kind)
        decorated = shrink.text + "\n\n" + _note(
            shrink.kind, C.byte_len(output), C.byte_len(shrink.text), full,
            _recovery_hint("terminal"),
        )
        _record("terminal", shrink.kind, C.byte_len(output), C.byte_len(decorated))
        return decorated
    except Exception:
        return None


def _already_injected(history) -> bool:
    if not history:
        return False
    try:
        return MARKER in json.dumps(history, ensure_ascii=False, default=str)
    except Exception:
        return False


def on_pre_llm_call(session_id: str = "", conversation_history=None, **kwargs):
    """pre_llm_call: inject cost discipline once per session."""
    try:
        if not _enabled() or not bool(_CTX.get_config("rules.enabled", True)):
            return None
        if _already_injected(conversation_history):
            return None
        return {"context": BLOCK}
    except Exception:
        return None


# --------------------------------------------------------------------------- #
# Registration
# --------------------------------------------------------------------------- #


def _command(raw_args: str = "", **kwargs) -> str:
    arg = (raw_args or "").strip().lower()
    if arg in ("all", "total"):
        return report(None, "all time")
    if arg in ("session", "today", "24h", ""):
        return report(24 * 3600, "last 24h")
    if arg in ("week", "7d"):
        return report(7 * 24 * 3600, "last 7 days")
    return report(24 * 3600, "last 24h") + "\n\nusage: /saver [session|week|all]"


def register(ctx):  # noqa: D103
    global _CTX
    _CTX = ctx
    ctx.register_hook("transform_tool_result", on_tool_result)
    ctx.register_hook("transform_terminal_output", on_terminal_output)
    ctx.register_hook("pre_llm_call", on_pre_llm_call)
    ctx.register_command(
        "saver",
        _command,
        description="Token savings report: bytes and estimated tokens cut by saver-tokens.",
        args_hint="[session|week|all]",
    )
