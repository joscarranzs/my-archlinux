#!/usr/bin/env python3
"""Audit WCAG 2.x contrast ratios for pairs of design tokens.

Usage:
    python3 contrast_audit.py tokens.json pairs.json

*tokens.json* is a DTCG-style nested object (tokens carry `$value`; color values may be
hex strings, DTCG color objects with `hex` or `components`, or `rgb(...)` strings).
Aliases of the form `{path.to.token}` are resolved recursively.

*pairs.json* is `{"pairs": [{"fg": "dot.path", "bg": "dot.path", "kind": "text"|"large"|"non-text"|"focus", "note": "optional"}]}`.

Thresholds: text 4.5, large 3.0, non-text 3.0, focus 3.0. Ratios are never rounded
before comparison (WCAG treats them as thresholds). Exit code 1 if any pair fails.
"""
from __future__ import annotations

import json
import re
import sys

THRESHOLDS = {"text": 4.5, "large": 3.0, "non-text": 3.0, "focus": 3.0}
HEX_RE = re.compile(r"^#([0-9a-fA-F]{3,8})$")
RGB_RE = re.compile(r"^rgba?\(([^)]+)\)$")


def load_tokens(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def get_node(tokens: dict, dotted: str):
    node = tokens
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(dotted)
        node = node[part]
    return node


def resolve(tokens: dict, dotted: str, seen: tuple[str, ...] = ()):
    if dotted in seen:
        raise ValueError(f"alias cycle at {dotted}")
    node = get_node(tokens, dotted)
    if isinstance(node, dict) and "$value" in node:
        node = node["$value"]
    if isinstance(node, str):
        stripped = node.strip()
        if stripped.startswith("{") and stripped.endswith("}"):
            return resolve(tokens, stripped[1:-1].strip(), seen + (dotted,))
    return node


def parse_channel(value: str) -> float:
    value = value.strip()
    if value.endswith("%"):
        return float(value[:-1]) / 100.0
    return float(value) / 255.0


def parse_color(value) -> tuple[float, float, float, float]:
    """Return (r, g, b, alpha) with channels in 0..1."""
    if isinstance(value, dict):
        alpha = float(value.get("alpha", 1))
        if value.get("colorSpace", "srgb") != "srgb":
            raise ValueError(f"unsupported colour space: {value.get('colorSpace')}")
        if "components" in value:
            comps = [float(c) for c in value["components"]]
            if len(comps) == 4 and "alpha" not in value:
                return comps[0], comps[1], comps[2], comps[3]
            if len(comps) != 3:
                raise ValueError(f"expected 3 components, got {len(comps)}")
            return comps[0], comps[1], comps[2], alpha
        if "hex" in value:
            return parse_color(value["hex"])
        raise ValueError(f"colour object lacks components and hex: {value}")
    if isinstance(value, str):
        text = value.strip()
        m = HEX_RE.match(text)
        if m:
            digits = m.group(1)
            if len(digits) in (3, 4):
                digits = "".join(ch * 2 for ch in digits)
            if len(digits) == 6:
                digits += "FF"
            if len(digits) != 8:
                raise ValueError(f"bad hex: {text}")
            r, g, b, a = (int(digits[i : i + 2], 16) for i in range(0, 8, 2))
            return r / 255.0, g / 255.0, b / 255.0, a / 255.0
        m = RGB_RE.match(text)
        if m:
            body = m.group(1).replace("/", " ").replace(",", " ")
            parts = [p for p in body.split() if p]
            if len(parts) == 3:
                parts.append("1")
            if len(parts) != 4:
                raise ValueError(f"bad rgb(): {text}")
            r, g, b = (parse_channel(p) for p in parts[:3])
            alpha = float(parts[3][:-1]) / 100.0 if parts[3].endswith("%") else float(parts[3])
            return r, g, b, alpha
    raise ValueError(f"unsupported colour value: {value!r}")


def composite(fg: tuple[float, float, float, float], bg: tuple[float, float, float]) -> tuple[float, float, float]:
    if fg[3] >= 1.0:
        return fg[0], fg[1], fg[2]
    r = fg[0] * fg[3] + bg[0] * (1 - fg[3])
    g = fg[1] * fg[3] + bg[1] * (1 - fg[3])
    b = fg[2] * fg[3] + bg[2] * (1 - fg[3])
    return r, g, b


def luminance(rgb: tuple[float, float, float]) -> float:
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg_raw, bg_raw) -> float:
    fg = parse_color(fg_raw)
    bg = parse_color(bg_raw)
    bg_flat = composite(bg, (1.0, 1.0, 1.0))
    fg_flat = composite(fg, bg_flat)
    l1, l2 = luminance(fg_flat), luminance(bg_flat)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("Usage: python3 contrast_audit.py tokens.json pairs.json", file=sys.stderr)
        return 2
    tokens = load_tokens(argv[1])
    with open(argv[2], encoding="utf-8") as fh:
        spec = json.load(fh)
    failures = 0
    rows = spec.get("pairs", [])
    for row in rows:
        kind = row.get("kind", "text")
        if kind not in THRESHOLDS:
            print(f"ERROR unknown kind {kind!r} for {row}", file=sys.stderr)
            return 2
        try:
            fg = resolve(tokens, row["fg"])
            bg = resolve(tokens, row["bg"])
            ratio = contrast_ratio(fg, bg)
        except (KeyError, ValueError) as exc:
            print(f"ERROR {row.get('fg')} on {row.get('bg')}: {exc}", file=sys.stderr)
            return 2
        limit = THRESHOLDS[kind]
        ok = ratio >= limit
        failures += 0 if ok else 1
        note = f"  ({row['note']})" if row.get("note") else ""
        print(f"{'PASS' if ok else 'FAIL'} {ratio:5.2f}:1  needs {limit}:1  {kind:8s} {row['fg']} on {row['bg']}{note}")
    print(f"\n{len(rows)} pair(s) checked, {failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
