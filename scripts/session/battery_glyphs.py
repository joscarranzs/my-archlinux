#!/usr/bin/env python3
"""Which battery glyph a state draws — one table for the bar and the plaque.

Both surfaces report the same pack, so they must not disagree about what it is
doing. `battery-state.py` (the panel, over upower) and `bar-state.py` (the bar,
over sysfs) each answer a different question but both import this, so a band that
changes here changes on the bar's 16 px glyph and on the panel's mark together.

Material's horizontal family is one envelope with the fill changing inside it, so
the levels 0..6 are the same icon at seven fills; the charging and unknown glyphs
come from the same family and the critical one is the alert glyph the bar has
always drawn under 15 %.
"""

from __future__ import annotations

FULL = "battery_android_full"
CHARGING = "battery_android_bolt"
ALERT = "battery_alert"
UNKNOWN = "battery_unknown"
LEVELS = 6          # battery_android_0 … battery_android_6
CRITICAL = 15       # below this the glyph is the alert, whatever the band says


def glyph(percent: int, state: str = "", present: bool = True) -> str:
    """`(82, "discharging")` -> `battery_android_5`. Never raises on junk."""
    if not present or percent is None or percent < 0:
        return UNKNOWN
    if state in ("charging", "pending-charge"):
        return CHARGING
    if state == "fully-charged":
        return FULL
    if percent < CRITICAL:
        return ALERT
    band = round(percent * LEVELS / 100)
    return f"battery_android_{max(0, min(LEVELS, band))}"
