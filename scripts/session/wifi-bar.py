#!/usr/bin/env python3
"""One JSON line per wifi change, for the bar's glyph.

The bar needs three facts and they are not the same fact: whether the radio is on,
whether a network is associated, and whether that network reaches the internet. A
laptop on a captive portal is connected and has no internet; the glyph has to say
so, which is the whole reason this is not a boolean.

    wifi-bar.py         stream JSON lines
    wifi-bar.py once    print one line and exit (for tests)

The shape is:

    {"radio": true, "state": "connected", "connectivity": "full", "signal": 53}
"""
from __future__ import annotations

import ctypes
import json
import signal
import subprocess
import sys
import threading
import time

DEBOUNCE = 0.12


def _die_with_parent() -> None:
    """Child-side: get SIGTERM when this helper dies, whoever kills it."""
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG


def snapshot() -> dict:
    radio, connectivity = False, "unknown"
    out = subprocess.run(["nmcli", "-t", "-f", "WIFI,CONNECTIVITY", "general", "status"],
                         capture_output=True, text=True).stdout.strip()
    for line in out.splitlines():
        parts = line.split(":")
        if len(parts) >= 2 and parts[0] == "enabled":
            radio = True
            connectivity = parts[1] or "unknown"
    state = "unknown"
    dev = subprocess.run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device", "status"],
                         capture_output=True, text=True).stdout
    for line in dev.splitlines():
        parts = line.split(":")
        if len(parts) >= 3 and parts[1] == "wifi":
            state = parts[2]
            if parts[2] == "connected":
                break
    signal = -1
    if state == "connected":
        # The active access point's strength, marked with a leading `*`. A scan per
        # event costs a few hundred milliseconds; only the connected case asks.
        listed = subprocess.run(["nmcli", "-t", "-f", "IN-USE,SIGNAL", "device", "wifi", "list"],
                                capture_output=True, text=True).stdout
        for line in listed.splitlines():
            parts = line.split(":")
            if len(parts) >= 2 and parts[0] == "*":
                try:
                    signal = int(parts[1])
                except ValueError:
                    pass
    return {"radio": radio, "state": state, "connectivity": connectivity,
            "signal": signal}


def stream() -> None:
    # The helper itself needs the death signal, not only its `nmcli` child: with the
    # bar gone it keeps polling every five seconds forever, because `emit()` dedupes
    # and never writes again to a pipe it no longer has a reader for.
    _die_with_parent()

    changed = threading.Event()

    def watcher() -> None:
        # nmcli monitor prints a line per change and never exits.
        with subprocess.Popen(["stdbuf", "-oL", "nmcli", "monitor"],
                              stdout=subprocess.PIPE, text=True,
                              preexec_fn=_die_with_parent) as sub:
            for line in sub.stdout or ():
                if line.strip():
                    changed.set()

    threading.Thread(target=watcher, daemon=True).start()

    last = None

    def emit() -> None:
        nonlocal last
        try:
            line = json.dumps(snapshot())
        except Exception:
            return
        if line != last:
            last = line
            print(line, flush=True)

    emit()
    while True:
        changed.wait(timeout=5.0)
        time.sleep(DEBOUNCE)          # a reconnect is a burst, not one event
        changed.clear()
        emit()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "once":
        print(json.dumps(snapshot()))
    else:
        try:
            stream()
        except (BrokenPipeError, KeyboardInterrupt):
            sys.exit(0)
