#!/usr/bin/env python3
"""One JSON line per read for the wifi panel.

Quickshell 0.3.2 ships a Networking module, but on this build `WifiDevice.networks`
holds only the network that is up (one row, `known: true`) and writing
`scannerEnabled = true` changes nothing — so it cannot fill a picker. `nmcli` can,
and it is the same source the rest of the session already trusts
(`captive-portal.sh` watches `nmcli monitor`).

    wifi-state.py         print one line (the panel polls it while it is open)
    wifi-state.py once    same thing, spelled out for a script

The shape is:

    {"radio": true, "state": "connected", "active": "CRZ-301102-5GHz",
     "connectivity": "full", "device": "wlan0",
     "networks": [{"ssid": "CRZ-301102-5GHz", "signal": 60, "secure": true,
                   "security": "WPA2", "known": true, "active": true, "freq": 5180}]}

Nothing here changes the machine: connecting is the panel's job, so this file stays
a reader and can be run by hand.
"""

from __future__ import annotations

import json
import subprocess
import sys

TIMEOUT = 6


def nmcli(*args: str) -> str:
    out = subprocess.run(["nmcli", *args], capture_output=True, text=True, timeout=TIMEOUT)
    return out.stdout


def fields(line: str) -> list[str]:
    """Split one terse line on unescaped colons.

    `nmcli -t` escapes a colon inside a value as `\\:` and a backslash as `\\\\`, so
    an SSID like `Casa\\:2` must not be cut in half.
    """
    out, current, escaped = [], [], False
    for char in line:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            out.append("".join(current))
            current = []
        else:
            current.append(char)
    out.append("".join(current))
    return out


def link_status() -> tuple[bool, str]:
    """(radio on, connectivity) from one call.

    `nmcli -t -f WIFI,CONNECTIVITY general status` prints a single line,
    `enabled:full` — with `-t` the field names are dropped, so the values are read
    by position.
    """
    line = nmcli("-t", "-f", "WIFI,CONNECTIVITY", "general", "status").strip()
    parts = fields(line) if line else []
    radio = len(parts) > 0 and parts[0] == "enabled"
    connectivity = parts[1] if len(parts) > 1 else "unknown"
    return radio, connectivity


def device_state() -> tuple[str, str, str]:
    """(device, state, active connection name) for the wireless device."""
    for line in nmcli("-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status").splitlines():
        parts = fields(line)
        if len(parts) >= 4 and parts[1] == "wifi":
            return parts[0], parts[2], parts[3]
    return "", "unmanaged", ""


def saved_profiles() -> set[str]:
    names = set()
    for line in nmcli("-t", "-f", "NAME,TYPE", "connection", "show").splitlines():
        parts = fields(line)
        if len(parts) >= 2 and parts[1] == "802-11-wireless":
            names.add(parts[0])
    return names


def scan() -> list[dict]:
    """Every AP NetworkManager has cached, deduplicated by SSID.

    `IN-USE` is `*` for the network that is up; `SECURITY` is empty for an open one.
    An empty SSID is a hidden AP: it cannot be picked from a list, so it is skipped.
    """
    best: dict[str, dict] = {}
    raw = nmcli("-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY,FREQ", "device", "wifi", "list")
    for line in raw.splitlines():
        parts = fields(line)
        if len(parts) < 5:
            continue
        in_use, ssid, signal, security, freq = parts[0], parts[1], parts[2], parts[3], parts[4]
        if not ssid:
            continue
        try:
            strength = int(signal)
        except ValueError:
            strength = 0
        entry = {
            "ssid": ssid,
            "signal": strength,
            "secure": bool(security),
            "security": security,
            "known": False,
            "active": in_use.strip() == "*",
            "freq": int(freq.split()[0]) if freq.split() else 0,
        }
        previous = best.get(ssid)
        if previous is None or (not previous["active"] and (entry["active"] or entry["signal"] > previous["signal"])):
            best[ssid] = entry
    return list(best.values())


def snapshot() -> dict:
    device, state, active = device_state()
    radio, connectivity = link_status()
    networks = scan() if device else []
    saved = saved_profiles()

    for network in networks:
        # `nmcli` reports the profile name, not the SSID, so a saved network is one
        # whose profile name matches the SSID; anything else is new to the machine.
        network["known"] = network["ssid"] in saved or network["active"]
        if network["active"]:
            active = network["ssid"]

    # Connected first, then the ones the machine already knows, then by name. Signal
    # is deliberately not part of the order: it jitters on every scan, and a list
    # that reorders under the keyboard would move the selection while the user is
    # walking it. The bars carry the level instead.
    networks.sort(key=lambda n: (not n["active"], not n["known"], n["ssid"].lower()))

    return {
        "radio": radio,
        "device": device,
        "state": state,
        "active": active if state == "connected" else "",
        "connectivity": connectivity,
        "networks": networks,
    }


if __name__ == "__main__":
    print(json.dumps(snapshot(), ensure_ascii=False))
