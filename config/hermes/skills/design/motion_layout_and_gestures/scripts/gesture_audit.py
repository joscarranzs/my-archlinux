#!/usr/bin/env python3
"""Static audit for Motion for React layout, scroll and gesture patterns.

Usage:
    python3 gesture_audit.py PATH [PATH ...]

Scans .ts/.tsx/.js/.jsx/.mjs files (skipping node_modules/dist/build/.next) for:

  layout-prop-animation  animate target touches width/height/top/left/right/bottom instead of transform or layout
  drag-no-constraints    `drag` prop without dragConstraints or useDragControls in the same file
  parallax-no-reduced    useScroll + useTransform combined without useReducedMotion in the file
  layout-no-reduced      project animates layout/layoutId but sets no reducedMotion or useReducedMotion anywhere

Exit code 1 when any finding is reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", "dist", "build", ".next", ".git", "coverage"}
EXTENSIONS = {".ts", ".tsx", ".js", ".jsx", ".mjs"}
LAYOUT_PROPS = ("width", "height", "top", "left", "right", "bottom")
ANIMATE_RE = re.compile(r"\banimate\s*=\s*\{\s*\{")
DRAG_RE = re.compile(r"(?<![\w$.])drag(?=\s|=|>|\\)")
LAYOUT_RE = re.compile(r"(?<![\w$.])layout(?:Id)?\s*(?:=|\s|>|\{)")
PARALLAX_RE = re.compile(r"useScroll|scrollY|scrollX")
TRANSFORM_RE = re.compile(r"useTransform")
REDUCED_RE = re.compile(r"reducedMotion|useReducedMotion")


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def object_text(text: str, brace_idx: int) -> str:
    depth = 0
    for idx in range(brace_idx, len(text)):
        ch = text[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[brace_idx : idx + 1]
    return text[brace_idx:]


def scan_file(path: Path) -> list[tuple[int, str, str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    findings: list[tuple[int, str, str]] = []
    for match in ANIMATE_RE.finditer(text):
        brace = text.index("{", match.start())
        obj = object_text(text, brace)
        for prop in LAYOUT_PROPS:
            if re.search(r"(?<![\w$])" + prop + r"\s*:", obj):
                findings.append(
                    (line_of(text, match.start()), "layout-prop-animation", f"animate target sets {prop}; use transform (x/y/scale) or the layout prop")
                )
                break
    if DRAG_RE.search(text) and "dragConstraints" not in text and "useDragControls" not in text:
        drag_match = DRAG_RE.search(text)
        assert drag_match is not None
        findings.append(
            (line_of(text, drag_match.start()), "drag-no-constraints", "drag without dragConstraints or dragControls; element can be dragged off anywhere")
        )
    if PARALLAX_RE.search(text) and TRANSFORM_RE.search(text) and not REDUCED_RE.search(text):
        scroll_match = PARALLAX_RE.search(text)
        assert scroll_match is not None
        findings.append(
            (line_of(text, scroll_match.start()), "parallax-no-reduced", "scroll transform without useReducedMotion in this file; zero the offset under reduced motion")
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
        print("Usage: python3 gesture_audit.py PATH [PATH ...]", file=sys.stderr)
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
    layout_files: list[Path] = []
    project_has_reduced = False
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        if LAYOUT_RE.search(text):
            layout_files.append(path)
        if REDUCED_RE.search(text):
            project_has_reduced = True
        findings = scan_file(path)
        total += len(findings)
        for line, rule, message in findings:
            print(f"{path}:{line}: {rule}: {message}")
    if layout_files and not project_has_reduced:
        print(f"{layout_files[0]}:1: layout-no-reduced: layout animations present but no reducedMotion config or useReducedMotion hook was found")
        total += 1
    print(f"\n{len(files)} file(s) scanned, {total} finding(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
