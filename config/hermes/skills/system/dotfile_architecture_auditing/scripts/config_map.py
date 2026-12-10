#!/usr/bin/env python3
"""Map a config tree: symlinks, targets, live-only dirs, and the Hyprland load graph.

Usage: python3 config_map.py [config_dir] [--repo DIR] [--json]

Reports which entries are symlinks into the dotfiles repo, which point elsewhere, which
exist live but not in the repo (lost on reinstall) and vice versa, plus the files listed
in hyprland.lua's load("name") calls and whether they exist. Read-only.
Exit codes: 0 ok, 1 problems found (broken or nested links), 2 unreadable path.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

LOAD_RE = re.compile(r'load\(\s*["\']([^"\']+)["\']\s*\)')


def classify(path: Path, repo: Path | None):
    target = Path(os.path.realpath(path))
    inside = bool(repo) and str(target).startswith(str(repo))
    return {"path": str(path), "target": str(target), "inside_repo": inside}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config_dir", nargs="?", default=str(Path.home() / ".config"))
    ap.add_argument("--repo", default=str(Path.home() / ".dotfiles/config"))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    config = Path(args.config_dir).expanduser()
    repo = Path(args.repo).expanduser()
    if not config.is_dir():
        print(f"FAIL  {config}: not a directory", file=sys.stderr)
        return 2
    repo_exists = repo.is_dir()

    links, real_dirs, live_only, repo_only, problems = [], [], [], [], []
    for entry in sorted(config.iterdir()):
        if entry.is_symlink():
            info = classify(entry, repo if repo_exists else None)
            links.append(info)
            if not Path(info["target"]).exists():
                problems.append(f"broken link: {info['path']} -> {info['target']}")
            nested = Path(info["target"]) / entry.name
            if nested.is_symlink():
                problems.append(f"nested link: {nested} (ln -sfn onto a directory)")
        elif entry.is_dir():
            real_dirs.append(str(entry))
            if repo_exists and not (repo / entry.name).exists():
                live_only.append(str(entry))

    if repo_exists:
        for entry in sorted(repo.iterdir()):
            if not (config / entry.name).exists():
                repo_only.append(str(entry))

    load_graph, missing_loads = [], []
    hypr_dir = Path(os.path.realpath(config / "hypr")) if (config / "hypr").exists() else None
    if hypr_dir and (hypr_dir / "hyprland.lua").is_file():
        text = (hypr_dir / "hyprland.lua").read_text(encoding="utf-8", errors="replace")
        for name in LOAD_RE.findall(text):
            load_graph.append(name)
            if not (hypr_dir / f"{name}.lua").is_file():
                missing_loads.append(name)
                problems.append(f"load(\"{name}\") has no {name}.lua in {hypr_dir}")

    report = {
        "config": str(config), "repo": str(repo), "repo_exists": repo_exists,
        "symlinks": links, "real_dirs": real_dirs, "live_only": live_only,
        "repo_only": repo_only, "load_graph": load_graph, "problems": problems,
    }
    if args.json:
        print(json.dumps(report, indent=2))
        return 1 if problems else 0

    print(f"config  {config}")
    print(f"repo    {repo}{'' if repo_exists else '  (MISSING)'}")
    print(f"links   {len(links)}  real dirs {len(real_dirs)}")
    for info in links:
        flag = "repo" if info["inside_repo"] else "EXTERNAL"
        print(f"  [{flag:8}] {Path(info['path']).name} -> {info['target']}")
    for path in real_dirs:
        print(f"  [real    ] {Path(path).name}")
    if live_only:
        print(f"live-only ({len(live_only)} not in the repo, lost on reinstall)")
        for path in live_only[:8]:
            print(f"  {Path(path).name}")
        if len(live_only) > 8:
            print(f"  ... {len(live_only) - 8} more (--json for the full list)")
    if repo_only:
        print("repo-only (no live link)")
        for path in repo_only:
            print(f"  {Path(path).name}")
    if load_graph:
        print("hyprland.lua loads:", ", ".join(load_graph))
    for problem in problems:
        print(f"PROBLEM {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
