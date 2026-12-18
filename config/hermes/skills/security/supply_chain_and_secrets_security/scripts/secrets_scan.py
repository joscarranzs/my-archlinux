#!/usr/bin/env python3
"""Scan a working tree for hardcoded secrets.

Usage:
    python3 secrets_scan.py PATH [PATH ...]

Detects provider token formats, private key blocks, JWTs, credentials in URLs
and generic assignments of api keys/secrets/passwords. Matches containing
obvious placeholders (example, changeme, your_, <...>, ${...}) are ignored.
Output is masked: only the first 4 characters and the length are printed.

Exit code 1 when any finding is reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", "dist", "build", ".next", ".git", "venv", ".venv", "__pycache__", "target", "vendor"}
SKIP_NAMES = {
    "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "Cargo.lock", "poetry.lock",
    "uv.lock", "go.sum", "Gemfile.lock", "secrets_scan.py",
}
SKIP_EXT = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".gz", ".tgz", ".woff", ".woff2", ".ttf", ".so", ".dll", ".exe", ".pyc"}

PATTERNS = [
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("stripe-key", re.compile(r"\bsk_live_[0-9a-zA-Z]{24,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("url-credentials", re.compile(r"://[^/\s:@]+:[^/\s:@]+@")),
    (
        "generic-assignment",
        re.compile(r"(?i)\b(?:api[_-]?key|secret|password|passwd|token|access[_-]?key)\b\s*[:=]\s*['\"][^'\"]{12,}['\"]"),
    ),
]
PLACEHOLDER_RE = re.compile(r"example|changeme|change-me|your[_-]|placeholder|dummy|sample|xxxx|<|>|\$\{|\b0{6,}\b", re.I)


def mask(value: str) -> str:
    return f"{value[:4]}...({len(value)} chars)"


def scan_file(path: Path) -> list[str]:
    findings: list[str] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    for lineno, line in enumerate(text.splitlines(), start=1):
        for rule, pattern in PATTERNS:
            match = pattern.search(line)
            if not match:
                continue
            value = match.group(0)
            if PLACEHOLDER_RE.search(line):
                continue
            findings.append(f"{path}:{lineno}: {rule}: {mask(value)}")
    return findings


def collect(targets: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in targets:
        path = Path(raw)
        if path.is_dir():
            for file in sorted(path.rglob("*")):
                if any(part in SKIP_DIRS for part in file.parts):
                    continue
                if not file.is_file() or file.name in SKIP_NAMES or file.suffix.lower() in SKIP_EXT:
                    continue
                files.append(file)
        elif path.is_file():
            files.append(path)
        else:
            raise FileNotFoundError(raw)
    return files


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python3 secrets_scan.py PATH [PATH ...]", file=sys.stderr)
        return 2
    try:
        files = collect(argv[1:])
    except FileNotFoundError as exc:
        print(f"not found: {exc}", file=sys.stderr)
        return 2
    if not files:
        print("no files found", file=sys.stderr)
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
