#!/usr/bin/env python3
"""One JSON line per change for the Quickshell top bar.

Quickshell 0.3.2's Quickshell.Hyprland module answers nothing useful here (its
workspace model stays empty and `connected` is undefined), so the bar reads the
compositor the way the previous one did: Hyprland's socket2 stream says *when*
something changed, and `hyprctl -j` answers *what*.

CPU and RAM need a delta, so the loop keeps the previous /proc/stat sample and
emits a tick every two seconds even when nothing moved. Everything is one
process: the bar starts it, reads lines, and never polls from QML.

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


def cpu_sample() -> tuple[int, int]:
    fields = Path("/proc/stat").read_text().splitlines()[0].split()[1:]
    values = [int(v) for v in fields]
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    return sum(values), idle


def cpu_percent(previous: tuple[int, int] | None) -> tuple[int, tuple[int, int]]:
    now = cpu_sample()
    if previous is None:
        return 0, now
    total = now[0] - previous[0]
    idle = now[1] - previous[1]
    busy = 0 if total <= 0 else round(100 * (total - idle) / total)
    return max(0, min(100, busy)), now


def ram_percent() -> int:
    info: dict[str, int] = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, _, rest = line.partition(":")
        info[key] = int(rest.split()[0])
    total = info.get("MemTotal", 0)
    available = info.get("MemAvailable", 0)
    if total <= 0:
        return 0
    return max(0, min(100, round(100 * (total - available) / total)))


def battery_percent() -> int:
    for supply in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            return int((supply / "capacity").read_text().strip())
        except (OSError, ValueError):
            continue
    return -1


def snapshot(cpu: int, ram: int, bat: int) -> dict:
    workspaces = hyprctl("workspaces") or []
    active = hyprctl("activeworkspace") or {}
    window = hyprctl("activewindow") or {}
    occupied = {w.get("id") for w in workspaces if w.get("windows", 0) > 0}
    return {
        "ws": [{"id": i, "occupied": i in occupied} for i in WORKSPACES],
        "active": active.get("id", 0),
        "class": (window.get("class") or "").strip(),
        "title": (window.get("title") or "").strip(),
        "cpu": cpu,
        "ram": ram,
        "bat": bat,
    }


def emit(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()


def main(argv: list[str]) -> int:
    previous = None
    cpu, ram, bat = 0, ram_percent(), battery_percent()
    if len(argv) > 1 and argv[1] == "once":
        cpu, previous = cpu_percent(previous)
        time.sleep(TICK / 4)
        cpu, previous = cpu_percent(previous)
        emit(snapshot(cpu, ram, bat))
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
        cpu, previous = cpu_percent(previous)
        ram = ram_percent()
        bat = battery_percent()
        emit(snapshot(cpu, ram, bat))


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv))
    except (BrokenPipeError, KeyboardInterrupt):
        raise SystemExit(0)
