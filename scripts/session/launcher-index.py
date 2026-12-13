#!/usr/bin/env python3
"""Desktop-entry index for the Quickshell launcher.

Quickshell 0.3.2 ships no DesktopEntries module, so the index is built here and
handed to QML as one JSON blob. Usage counts live in a separate state file so a
re-render or a package update never loses frecency.

    launcher-index.py list           -> {"total": N, "apps": [...]}
    launcher-index.py record <id>    -> bumps the launch counter for <id>
    launcher-index.py check          -> prints the count and validates the JSON

Only what the launcher draws is extracted: the name, the command, the icon name
and one short category tag. `Terminal=true` entries are skipped: the launcher
has no terminal surface to hand them to yet.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
import time
from pathlib import Path

STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "quickshell/launcher-usage.json"

# XDG categories are a deep hierarchy; the launcher shows one word on the right
# rail, so the first match wins. Order matters: a browser is also a Network app.
TAGS = [
    ("WebBrowser", "WEB"),
    ("Email", "MAIL"),
    ("FileManager", "FILES"),
    ("Graphics", "DESIGN"),
    ("Photography", "PHOTO"),
    ("AudioVideo", "VIDEO"),
    ("Audio", "AUDIO"),
    ("Player", "MEDIA"),
    ("Development", "DEV"),
    ("Office", "OFFICE"),
    ("TextEditor", "EDITOR"),
    ("Game", "GAME"),
    ("Network", "NETWORK"),
    ("Settings", "SYSTEM"),
    ("System", "SYSTEM"),
    ("Utility", "TOOLS"),
]

# Field codes are the desktop spec's placeholders for arguments the launcher does
# not have: %U/%u are URLs, %f/%F files, %i the icon, %c the localised name and
# %k the path to the entry itself. A literal %U reaching the command is a file
# path, which is how `nautilus --new-window %U` ended up looking for a file named
# "%U" in the launcher's own working directory.
FIELD_CODES = {"%f", "%F", "%u", "%U", "%i", "%c", "%k", "%d", "%D", "%n", "%N", "%v", "%m"}


def command_argv(command: str, icon: str, desktop_path: str, name: str) -> list[str]:
    argv: list[str] = []
    for token in shlex.split(command):
        if token in FIELD_CODES:
            if token == "%i" and icon:
                argv += ["--icon", icon]
            elif token == "%c":
                argv.append(name)
            elif token == "%k":
                argv.append(desktop_path)
            continue
        stripped = re.sub(r"%[fFuU]", "", token)
        if stripped:
            argv.append(stripped)
    return argv


DESKTOP_DIRS = [
    Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "applications",
    *[Path(p) / "applications" for p in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")],
]

# Icon lookup happens here, not in QML, on purpose: Qt caches the icon theme
# index per process, so a launcher that started before `pacman -U` brought a new
# app keeps drawing the fallback glyph until it restarts. Resolving the file on
# every `list` — the launcher already reruns it on each open — makes a new icon
# appear on the next open, and keeps that true for apps installed later.
ICON_DIRS = [
    Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "icons",
    *[Path(p) / "icons" for p in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")],
]
PIXMAP_DIRS = [
    Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "pixmaps",
    *[Path(p) / "pixmaps" for p in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")],
]
# Big rasters first, then the vector, then the small ones: a 512 px PNG is what
# the panel wants to draw, and an SVG is only better than a 16 px icon.
ICON_SIZES = ["512x512", "256x256", "128x128", "96x96", "64x64", "scalable", "48x48", "32x32", "24x24", "22x22", "16x16"]
ICON_EXTS = ["png", "svg", "xpm"]


def icon_file(icon: str) -> str:
    """Absolute path of an entry's icon file, or "" when nothing matches.

    hicolor first — it is the theme every package installs into — then the other
    themes in the search path, largest raster before the vector, because a
    downscaled 256 beats an SVG the panel would have to rasterise on open.
    """
    if not icon:
        return ""
    candidate = Path(icon)
    if candidate.is_absolute():
        return str(candidate) if candidate.is_file() else ""
    name, _, ext = icon.rpartition(".")
    stems = [icon] if ext in ICON_EXTS else [f"{icon}.{e}" for e in ICON_EXTS]
    themes = []
    for base in ICON_DIRS:
        if base.is_dir():
            hicolor = base / "hicolor"
            if hicolor.is_dir():
                themes.append(hicolor)
            themes += [d for d in sorted(base.iterdir()) if d.is_dir() and d.name != "hicolor"]
    for theme in themes:
        for size in ICON_SIZES:
            for stem in stems:
                path = theme / size / "apps" / stem
                if path.is_file():
                    return str(path)
        # Some themes keep the app icons flat instead of one directory per size.
        for stem in stems:
            path = theme / "apps" / stem
            if path.is_file():
                return str(path)
    for stem in stems:
        for base in PIXMAP_DIRS:
            path = base / stem
            if path.is_file():
                return str(path)
    return ""


def tag_for(categories: str, name: str) -> str:
    words = {c.strip() for c in categories.split(";") if c.strip()}
    for key, tag in TAGS:
        if key in words:
            return tag
    if name.lower() in {"alacritty", "kitty", "foot", "wezterm"}:
        return "TERM"
    return "TOOLS"


def parse_entry(path: Path) -> dict | None:
    entry: dict[str, str] = {}
    section = ""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            continue
        if section != "Desktop Entry" or "=" not in line:
            continue
        key, _, value = line.partition("=")
        # Localized keys (Name[es]) are skipped: the launcher runs in English and
        # mixing languages in one column reads as a bug.
        if "[" not in key:
            entry[key.strip()] = value.strip()
    if entry.get("Type", "Application") != "Application":
        return None
    if entry.get("Hidden", "").lower() == "true" or entry.get("NoDisplay", "").lower() == "true":
        return None
    if entry.get("Terminal", "").lower() == "true":
        return None
    name, command = entry.get("Name"), entry.get("Exec")
    if not name or not command:
        return None
    icon = entry.get("Icon", "")
    argv = command_argv(command, icon, str(path), name)
    if not argv:
        return None
    return {
        "id": path.name.removesuffix(".desktop"),
        "name": name,
        "argv": argv,
        "icon": icon,
        "iconFile": icon_file(icon),
        "tag": tag_for(entry.get("Categories", ""), name),
        "comment": entry.get("Comment", ""),
    }


def load_usage() -> dict:
    try:
        return json.loads(STATE.read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def save_usage(usage: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(usage, indent=2))
    tmp.replace(STATE)


def build() -> list[dict]:
    seen: dict[str, dict] = {}
    # First directory wins, which is XDG's precedence rule: DESKTOP_DIRS is
    # ordered XDG_DATA_HOME first, so ~/.local/share/applications overrides
    # /usr/share for the same desktop id. Iterating these in reverse took the
    # package's entry and silently ignored a user override.
    for directory in DESKTOP_DIRS:
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.desktop")):
            if path.name in seen:
                continue
            entry = parse_entry(path)
            if entry:
                seen[path.name] = entry
    usage = load_usage()
    apps = list(seen.values())
    for app in apps:
        record = usage.get(app["id"], {})
        app["launches"] = int(record.get("n", 0))
        app["last"] = int(record.get("t", 0))
    apps.sort(key=lambda a: (-a["launches"], a["name"].lower()))
    return apps


def main(argv: list[str]) -> int:
    command = argv[1] if len(argv) > 1 else "list"
    if command == "list":
        apps = build()
        print(json.dumps({"total": len(apps), "apps": apps}, ensure_ascii=False))
        return 0
    if command == "record" and len(argv) > 2:
        usage = load_usage()
        record = usage.setdefault(argv[2], {"n": 0, "t": 0})
        record["n"] = int(record.get("n", 0)) + 1
        record["t"] = int(time.time())
        save_usage(usage)
        return 0
    if command == "check":
        apps = build()
        names = [a["name"] for a in apps]
        assert len(names) == len(set(names)), "duplicate names in the index"
        assert all(a["argv"] for a in apps), "entry without a command"
        print(json.dumps({"total": len(apps), "first": names[:8]}, ensure_ascii=False))
        return 0
    print(__doc__.strip().splitlines()[0], file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
