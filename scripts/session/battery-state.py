#!/usr/bin/env python3
"""One JSON line per battery change, for the panel and the bar glyph.

Reads upower over D-Bus (`upower -i <device>`), not sysfs: this MSI Modern 14's
BAT1 publishes no `power_now` and no `design_capacity`, so sysfs cannot report the
drain rate or the health.

    battery-state.py         stream JSON lines
    battery-state.py once    print one line and exit

Shape:

    {"present": true, "percent": 54, "state": "discharging",
     "seconds": 9000, "rate": 8.4, "energy": 28.9, "energyFull": 44.0,
     "design": 44.0, "health": 100.0, "cycles": 21, "warning": "none",
     "glyph": "battery_android_3"}

A zero `seconds` means upower is not estimating; the panel prints a dash instead
of a guess, so the field is passed through rather than smoothed here.
"""
from __future__ import annotations

import ctypes
import json
import signal
import subprocess
import sys
import threading
import time

from battery_glyphs import glyph as battery_glyph

DEBOUNCE = 0.15


def number(value: str) -> float:
    """`"24.4758 Wh"` -> 24.4758. upower prints the unit in the value."""
    return float(value.split()[0].replace(",", ".").rstrip("%"))


def seconds(value: str) -> int:
    """`"12.0 minutes"` / `"1.5 hours"` -> seconds. Zero means "not estimating"."""
    parts = value.split()
    try:
        amount = float(parts[0].replace(",", "."))
    except (IndexError, ValueError):
        return 0
    unit = parts[1].lower() if len(parts) > 1 else "minutes"
    return int(round(amount * 3600)) if unit.startswith("hour") else int(round(amount * 60))


FIELDS = {
    "present": ("present", lambda v: v == "yes"),
    "percent": ("percentage", lambda v: int(round(number(v)))),
    "state": ("state", str),
    "seconds": ("time to empty", seconds),
    "secondsFull": ("time to full", seconds),
    "rate": ("energy-rate", number),
    "energy": ("energy", number),
    "energyFull": ("energy-full", number),
    "design": ("energy-full-design", number),
    "health": ("capacity", lambda v: round(number(v), 1)),
    "cycles": ("charge-cycles", lambda v: int(number(v))),
    "warning": ("warning-level", str),
}


def _die_with_parent() -> None:
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG


def device() -> str:
    out = subprocess.run(["upower", "-e"], capture_output=True, text=True).stdout
    for path in out.splitlines():
        if "battery" in path.lower():
            return path.strip()
    return ""


def snapshot() -> dict:
    path = device()
    data = {"present": False, "percent": -1, "state": "unknown", "seconds": 0,
            "secondsFull": 0, "rate": 0.0, "energy": 0.0, "energyFull": 0.0,
            "design": 0.0, "health": 0.0, "cycles": 0, "warning": "none",
            "glyph": battery_glyph(-1, "unknown", False)}
    if not path:
        return data
    text = subprocess.run(["upower", "-i", path], capture_output=True, text=True).stdout
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key, value = key.strip().lower(), value.strip()
        for field, (label, cast) in FIELDS.items():
            if key != label or not value:
                continue
            try:
                data[field] = cast(value)
            except (TypeError, ValueError):
                pass
    data["glyph"] = battery_glyph(data["percent"], data["state"], data["present"])
    return data


def stream() -> None:
    changed = threading.Event()

    def watcher() -> None:
        # upower --monitor prints one line per change and never exits.
        with subprocess.Popen(["stdbuf", "-oL", "upower", "--monitor"],
                              stdout=subprocess.PIPE, text=True,
                              preexec_fn=_die_with_parent) as sub:
            for line in sub.stdout or ():
                if line.strip():
                    changed.set()

    threading.Thread(target=watcher, daemon=True).start()

    last = None

    def emit() -> None:
        nonlocal last
        line = json.dumps(snapshot())
        if line != last:
            last = line
            print(line, flush=True)

    emit()
    while True:
        changed.wait(timeout=30.0)   # a slow self-heal if the monitor dies
        time.sleep(DEBOUNCE)
        changed.clear()
        emit()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "once":
        print(json.dumps(snapshot()))
    else:
        # Same rule one level up: a killed panel must take its helper with it, or the
        # helper keeps the subscription child alive and the server runs out of slots.
        _die_with_parent()
        try:
            stream()
        except (BrokenPipeError, KeyboardInterrupt):
            sys.exit(0)
