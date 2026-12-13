#!/usr/bin/env python3
"""One JSON line per change for the brightness panel.

The panel needs the level of every display that can be dimmed, in the order the
compositor lists them. Two sources answer that:

  * `/sys/class/backlight/*` — one directory per dimmable device; the DEVPATH says
    which output it belongs to (`…/card1/card1-eDP-1/intel_backlight`).
  * `hyprctl -j monitors` — the connector's size, and which output has focus.

The "when" is a kernel uevent: writing brightness emits a `change` event on the
backlight device, and `udevadm monitor --subsystem-match=backlight` streams them.
A monitor being plugged or focused comes over Hyprland's own socket, so a row can
appear without waiting for the next dim.

    brightness-state.py         stream JSON lines
    brightness-state.py once    print a single line (for tests)

The shape is:

    {"level": 60, "device": "intel_backlight", "max": 120000,
     "displays": [{"name": "intel_backlight", "connector": "eDP-1",
                   "label": "eDP-1 · 1920 × 1080", "level": 60, "max": 120000,
                   "active": true}]}

`level` and `device` repeat the active row, so a reader that only wants the level
does not have to walk the list.

Nothing here sets anything: writing the level is the shell's job (it goes through
logind, because sysfs is root-owned), so this file stays a reader and can be run
by hand without changing the machine.
"""

from __future__ import annotations

import glob
import ctypes
import json
import os
import re
import signal
import socket
import subprocess
import threading
import time

DEBOUNCE = 0.04
TICK = 5.0
SYSFS = "/sys/class/backlight"


def read_int(path: str, default: int = 0) -> int:
    try:
        with open(path, encoding="utf-8") as handle:
            return int(handle.read().strip())
    except (OSError, ValueError):
        return default


def connector_of(device: str) -> str:
    """The output a backlight belongs to, off its DEVPATH.

    `/sys/class/backlight/intel_backlight` resolves under
    `…/drm/card1/card1-eDP-1/intel_backlight`, and the segment before the device
    is `card<idx>-<connector>`. Panels driven by a vendor module carry no such
    segment and answer an empty string.
    """
    try:
        parent = os.path.basename(os.path.dirname(os.path.realpath(f"{SYSFS}/{device}")))
    except OSError:
        return ""
    found = re.match(r"^card\d+-(.+)$", parent)
    return found.group(1) if found else ""


def monitors() -> list[dict]:
    try:
        out = subprocess.run(["hyprctl", "-j", "monitors"], capture_output=True,
                             text=True, timeout=3)
        return json.loads(out.stdout or "[]")
    except (subprocess.SubprocessError, json.JSONDecodeError, OSError):
        return []


def snapshot() -> dict:
    screens = monitors()
    by_name = {m.get("name"): m for m in screens}
    focused = next((m.get("name") for m in screens if m.get("focused")), "")

    displays = []
    for device in sorted(os.path.basename(path) for path in glob.glob(f"{SYSFS}/*")):
        maximum = read_int(f"{SYSFS}/{device}/max_brightness")
        if maximum <= 0:
            continue
        current = read_int(f"{SYSFS}/{device}/brightness")
        connector = connector_of(device)
        screen = by_name.get(connector) or {}
        label = device
        if connector:
            size = f"{screen.get('width', '?')} × {screen.get('height', '?')}"
            label = f"{connector} · {size}" if screen else connector
        displays.append({
            "name": device,
            "connector": connector,
            "label": label,
            "level": round(current * 100 / maximum),
            "max": maximum,
            "active": bool(connector) and connector == focused,
        })

    if displays and not any(d["active"] for d in displays):
        displays[0]["active"] = True
    active = next((d for d in displays if d["active"]), {})
    return {
        "level": active.get("level", 0),
        "device": active.get("name", ""),
        "max": active.get("max", 0),
        "displays": displays,
    }


def watch_hyprland(changed: threading.Event) -> None:
    """The output list changes without a backlight event: plug, unplug, focus."""
    runtime = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
    if not signature:
        return
    conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        conn.connect(os.path.join(runtime, "hypr", signature, ".socket2.sock"))
    except OSError:
        return
    with conn, conn.makefile("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if line.startswith(("monitoradded", "monitorremoved", "focusedmon", "monitor")):
                changed.set()


def _die_with_parent() -> None:
    """Get SIGTERM when the process that started this one dies, whoever kills it."""
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG


def watch_udev(changed: threading.Event) -> None:
    """Writing brightness emits a `change` uevent on the backlight device."""
    try:
        with subprocess.Popen(["udevadm", "monitor", "--subsystem-match=backlight"],
                              stdout=subprocess.PIPE, text=True,
                              preexec_fn=_die_with_parent) as sub:
            for line in sub.stdout or ():
                if line.startswith("KERNEL["):
                    changed.set()
    except (OSError, subprocess.SubprocessError):
        return


def stream() -> None:
    changed = threading.Event()
    threading.Thread(target=watch_udev, args=(changed,), daemon=True).start()
    threading.Thread(target=watch_hyprland, args=(changed,), daemon=True).start()

    last = None

    def emit() -> None:
        nonlocal last
        line = json.dumps(snapshot(), ensure_ascii=False)
        if line != last:
            last = line
            print(line, flush=True)

    # First line at once: the panel is useless until it has one.
    emit()
    while True:
        # A drag is dozens of uevents; one emit after the burst is what the panel
        # wants. The timeout is a slow self-heal if a watcher ever dies.
        woke = changed.wait(timeout=TICK)
        changed.clear()
        if woke:
            time.sleep(DEBOUNCE)
            changed.clear()
        emit()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "once":
        print(json.dumps(snapshot(), ensure_ascii=False))
    else:
        # A killed panel must take its helper with it, or the helper keeps the
        # udevadm subscription alive and every later read inherits a dead pipe.
        _die_with_parent()
        stream()
