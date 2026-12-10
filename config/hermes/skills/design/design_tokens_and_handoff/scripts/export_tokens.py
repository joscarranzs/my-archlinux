#!/usr/bin/env python3
"""Generate CSS custom properties and a markdown table from tokens.json.

Usage: python3 export_tokens.py --json tokens.json [--css out.css] [--md out.md]

Nested keys flatten to dot paths: {"color": {"surface": {"raised": "#fff"}}} becomes
--color-surface-raised. Values keep their unit as written ("16px", "0.5rem", 16).
Exit codes: 0 ok, 2 unreadable or empty token file. Stdlib only.
"""

import argparse
import json
import re
import sys
from pathlib import Path


def flatten(obj, prefix=""):
    items = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            name = f"{prefix}{key}"
            if isinstance(value, dict):
                items.extend(flatten(value, f"{name}."))
            elif not isinstance(value, (list, dict)):
                items.append((name, value))
    return items


def kebab(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace(".", "-")).strip("-")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", required=True)
    ap.add_argument("--css")
    ap.add_argument("--md")
    ap.add_argument("--prefix", default="")
    args = ap.parse_args()

    path = Path(args.json).expanduser()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL  cannot read {path}: {exc}", file=sys.stderr)
        return 2

    tokens = flatten(data)
    if not tokens:
        print(f"FAIL  {path} has no scalar values", file=sys.stderr)
        return 2

    css_lines = ["/* generated from %s - do not edit by hand */" % path.name, ":root {"]
    md_lines = ["| Token | Value |", "|---|---|"]
    for name, value in tokens:
        var = f"--{kebab(args.prefix + name)}"
        css_lines.append(f"  {var}: {value};")
        md_lines.append(f"| `{var}` | `{value}` |")
    css_lines.append("}")

    css = "\n".join(css_lines) + "\n"
    md = "\n".join(md_lines) + "\n"
    if args.css:
        Path(args.css).parent.mkdir(parents=True, exist_ok=True)
        Path(args.css).write_text(css, encoding="utf-8")
        print(f"wrote {args.css}  ({len(tokens)} tokens)")
    else:
        print(css)
    if args.md:
        Path(args.md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md).write_text(md, encoding="utf-8")
        print(f"wrote {args.md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
