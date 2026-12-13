#!/usr/bin/env python3
"""One JSON line per change for the volume panel.

The panel needs three facts: the default sink's level, whether it is muted, and
the output list with the current one marked. PipeWire answers all of them over
`pactl`, and `pactl subscribe` says *when* — so the QML reads one stream and never
polls.

    volume-state.py         stream JSON lines
    volume-state.py once    print a single line (for tests)

The shape is:

    {"level": 65, "muted": false, "sink": "alsa_output…",
     "sinks": [{"name": "alsa_output…", "label": "Built-in Audio Analog Stereo",
                "active": true}]}

Nothing here sets anything: writing the level is the shell's job, so this file
stays a reader and can be run by hand without changing the machine.
"""

from __future__ import annotations

import ctypes
import json
import signal
import subprocess
import sys
import threading
import time

DEBOUNCE = 0.04
TICK = 5.0


def pactl(*args: str) -> str:
    out = subprocess.run(["pactl", "-f", "json", *args], capture_output=True, text=True, timeout=3)
    return out.stdout


def percent(sink: dict) -> int:
    volume = sink.get("volume") or {}
    # The channel map decides the key: mono sinks have "mono", the rest "front-left".
    for key in ("front-left", "mono", *(volume.keys() or ())):
        value = volume.get(key, {}).get("value_percent")
        if value:
            return int(value.rstrip("%"))
    return 0


def snapshot() -> dict:
    try:
        info = json.loads(pactl("info") or "{}")
        sinks = json.loads(pactl("list", "sinks") or "[]")
    except (json.JSONDecodeError, subprocess.SubprocessError):
        return {"level": 0, "muted": False, "sink": "", "sinks": []}

    default = info.get("default_sink_name", "")
    listed = []
    level, muted = 0, False
    for sink in sinks:
        active = sink.get("name") == default
        listed.append({
            "name": sink.get("name", ""),
            "label": sink.get("description") or sink.get("name", ""),
            "active": active,
        })
        if active:
            level, muted = percent(sink), bool(sink.get("mute"))
    return {"level": level, "muted": muted, "sink": default, "sinks": listed}


def _die_with_parent() -> None:
    """Child-side: get SIGTERM when this helper dies, whoever kills it."""
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG


def stream() -> None:
    changed = threading.Event()

    def watcher() -> None:
        # `pactl subscribe` prints one line per server event and never exits.
        # stdbuf -oL: redirected to a pipe its stdout is block-buffered, and the
        # events would sit in the buffer instead of waking the panel.
        # PR_SET_PDEATHSIG: a subscription is a client on pipewire-pulse, and a
        # killed helper leaves it behind — silent, because with no audio events it
        # never writes, so the broken pipe never kills it. Sixty of those exhaust
        # the server's client slots and every `pactl` call starts failing with
        # "Connection terminated". The kernel reaps it with the parent instead.
        with subprocess.Popen(["stdbuf", "-oL", "pactl", "subscribe"],
                              stdout=subprocess.PIPE, text=True,
                              preexec_fn=_die_with_parent) as sub:
            for line in sub.stdout or ():
                if line.startswith("Event"):
                    changed.set()

    threading.Thread(target=watcher, daemon=True).start()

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
        # A drag is dozens of events; one emit after the burst is what the panel
        # wants. The timeout is a slow self-heal if the subscription ever dies.
        woke = changed.wait(timeout=TICK)
        changed.clear()
        if woke:
            time.sleep(DEBOUNCE)
            changed.clear()
        emit()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "once":
        print(json.dumps(snapshot(), ensure_ascii=False))
    else:
        # A killed panel must take its helper with it: the helper's `pactl subscribe`
        # child then dies too, and the server does not run out of client slots.
        _die_with_parent()
        stream()
