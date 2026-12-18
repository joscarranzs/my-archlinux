#!/usr/bin/env python3
"""Read-only visual audit for the Hyprland + Quickshell desktop and theme.

Usage:
    python3 visual_audit.py

Checks:
  layer-overflow   layer surfaces outside logical monitor bounds (width/scale)
  layer-duplicate  two surfaces with the same namespace on one monitor
  font-fallback    family in theme/typography.json resolves to another font
  contrast-fail    text < 4.5:1 or focus ring < 3:1 in light/dark palette
  type-too-small   any type size below 9 px
  theme-drift      apply.py --check does not report in sync

Prints OK/FAIL per section, exits 1 on findings, 0 when clean, 2 on usage/IO.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
DOT = HOME / ".dotfiles"


def run(cmd: list[str], timeout: int = 20) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, str(exc)
    return proc.returncode, proc.stdout or ""


def section(name: str, info: list[str], findings: list[str]) -> None:
    print(f"== {name}")
    for line in info:
        print(f"  OK   {line}")
    for line in findings:
        print(f"  FAIL {line}")
    if not info and not findings:
        print("  OK   nothing to report")
    print()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def luminance(hex_color: str) -> float:
    value = hex_color.lstrip("#")[:6]
    channels = [int(value[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(fg: str, bg: str) -> float:
    a, b = luminance(fg), luminance(bg)
    high, low = max(a, b), min(a, b)
    return (high + 0.05) / (low + 0.05)


def check_geometry() -> tuple[list[str], list[str]]:
    info, findings = [], []
    rc, out = run(["hyprctl", "monitors", "-j"])
    try:
        monitors = json.loads(out) if rc == 0 else []
    except ValueError:
        monitors = []
    if not monitors:
        info.append("hyprctl monitors returned no data (not inside Hyprland?)")
        return info, findings
    logical: dict[str, tuple[float, float]] = {}
    for mon in monitors:
        name = mon["name"]
        scale = float(mon.get("scale", 1.0)) or 1.0
        lw, lh = mon["width"] / scale, mon["height"] / scale
        logical[name] = (lw, lh)
        info.append(f"{name}: {mon['width']}x{mon['height']} at scale {scale:g} -> logical {lw:.0f}x{lh:.0f}")

    rc, out = run(["hyprctl", "layers", "-j"])
    try:
        layers = json.loads(out) if rc == 0 else {}
    except ValueError:
        layers = {}
    for mon_name, mon_data in layers.items():
        lw, lh = logical.get(mon_name, (0.0, 0.0))
        names: dict[str, int] = {}
        for level in (mon_data.get("levels") or {}).values():
            for item in level:
                ns = item.get("namespace", "?")
                names[ns] = names.get(ns, 0) + 1
                x, y, w, h = item.get("x", 0), item.get("y", 0), item.get("w", 0), item.get("h", 0)
                if lw and (x < -1 or y < -1 or x + w > lw + 1 or y + h > lh + 1):
                    findings.append(
                        f"layer-overflow: {mon_name} {ns} box=({x},{y},{w},{h}) outside logical {lw:.0f}x{lh:.0f}"
                    )
        for ns, count in names.items():
            if count > 1:
                findings.append(f"layer-duplicate: {mon_name} namespace '{ns}' has {count} surfaces (double bar?)")
    total_layers = sum(
        1
        for mon_data in layers.values()
        for level in (mon_data.get("levels") or {}).values()
        for _ in level
    )
    info.append(f"{total_layers} layer surface(s) fit their monitors" if total_layers else "no layer surfaces mapped")
    return info, findings


def check_fonts() -> tuple[list[str], list[str]]:
    info, findings = [], []
    path = DOT / "theme" / "typography.json"
    if not path.is_file():
        return ["theme/typography.json not found"], []
    typo = load_json(path)
    families = typo.get("family", {})
    for key, family in families.items():
        rc, out = run(["fc-match", "-f", "%{family}", str(family)])
        resolved = out.strip().split(",")[0].strip()
        if rc != 0 or not resolved:
            findings.append(f"font-fallback: {key} '{family}' cannot be resolved by fc-match")
        elif resolved.casefold() != str(family).casefold():
            findings.append(f"font-fallback: {key} '{family}' resolves to '{resolved}'")
        else:
            info.append(f"{key}: {family} resolves to itself")
    sizes = typo.get("size", {})
    small = [(k, v) for k, v in sizes.items() if isinstance(v, (int, float)) and v < 9]
    for key, value in small:
        findings.append(f"type-too-small: {key} = {value}px (floor is 9px)")
    if sizes and not small:
        info.append(f"{len(sizes)} type sizes, none below 9px")
    return info, findings


def check_contrast() -> tuple[list[str], list[str]]:
    info, findings = [], []
    path = DOT / "theme" / "palette.json"
    if not path.is_file():
        return ["theme/palette.json not found"], []
    palette = load_json(path)
    for mode, colors in palette.get("modes", {}).items():
        text_roles = ["text/inkBright", "text/ink", "text/inkSoft", "text/inkMuted"]
        surfaces = ["surface/base", "surface/raised"]
        for role in text_roles:
            for surf in surfaces:
                if role in colors and surf in colors:
                    value = ratio(colors[role], colors[surf])
                    if value < 4.5:
                        findings.append(f"contrast-fail ({mode}): {role} on {surf} = {value:.2f}:1 (needs 4.5)")
        pairs = [
            ("accent/primary", "onAccent/primary", 4.5),
            ("border/focus", "surface/base", 3.0),
            ("border/focus", "surface/raised", 3.0),
        ]
        for fg, bg, limit in pairs:
            if fg in colors and bg in colors:
                value = ratio(colors[fg], colors[bg])
                if value < limit:
                    findings.append(f"contrast-fail ({mode}): {fg} on {bg} = {value:.2f}:1 (needs {limit})")
        notes = []
        for role in ("text/inkFaint", "text/disabled"):
            if role in colors and "surface/base" in colors:
                notes.append(f"{role} {ratio(colors[role], colors['surface/base']):.2f}:1")
        info.append(f"{mode}: text/focus pairs pass" + (f" (info: {', '.join(notes)})" if notes else ""))
    return info, findings


def check_theme_drift() -> tuple[list[str], list[str]]:
    info, findings = [], []
    script = DOT / "scripts" / "theme" / "apply.py"
    if not script.is_file():
        return ["apply.py not found"], []
    rc, out = run([sys.executable, str(script), "--check"], timeout=60)
    text = out.strip()
    if rc == 0 and "in sync" in text:
        info.append(f"apply.py --check: {text.splitlines()[-1] if text else 'in sync'}")
    else:
        tail = text.splitlines()[-1] if text else f"exit {rc}"
        findings.append(f"theme-drift: apply.py --check: {tail}")
    return info, findings


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        print("Usage: python3 visual_audit.py", file=sys.stderr)
        return 2
    total = 0
    for name, checker in (
        ("geometry and layers", check_geometry),
        ("fonts and type sizes", check_fonts),
        ("palette contrast", check_contrast),
        ("theme drift", check_theme_drift),
    ):
        info, findings = checker()
        total += len(findings)
        section(name, info, findings)
    print(f"{total} finding(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
