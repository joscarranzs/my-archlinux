#!/usr/bin/env python3
"""Audit symlink-based dotfiles: expected links, wrong targets, nested links.

Usage: python3 stow_audit.py <repo-config-dir> [--home DIR] [--json]

For every top-level entry in the repo config dir it expects <home>/.config/<name> to be a
symlink to it. Reports: ok, wrong target, real directory (copy instead of link), missing,
and nested links (a directory containing a link named like itself, the `ln -sfn` trap).
Exit codes: 0 clean, 1 problems, 2 unreadable path. Read-only.
"""

import argparse
import json
import os
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_config")
    ap.add_argument("--home", default=str(Path.home()))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ignore", default="", help="comma-separated entry names to skip")
    args = ap.parse_args()

    repo = Path(args.repo_config).expanduser().resolve()
    home = Path(args.home).expanduser()
    if not repo.is_dir():
        print(f"FAIL  {repo}: not a directory", file=sys.stderr)
        return 2
    live_root = home / ".config"
    if not live_root.is_dir():
        print(f"FAIL  {live_root}: not a directory", file=sys.stderr)
        return 2

    ignored = {name.strip() for name in args.ignore.split(",") if name.strip()}
    rows, problems = [], []
    for entry in sorted(repo.iterdir()):
        if entry.name.startswith(".") or entry.name in ignored:
            continue
        live = live_root / entry.name
        state = "ok"
        detail = ""
        if live.is_symlink():
            target = Path(os.path.realpath(live))
            if target != entry.resolve():
                state, detail = "wrong-target", f"-> {target}"
                problems.append(f"{live} points at {target}, not {entry}")
        elif live.is_dir():
            state, detail = "real-dir", "copy, not a link"
            problems.append(f"{live} is a real directory; the repo copy is unused")
        elif live.exists():
            state, detail = "real-file", "copy, not a link"
            problems.append(f"{live} is a real file; the repo copy is unused")
        else:
            state = "missing"
            problems.append(f"{live} does not exist (no link to {entry})")
        nested = entry / entry.name
        if nested.is_symlink():
            problems.append(f"nested link inside the repo: {nested} (ln -sfn onto a directory)")
        rows.append({"name": entry.name, "live": str(live), "state": state, "detail": detail})

    if args.json:
        print(json.dumps({"repo": str(repo), "home": str(home), "entries": rows, "problems": problems}, indent=2))
        return 1 if problems else 0

    print(f"repo  {repo}")
    print(f"home  {home}")
    for row in rows:
        print(f"  {row['state']:<13} {row['name']}  {row['detail']}")
    for problem in problems:
        print(f"PROBLEM {problem}")
    ok = sum(1 for row in rows if row["state"] == "ok")
    print(f"\n{ok}/{len(rows)} linked correctly, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
