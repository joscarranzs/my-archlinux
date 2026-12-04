#!/usr/bin/env python3
"""Contrast checker: WCAG 2.x ratio plus APCA Lc for text and UI colors.

Why two metrics: WCAG 2.x ratio is the compliance gate reviewers expect, but it
over-rates thin light text on dark surfaces and under-rates saturated dark colors.
APCA models perceived lightness contrast and catches the cases the ratio misses.

Usage
    contrast.py "#111827" "#ffffff"                  # one fg/bg pair
    contrast.py "#111827" "#ffffff" "#6b7280" "#f9fafb" --label body,muted
    contrast.py --file pairs.txt --min 4.5           # batch: "fg bg [label]", '#' + space comments
    contrast.py "#111827" "#ffffff" --json

Exit code is 1 when any pair falls below --min, so it can gate a review or CI.
"""

from __future__ import annotations

import argparse
import json
import re
import sys

WCAG_LINEAR_THRESHOLD = 0.03928  # as used by the WCAG 2.x relative luminance definition
APCA_BLK_THRS = 0.022
APCA_BLK_CLMP = 1.414
APCA_SCALE = 1.14
APCA_LO_OFFSET = 0.027
APCA_LO_CLIP = 0.1
APCA_DELTA_Y_MIN = 0.0005


def parse_color(value: str) -> tuple[int, int, int]:
    """Parse #rgb, #rrggbb, rgb(r,g,b) or 'r,g,b' into 0-255 ints."""
    raw = value.strip()
    if raw.startswith("rgb"):
        inner = raw[raw.find("(") + 1 : raw.rfind(")")].strip()
        parts = [p for p in re.split(r"[,\s/]+", inner) if p]
        if len(parts) < 3:
            raise ValueError(f"bad rgb() color: {value!r}")
        channels = []
        for part in parts[:3]:
            if part.endswith("%"):
                channels.append(round(float(part[:-1]) * 2.55))
            else:
                channels.append(round(float(part)))
        if any(c < 0 or c > 255 for c in channels):
            raise ValueError(f"channel out of range in {value!r}")
        return tuple(channels)  # type: ignore[return-value]
    if "," in raw:
        parts = [p.strip() for p in raw.split(",")[:3]]
        return tuple(int(float(p)) for p in parts)  # type: ignore[return-value]
    if raw.startswith("#"):
        raw = raw[1:]
    if len(raw) == 3:
        raw = "".join(c * 2 for c in raw)
    if len(raw) == 4:  # #rgba
        raw = raw[:3]
        raw = "".join(c * 2 for c in raw)
    if len(raw) == 8:  # #rrggbbaa
        raw = raw[:6]
    if len(raw) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", raw):
        raise ValueError(f"bad color: {value!r}")
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)


