#!/usr/bin/env python3
"""Read-only functional audit of the Arch/Hyprland/Quickshell session.

Usage:
    python3 system_audit.py [--updates]

Checks systemd failed units, journal errors this boot (system + user),
.pacnew/.pacsave files, pacman orphans/foreign packages, dotfile symlinks,
Lua/bash/JSON syntax, Hyprland configerrors/binds/log errors and Quickshell
instances/QML warnings. Prints OK/FAIL lines per section and exits 1 when any
finding is reported, 0 when clean, 2 on unexpected runtime errors.

--updates also runs checkupdates (network, slower).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
DOT = HOME / ".dotfiles"


def run(cmd: list[str], timeout: int = 25) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, str(exc)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def section(name: str, info: list[str], findings: list[str]) -> None:
    print(f"== {name}")
    for line in info:
        print(f"  OK   {line}")
    for line in findings:
        print(f"  FAIL {line}")
    if not info and not findings:
        print("  OK   nothing to report")
    print()


def check_systemd() -> tuple[list[str], list[str]]:
    info, findings = [], []
    for scope, prefix in (("system", []), ("user", ["--user"])):
        rc, out = run(["systemctl", *prefix, "--failed", "--no-legend", "--no-pager"])
        lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
        if lines:
            for ln in lines:
                findings.append(f"systemd-failed ({scope}): {ln}")
        else:
            info.append(f"{scope} bus has no failed units")
    return info, findings


def dedupe_messages(lines: list[str], limit: int = 6) -> list[tuple[str, int]]:
    counts: dict[str, int] = {}
    for line in lines:
        key = line.strip()
        if key:
            counts[key] = counts.get(key, 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: -kv[1])
    return ordered[:limit]


def check_journal() -> tuple[list[str], list[str]]:
    info, findings = [], []
    for scope, prefix in (("system", []), ("user", ["--user"])):
        rc, out = run(["journalctl", *prefix, "-b", "-p", "3", "--no-pager", "-o", "cat", "-n", "80"])
        lines = [ln for ln in out.splitlines() if ln.strip()]
        if not lines:
            info.append(f"{scope} journal: no errors this boot")
            continue
        for msg, count in dedupe_messages(lines):
            suffix = f" x{count}" if count > 1 else ""
            findings.append(f"journal-err ({scope}): {msg[:140]}{suffix}")
    return info, findings


def check_pacman(updates: bool) -> tuple[list[str], list[str]]:
    info, findings = [], []
    pacnew = []
    for root, _dirs, files in os.walk("/etc", onerror=lambda _e: None):
        for name in files:
            if name.endswith((".pacnew", ".pacsave")):
                pacnew.append(str(Path(root) / name))
    if pacnew:
        findings.extend(f"pacnew: {p} (merge with pacdiff)" for p in sorted(pacnew))
    else:
        info.append("no .pacnew/.pacsave files under /etc")

    rc, out = run(["pacman", "-Qdtq"])
    orphans = [ln.strip() for ln in out.splitlines() if ln.strip() and rc == 0]
    if orphans:
        findings.append(f"pacman-orphans: {', '.join(orphans)}")
    else:
        info.append("no orphan packages")

    rc, out = run(["pacman", "-Qm"])
    foreign = [ln.strip() for ln in out.splitlines() if ln.strip()]
    if foreign:
        info.append(f"foreign packages ({len(foreign)}): {', '.join(foreign[:8])}")
    if updates:
        rc, out = run(["checkupdates"], timeout=60)
        pending = [ln for ln in out.splitlines() if ln.strip()]
        info.append(f"pending repo updates: {len(pending)}" if rc == 0 else "pending repo updates: 0")
    return info, findings


SPECIAL_LINKS = {
    "hermes": [("~/.hermes/SOUL.md", "config/hermes/SOUL.md")],
    "systemd": [("~/.config/systemd/user/xdg-desktop-portal.service.d", "config/systemd/user/xdg-desktop-portal.service.d")],
    "shell": [("~/.bashrc", "config/shell/bashrc"), ("~/.bash_profile", "config/shell/bash_profile")],
}


def check_dotfiles() -> tuple[list[str], list[str]]:
    info, findings = [], []
    config_src = DOT / "config"
    if not config_src.is_dir():
        findings.append(f"dotfiles-missing: {config_src} not found")
        return info, findings
    checked = 0
    for entry in sorted(config_src.iterdir()):
        if entry.name.startswith("."):
            continue
        if entry.name in SPECIAL_LINKS:
            for link_str, rel in SPECIAL_LINKS[entry.name]:
                link = Path(link_str).expanduser()
                expected = DOT / rel
                if not link.is_symlink() or link.resolve() != expected.resolve():
                    findings.append(f"symlink-special: {link_str} should point to ~/.dotfiles/{rel}")
            continue
        checked += 1
        target = HOME / ".config" / entry.name
        if not target.exists() and not target.is_symlink():
            findings.append(f"symlink-missing: ~/.config/{entry.name} has no entry")
        elif target.is_symlink() and target.resolve() != entry.resolve():
            findings.append(f"symlink-mismatch: ~/.config/{entry.name} -> {os.readlink(target)}")
        elif not target.is_symlink() and entry.is_dir():
            merged = [
                child for child in target.rglob("*")
                if child.is_symlink() and child.resolve().is_relative_to(entry.resolve())
            ]
            if merged:
                info.append(f"merged dir ~/.config/{entry.name}: {len(merged)} per-entry symlink(s) into dotfiles")
            else:
                findings.append(f"symlink-copy: ~/.config/{entry.name} is a directory, not a symlink")
    info.append(f"{checked} dotfile entries mapped to ~/.config")

    hypr_dir = config_src / "hypr"
    if hypr_dir.is_dir():
        for lua in sorted(hypr_dir.glob("*.lua")):
            rc, out = run(["luac", "-p", str(lua)])
            if rc != 0:
                findings.append(f"lua-syntax: {lua.name}: {out.strip().splitlines()[-1] if out.strip() else 'invalid'}")
        info.append(f"{len(list(hypr_dir.glob('*.lua')))} Hyprland Lua files parsed with luac -p")

    scripts = DOT / "scripts"
    if scripts.is_dir():
        shells = sorted(scripts.rglob("*.sh"))
        bad = 0
        for sh in shells:
            rc, out = run(["bash", "-n", str(sh)])
            if rc != 0:
                bad += 1
                findings.append(f"shell-syntax: {sh.relative_to(DOT)}: {out.strip()[:100]}")
        info.append(f"{len(shells) - bad}/{len(shells)} shell scripts pass bash -n")

    theme_dir = DOT / "theme"
    if theme_dir.is_dir():
        jsons = sorted(theme_dir.glob("*.json"))
        bad = 0
        for jf in jsons:
            try:
                json.loads(jf.read_text(encoding="utf-8"))
            except ValueError as exc:
                bad += 1
                findings.append(f"json-syntax: {jf.name}: {exc}")
        info.append(f"{len(jsons) - bad}/{len(jsons)} theme JSON files parse")
    return info, findings


def check_hyprland() -> tuple[list[str], list[str]]:
    info, findings = [], []
    rc, out = run(["hyprctl", "configerrors"])
    errors = [ln.strip() for ln in out.splitlines() if ln.strip()]
    if errors:
        findings.extend(f"hypr-configerror: {ln}" for ln in errors[:10])
    else:
        info.append("hyprctl configerrors is empty")

    rc, out = run(["hyprctl", "binds", "-j"])
    try:
        binds = json.loads(out) if rc == 0 else []
    except ValueError:
        binds = []
    if binds:
        missing = []
        for bind in binds:
            arg = str(bind.get("arg") or "")
            for token in re.split(r"\s+", arg):
                token = token.strip("'\"")
                if token.startswith(("~/", "/")) and ("/" in token[1:] or token.endswith(".sh")):
                    path = Path(token).expanduser()
                    if not path.exists():
                        missing.append(f"{bind.get('key')} -> {token}")
        if missing:
            findings.extend(f"bind-missing-script: {m}" for m in missing[:10])
        info.append(f"{len(binds)} Hyprland binds, {len(missing)} with missing script paths")
    else:
        info.append("hyprctl binds returned no data (not inside Hyprland?)")

    runtime = Path(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"))
    logs = sorted(runtime.glob("hypr/*/hyprland.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    if logs:
        tail = logs[0].read_text(encoding="utf-8", errors="replace").splitlines()[-400:]
        err_lines = [
            ln for ln in tail
            if not ln.startswith("DEBUG") and re.search(r"(?i)\b(error|failed|fatal)\b", ln)
        ]
        if err_lines:
            for msg, count in dedupe_messages(err_lines, limit=5):
                suffix = f" x{count}" if count > 1 else ""
                findings.append(f"hypr-log-error: {msg[:140]}{suffix}")
        else:
            info.append(f"{logs[0].name}: no errors in last 400 lines")
    return info, findings


def check_quickshell() -> tuple[list[str], list[str]]:
    info, findings = [], []
    rc, out = run(["qs", "list", "--all"])
    paths = re.findall(r"Config path:\s*(\S+)", out)
    if not paths:
        info.append("no running Quickshell instances")
    else:
        seen: dict[str, int] = {}
        for p in paths:
            seen[p] = seen.get(p, 0) + 1
        for p, count in seen.items():
            if count > 1:
                findings.append(f"qs-duplicate: {p} running x{count} (double bar/surface bug)")
            if not Path(p).is_file():
                findings.append(f"qs-missing-shell: {p}")
        info.append(f"{len(paths)} Quickshell instance(s) across {len(seen)} config path(s)")

    rc, out = run(["qs", "log", "-t", "60"])
    warn_lines = [
        ln for ln in out.splitlines()
        if re.search(r"(?i)typeerror|referenceerror|binding loop|unable to assign|cannot assign|is not a type|error:|warning:", ln)
    ]
    if warn_lines:
        for msg, count in dedupe_messages(warn_lines, limit=6):
            suffix = f" x{count}" if count > 1 else ""
            findings.append(f"qml-warning: {msg[:140]}{suffix}")
    else:
        info.append("qs log: no QML warnings in the last 60 lines")
    return info, findings


def main(argv: list[str]) -> int:
    updates = "--updates" in argv[1:]
    total = 0
    for name, checker in (
        ("systemd units", check_systemd),
        ("journal errors", check_journal),
        ("pacman state", lambda: check_pacman(updates)),
        ("dotfiles and syntax", check_dotfiles),
        ("Hyprland runtime", check_hyprland),
        ("Quickshell / QML", check_quickshell),
    ):
        info, findings = checker()
        total += len(findings)
        section(name, info, findings)
    print(f"{total} finding(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
