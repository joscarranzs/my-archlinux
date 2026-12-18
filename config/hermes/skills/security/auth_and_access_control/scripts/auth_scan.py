#!/usr/bin/env python3
"""Static scan for authentication and authorization smells.

Usage:
    python3 auth_scan.py PATH [PATH ...]

Scans .py/.ts/.tsx/.js/.jsx/.mjs/.go/.java/.rb/.php files (skipping node_modules,
dist, build, .next, .git, venv, __pycache__) for:

  jwt-alg-none        JWT algorithms list includes 'none'
  jwt-no-verify       verify_signature / verify disabled in JWT decode
  weak-password-hash  password hashed with md5/sha1/sha256
  weak-bcrypt-cost    bcrypt gensalt cost below 10
  token-in-storage    token written to localStorage/sessionStorage
  cookie-flags-review cookie set without visible HttpOnly/Secure/SameSite
  route-authz-review  route handler with no auth guard in the next lines
  default-secret      SECRET_KEY / secret set to a dev or guessable value
  password-log        password value passed to a logger

Heuristic prompts, not proof of vulnerability. Exit code 1 when any finding is
reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", "dist", "build", ".next", ".git", "venv", ".venv", "__pycache__", "target"}
EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".go", ".java", ".rb", ".php"}

ALG_NONE_RE = re.compile(r"algorithms?\s*[:=]\s*\[?[^\]]*['\"]none['\"]")
NO_VERIFY_RE = re.compile(r"(?:verify_signature|verify)['\"]?\s*[:=]\s*False|jwt\.decode\([^)]*verify\s*=\s*False")
WEAK_PW_HASH_RE = re.compile(r"hashlib\.(?:md5|sha1|sha256)\s*\(|createHash\(\s*['\"](?:md5|sha1|sha256)['\"]")
BCRYPT_COST_RE = re.compile(r"(?:gensalt|genSalt)\(\s*(?:rounds\s*=\s*)?([1-9])\b")
STORAGE_TOKEN_RE = re.compile(r"(?:localStorage|sessionStorage)\.setItem\([^)]*(?:token|jwt|session)", re.I)
COOKIE_SET_RE = re.compile(r"(?:set_cookie|\.cookie|Set-Cookie|setCookie)\(", re.I)
COOKIE_FLAG_RE = re.compile(r"httponly|http_only|secure|samesite|same_site", re.I)
ROUTE_RE = re.compile(r"@\w+\.(?:route|get|post|put|patch|delete)\(|\b(?:app|router|bp)\.(?:get|post|put|patch|delete|all)\(")
AUTH_GUARD_RE = re.compile(r"login_required|requires?_auth|require_login|ensure_auth|authenticate|get_current_user|current_user|authoriz|permission|depends\(|middleware|auth", re.I)
DEFAULT_SECRET_RE = re.compile(r"SECRET_KEY\s*[:=]\s*['\"][^'\"]*(?:dev|secret|changeme|change-me|default|test|1234)|\bsecret\s*[:=]\s*['\"](?:dev|secret|changeme|password|test)", re.I)
PASSWORD_LOG_RE = re.compile(r"log(?:ger)?\.\w+\([^)]*password", re.I)


def scan_file(path: Path) -> list[str]:
    findings: list[str] = []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for idx, line in enumerate(lines):
        lineno = idx + 1
        stripped = line.strip()
        if stripped.startswith(("#", "//", "*", "/*")):
            continue
        if ALG_NONE_RE.search(line):
            findings.append(f"{path}:{lineno}: jwt-alg-none: 'none' in allowed JWT algorithms; use an explicit asymmetric allowlist")
        if NO_VERIFY_RE.search(line):
            findings.append(f"{path}:{lineno}: jwt-no-verify: token decoded without signature verification")
        if WEAK_PW_HASH_RE.search(line) and re.search(r"pass", line, re.I):
            findings.append(f"{path}:{lineno}: weak-password-hash: password hashed with md5/sha1/sha256; use Argon2id or bcrypt")
        if BCRYPT_COST_RE.search(line):
            findings.append(f"{path}:{lineno}: weak-bcrypt-cost: bcrypt cost below 10; raise to 10 or more")
        if STORAGE_TOKEN_RE.search(line):
            findings.append(f"{path}:{lineno}: token-in-storage: token stored in web storage; use HttpOnly cookies or memory")
        if COOKIE_SET_RE.search(line) and not COOKIE_FLAG_RE.search(line) and not re.match(r"\s*(?:async\s+)?def\s", line):
            findings.append(f"{path}:{lineno}: cookie-flags-review: cookie set without visible Secure/HttpOnly/SameSite flags")
        if ROUTE_RE.search(line):
            window = "\n".join(lines[idx : idx + 5])
            if not AUTH_GUARD_RE.search(window):
                findings.append(f"{path}:{lineno}: route-authz-review: route has no visible auth guard or dependency in the next lines")
        if DEFAULT_SECRET_RE.search(line):
            findings.append(f"{path}:{lineno}: default-secret: secret key looks like a default; load from a secret store")
        if PASSWORD_LOG_RE.search(line):
            findings.append(f"{path}:{lineno}: password-log: password may be written to logs")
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
        print("Usage: python3 auth_scan.py PATH [PATH ...]", file=sys.stderr)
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
