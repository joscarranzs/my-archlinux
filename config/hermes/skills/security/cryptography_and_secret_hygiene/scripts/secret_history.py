#!/usr/bin/env python3
"""Find secrets in a repo tree and in git history, with the value redacted.

Usage: python3 secret_history.py <repo> [--history] [--max-commits N] [--json]

Patterns cover the common provider shapes (sk-, ghp_/gho_, AKIA, PEM private keys, Slack,
Stripe) plus assigned secrets (`password = "..."`, `api_key: '...'`) with a length floor.
History hits are reported per commit. Nothing is printed in full: 6 leading chars only.
Exit codes: 0 no hits, 1 hits found, 2 unreadable path. Stdlib only; never writes.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

PATTERNS = [
    ("openai", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("github", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("aws", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("pem", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("slack", re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}")),
    ("stripe", re.compile(r"(?:sk|rk)_live_[A-Za-z0-9]{16,}")),
    ("assigned", re.compile(r"(?i)(?:password|passwd|secret|api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*['\"][^'\"\s]{12,}['\"]")),
]
SKIP_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".pdf", ".woff", ".woff2", ".ttf", ".ico", ".zip"}
SAFE_HINTS = ("example", "sample", "placeholder", "dummy", "changeme", "your-", "xxxx")


def redact(text: str) -> str:
    return text[:6] + "...redacted"


def classify(value: str) -> str:
    low = value.lower()
    if any(hint in low for hint in SAFE_HINTS):
        return "placeholder"
    return "live"


def scan_text(text: str, where: str):
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if len(line) > 1000:
            continue
        for kind, pattern in PATTERNS:
            match = pattern.search(line)
            if not match:
                continue
            hits.append({
                "where": where, "line": lineno, "kind": kind,
                "class": classify(match.group(0)), "value": redact(match.group(0)),
            })
    return hits


def tree_hits(root: Path):
    hits = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() in SKIP_EXT:
            continue
        if any(part in {".git", "node_modules", ".venv", "dist"} for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for hit in scan_text(text, str(path.relative_to(root))):
            hit["scope"] = "tree"
            hits.append(hit)
    return hits


def history_hits(root: Path, max_commits: int):
    cmd = ["git", "-C", str(root), "log", "--all", "-p", "--no-color", f"-{max_commits}"]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return []
    if res.returncode != 0:
        return []
    hits, commit, path = [], "?", "?"
    for raw in res.stdout.splitlines():
        if raw.startswith("commit "):
            commit = raw.split()[1][:12]
        elif raw.startswith("+++ b/"):
            path = raw[6:]
        elif raw.startswith("+") and not raw.startswith("+++"):
            for hit in scan_text(raw[1:], path):
                hit.update({"scope": "history", "commit": commit})
                hits.append(hit)
    return hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--history", action="store_true")
    ap.add_argument("--max-commits", type=int, default=500)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    root = Path(args.repo).expanduser().resolve()
    if not root.is_dir():
        print(f"FAIL  {root}: not a directory", file=sys.stderr)
        return 2

    hits = tree_hits(root)
    if args.history:
        hits.extend(history_hits(root, args.max_commits))

    live = [h for h in hits if h["class"] == "live"]
    if args.json:
        print(json.dumps({"repo": str(root), "count": len(hits), "live": len(live), "findings": hits}, indent=2))
        return 1 if hits else 0

    for hit in hits:
        where = f"{hit.get('commit', '-')}:{hit['where']}:{hit['line']}"
        print(f"{hit['class']:<11} {hit['kind']:<9} {where}  {hit['value']}")
    print(f"\n{len(hits)} hits, {len(live)} classified live (rotation required, not deletion)")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
