#!/usr/bin/env python3
"""One JSON line describing the session, for the power panel's header and tags.

The panel is a menu, not a monitor: every field here changes on the scale of hours
or on a window opening, so the helper prints once and exits instead of streaming.

    {"uptime": "UP 3 D 14 H", "windows": "12 WINDOWS", "apps": "9 APPS",
     "battery": "BAT 82 %", "kernel": "KERNEL 6.12"}

A field the machine cannot answer is an empty string, and the panel draws no tag
for that row rather than a made-up number.
"""
from __future__ import annotations

import json
import platform
import subprocess
import sys
from pathlib import Path


def uptime() -> str:
    """The boot's age, the way the sheet writes it: UP 3 D 14 H."""
    try:
        seconds = int(float(Path("/proc/uptime").read_text().split()[0]))
    except (OSError, ValueError):
        return ""
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    if days:
        return f"UP {days} D {hours} H"
    if hours:
        return f"UP {hours} H"
    return f"UP {max(1, rest // 60)} M"


def session() -> tuple[str, str]:
    """Windows the session holds, and the distinct apps behind them."""
    try:
        done = subprocess.run(["hyprctl", "clients", "-j"], capture_output=True,
                              text=True, timeout=5)
        clients = json.loads(done.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return "", ""
    if not isinstance(clients, list):
        return "", ""
    classes = {str(c.get("class") or "") for c in clients} - {""}
    return f"{len(clients)} WINDOWS", f"{len(classes)} APPS"


def battery() -> str:
    """The pack's charge, or the fact that this machine runs on mains."""
    for supply in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            return f"BAT {int((supply / 'capacity').read_text().strip())} %"
        except (OSError, ValueError):
            continue
    return "AC"


def kernel() -> str:
    """Major.minor of the running kernel; the patch number is noise in 9 px."""
    release = platform.release()
    parts = release.split(".")
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        return f"KERNEL {parts[0]}.{parts[1]}"
    return f"KERNEL {release}" if release else ""


def snapshot() -> dict:
    windows, apps = session()
    return {"uptime": uptime(), "windows": windows, "apps": apps,
            "battery": battery(), "kernel": kernel()}


if __name__ == "__main__":
    try:
        print(json.dumps(snapshot()), flush=True)
    except Exception as error:  # the panel draws nothing rather than a crash line
        print(json.dumps({"error": str(error)}))
        sys.exit(1)
