#!/usr/bin/env python3
"""Static scan for boundary violations in a modular source tree.

Usage:
    python3 boundary_scan.py PATH [PATH ...]

Scans .py/.ts/.tsx/.js/.jsx/.mjs files and reports:

  deep-import        import of another module's `internal` package (module = path segment after `modules/`)
  barrel-leak        `export * from ".../internal..."` or `from .internal import *`
  raw-error-detail   HTTP error responses built from `str(e)` or `err.message`
  stack-in-response  JSON payload includes a stack/stacktrace/traceback field

Exit code 1 when any finding is reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", "dist", "build", ".next", ".git", "venv", ".venv", "__pycache__", "target"}
EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs"}
DEEP_IMPORT_RE = re.compile(r"modules[./]([A-Za-z0-9_-]+)[./]internal\b")
BARREL_RE = re.compile(r"export\s+\*\s+from\s+[\"'][^\"']*internal|from\s+\.?internal\s+import\s+\*")
RAW_ERROR_RES = [
    re.compile(r"detail\s*=\s*str\("),
    re.compile(r"(?:json|JSONResponse)\(\s*\{.*[\"']?(?:error|message)[\"']?\s*:\s*\w+\.message"),
    re.compile(r"(?:json|JSONResponse)\(\s*\{.*[\"']?(?:error|message)[\"']?\s*:\s*str\("),
]
STACK_RE = re.compile(r"[\"'](?:stack|stacktrace|traceback)[\"']\s*:")


def current_module(path: Path) -> str | None:
    parts = path.parts
    if "modules" in parts:
        idx = parts.index("modules")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    return None


def scan_file(path: Path) -> list[str]:
    findings: list[str] = []
    module = current_module(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    for lineno, line in enumerate(text.splitlines(), start=1):
        for match in DEEP_IMPORT_RE.finditer(line):
            target = match.group(1)
            if module is None or target != module:
                findings.append(
                    f"{path}:{lineno}: deep-import: reaches into module '{target}' internals; import its public surface instead"
                )
        if BARREL_RE.search(line):
            findings.append(
                f"{path}:{lineno}: barrel-leak: re-exports internal files from the module entry point"
            )
        if any(pattern.search(line) for pattern in RAW_ERROR_RES):
            findings.append(
                f"{path}:{lineno}: raw-error-detail: response exposes the raw exception message; map to the shared error taxonomy"
            )
        if STACK_RE.search(line):
            findings.append(
                f"{path}:{lineno}: stack-in-response: response payload includes a stack or traceback field"
            )
    return findings


def collect(targets: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in targets:
        path = Path(raw)
        if path.is_dir():
            for file in sorted(path.rglob("*")):
                if any(part in SKIP_DIRS for part in file.parts):
                    continue
                if file.is_file() and file.suffix in EXTENSIONS:
                    files.append(file)
        elif path.is_file():
            files.append(path)
        else:
            raise FileNotFoundError(raw)
    return files


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python3 boundary_scan.py PATH [PATH ...]", file=sys.stderr)
        return 2
    try:
        files = collect(argv[1:])
    except FileNotFoundError as exc:
        print(f"not found: {exc}", file=sys.stderr)
        return 2
    if not files:
        print("no source files found", file=sys.stderr)
        return 2
    total = 0
    for path in files:
        findings = scan_file(path)
        total += len(findings)
        for line in findings:
            print(line)
    print(f"\n{len(files)} file(s) scanned, {total} finding(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
