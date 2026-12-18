#!/usr/bin/env python3
"""Regex scan for classic application security smells.

Usage:
    python3 appsec_scan.py PATH [PATH ...]

Scans .py/.ts/.tsx/.js/.jsx/.mjs/.go/.java/.rb/.php files (skipping node_modules,
dist, build, .next, .git, venv, __pycache__) for:

  sql-concat        SQL built with f-strings, concatenation or template interpolation
  shell-injection   shell=True, os.system, child_process.exec/execSync
  dynamic-code      eval, new Function, innerHTML, document.write, dangerouslySetInnerHTML
  tls-verify-off    verify=False, rejectUnauthorized:false, NODE_TLS_REJECT_UNAUTHORIZED
  debug-on          debug=True / DEBUG=True left in code
  weak-hash         hashlib.md5/sha1 or createHash('md5'|'sha1')
  ssrf-review       HTTP client call with a variable URL (verify allowlist and IP checks)

Heuristic prompts, not proof of vulnerability. Exit code 1 when any finding is
reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", "dist", "build", ".next", ".git", "venv", ".venv", "__pycache__", "target"}
EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".go", ".java", ".rb", ".php"}

RULES = [
    (
        "sql-concat",
        re.compile(
            r"(?:execute|query|raw)\s*\(\s*(?:f[\"']|[\"'][^\"']*[\"']\s*(?:\+|%|\.format)|`[^`]*\$\{)"
            r"|(?:f[\"']|`)\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^\"'`]*\{"
        ),
        "SQL built by interpolation; use parameterized queries",
    ),
    (
        "shell-injection",
        re.compile(r"shell\s*=\s*True|\bos\.system\s*\(|child_process\.exec(?:Sync)?\(|execSync\("),
        "shell execution; use argument arrays without a shell",
    ),
    (
        "dynamic-code",
        re.compile(r"\beval\s*\(|new Function\s*\(|dangerouslySetInnerHTML|document\.write\s*\(|\.innerHTML\s*="),
        "dynamic code or raw HTML sink; use DOM APIs or sanitize first",
    ),
    (
        "tls-verify-off",
        re.compile(r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED"),
        "TLS verification disabled; enable certificate checks",
    ),
    (
        "debug-on",
        re.compile(r"\b(?:debug|DEBUG)\s*=\s*True|app\.run\([^)]*debug\s*=\s*True"),
        "debug mode enabled; turn it off outside local development",
    ),
    (
        "weak-hash",
        re.compile(r"hashlib\.(?:md5|sha1)\s*\(|createHash\(\s*[\"'](?:md5|sha1)[\"']"),
        "weak hash (md5/sha1); use sha256+ or a password KDF",
    ),
    (
        "ssrf-review",
        re.compile(
            r"(?:requests\.(?:get|post|put|delete|head)|httpx\.(?:get|post)|fetch|axios\.(?:get|post))\s*\(\s*[A-Za-z_$][\w$]*(?:\.[\w$]+|\[[^\]]+\])*\s*[,)]"
        ),
        "HTTP client called with a variable URL; verify scheme/host allowlist and private-IP blocking",
    ),
]


def scan_file(path: Path) -> list[str]:
    findings: list[str] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith(("#", "//", "*", "/*")):
            continue
        for rule, pattern, message in RULES:
            if pattern.search(line):
                findings.append(f"{path}:{lineno}: {rule}: {message}")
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
        print("Usage: python3 appsec_scan.py PATH [PATH ...]", file=sys.stderr)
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
