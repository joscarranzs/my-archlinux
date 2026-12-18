---
name: arch_safe_package_management
description: Use when managing Arch packages with pacman or AUR helpers.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: system
    tags: [Arch, Pacman, Paru, Maintenance]
    related_skills: [arch_system_rollback_validation]
---

# Arch Safe Package Management

Installs, upgrades and cleans packages on Arch with pacman and paru, checking dependencies, conflicts and `.pacnew` files before and after changes. This box runs pacman 7.1.0, paru 2.2.1 (paru-bin) and pacman-contrib 1.13.1 (`pacdiff`, `checkupdates`, `paccache`); no `yay`.

## When to Use

- Install, remove or upgrade packages, or rebuild AUR packages.
- A `.pacnew`/`.pacsave` file appeared, or orphaned dependencies need review.
- A build warns about conflicts, replaces or partial upgrades.

Don't use for: rollback planning and backups (see `arch_system_rollback_validation`); non-Arch managers.

## Prerequisites

Read the Arch news (https://archlinux.org/) before a big upgrade; check the `pacman -V` version and enabled repos in `/etc/pacman.conf`. Back up `/etc` files you will touch and save `pacman -Qqe` when the package set changes. Upgrade only when there is time to fix fallout.

## How to Run

Query → plan → full upgrade → reconcile `.pacnew` → clean → verify. Recipes in `references/pacman-and-aur.md`; record the change in `templates/package-change.md`.

## Quick Reference

```bash
checkupdates                        # pending updates without touching the db
pacman -Qu                          # outdated installed packages
pacman -Si <pkg>                    # candidate: deps, conflicts, replaces, optdepends
pacman -Qi <pkg>                    # installed: version, required by, backup files
pacman -Qo <file>                   # which package owns a file
pacman -Qdtq                        # orphaned dependencies (review first)
pacman -Qm                          # foreign / AUR packages
sudo pacman -Syu                    # the only supported way to upgrade
paru -Sua                           # upgrade AUR packages only (as user, not root)
paru -S <pkg>                       # AUR install; review the PKGBUILD
pacdiff -o                          # list pending .pacnew/.pacsave files
sudo pacdiff -s                     # merge interactively with sudo/sudoedit
paccache -rk3                       # keep the 3 newest cached versions per package
sudo pacman -Rns <pkg>              # remove with deps, no .pacsave left
```

## Procedure

1. **Plan with the db untouched.** `checkupdates` lists pending upgrades safely; note kernel, systemd, glibc, wayland and hyprland entries and read Arch news for manual interventions.
2. **Never partial-upgrade.** Always `sudo pacman -Syu`; never `pacman -Sy <pkg>` or `-Syuw`. `IgnorePkg` and skipped `-Su` after a failed sync create the same unsupported state. If `-Su` fails after the sync, fix it before any other package operation.
3. **Inspect before installing.** `pacman -Si` shows depends, conflicts, replaces and optdepends; `pacman -Qi` shows what would break. Read file-conflict errors instead of reaching for `--overwrite`; `--overwrite`, `-Rdd` and `--nodeps` only with Arch developers' explicit advice.
4. **AUR discipline.** `paru -S <pkg>` shows the PKGBUILD; check it, last update and source. Run `paru -Sua` after repo upgrades that bump sonames: foreign packages are not rebuilt by pacman and break silently.
5. **Apply and watch the output.** `sudo pacman -Syu`; read warnings about `.pacnew`, scriptlets and hooks. Reboot or restart services after kernel, systemd or library upgrades: running processes keep old libraries.
6. **Reconcile `.pacnew` immediately.** Never overwrite the live file blindly. Compare live vs `.pacnew` (`sudo pacdiff -s`, or `diff` via `terminal`), merge both changes, delete the `.pacnew` afterwards. Decide `.pacsave` files on removal the same way; keep a copy if in doubt.
7. **Clean carefully.** Review `pacman -Qdtq` before `sudo pacman -Rns` (optional deps are not orphans); keep cache versions that may be your rollback path (`paccache -rk3`, never `-Scc` before a risky change); `paru -Sc` for paru's own cache.
8. **Verify.** `checkupdates` quiet, `systemctl --failed` and `systemctl --user --failed` clean, `journalctl -b -p err --since "10 min ago"` without new errors, `pacdiff -o` empty.

## Pitfalls

- `pacman -Sy pkg` is a partial upgrade even when it looks innocent; the same goes for `-Syuw` and `IgnorePkg`.
- A forgotten `.pacnew` leaves old configuration in charge: classic causes of broken `pacman.conf`, sudoers or daemons after months.
- `pacdiff` needs root to write `/etc`; `sudo pacdiff -s` edits with `sudoedit`. `pacdiff -o` only lists.
- `pacman -Rns` adds `-n`, so no `.pacsave` is created; if the config matters, back it up before removing.
- Foreign packages (`pacman -Qm`) need `paru -Sua` after library bumps; `paru` must not be run as root.
- The package cache is the downgrade mechanism (`pacman -U /var/cache/pacman/pkg/<pkg>-<ver>.pkg.tar.zst`); aggressive cache cleaning removes that option.

## Verification

The full `-Syu` completed, no pending `.pacnew`/`.pacsave` remains, no failed system or user units, no new journal errors, and orphans and cache were reviewed rather than blindly removed.
