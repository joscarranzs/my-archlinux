#!/usr/bin/env python3
"""Lint an ADR directory for numbering, required sections, status and costs.

Usage:
    python3 adr_lint.py docs/adr [more_dirs ...]

Checks each .md file (README/index files skipped):

  filename-number        name does not start with 3-4 digits (optionally adr- prefix)
  duplicate-number       the same ADR number appears in two files
  missing-section        no Status, Context, Decision or Consequences section
  bad-status             status is not proposed|accepted|deprecated|superseded|rejected|amended|draft
  superseded-no-link     status says superseded without naming the replacement ADR
  consequences-no-cost   Consequences never mention a cost, risk or negative outcome
  short-decision         Decision text is under 40 characters

Exit code 1 when any finding is reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED = ("status", "context", "decision", "consequences")
STATUS_WORDS = ("proposed", "accepted", "deprecated", "superseded", "rejected", "amended", "draft")
COST_WORDS = re.compile(r"negative|cost|trade[- ]?off|risk|drawback|downside|overhead", re.I)
ADR_REF_RE = re.compile(r"adr[- _]?\d{1,4}", re.I)
SKIP_NAMES = {"readme.md", "index.md", "template.md"}


def parse_sections(text: str) -> dict[str, str]:
    lines = text.splitlines()
    heads: list[tuple[int, int, str]] = []
    for idx, line in enumerate(lines):
        match = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if match:
            heads.append((idx, len(match.group(1)), match.group(2).strip().lower()))
    sections: dict[str, str] = {}
    for pos, (idx, level, title) in enumerate(heads):
        end = len(lines)
        for idx2, level2, _ in heads[pos + 1 :]:
            if level2 <= level:
                end = idx2
                break
        sections.setdefault(title, "\n".join(lines[idx + 1 : end]).strip())
    return sections


def find_section(sections: dict[str, str], key: str) -> str | None:
    for title, body in sections.items():
        if title.startswith(key):
            return body
    return None


def lint_file(path: Path) -> tuple[str | None, list[str]]:
    findings: list[str] = []
    name = path.name
    number_match = re.match(r"^(?:adr[-_])?(\d{3,4})", name, re.I)
    number = number_match.group(1) if number_match else None
    if not number:
        findings.append(f"{path}: filename-number: name does not start with 3-4 digits (e.g. 0007-title.md)")

    text = path.read_text(encoding="utf-8", errors="replace")
    sections = parse_sections(text)

    bodies: dict[str, str] = {}
    for key in REQUIRED:
        body = find_section(sections, key)
        if body is None:
            inline = re.search(rf"\*\*{key}\s*:?\*\*\s*:?\s*(.+)", text, re.I)
            if inline:
                body = inline.group(1).strip()
            else:
                findings.append(f"{path}: missing-section: no '{key.title()}' section")
                continue
        bodies[key] = body

    status_text = bodies.get("status", "")
    status_line = next((ln.strip() for ln in status_text.splitlines() if ln.strip()), "")
    status_word = re.match(r"[A-Za-z]+", status_line)
    if status_word and status_word.group(0).lower() not in STATUS_WORDS:
        findings.append(
            f"{path}: bad-status: '{status_word.group(0)}' is not one of {', '.join(STATUS_WORDS)}"
        )
    if status_word and status_word.group(0).lower() == "superseded" and not re.search(r"\d{3,4}", status_text):
        findings.append(f"{path}: superseded-no-link: superseded status does not name the replacement ADR number")

    decision_text = bodies.get("decision", "")
    if decision_text and len(decision_text) < 40:
        findings.append(f"{path}: short-decision: Decision text is under 40 characters; state it in full sentences")

    consequences_text = bodies.get("consequences", "")
    if consequences_text and not COST_WORDS.search(consequences_text):
        findings.append(
            f"{path}: consequences-no-cost: list at least one negative consequence, cost or risk"
        )

    return number, findings


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python3 adr_lint.py docs/adr [more_dirs ...]", file=sys.stderr)
        return 2
    files: list[Path] = []
    for raw in argv[1:]:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(p for p in path.glob("*.md") if p.name.lower() not in SKIP_NAMES))
        elif path.is_file():
            files.append(path)
        else:
            print(f"not found: {raw}", file=sys.stderr)
            return 2
    if not files:
        print("no ADR markdown files found", file=sys.stderr)
        return 2
    all_findings: list[str] = []
    seen: dict[str, Path] = {}
    for path in files:
        number, findings = lint_file(path)
        all_findings.extend(findings)
        if number:
            if number in seen:
                all_findings.append(f"{path}: duplicate-number: ADR {number} also used by {seen[number]}")
            else:
                seen[number] = path
    for line in all_findings:
        print(line)
    print(f"\n{len(files)} ADR file(s) checked, {len(all_findings)} finding(s)")
    return 1 if all_findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
