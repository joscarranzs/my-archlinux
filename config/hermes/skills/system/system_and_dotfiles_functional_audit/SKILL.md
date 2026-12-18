---
name: system_and_dotfiles_functional_audit
description: Use when auditing systemd, logs, dotfiles and QML errors.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: system
    tags: [Audit, Systemd, Journalctl, Hyprland, Quickshell]
    related_skills: [quickshell_qml_development, hyprland_config_engineering, desktop_visual_and_ui_audit]
---

# System and dotfiles functional audit

One read-only pass over the whole desktop session: journalctl logs, systemd units, pacman state (.pacnew, orphans, foreign packages), dotfile symlinks and syntax, Hyprland binds/rules and Quickshell/QML runtime errors. It reports findings; fixes go to the owning skills.

## When to Use

- "algo no funciona en el escritorio", "revisa el sistema", "auditoría de la sesión"
- After a system update, a slow boot, a panel that broke or a log that repeats errors.
- Periodic health check before a release or a theme change.

Don't use for: visual glitches (`desktop_visual_and_ui_audit`); editing Hyprland config (`hyprland_config_engineering`); building QML (`quickshell_qml_development`); risky system edits (`arch_system_rollback_validation`).

## Prerequisites

journalctl, systemctl, pacman, luac, hyprctl, qs, fc-list. `qmllint` is not installed on this box: QML errors come from `qs log` and the Hyprland journal.

## How to Run

```
python3 scripts/system_audit.py
```

Per-area commands and how to read each result are in `references/audit-playbook.md`.

## Quick Reference

| Area | Commands |
| --- | --- |
| Units | `systemctl --failed`, `systemctl --user --failed` |
| Logs | `journalctl -b -p 3`, `journalctl --user -b -p 3` |
| pacman | `find /etc -name '*.pacnew' -o -name '*.pacsave'`, `pacman -Qdtq`, `pacman -Qm` |
| Dotfiles | symlink check against `~/.dotfiles/config/*`, `luac -p`, `bash -n`, JSON parse |
| Hyprland | `hyprctl configerrors`, `hyprctl binds -j`, newest `$XDG_RUNTIME_DIR/hypr/*/hyprland.log` |
| Quickshell | `qs list --all`, `qs log -t 40`, config `shell.qml` existence |

## Procedure

1. Run `scripts/system_audit.py` and read sections in order: systemd, journal, pacman, dotfiles, Hyprland, Quickshell. Done when each section shows OK or a concrete finding.
2. Deduplicate journal errors: repeated messages (portal, dbus) count once with an xN count; check the unit with `journalctl --user -u <unit> -b --no-pager`.
3. For `.pacnew` files, inspect with `pacdiff` or a diff; never delete blindly; merge via the package owner skill. Foreign packages (`pacman -Qm`) are AUR/untracked: review updates, not a failure by itself.
4. Check symlinks: every `~/.dotfiles/config/<name>` must map to `~/.config/<name>` and resolve; broken links or copies are findings. Per-area detail in `references/audit-playbook.md`.
5. Hyprland: `hyprctl configerrors` must be empty; `hyprctl binds -j` must reference existing scripts; verify config edits only on copies stripped of top-level `hl.exec_cmd` (`hyprland --verify-config` spawns them).
6. Quickshell: one instance per config path in `qs list --all` (duplicates are the double-bar bug); `qs log -t 40` must show no TypeError, ReferenceError or binding-loop warnings.
7. Report findings with the owning skill for each fix; re-run the audit after fixes.

## Pitfalls

- `hyprland --verify-config` evaluates Lua and runs top-level exec helpers; test a stripped copy.
- `journalctl -p 3` shows priorities 0-3 (emerg..err); warnings are `-p 4`. A repeated harmless message (portal duplicate name) still counts as noise, not a blocker.
- `pacman -Qdtq` lists true orphans; check before removing because some are optional deps of foreign packages.
- A symlinked `~/.config/quickshell` means edits go to `~/.dotfiles/config/quickshell`, never to a copied directory.
- `qs` logs are per instance; `qs log -t 40` reads the latest log file and can be empty after a restart.
- A QML binding loop or zero-size warning is a functional bug even when the panel renders.
- `qmllint` is absent here; do not fail the audit for a missing linter, report it as an optional install.

## Verification

`scripts/system_audit.py` exits 0 (or lists only accepted findings), `hyprctl configerrors` is empty, `systemctl --failed` and `systemctl --user --failed` are empty, and `qs list --all` shows one instance per config with no QML errors in `qs log`.
