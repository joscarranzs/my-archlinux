---
name: dotfile_architecture_auditing
description: Use when mapping ~/.config modules and symlinks.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Dotfiles, Config-Map, Symlinks, Quickshell]
    category: system
    requires_toolsets: [terminal, file]
---

# Dotfile architecture auditing

Maps how the desktop is assembled before editing it: which paths in `~/.config` are real
files and which are symlinks into `~/.dotfiles`, how `hyprland.lua` (or a legacy
`hyprland.conf`) loads its satellites, which Quickshell panels exist and what they import.
Read-only; it produces the file→role map that every later edit depends on.

## When to Use

- "dónde está la config de X", "qué carga esto", "por qué no se aplica mi cambio"
- First edit in a session on this box, or after a repo reorganisation.
- A change applied to a file that is not the one the compositor reads (symlink trap).
- Before `ricer_theme_and_token_sync` or any Quickshell work.

## Prerequisites

- `~/.dotfiles` present; `readlink`, `find`, `rg`, `tree` (all installed).
- `scripts/config_map.py` for the symlink/duplicate report.

## How to Run

```text
/dotfile-architecture-auditing map ~/.config/quickshell before I add a new panel
```

## Quick Reference

| Question | Command |
|---|---|
| What is a symlink | `find ~/.config -maxdepth 1 -type l -printf '%p -> %l\n'` |
| Where does it point | `readlink -f ~/.config/hypr` |
| Real vs linked | `test -L ~/.config/hypr && echo link \|\| echo real` |
| Load graph (Lua) | `rg -n 'load\(' ~/.config/hypr/hyprland.lua` |
| Load graph (legacy) | `rg -n '^\s*source\s*=' ~/.config/hypr/*.conf` |
| QML tree | `tree -L 2 ~/.config/quickshell` |
| Module imports | `rg -n '^import ' ~/.config/quickshell` |
| Undeclared config dirs | `comm -23 <(ls ~/.config) <(ls ~/.dotfiles/config)` |

## Procedure

1. **Run `scripts/config_map.py ~/.config`**: it lists every symlink with its target, flags
   links pointing outside `~/.dotfiles`, and reports config directories that exist live but
   not in the repo (they are lost on reinstall) or vice versa.
2. **Establish the write path rule**: here `~/.config/*` is a symlink into
   `~/.dotfiles/config/*` (except `hermes/` and `systemd/`). Editing through either path is
   the same file — confirm with `readlink -f` before claiming you edited something.
3. **Trace the load graph, don't guess it.** Hyprland here is configured in **Lua**: a new
   `*.lua` is dead until its name is added to the local `load()` helper in `hyprland.lua`.
   Legacy `.conf` trees use `source = ~/.config/hypr/x.conf`; check which one this repo is.
4. **Map Quickshell panels**: one directory per panel under `~/.config/quickshell/<panel>/`,
   each with a `shell.qml`/`test.qml` entry and its own imports. Note which panels share a
   theme singleton.
5. **Find generated files** before touching them: the theme pipeline writes
   `config/kitty/theme.conf`, `starship.toml`, `config/hypr/{theme,look,animations}.lua`,
   Quickshell `Appearance.qml` and SDDM artwork. They carry the source in `theme/*.json`;
   editing the output is work that the next regeneration deletes.
6. **Write the map**: path → role → owner (hand-written vs generated vs symlinked). Ten lines
   is enough and it survives the session.
7. **Flag the risky paths** explicitly: anything system-wide (`/etc/`, SDDM, PAM) and
   anything that can lock you out of a graphical session belong in the map with a warning.

## Pitfalls

- **Editing a copy.** If `~/.config/hypr` is a symlink, an editor that writes via a temp file
  may replace the link with a regular file and silently detach the repo. Check with `test -L`
  after saving.
- **`ln -sfn` into an existing directory nests the link inside it** instead of replacing the
  path, which is how `~/.hermes/skills` ended up as a real directory. Rename the target first.
- **Assuming `.conf`.** This repo's Hyprland is Lua; `source=` searches find nothing and look
  like a broken config.
- **Missing the generated layer.** A hand edit in `Appearance.qml` disappears on the next
  `apply-theme.py` run, and can break the panel that binds to it.
- **Undeclared directories.** Live-only configs look fine until the machine is reinstalled.
- **Mapping only files, not services**: `systemd --user` units and `/etc` drop-ins are part
  of the architecture too.

## Verification

```text
python3 <skill_dir>/scripts/config_map.py ~/.config
```

Every `~/.config` entry is either a symlink into `~/.dotfiles` or listed as live-only, and the
load graph you reported matches `rg 'load\('` output.
