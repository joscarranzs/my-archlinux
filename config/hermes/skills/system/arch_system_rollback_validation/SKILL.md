---
name: arch_system_rollback_validation
description: Use when testing risky system edits with a rollback plan.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: system
    tags: [Arch, Rollback, Backup, Journalctl, Recovery]
    related_skills: [arch_safe_package_management, hyprland_config_engineering]
---

# Arch System Rollback Validation

Tests risky system changes — compositor config, packages, user services — in a safe order (static validation, isolated run, small live steps, journal check after each) and reverts fast from explicit backups or snapshots. This box: root is ext4 on device-mapper (`/dev/mapper/root`); btrfs, snapper, timeshift, LVM tools and rsync are NOT installed; `/var/log/journal` exists (persistent journal); dotfiles live in git at `~/.dotfiles`; `tar`, `cp`, `systemd-nspawn`, `dbus-run-session`, `systemd-run` exist.

## When to Use

- Before touching anything that could break login, the compositor or the package set.
- Testing a config, service or package change that needs a failed-and-restored proof.
- Recovering after a change already broke the session or a unit.

Don't use for: routine reversible edits with no session risk; writing packages/config content itself.

## Prerequisites

Know the single change and its blast radius; check filesystem with `lsblk -f /` and `findmnt -T /` to decide backup type (ext4 here → file copies and git, no snapshots unless a snapshot tool is actually installed); confirm `git -C ~/.dotfiles status` is clean so `git restore` works; know TTY switch and Hyprland emergency binds (`SUPER+Q`, `SUPER+R` launcher, `SUPER+M` exit, registered only if binds did not fail).

## How to Run

Backup → validate statically → test isolated → apply in one small step → read config errors and `journalctl` → repeat or roll back. Record in `templates/change-and-rollback.md`; recovery recipes in `references/validation-and-recovery.md`.

## Procedure

1. **Back up what you will touch, outside the failure path.** `cp -a <file> <file>.bak-$(date +%F-%H%M)` or `tar -czf <backup>.tar.gz -C <dir> <paths>`; for dotfiles, commit or confirm clean git state so `git restore <path>` is the rollback; save `pacman -Qqe > <file>` when packages change. Put backups in a path that survives the change.
2. **Validate statically.** `luac -p` for Lua; `hyprland --verify-config -c <file>` on a copy stripped of top-level `hl.exec_cmd`/autostart (verified on 0.57.2: verify evaluates Lua and runs those commands); `bash -n` / `python -m py_compile` for scripts; `systemd-analyze --user verify <unit>`; project gates (for the dotfiles theme, `scripts/theme/apply.py --check`).
3. **Test isolated when possible.** New compositor config in a nested Hyprland started with `-c <disposable.lua>` from the current Wayland session; user unit as a transient `systemd-run --user --wait ...` or under `dbus-run-session` instead of enabling it; QML probes via `timeout N qs -p <dir>`; throwaway package checks with `pacman -Si`/`paru --review`. Login-critical changes (display manager, kernel, drivers) are not fully testable live: validate more statically and know the live USB/TTY path.
4. **Apply one step, then read errors.** `hyprctl reload config-only` + `hyprctl configerrors`; `systemctl --user daemon-reload && systemctl --user restart <unit>`; after a package upgrade, the package skill's checks. After each step: `journalctl -b -p err --since "2 min ago"`, `journalctl --user -b -p err --since "2 min ago"`, `systemctl --failed`, `systemctl --user --failed`.
5. **Have the rollback ready before it is needed.** File: restore `.bak-*` or `git restore`, then reload/restart the consumer. Unit: `systemctl --user disable --now <unit>`. Package: `sudo pacman -U /var/cache/pacman/pkg/<pkg>-<oldver>.pkg.tar.zst` (cache ~1.1 GB here; only works if the version was not cleaned). Config tree: re-run the generator from the reverted JSON or restore the tarball.
6. **If the session breaks, escape without restarting blindly.** Open a TTY (Ctrl+Alt+F<n> on Linux VT after leaving the compositor) or use the emergency binds if present; log in, restore the file, `hyprctl reload` when the session is alive again; only then retest. Kernel/systemd upgrades need a reboot to apply — schedule it, don't test mid-work.
7. **Prove the restore.** Deliberately roll back once and confirm the previous state returns (config reloads, unit starts, journal clean), then re-apply the intended change if still wanted.
8. **Close with evidence.** Fill `templates/change-and-rollback.md`: files touched, backups, static/isolation output, journal excerpts before/after, rollback command tested, residual risk.

## Pitfalls

- `hyprland --verify-config` runs top-level `hl.exec_cmd`; the verification itself can spawn every session helper. Verify a side-effect-free copy.
- `daemon-reload` does not restart running units; a reboot is required for kernel, systemd and driver upgrades.
- Backups on the same failing filesystem do not survive disk failure; they only cover change mistakes — say which one you have.
- There are no snapshots on this ext4 install (no btrfs/snapper/timeshift/lvm tools): do not claim a snapshot exists; file copies, git and the pacman cache are the rollback tools.
- `journalctl -b` covers the current boot only; `-b -1` needs the previous boot to still be in the journal (persistent here).
- `~/.config/hypr` and `~/.config/quickshell` are symlinks into `~/.dotfiles/config`; put `.bak` copies outside the symlink and roll back through git.
- Skip disabling safety nets (emergency binds, config checks, watchdog) "temporarily"; that is when the lockout happens.

## Verification

Every change step has a static/isolation output with exit 0 and a journal check with no new errors; the backup or snapshot path is real and was exercised or is one documented command away; the pre-change state was restored once to prove the rollback works.
