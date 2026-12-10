#!/usr/bin/env python3
"""Map a repo without reading it: packages, size, imports, entry points.

Usage: python3 repo_map.py [repo] [--imports] [--json] [--limit N]

Uses `git ls-files` when the path is a repo (so vendor and generated trees are
excluded for free), otherwise walks the tree with the usual excludes. Imports are
parsed with `ast` for Python; other languages are counted, not analysed.
Exit codes: 0 ok, 2 path not found. Stdlib only; never writes.
"""

import argparse
import ast
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

EXCLUDE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".next", "target", "vendor",
}
CODE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".rb", ".php", ".c", ".h", ".cpp", ".cs", ".sh"}


def tracked_files(repo: Path):
    try:
        res = subprocess.run(
            ["git", "-C", str(repo), "ls-files"], capture_output=True, text=True, check=False
        )
        if res.returncode == 0 and res.stdout.strip():
            return [repo / line for line in res.stdout.splitlines()]
    except OSError:
        pass
    files = []
    for path in repo.rglob("*"):
        if not path.is_file() or any(part in EXCLUDE_DIRS for part in path.parts):
            continue
        files.append(path)
    return files


def top_package(rel: Path) -> str:
    return rel.parts[0] if len(rel.parts) > 1 else "(root)"


def py_imports(path: Path) -> tuple[set[str], int, int]:
    """Return (imported top-level module names, def count, class count)."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, ValueError, OSError):
        return set(), 0, 0
    mods, defs, classes = set(), 0, 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0] or "(relative)")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs += 1
        elif isinstance(node, ast.ClassDef):
            classes += 1
    return mods, defs, classes


def has_main_guard(path: Path) -> bool:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, ValueError, OSError):
        return False
    for node in tree.body:
        if isinstance(node, ast.If) and "__main__" in ast.dump(node.test):
            return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--imports", action="store_true", help="print every internal edge")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--limit", type=int, default=20)
    args = ap.parse_args()

    repo = Path(args.repo).expanduser().resolve()
    if not repo.is_dir():
        print(f"FAIL  {repo}: not a directory", file=sys.stderr)
        return 2

    files = [f for f in tracked_files(repo) if f.is_file()]
    code = [f for f in files if f.suffix in CODE_EXT]
    if not code:
        print(f"FAIL  {repo}: no tracked source files", file=sys.stderr)
        return 2

    packages = defaultdict(lambda: {"files": 0, "loc": 0, "defs": 0, "classes": 0, "imports": set(), "py": 0})
    entrypoints, edges = [], defaultdict(set)

    for path in code:
        rel = path.relative_to(repo)
        pkg = top_package(rel)
        info = packages[pkg]
        info["files"] += 1
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        info["loc"] += text.count("\n") + 1
        if path.suffix == ".py":
            info["py"] += 1
            mods, defs, classes = py_imports(path)
            info["defs"] += defs
            info["classes"] += classes
            info["imports"].update(mods)
            if has_main_guard(path):
                entrypoints.append(str(rel))
            for mod in mods:
                if mod != pkg:
                    edges[pkg].add(mod)

    known = set(packages)
    internal = {pkg: sorted(info["imports"] & known - {pkg}) for pkg, info in packages.items()}

    if args.json:
        payload = {
            "repo": str(repo),
            "files": len(files),
            "source_files": len(code),
            "packages": {
                pkg: {
                    "files": info["files"], "loc": info["loc"], "py_files": info["py"],
                    "defs": info["defs"], "classes": info["classes"],
                    "internal_imports": internal[pkg],
                }
                for pkg, info in sorted(packages.items())
            },
            "entrypoints": sorted(entrypoints),
        }
        print(json.dumps(payload, indent=2))
        return 0

    print(f"repo    {repo}")
    print(f"files   {len(files)} tracked, {len(code)} source")
    print("package                 src    loc    py  defs  cls  internal")
    for pkg, info in sorted(packages.items(), key=lambda kv: -kv[1]["loc"])[: args.limit]:
        deps = ",".join(internal[pkg]) or "-"
        print(f"{pkg[:22]:<22} {info['files']:>5} {info['loc']:>6} {info['py']:>5} {info['defs']:>5} {info['classes']:>4}  {deps[:60]}")
    if len(packages) > args.limit:
        print(f"... {len(packages) - args.limit} more packages (--limit)")

    if entrypoints:
        print("entrypoints")
        for ep in sorted(entrypoints)[:15]:
            print(f"  {ep}")
    if args.imports:
        print("edges")
        for pkg in sorted(edges):
            targets = sorted(edges[pkg] & known)
            if targets:
                joined = ", ".join(targets)
                print(f"  {pkg} -> {joined}")

    cycles = sorted({(a, b) for a in edges for b in edges[a] if a in edges.get(b, ())})
    if cycles and args.imports:
        # Coarse: package-level mutual imports are normal in a monorepo. Confirm at
        # file level before calling any of these a real cycle.
        print(f"mutual package imports ({len(cycles)}, coarse)")
        for a, b in cycles[:8]:
            print(f"  {a} <-> {b}")
        if len(cycles) > 8:
            print(f"  ... {len(cycles) - 8} more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
