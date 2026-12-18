#!/usr/bin/env python3
"""Static scan of CSS/SCSS files for state, token and motion problems.

Usage:
    python3 state_scan.py PATH [PATH ...]

Checks per file (simple brace-based parser; nested at-rules are flattened and may
attribute a rule to the wrong parent, so treat output as review prompts):

  hover-no-focus   selector has :hover but the same base never appears with :focus-visible
  outline-none     `outline: none|0` without a matching :focus-visible rule in the file
  color-literal    hex, rgb()/rgba()/hsl()/oklch() outside custom property declarations
  raw-px           raw px margin/padding/gap/border-radius/font-size (0 and 1px excepted)
  transition-all   `transition: all`
  long-motion      transition/animation duration above 500ms
  no-reduced-motion  file animates but has no prefers-reduced-motion block

Exit code 1 when any finding is reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}", re.S)
COLOR_RE = re.compile(r"(#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|oklch|oklab|color-mix)\([^;]*)")
RAW_PX_RE = re.compile(r"\b(?:margin|padding|gap|row-gap|column-gap|border-radius|font-size)(?:-[a-z]+)?\s*:\s*([^;]*)")
DURATION_RE = re.compile(r"(\d*\.?\d+)(ms|s)\b")
COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
KEYFRAME_RE = re.compile(r"@keyframes\b|\banimation(?:-name)?\s*:", re.I)


def strip_comments(text: str) -> str:
    return COMMENT_RE.sub("", text)


def split_selector(selector: str) -> str:
    return selector.strip().split("\n")[-1].strip()


def base_of(selector: str) -> str:
    """Return the selector without its trailing pseudo-class(es)."""
    parts = [p.strip() for p in selector.split(",")]
    out = []
    for part in parts:
        stripped = re.sub(r"::?[a-z-]+(\([^)]*\))?$", "", part.strip()).strip()
        out.append(stripped or part.strip())
    return ", ".join(out)


def scan_file(path: Path) -> list[str]:
    text = strip_comments(path.read_text(encoding="utf-8", errors="replace"))
    findings: list[tuple[int, str, str]] = []

    blocks = []
    for m in RULE_RE.finditer(text):
        selector = split_selector(" ".join(m.group(1).split()))
        body = m.group(2)
        if selector.startswith("@"):
            continue
        blocks.append((selector, body, text[: m.start(2)].count("\n") + 1))

    hover_bases = set()
    focus_bases = set()
    has_focus_rule = False
    for selector, body, line in blocks:
        for sel in selector.split(","):
            sel = sel.strip()
            if ":hover" in sel:
                hover_bases.add(base_of(sel))
            if ":focus-visible" in sel or re.search(r":focus\b", sel):
                focus_bases.add(base_of(sel))
                has_focus_rule = True
            if re.search(r"outline\s*:\s*(none|0)\b", body):
                findings.append((line, "outline-none", f"{sel} removes the outline without a local replacement"))

        if "transition" in body and re.search(r"transition\s*:\s*all\b", body):
            findings.append((line, "transition-all", f"{selector} animates all properties"))

        motion_text = " ".join(
            part for part in re.findall(r"(?:transition|animation)(?:-duration)?\s*:\s*([^;]+)", body)
        )
        for value, unit in DURATION_RE.findall(motion_text):
            seconds = float(value) / 1000.0 if unit == "ms" else float(value)
            if seconds > 0.5:
                findings.append((line, "long-motion", f"{selector} runs {value}{unit} (>500ms)"))

        if "--" not in body:
            for m in COLOR_RE.finditer(body):
                findings.append((line, "color-literal", f"{selector} uses {m.group(1)[:32]}"))

        for m in RAW_PX_RE.finditer(body):
            for value in re.findall(r"(\d*\.?\d+)px", m.group(1)):
                number = float(value)
                if number not in (0.0, 1.0):
                    findings.append((line, "raw-px", f"{selector} uses {value}px outside the spacing scale"))
                    break

    for base in sorted(hover_bases - focus_bases):
        line = next(
            (ln for sel, _, ln in blocks if ":hover" in sel and base_of(sel) == base), 1
        )
        findings.append((line, "hover-no-focus", f"{base} has :hover but no :focus-visible rule"))

    if not has_focus_rule and any(":focus" in sel for sel, _, _ in blocks):
        findings.append((1, "outline-none", "focus styling exists but no :focus-visible rule was found"))

    animates = bool(KEYFRAME_RE.search(text)) or any("transition" in body for _, body, _ in blocks)
    if animates and "prefers-reduced-motion" not in text:
        findings.append((1, "no-reduced-motion", "file animates or transitions without a prefers-reduced-motion block"))

    findings.sort(key=lambda item: (item[0], item[1]))
    return [f"{path}:{line}: {rule}: {message}" for line, rule, message in findings]


def collect(targets: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in targets:
        path = Path(raw)
        if path.is_dir():
            for pattern in ("*.css", "*.scss"):
                files.extend(sorted(path.rglob(pattern)))
        elif path.is_file():
            files.append(path)
        else:
            raise FileNotFoundError(raw)
    return files


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python3 state_scan.py PATH [PATH ...]", file=sys.stderr)
        return 2
    try:
        files = collect(argv[1:])
    except FileNotFoundError as exc:
        print(f"not found: {exc}", file=sys.stderr)
        return 2
    if not files:
        print("no CSS/SCSS files found", file=sys.stderr)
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
