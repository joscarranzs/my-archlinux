#!/usr/bin/env python3
"""Static lint for Motion for React timing and presence patterns.

Usage:
    python3 motion_lint.py PATH [PATH ...]

Scans .ts/.tsx/.js/.jsx/.mjs files (skipping node_modules/dist/build/.next) for:

  spring-duration      `type: "spring"` with `duration` but no `bounce` (duration is ignored)
  long-duration        numeric `duration` above 0.5s on an interaction transition
  exit-no-presence     `exit` prop in a file that never mentions AnimatePresence
  no-reduced-motion    project imports Motion but never sets reducedMotion or useReducedMotion

Exit code 1 when any finding is reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", "dist", "build", ".next", ".git", "coverage"}
EXTENSIONS = {".ts", ".tsx", ".js", ".jsx", ".mjs"}
MOTION_IMPORT_RE = re.compile(r"from\s+[\"'](?:motion|framer-motion)(?:/[\w-]+)?[\"']")
SPRING_RE = re.compile(r"type\s*:\s*[\"']spring[\"']")
DURATION_RE = re.compile(r"(?<![\w$])duration\s*:\s*(\d*\.?\d+)")
EXIT_RE = re.compile(r"(?<![\w$])exit\s*(?:=\s*\{|=\s*[\"'])")
REDUCED_RE = re.compile(r"reducedMotion|useReducedMotion")

def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1

def enclosing_object(text: str, pos: int) -> str | None:
    """Return the text of the innermost {...} literal that contains pos."""
    depth = 0
    start = -1
    for idx in range(pos, -1, -1):
        ch = text[idx]
        if ch == "}":
            depth += 1
        elif ch == "{":
            if depth == 0:
                start = idx
                break
            depth -= 1
    if start < 0:
        return None
    depth = 0
    for idx in range(start, len(text)):
        ch = text[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : idx + 1]
    return None

def object_keys(obj: str) -> set[str]:
    return set(re.findall(r"(?<![\w$])([A-Za-z_$][\w$]*)\s*:", obj))

def scan_file(path: Path) -> list[tuple[int, str, str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    findings: list[tuple[int, str, str]] = []
    for m in SPRING_RE.finditer(text):
        obj = enclosing_object(text, m.start())
        if not obj:
            continue
        keys = object_keys(obj)
        if "duration" in keys and "bounce" not in keys:
            findings.append(
                (line_of(text, m.start()), "spring-duration", "spring ignores duration unless bounce is set; use visualDuration + bounce or add bounce")
            )
    for m in DURATION_RE.finditer(text):
        value = float(m.group(1))
        if value > 0.5:
            findings.append((line_of(text, m.start()), "long-duration", f"duration {value:g}s exceeds 0.5s for interaction feedback"))
    exit_match = EXIT_RE.search(text)
    if exit_match and "AnimatePresence" not in text:
        findings.append(
            (line_of(text, exit_match.start()), "exit-no-presence", "exit prop present but AnimatePresence is not imported or used in this file")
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
        print("Usage: python3 motion_lint.py PATH [PATH ...]", file=sys.stderr)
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
    motion_files: list[Path] = []
    project_has_reduced = False
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        if MOTION_IMPORT_RE.search(text):
            motion_files.append(path)
        if REDUCED_RE.search(text):
            project_has_reduced = True
        findings = scan_file(path)
        total += len(findings)
        for line, rule, message in findings:
            print(f"{path}:{line}: {rule}: {message}")
    if motion_files and not project_has_reduced:
        first = motion_files[0]
        print(f"{first}:1: no-reduced-motion: Motion is imported but no reducedMotion config or useReducedMotion hook was found")
        total += 1
    print(f"\n{len(files)} file(s) scanned, {total} finding(s)")
    return 1 if total else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
