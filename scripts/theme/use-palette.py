#!/usr/bin/env python3
"""Switch the desktop between the palette variants in theme/palettes/.

theme/colors.json stays the *active* palette: the generator, the contrast report
and every note in docs/design-system.md read that one file. A variant is a
complete palette in the same shape, so switching is a copy plus a regeneration —
never a merge, and never a second place where a colour lives.

    ./scripts/theme/use-palette.py --list        # variants and which is live
    ./scripts/theme/use-palette.py farline-dark  # make it the active palette

The candidate is graded *before* the desktop moves: contrast-report.py runs on
the freshly written colors.json, and a palette that misses a target is rolled
back instead of leaving a desktop that is half-recoloured and half-legible.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PALETTES = ROOT / "theme" / "palettes"
COLORS = ROOT / "theme" / "colors.json"
APPLY = ROOT / "scripts" / "theme" / "apply-theme.py"
REPORT = ROOT / "scripts" / "theme" / "contrast-report.py"

# The herdr app and the Hermes skin both key their theme by palette name, so the
# two hand-owned pointers have to follow the palette or they keep selecting a
# file the generator just retired.
HERDR_SETTINGS = (
    Path.home() / ".config" / "herdr-app" / "settings.json",
    ROOT / "config" / "herdr-app" / "settings.json",
)
HERMES_CONFIG = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes") / "config.yaml"


def die(message: str) -> None:
    print(f"use-palette: {message}", file=sys.stderr)
    raise SystemExit(1)


def variants() -> list[dict]:
    found = []
    for path in sorted(PALETTES.glob("*.json")):
        data = json.loads(path.read_text())
        found.append({
            "path": path,
            "name": data.get("name", path.stem),
            "mode": data.get("mode"),
            "description": data.get("description", ""),
        })
    return found


def active_name() -> str:
    return json.loads(COLORS.read_text()).get("name", "?")


def list_variants() -> None:
    live = active_name()
    width = max(len(v["name"]) for v in variants()) if variants() else 8
    for v in variants():
        mark = "*" if v["name"] == live else " "
        print(f"{mark} {v['name']:<{width}}  {v['mode']:<5}  {v['description']}")
    print(f"\nactive: {live}  ({COLORS.relative_to(ROOT)})")


def family(name: str) -> tuple[str, str | None]:
    for suffix in ("-dark", "-light"):
        if name.endswith(suffix):
            return name[: -len(suffix)], suffix
    return name, None


def update_herdr(name: str) -> None:
    """Point herdr at this palette, and at both rungs of its family when they exist."""
    root, suffix = family(name)
    exists = {v["name"] for v in variants()}
    dark = f"{root}-dark" if f"{root}-dark" in exists else name
    light = f"{root}-light" if f"{root}-light" in exists else name
    mode = json.loads((PALETTES / f"{name}.json").read_text())["mode"]
    for path in HERDR_SETTINGS:
        if not path.exists():
            print(f"use-palette: {path} absent, skipped", file=sys.stderr)
            continue
        settings = json.loads(path.read_text())
        settings["appearance"] = mode
        settings.setdefault("theme", {})
        settings["theme"]["dark"] = dark
        settings["theme"]["light"] = light
        path.write_text(json.dumps(settings, indent=2) + "\n")
        print(f"Wrote {path}  (theme {mode}: {settings['theme'][mode]})")


def update_hermes_skin(name: str) -> None:
    if not HERMES_CONFIG.exists():
        print(f"use-palette: {HERMES_CONFIG} absent, skin not switched", file=sys.stderr)
        return
    text = HERMES_CONFIG.read_text()
    new_text, count = re.subn(r"(?m)^(\s*)skin:\s*\S+.*$", rf"\1skin: {name}", text)
    if count != 1:
        print(f"use-palette: {HERMES_CONFIG} has {count} live `skin:` lines, "
              "left untouched", file=sys.stderr)
        return
    HERMES_CONFIG.write_text(new_text)
    print(f"Wrote {HERMES_CONFIG}  (skin: {name})")


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-l", "--list"):
        list_variants()
        return 0

    name = argv[0]
    path = PALETTES / f"{name}.json"
    if not path.exists():
        die(f"no such variant: {name} (see --list)")
    data = json.loads(path.read_text())
    if data.get("name") != name:
        die(f"{path.name} declares name '{data.get('name')}', expected '{name}'")
    if data.get("mode") not in ("dark", "light"):
        die(f"{name} must declare \"mode\": \"dark\" or \"light\"")
    for group in ("surface", "text", "accent", "onAccent", "signal", "ansi", "reading"):
        if group not in data:
            die(f"{name} is missing the '{group}' group")

    previous = COLORS.read_text()
    previous_name = active_name()
    # Atomic enough for every watcher on this box: write beside, then rename.
    tmp = COLORS.with_name(f".{COLORS.name}.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, COLORS)

    # Gate first: a palette that misses a contrast target never reaches the
    # desktop, so switching back is a no-op instead of a repair.
    graded = subprocess.run([sys.executable, str(REPORT)], capture_output=True, text=True)
    sys.stdout.write(graded.stdout)
    if graded.returncode != 0:
        COLORS.write_text(previous)
        sys.stderr.write(graded.stderr)
        die(f"{name} is under target; kept {previous_name}")

    # The generator is the second gate: a palette can pass every contrast pair and
    # still trip a template check (a role that the QML gate refuses). Either way the
    # palette never half-lands: colors.json goes back and the desktop keeps the
    # colours it was already wearing.
    applied = subprocess.run([sys.executable, str(APPLY)], capture_output=True, text=True)
    sys.stdout.write(applied.stdout)
    if applied.returncode != 0:
        COLORS.write_text(previous)
        sys.stderr.write(applied.stderr)
        die(f"apply-theme.py refused {name}; kept {previous_name}")

    update_herdr(name)
    update_hermes_skin(name)
    print(f"\nActive palette: {name} ({data['mode']}) — was {previous_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
