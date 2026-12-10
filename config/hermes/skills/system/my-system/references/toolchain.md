# Toolchain, packages, maintenance

## Languages and editors

| | |
|---|---|
| Python | 3.14.9, `uv`/`uvx` from the standalone installer (Hermes builds its tool venvs with it) |
| Node | v26.14.0, `npm` global prefix `~/.npm-global` |
| Rust | 1.100.1 (`cargo`), `tree-sitter-cli` 0.27 installed to `~/.local` — it shadows the pacman 0.26.9 and `nvim-treesitter` v1.x needs ≥0.26.1 |
| Neovim | 0.12.7, config in **`~/.config/nvim` — its own repo** (`joscarranzs/neovim-config`), not a submodule, not tracked here. It keeps its own colourscheme (`theme.lua`, hand-owned): the desktop palette is pitched for large surfaces and does not survive as running text. `apply-theme.py` must not touch it. |
| Terminal | kitty, palette generated into `config/kitty/theme.conf` |
| Files | nautilus (GUI), yazi (TUI, `config/yazi/`), `eza`/`bat` aliased over `ls`/`cat` |
| Media | mpv, imv, evince, obs-studio |

Shell niceties in `config/shell/bashrc`: `fzf` with `fnv()` (pick a file → `$EDITOR`; preview
disabled on purpose — fzf 0.74.5 mis-parses its own `--preview`), `zoxide`, `starship`, history
100k with `ignoreboth:erasedups`. `EDITOR`/`VISUAL` = `nvim`.

## Package lists (`packages/`, 118 lines total)

| File | Count | Install |
|---|---|---|
| `pacman.txt` | 88 explicit | `sudo pacman -S --needed - < packages/pacman.txt` |
| `aur.txt` | 3 — `paru-bin`, `genoffice-bin`, `omasnap-bin` | `paru -S --needed - < packages/aur.txt` |
| `npm.txt` | 2 | `npm install -g $(grep -v '^#' packages/npm.txt)` |
| `local.txt` | 23 | manual: herdr*, hermes wrappers, `jq` static, `uv`, `tree-sitter`, `pygount` |

Fonts are only two families, both pacman: `ttf-jetbrains-mono-nerd` (UI/terminal/code, ligatures on)
and `ttf-material-symbols-variable` (icons). `~/.local/share/fonts` is empty by design; Japanese
comes from `noto-fonts-cjk`. Icons use Material Symbols Rounded at `wght 700, GRAD 0, opsz 24, FILL 0`.

## Maintenance commands (in `~/.local/bin`, sourced from `scripts/system/`)

| Command | Does |
|---|---|
| `upgrade-system` | pacman + AUR + Node, then tidy the cache and report leftovers |
| `clean-system` | `paccache -rk0` — non-interactive equivalent of `pacman -Scc` |
| `optimize-system` | system trimming pass |
| `shutdown-in` | delayed shutdown with a broadcast warning |
| `hermes-db-compact` | compacts `~/.hermes/state.db` |
| `hc` | herdr shorthand |

Wifi repair ladder: `wifi-single-owner.sh` → `wifi-boot-fix.sh` → `wifi-rescue.sh` →
`nm-iwd-switch.sh`, with `docs/wifi-iwd-to-networkmanager.md` explaining why stopping iwd killed
the radio and the order that hands it back without going offline.

## Theme pipeline

`~/.dotfiles/theme/` holds `colors.json`, `look.json`, `animations.json`, `typography.json` and
`palettes/{farline-dark,farline-light,warm-paper}.json`. Active palette: **farline-dark** (ink-blue
charcoal, paper-grey inks, muted mineral accents; from `atif-1402/omarchy-farline-theme`
re-pitched onto the desktop's role ladder).

```bash
./scripts/theme/use-palette.py <name>   # switch palette
./scripts/theme/apply-theme.py          # regenerate every consuming surface
./scripts/theme/apply-theme.py --check  # render, diff, write nothing
./scripts/theme/contrast-report.py      # contrast audit
```

Templates live in `scripts/theme/templates/` (`general/`, `tools/`). A fix made in a generated file is
deleted by the next run: on 2026-12-09 the launcher's `Appearance.qml` carried a hand-added label-metrics
block (commit `f3d961d`) that the template lacked, so regenerating dropped `launcherItemHeight` /
`launcherRowHeight` and the launcher stopped rendering. Move such a change into the template first.

Generated consumers: hypr `theme/look/animations.lua`, kitty `theme.conf`, `~/.config/starship.toml`,
Quickshell token files, SDDM artwork (`sddm-assets.py`), `~/.config/herdr-app/themes/`, yazi
`theme.toml`, gsettings, and the **Hermes skin** `$HERMES_HOME/skins/<palette>.yaml`. Nothing pins a
colour by hand — a hand-picked name outlives the palette it belonged to.

The Hermes skin is written straight to `~/.hermes/skins/farline-dark.yaml` (not into the repo), and
the generator deletes skins it generated for a previous palette but skips symlinks. Activate it with
`hermes config set display.skin farline-dark`; the gateway repaints every surface live. The committed
copy at `config/hermes/skins/farline-dark.yaml` is a snapshot: after a palette change,
`cp ~/.hermes/skins/farline-dark.yaml ~/.dotfiles/config/hermes/skins/` and commit, or the repo copy
silently drifts (it was already behind on 2026-12-09).
