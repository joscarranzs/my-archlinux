#!/usr/bin/env python3
"""Assert that named theme tokens reached a generated surface.

Usage:
  token_sync.py --theme theme/colors.json --list
  token_sync.py --theme theme/colors.json --key surface.border --key accent.primary \
                --check config/hypr/theme.lua config/quickshell/Appearance.qml

Only the keys you name are asserted. Completeness is not checkable here: a Hyprland theme
file owns two colours by design, and a terminal theme emits a 256-colour cube. Use
`apply-theme.py --check` for "is everything regenerated".
Exit codes: 0 every named token found in every target, 1 missing, 2 bad input.
"""

import argparse
import json
import sys
from pathlib import Path

HEX_RE = None


def resolve(data, dotted: str):
    node = data
    for part in dotted.split("."):
        if isinstance(node, list):
            try:
                node = node[int(part)]
                continue
            except (ValueError, IndexError):
                return None
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def walk(obj, prefix=""):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield from walk(value, f"{prefix}{key}.")
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            yield from walk(value, f"{prefix}{idx}.")
    else:
        yield prefix.rstrip("."), obj


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--theme", nargs="+", required=True)
    ap.add_argument("--key", action="append", default=[])
    ap.add_argument("--check", nargs="+")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    merged, source_of = {}, {}
    for path_str in args.theme:
        path = Path(path_str).expanduser()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"FAIL  cannot read {path}: {exc}", file=sys.stderr)
            return 2
        for key, value in walk(data):
            if key in {"name", "description", "source", "mode", "author", "license"}:
                continue
            merged[key] = value
            source_of[key] = path.name

    if args.list or not args.key:
        for key in sorted(merged):
            print(f"{key:32} {merged[key]}")
        if not args.key:
            print("\npass --key <path> --check <files...> to assert values", file=sys.stderr)
        return 0

    expected = []
    for key in args.key:
        value = merged.get(key)
        if value is None:
            near = [k for k in merged if key.split(".")[-1] in k][:5]
            print(f"FAIL  key {key!r} not in {', '.join(a for a in args.theme)}; close: {near}", file=sys.stderr)
            return 2
        expected.append((key, str(value)))

    if not args.check:
        for key, value in expected:
            print(f"{key:32} {value}  ({source_of[key]})")
        return 0

    drift = 0
    for target_str in args.check:
        target = Path(target_str).expanduser()
        if not target.is_file():
            print(f"FAIL  {target}: not a file", file=sys.stderr)
            return 2
        text = target.read_text(encoding="utf-8", errors="replace").lower()
        missing = [(key, value) for key, value in expected if value.lower() not in text]
        drift += bool(missing)
        print(f"{'OK' if not missing else 'DRIFT':<5} {target}  {len(expected) - len(missing)}/{len(expected)} tokens")
        for key, value in missing:
            print(f"        missing {value} ({key})")
    return 1 if drift else 0


if __name__ == "__main__":
    raise SystemExit(main())
