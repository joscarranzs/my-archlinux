#!/usr/bin/env python3
"""One JSON line per change for the Quickshell top bar.

Quickshell 0.3.2's Quickshell.Hyprland module answers nothing useful here (its
workspace model stays empty and `connected` is undefined), so the bar reads the
compositor the way the previous one did: Hyprland's socket2 stream says *when*
something changed, and `hyprctl -j` answers *what*.

The bar shows workspaces, the active one and the battery, so that is all the
stream carries: no CPU or RAM sampling, and no polling from QML. Everything is
one process: the bar starts it and reads lines.

    bar-state.py      stream JSON lines
    bar-state.py once print a single line (for tests)
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from battery_glyphs import glyph as battery_glyph

TICK = 2.0
DEBOUNCE = 0.04
WORKSPACES = [1, 2, 3, 4, 5]


def hyprctl(*args: str):
    try:
        out = subprocess.run(["hyprctl", "-j", *args], capture_output=True, text=True, timeout=2).stdout
        return json.loads(out or "null")
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return None


def battery_percent() -> int:
    for supply in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            return int((supply / "capacity").read_text().strip())
        except (OSError, ValueError):
            continue
    return -1


def battery_state() -> str:
    """sysfs `status`: Charging, Discharging, Full, Not charging, Unknown."""
    for supply in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            raw = (supply / "status").read_text().strip().lower()
        except OSError:
            continue
        return "fully-charged" if raw == "full" else raw.replace(" ", "-")
    return "unknown"


def snapshot(bat: int, active: int | None = None, state: str | None = None) -> dict:
    # The workspace event already carries the id, so the common case costs no
    # process at all: hyprctl is only asked when the tick comes with no event.
    if active is None:
        active = (hyprctl("activeworkspace") or {}).get("id", 0)
    if state is None:
        state = battery_state()
    return {
        "active": active,
        "bat": bat,
        "batState": state,
        # The bar's glyph and the panel's mark come from one table, so the two
        # surfaces cannot disagree about what the pack is doing.
        "batGlyph": battery_glyph(bat, state, bat >= 0),
    }


def emit(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()


def main(argv: list[str]) -> int:
    if len(argv) > 1 and argv[1] == "once":
        emit(snapshot(battery_percent()))
        return 0

    wake = threading.Event()
    # The workspace event carries the new id ("workspace>>4"), so the listener
    # hands it straight to the loop and no process has to be spawned to learn
    # what already arrived on the socket.
    pending = {"ws": None}
    runtime = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")

    def listen() -> None:
        if not signature:
            return
        path = os.path.join(runtime, "hypr", signature, ".socket2.sock")
        conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            conn.connect(path)
        except OSError:
            return
        interesting = ("workspace", "window", "monitor", "createworkspace", "destroyworkspace")
        with conn, conn.makefile("r", encoding="utf-8", errors="replace") as stream:
            for line in stream:
                event, _, payload = line.partition(">>")
                if event not in interesting:
                    continue
                if event.startswith("workspace"):
                    value = payload.strip()
                    if value.isdigit():
                        pending["ws"] = int(value)
                wake.set()

    threading.Thread(target=listen, daemon=True).start()

    while True:
        wake.wait(timeout=TICK)
        wake.clear()
        # Debounce: a workspace switch emits three or four events in a row. One
        # sleep, then emit — an earlier version also skipped the emit when two
        # updates fell inside the window, which dropped the update and left the
        # bar waiting for the next tick.
        time.sleep(DEBOUNCE)
        wake.clear()
        workspace, pending["ws"] = pending["ws"], None
        emit(snapshot(battery_percent(), workspace))


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv))
    except (BrokenPipeError, KeyboardInterrupt):
        raise SystemExit(0)
