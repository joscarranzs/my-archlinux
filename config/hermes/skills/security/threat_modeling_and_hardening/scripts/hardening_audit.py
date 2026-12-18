#!/usr/bin/env python3
"""Read-only hardening audit for a local Linux host or a Dockerfile.

Usage:
    python3 hardening_audit.py --system
    python3 hardening_audit.py --dockerfile path/to/Dockerfile

System mode (no root required; missing files are skipped with a note):

  ssh-root-login        PermitRootLogin yes in /etc/ssh/sshd_config
  ssh-password-auth     PasswordAuthentication yes
  ssh-empty-password    PermitEmptyPasswords yes
  ssh-x11               X11Forwarding yes
  ssh-max-auth-tries    MaxAuthTries above 5
  sysctl-*              kptr_restrict < 2, dmesg_restrict != 1, ptrace_scope < 1,
                        tcp_syncookies != 1, rp_filter not 1/2
  listener-exposed      TCP listener bound to a non-loopback address (/proc/net/tcp*)

Dockerfile mode:

  dockerfile-unpinned-base  FROM without @sha256: digest
  dockerfile-root-user      no USER instruction or USER root/0
  dockerfile-pipe-shell     curl/wget piped to sh
  dockerfile-add-remote     ADD with an http(s) URL
  dockerfile-secret-env     ENV/ARG with a secret-like name
  dockerfile-world-writable chmod 777

Exit code 1 when any finding is reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import ipaddress
import re
import sys
from pathlib import Path

SYSCTL_RULES = [
    ("kernel/kptr_restrict", "sysctl-kptr-restrict", lambda v: v >= 2, "should be 2"),
    ("kernel/dmesg_restrict", "sysctl-dmesg-restrict", lambda v: v == 1, "should be 1"),
    ("kernel/yama/ptrace_scope", "sysctl-ptrace-scope", lambda v: v >= 1, "should be 1 or more"),
    ("net/ipv4/tcp_syncookies", "sysctl-syncookies", lambda v: v == 1, "should be 1"),
    ("net/ipv4/conf/all/rp_filter", "sysctl-rp-filter", lambda v: v in (1, 2), "should be 1 or 2"),
]


def check_ssh() -> list[str]:
    findings: list[str] = []
    path = Path("/etc/ssh/sshd_config")
    if not path.is_file():
        return ["system: info: /etc/ssh/sshd_config not found, SSH checks skipped"]
    text = path.read_text(encoding="utf-8", errors="replace")
    settings: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split(None, 1)
        if len(parts) == 2:
            settings[parts[0].lower()] = parts[1].strip()
    if settings.get("permitrootlogin", "").lower() == "yes":
        findings.append("system: ssh-root-login: PermitRootLogin yes; set to no")
    if settings.get("passwordauthentication", "").lower() == "yes":
        findings.append("system: ssh-password-auth: PasswordAuthentication yes; use keys only")
    if settings.get("permitemptypasswords", "").lower() == "yes":
        findings.append("system: ssh-empty-password: PermitEmptyPasswords yes; disable it")
    if settings.get("x11forwarding", "").lower() == "yes":
        findings.append("system: ssh-x11: X11Forwarding yes; disable unless needed")
    tries = settings.get("maxauthtries")
    if tries and tries.isdigit() and int(tries) > 5:
        findings.append(f"system: ssh-max-auth-tries: MaxAuthTries {tries} above 5")
    return findings


def check_sysctls() -> list[str]:
    findings: list[str] = []
    for rel, rule, ok, expectation in SYSCTL_RULES:
        path = Path("/proc/sys") / rel
        try:
            raw = path.read_text().strip()
            value = int(raw)
        except (OSError, ValueError):
            continue
        if not ok(value):
            findings.append(f"system: {rule}: {rel.replace('/', '.')} is {value}, {expectation}")
    return findings


def decode_ipv4(addr_hex: str) -> str:
    octets = [str(int(addr_hex[i : i + 2], 16)) for i in (6, 4, 2, 0)]
    return ".".join(octets)


def decode_ipv6(addr_hex: str) -> str:
    words = [addr_hex[i : i + 8] for i in range(0, 32, 8)]
    raw = b"".join(bytes.fromhex(word)[::-1] for word in words)
    return str(ipaddress.IPv6Address(raw))


def check_listeners() -> list[str]:
    findings: list[str] = []
    seen: set[tuple[str, int]] = set()
    for proc_file, family in (("/proc/net/tcp", 4), ("/proc/net/tcp6", 6)):
        path = Path(proc_file)
        if not path.is_file():
            continue
        for line in path.read_text().splitlines()[1:]:
            cols = line.split()
            if len(cols) < 4 or cols[3] != "0A":
                continue
            addr_hex, port_hex = cols[1].split(":")
            port = int(port_hex, 16)
            try:
                ip_str = decode_ipv4(addr_hex) if family == 4 else decode_ipv6(addr_hex)
                ip = ipaddress.ip_address(ip_str)
            except ValueError:
                continue
            if ip.is_loopback:
                continue
            if (proc_file, port) in seen:
                continue
            seen.add((proc_file, port))
            scope = "all interfaces" if ip.is_unspecified else str(ip)
            findings.append(
                f"system: listener-exposed: TCP port {port} ({'ipv6' if family == 6 else 'ipv4'}) listening on {scope}; confirm it must be reachable"
            )
    return findings


def check_dockerfile(path: Path) -> list[str]:
    findings: list[str] = []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    has_user = False
    root_user = False
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        upper = stripped.upper()
        if upper.startswith("FROM "):
            if "@sha256:" not in stripped:
                findings.append(f"{path}:{lineno}: dockerfile-unpinned-base: FROM without @sha256 digest; pin the image digest")
        elif upper.startswith("USER "):
            has_user = True
            user = stripped.split(None, 1)[1].strip()
            if user in ("root", "0", "0:0"):
                root_user = True
        if re.search(r"(?:curl|wget)\s+[^|]*\|\s*(?:ba)?sh\b", stripped):
            findings.append(f"{path}:{lineno}: dockerfile-pipe-shell: remote script piped to a shell; download, verify, then run")
        if re.match(r"(?i)ADD\s+https?://", stripped):
            findings.append(f"{path}:{lineno}: dockerfile-add-remote: ADD from URL; use COPY of a verified local file")
        if re.match(r"(?i)(?:ENV|ARG)\s+.*(?:password|secret|token|api[_-]?key|private[_-]?key)", stripped):
            findings.append(f"{path}:{lineno}: dockerfile-secret-env: secret-like name in ENV/ARG; use BuildKit --secret mounts")
        if re.search(r"chmod\s+(?:-R\s+)?777\b", stripped):
            findings.append(f"{path}:{lineno}: dockerfile-world-writable: chmod 777; use least-privilege permissions")
    if not has_user:
        findings.append(f"{path}:1: dockerfile-root-user: no USER instruction; container runs as root by default")
    elif root_user:
        findings.append(f"{path}:1: dockerfile-root-user: USER root/0; switch to a non-root uid")
    return findings


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--system":
        findings = check_ssh() + check_sysctls() + check_listeners()
        scope = "system"
    elif len(argv) == 3 and argv[1] == "--dockerfile":
        path = Path(argv[2])
        if not path.is_file():
            print(f"not a file: {path}", file=sys.stderr)
            return 2
        findings = check_dockerfile(path)
        scope = str(path)
    else:
        print("Usage: python3 hardening_audit.py --system | --dockerfile PATH", file=sys.stderr)
        return 2
    real = [f for f in findings if ": info:" not in f]
    for line in findings:
        print(line)
    print(f"\n{scope}: {len(real)} finding(s)")
    return 1 if real else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
