---
name: tty_recovery_and_fallback_guard
description: Use when a config edit could lock you out.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Recovery, Backups, Keybinds, Degradation]
    category: system
    requires_toolsets: [terminal, file]
---

# TTY recovery and fallback guard

The rule set for edits that can cost you the graphical session: snapshot first, keep an escape
hatch, degrade gracefully when a device is missing. Cheap insurance, applied before the risky
change rather than after.

## When to Use

- "voy a tocar la config de hyprland/kitty/sddm", "cambia el monitor principal"
- Any change to keybinds, monitors, PAM, SDDM, logind, or a `systemd` unit on the boot path.
- Installing/replacing the compositor or GPU driver stack.
- A widget that assumes hardware this machine may not have.

## Prerequisites

- `git -C ~/.dotfiles status` clean, or the pending work identified (`git-workflow`).
- A TTY reachable: Ctrl+Alt+F2 (getty on tty2) — verify with `systemctl status getty@tty2`
  before you need it, not during.

## How to Run

```text
/tty-recovery-and-fallback-guard snapshot before I rewrite the monitor rules
```

## Quick Reference

| Guard | Command |
|---|---|
| Snapshot dotfiles | `git -C ~/.dotfiles add -A && git -C ~/.dotfiles stash push -m pre-change` (or commit) |
| Snapshot whole dir | `tar czf ~/backups/hypr-$(date +%F-%H%M).tar.gz -C ~/.config hypr quickshell` |
| Check pending | `git -C ~/.dotfiles status --short` |
| Test config | `hyprctl configerrors` after `hyprctl reload` |
| Escape to TTY | Ctrl+Alt+F2, login, `hyprctl dispatch exit` or `systemctl restart sddm` |
| Restore | `git -C ~/.dotfiles checkout -- <path>` / `git stash pop` |
| Getty present | `systemctl is-enabled getty@tty2` |

## Procedure

1. **Snapshot before editing.** Either commit the current state or `git stash push`; a
   snapshot you can return to in one command is the whole point. For non-repo files
   (`/etc/`, `/usr/share/sddm`) use a `tar.gz` under `~/backups/`.
2. **State the escape hatch out loud**: Ctrl+Alt+F2 to a TTY, log in, then `hyprctl dispatch
   exit` (or `systemctl restart sddm`). If the getty is disabled, enable it first.
3. **Never remove the exit binds**: `SUPER + M` and `SUPER + BackSpace` exit the compositor
   here; keep at least one that works without touching the mouse.
4. **Test the config without restarting the session**: `hyprctl reload && hyprctl configerrors`.
   A monitor mistake is checked with `hyprctl monitors` before logging out.
5. **Degrade rather than crash**: a widget or script for a missing device (no battery, no
   backlight, no dGPU, broken lid switch) must hide or no-op. Guard with a cheap probe and a
   fallback path in the script.
6. **Validate the boot path before reboot**: `systemctl --user daemon-reload`, `systemctl
   --user status <unit>`, `sddm --test-mode` where applicable, and re-read the unit file you
   just edited (`systemd-analyze verify`).
7. **Keep one known-good session**: after a successful change, commit it, so the next risky
   edit has a real rollback point instead of a stash you forgot.
8. **Clean up snapshots** you no longer need; a pile of `pre-change` stashes is not a backup
   strategy (`dotfiles_packaging_and_stow` owns the durable version).

## Pitfalls

- **Editing monitors with no escape route** and the screen going black: the session is fine,
  the output is not. TTY first, then `hyprctl monitors all`.
- **`stash` then forgetting it**, so the "rollback" contains three unrelated experiments.
- **Disabling a getty** to save resources, then needing it.
- **`systemctl restart systemd-logind` on a live graphical session** — it kills the session.
  Drop-ins need a reboot.
- **Assuming the lid suspends.** The switch is physically broken on this laptop and logind
  ignores it; do not rely on closing the lid to recover or to leave.
- **Backing up the symlink instead of the file**: `tar` of `~/.config/hypr` follows the link
  fine, but `cp -a` of the link copies the link. Use `-L` deliberately or back up
  `~/.dotfiles` instead.
- **Testing at 3am without a second machine**: keep the TTY path printed in the session notes.

## Verification

```text
systemctl is-enabled getty@tty2 && git -C ~/.dotfiles stash list | head -3
```

A TTY is reachable, a snapshot exists (commit or stash) with the pre-change state, and
`hyprctl configerrors` is empty after the reload.
