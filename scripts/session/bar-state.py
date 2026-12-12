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

TICK = 2.0
DEBOUNCE = 0.15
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


def snapshot(bat: int) -> dict:
    workspaces = hyprctl("workspaces") or []
    active = hyprctl("activeworkspace") or {}
    occupied = {w.get("id") for w in workspaces if w.get("windows", 0) > 0}
    return {
        "ws": [{"id": i, "occupied": i in occupied} for i in WORKSPACES],
        "active": active.get("id", 0),
        "bat": bat,
    }


def emit(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()


def main(argv: list[str]) -> int:
    if len(argv) > 1 and argv[1] == "once":
        emit(snapshot(battery_percent()))
        return 0

    wake = threading.Event()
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
                if line.split(">>", 1)[0] in interesting:
                    wake.set()

    threading.Thread(target=listen, daemon=True).start()

    last = 0.0
    while True:
        wake.wait(timeout=TICK)
        wake.clear()
        # Debounce: a workspace switch emits three or four events in a row.
        time.sleep(DEBOUNCE)
        while wake.is_set():
            wake.clear()
            time.sleep(DEBOUNCE)
        now = time.monotonic()
        if now - last < DEBOUNCE:
            continue
        last = now
        emit(snapshot(battery_percent()))


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv))
    except (BrokenPipeError, KeyboardInterrupt):
        raise SystemExit(0)
