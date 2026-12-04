# Dotfiles: the repo, the symlinks, the scripts

## Repository

`~/.dotfiles` → GitHub `git@github.com:joscarranzs/my-archlinux.git`.

- Working branch: `development`. `master` is the released line; work is squashed into it by
  PR. There is a second branch, `skills`, checked out in a **separate worktree** at
  `~/.local/share/hermes/skills` (that is the real path behind `~/.hermes/skills`).
- Backup strategy is **remote tags**, not long-lived branches. Do not invent a branch per
  directory: `config/hermes/plugins/` and `config/hermes/skills/` already live in this tree.
- Top level: `AGENTS.md`, `config/`, `docs/`, `etc/`, `hosts/`, `packages/`, `patches/`,
  `scripts/`, `theme/`, `wallpapers/`.
- `AGENTS.md` holds the repo's own working rules. Read it before a multi-file change; it is
  shorter than this file and it wins.

## Symlink map

`$HOME` level:

| Link | Target |
|---|---|
| `~/.bashrc` | `~/.dotfiles/config/shell/bashrc` |
| `~/.bash_profile` | `~/.dotfiles/config/shell/bash_profile` |
| `~/.scripts` | `~/.dotfiles/scripts` |
| `~/.theme` | `~/.dotfiles/theme` |
| `~/.wallpapers` | `~/.dotfiles/wallpapers` |

`~/.config` level (symlinked): `chromium-flags.conf`, `environment.d`, `fontconfig`,
`gtk-3.0`, `gtk-4.0`, `hypr`, `kitty`, `quickshell`, `sddm`, `yazi`.

`~/.config` real directories, **not** in the repo: `nvim` (separate repo
`neovim-config`), `herdr-app`, `blender`, `chromium`, `chromium-headless`, `dconf`, `gh`,
`mpv`, `obs-studio`, `libreoffice`, and other application state.

`~/.config/hyprland.lua` is a compatibility symlink to `~/.config/hypr/hyprland.lua`.

Editing a symlinked file edits the repo — that is the point. Then commit, or the next
`git status` is a lie about what is installed.

## Scripts inventory

`~/.dotfiles/scripts/` — reachable as `~/.scripts/`.

- `session/` — `bar.sh`, `battery.sh`, `brightness.sh`, `calendar.sh`, `capslock-state.sh`,
  `captive-portal.sh`, `context.py`, `hypr-event-stream.py`, `kanban-feed.py`, `kanban.sh`,
  `launcher.sh`, `lock-and-suspend.sh`, `lockscreen.sh`, `on-battery.sh`, `tokens.sh`,
  `webapp.sh`, `wifi.sh`. These are the summoners for panels and the bind targets.
- `system/` — `clean-system`, `optimize-system`, `install-sddm.sh`,
  `install-power-policy.sh`, `install-resolved-hardening.sh`, `nm-wifi-backend.sh`,
  `nm-iwd-switch.sh`, and app wrappers (`nautilus`, `nvim`, `pdfcraft`, `deckcraft`,
  `gridcraft`).
- `theme/` — `apply-theme.py`, `contrast-report.py`, `verify-fonts.sh`, `templates/`.
- `skills/` — `validate-user-skills.py`.
- `icon-contrast.py` at the repo root of `scripts/`.

Conventions: bash with `set -euo pipefail`, quoting, and no hardcoded `/home/...` — use
`$HOME` or `$(dirname "$0")`. A script that only works from one directory is a bug in this
repo.

## The `~/.local/bin` trap

`~/.local/bin` shadows real binaries with wrappers: `hermes`, `herdr`, `herdr-app`,
`herdr-core`, `nautilus`, `jq`, `nvim`, `context`, `clean-system`, `optimize-system`,
`pdfcraft`, `deckcraft`, `gridcraft`, `powerprofilesctl`, `pygount`, `hyprland-share-picker`,
`hermes-db-compact`.

Inside a wrapper, `command -v <its own name>` returns **the wrapper**, so a naive
re-invocation loops forever and hangs the panel. Resolve the real binary by absolute path
(`/usr/bin/nautilus`) or by dropping `~/.local/bin` from `PATH` for that call.

## Docs that already exist

`~/.dotfiles/docs/`:

- `design-system.md` — tokens, spacing, the shared visual recipe.
- `maintenance.md` — periodic chores.
- `redesign-2026-11-23.md` — the reasoning behind the current look.
- `wifi-iwd-to-networkmanager.md` — why NM owns `wlan0` and iwd was retired (iwd destroyed
  the netdev on exit). Read this before touching Wi-Fi.

## Commits

English, conventional commits, one intent per commit, and the body states the verification
that was actually run. `git -C ~/.dotfiles status` before and after; never `git add -A` over
unrelated dirty state (application settings files show up modified all the time).
