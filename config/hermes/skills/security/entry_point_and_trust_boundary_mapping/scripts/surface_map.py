#!/usr/bin/env python3
"""Inventory entry points by kind, for a trust-boundary map.

Usage: python3 surface_map.py <repo> [--json] [--max N]

Heuristic, regex-based: it proposes surfaces with file:line so a human can classify them.
It does not prove reachability and does not judge auth. Stdlib only.
Exit codes: 0 ok, 2 unreadable path.
"""

import argparse
import json
import re
import sys
from pathlib import Path

EXCLUDE = {".git", "node_modules", "dist", "build", "__pycache__", ".venv", "vendor", "target", "coverage"}
EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rb", ".php", ".java", ".rs", ".ex", ".cs"}

PATTERNS = [
    ("http", re.compile(
        r"@(?:app|router|bp|api)\.(?:route|get|post|put|patch|delete)\w*\("
        r"|\b(?:app|router|r)\.(?:get|post|put|patch|delete)\("
        r"|HandleFunc\(|http\.HandleFunc"
        r"|Route::(?:get|post|put|delete)"
        r"|routes\.(?:get|post|put|delete)"
    )),
    ("graphql", re.compile(
        r"type\s+(?:Query|Mutation)\b"
        r"|@(?:Query|Mutation)Mapping"
        r"|GraphQLSchema\("
        r"|resolve_\w+\("
    )),
    ("websocket", re.compile(
        r"@\w*\.websocket"
        r"|WebSocketHandler"
        r"|\bws\.on\("
        r"|socket\.on\("
    )),
    ("upload", re.compile(
        r"File\(\s*"
        r"|UploadFile"
        r"|multer\("
        r"|multipart"
        r"|request\.files"
    )),
    ("cli", re.compile(
        r"argparse\.ArgumentParser"
        r"|click\.command"
        r"|@click\.option"
        r"|typer\.Typer"
        r"|cobra\.Command"
        r"|yargs\("
    )),
    ("queue", re.compile(
        r"@\w*\.task"
        r"|celery\.task"
        r"|@shared_task"
        r"|consumer\.on\("
        r"|@RabbitListener"
        r"|@KafkaListener"
    )),
]


def files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in EXT:
            continue
        if any(part in EXCLUDE for part in path.parts):
            continue
        yield path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max", type=int, default=200)
    args = ap.parse_args()

    root = Path(args.repo).expanduser()
    if not root.exists():
        print(f"FAIL  {root}: no such path", file=sys.stderr)
        return 2
    if root.is_file():
        root = root.parent

    found = []
    for path in files(root):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, 1):
            if len(line) > 400:
                continue
            for kind, pattern in PATTERNS:
                if pattern.search(line):
                    found.append({
                        "kind": kind,
                        "file": str(path.relative_to(root)),
                        "line": lineno,
                        "code": line.strip()[:140],
                    })
                    break

    counts = {}
    for item in found:
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1

    if args.json:
        print(json.dumps({"root": str(root), "counts": counts, "entry_points": found}, indent=2))
        return 0

    print(f"repo    {root}")
    print("counts  " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    for item in found[: args.max]:
        print(f"  {item['kind']:<9} {item['file']}:{item['line']:<5} {item['code'][:90]}")
    if len(found) > args.max:
        print(f"  ... {len(found) - args.max} more (--max / --json)")
    if not found:
        print("no entry points matched; check that this is the source tree and the extensions are supported")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