def _srgb_to_linear(channel: int) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= WCAG_LINEAR_THRESHOLD else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = (_srgb_to_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _apca_y(rgb: tuple[int, int, int]) -> float:
    r, g, b = (c / 255.0 for c in rgb)
    return 0.2126729 * r**2.4 + 0.7151522 * g**2.4 + 0.0721750 * b**2.4


def apca_lc(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    """APCA 0.1.9 lightness contrast. Positive = dark text on light bg."""
    y_txt = _apca_y(fg)
    y_bg = _apca_y(bg)
    if y_txt <= APCA_BLK_THRS:
        y_txt += (APCA_BLK_THRS - y_txt) ** APCA_BLK_CLMP
    if y_bg <= APCA_BLK_THRS:
        y_bg += (APCA_BLK_THRS - y_bg) ** APCA_BLK_CLMP
    if abs(y_bg - y_txt) < APCA_DELTA_Y_MIN:
        return 0.0
    if y_bg > y_txt:
        sapc = (y_bg**0.56 - y_txt**0.57) * APCA_SCALE
        if sapc < APCA_LO_CLIP:
            return 0.0
        return (sapc - APCA_LO_OFFSET) * 100
    sapc = (y_bg**0.65 - y_txt**0.62) * APCA_SCALE
    if sapc > -APCA_LO_CLIP:
        return 0.0
    return (sapc + APCA_LO_OFFSET) * 100


def apca_note(lc: float) -> str:
    a = abs(lc)
    if a == 0:
        return "below noise floor"
    if a >= 90:
        return "body text (preferred)"
    if a >= 75:
        return "body text (minimum)"
    if a >= 60:
        return "large or bold text only"
    if a >= 45:
        return "headlines / non-text only"
    return "insufficient for text"


def _line_tokens(line: str) -> list[str]:
    """Split a batch line, keeping rgb(...) groups intact."""
    if "rgb(" in line.replace(" ", "").lower():
        return re.findall(r"rgb\([^)]*\)|\S+", line)
    return line.replace(",", " ").split()


def iter_pairs(positional: list[str], labels: list[str], path: str | None):
    if path:
        with open(path, encoding="utf-8") as handle:
            for line_no, line in enumerate(handle, 1):
                stripped = line.strip()
                if not stripped or stripped.startswith("# ") or stripped.startswith("//"):
                    continue
                cleaned = _line_tokens(stripped)
                if len(cleaned) < 2:
                    raise ValueError(f"{path}:{line_no}: expected 'fg bg [label]'")
                label = " ".join(cleaned[2:]) or f"line{line_no}"
                yield cleaned[0], cleaned[1], label
        return
    if len(positional) % 2:
        raise ValueError("colors must come in fg/bg pairs")
    for index in range(0, len(positional), 2):
        label = labels[index // 2] if index // 2 < len(labels) else f"pair{index // 2 + 1}"
        yield positional[index], positional[index + 1], label


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="WCAG 2.x contrast ratio and APCA Lc for fg/bg pairs."
    )
    parser.add_argument("colors", nargs="*", help="fg bg fg bg ...")
    parser.add_argument("--file", help="batch file: 'fg bg [label]' per line, # comments")
    parser.add_argument("--label", default="", help="comma separated labels per pair")
    parser.add_argument("--min", type=float, default=4.5, help="WCAG fail threshold")
    parser.add_argument("--json", action="store_true", help="machine readable output")
    args = parser.parse_args(argv)

    labels = [item.strip() for item in args.label.split(",") if item.strip()]
    rows = []
    failures = 0
    try:
        pairs = list(iter_pairs(args.colors, labels, args.file))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not pairs:
        parser.print_help()
        return 2

    for fg_raw, bg_raw, label in pairs:
        try:
            fg = parse_color(fg_raw)
            bg = parse_color(bg_raw)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        ratio = contrast_ratio(fg, bg)
        lc = apca_lc(fg, bg)
        ok = ratio >= args.min
        failures += 0 if ok else 1
        rows.append(
            {
                "label": label,
                "fg": fg_raw,
                "bg": bg_raw,
                "ratio": round(ratio, 2),
                "apca_lc": round(lc, 1),
                "apca_note": apca_note(lc),
                "min": args.min,
                "pass": ok,
            }
        )

    if args.json:
        print(json.dumps({"pairs": rows, "failures": failures}, indent=2))
        return 1 if failures else 0

    width = max([len(r["label"]) for r in rows] + [5])
    w_fg = max([len(r["fg"]) for r in rows] + [2]) + 2
    w_bg = max([len(r["bg"]) for r in rows] + [2]) + 2
    print(f"{'pair':<{width}}  {'fg':<{w_fg}}{'bg':<{w_bg}}{'ratio':>6}  {'Lc':>7}  verdict")
    for row in rows:
        verdict = "PASS" if row["pass"] else f"FAIL (<{row['min']:g})"
        print(
            f"{row['label']:<{width}}  {row['fg']:<{w_fg}}{row['bg']:<{w_bg}}"
            f"{row['ratio']:>6.2f}  {row['apca_lc']:>+7.1f}  {verdict}"
            f"  [{row['apca_note']}]"
        )
    print(
        f"\n{len(rows)} pair(s), {failures} below {args.min:g}:1. "
        "Targets: body 4.5:1, large text and meaningful UI 3:1. "
        "APCA cross-check: body >= 75 Lc (90 preferred)."
    )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
