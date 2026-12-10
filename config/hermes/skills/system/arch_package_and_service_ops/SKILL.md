---
name: arch_package_and_service_ops
description: Use when installing, resolving or enabling Arch packages.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Arch, Pacman, AUR, Systemd-User]
    category: system
    requires_toolsets: [terminal, file]
---

# Arch package and service ops

Installs and resolves packages from the official repos and the AUR, untangles `-git` package
conflicts around Hyprland/Aquamarine, and enables user services without breaking the session.
It does not edit `/etc` configs beyond what a unit enable needs.

## When to Use

- "instala X", "esto sale del AUR", "el paquete hyprland-git da conflicto"
- A dependency is missing for a panel, theme or script.
- A `systemd --user` unit must run on login (idle daemon, gateway, panel service).
- Something broke right after an update.

## Prerequisites

- `pacman` and `paru` installed (`yay` is not). AUR builds need `base-devel` and network.
- `systemctl --user` works in the session; `sudo` for system packages only.

## How to Run

```text
/arch-package-and-service-ops install quickshell deps and enable the panel service
```

## Quick Reference

| Task | Command |
|---|---|
| Sync + upgrade everything | `sudo pacman -Syu` |
| Install from repos | `sudo pacman -S <pkg>` |
| Install from AUR | `paru -S <pkg>` |
| Foreign/AUR list | `pacman -Qm` |
| Who owns a file | `pacman -Qo <path>` |
| What needs it | `pacsift --deps` or `pacman -Qi <pkg>` |
| Hyprland stack versions | `pacman -Q hyprland aquamarine quickshell hypridle` |
| Rebuild an AUR `-git` pkg | `paru -S --rebuild <pkg>` |
| User unit | `systemctl --user enable --now <unit>` |
| Unit logs | `journalctl --user -u <unit> -n 50 --no-pager` |
| Reload user units | `systemctl --user daemon-reload` |

## Procedure

1. **Search before installing**: `pacman -Ss <name>` then `paru -Ss <name>`. Prefer the repo
   package; the AUR `-git` variant is a moving target that owns its own dependencies.
2. **Upgrade before adding**: `sudo pacman -Syu`, never a partial `-Sy <pkg>` — Arch breaks on
   partial upgrades (mismatched libraries is the usual symptom).
3. **Check the conflict before the AUR build**: `pacman -Q <pkg>` and `pacman -Qi <pkg> | rg
   'Provides\|Conflicts'`. `hyprland-git` conflicts with `hyprland`; one has to go, and
   `aquamarine-git` must match the compositor's git line.
4. **Rebuild the whole `-git` group when one member moves**: hyprland, aquamarine and the
   plugins built against them are ABI-coupled. Rebuild together (`paru -S --rebuild`), then
   restart the session.
5. **Keep a pre-update snapshot** when the update touches the compositor or the kernel
   (`tty_recovery_and_fallback_guard`): a broken session is recovered fastest from a rollback.
6. **Enable user units, not system ones**, for anything desktop-scoped; `systemctl --user`
   units die with the session unless lingering is enabled, and lingering is a deliberate
   choice, not a default.
7. **Reload, then verify the unit is active and quiet**: `systemctl --user status <unit>
   --no-pager` and the journal for restarts. A unit in `activating (auto-restart)` is failing
   silently.
8. **Record what changed**: package, version, whether it replaced another, and any service
   enabled. That line is what makes the next update debuggable.

## Pitfalls

- **`pacman -Sy <pkg>`**: partial upgrade, the classic way to break a rolling release.
- **Mixing official Hyprland with AUR `-git` plugins**: the plugin loads and crashes the
  compositor on version mismatch. Rebuild or remove it.
- **`sudo` on AUR helpers**: `paru` must build as your user, it escalates only for install.
- **Enabling a unit that needs the graphical session** (`graphical-session.target`): a plain
  `enable` starts it before Wayland exists. Use the target's `WantedBy` and
  `After=graphical-session.target`.
- **Editing `/etc/pacman.conf`** without a backup, or adding a repo for a single package.
- **Ignoring `pacman` output about `.pacnew`**: config drift accumulates until a package
  stops reading the file you think it reads.
- **Rebooting to "fix" it** before reading the journal: the evidence disappears with the
  previous boot.

## Verification

```text
pacman -Q <pkg> && systemctl --user is-active <unit> && journalctl --user -u <unit> -n 5 --no-pager
```

The package reports the expected version, the unit reports `active`, and the last five journal
lines show no restart loop.
