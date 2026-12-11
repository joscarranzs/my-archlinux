---
name: ricer_theme_and_token_sync
description: Use when syncing a palette across every surface.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Theme, Tokens, Palette, Consistency]
    category: system
    requires_toolsets: [terminal, file]
---

# Ricer theme and token sync

Keeps one palette authoritative and every surface derived from it: compositor, panel,
terminal, bar, greeter, GTK/Qt. Here that pipeline already exists
(`theme/*.json` → `~/.dotfiles/scripts/theme/apply-theme.py` → generated files); this skill edits the
source, regenerates, and proves there is no drift.

## When to Use

- "cambia los colores", "el tema no cuadra entre kitty y la barra", "añade un acento"
- Any palette, radius, gap, blur or font change that must reach more than one surface.
- A surface kept the old colour after a theme change.
- Before shipping a dotfiles release that touches theming.

## Prerequisites

- `~/.dotfiles/theme/*.json` as the source of truth and `~/.dotfiles/scripts/theme/apply-theme.py` to
  regenerate. `matugen` and `pywal`/`wal` are **not installed** here; do not write a pipeline
  that calls them unless you install and configure one first.
- Fonts: Nerd Font variants must exist (`fc-list | rg -i 'nerd'`), or icons render as boxes.

## How to Run

```text
/ricer-theme-and-token-sync add a warmer accent and propagate it everywhere
```

## Quick Reference

| Surface | Generated file |
|---|---|
| Hyprland | `config/hypr/{theme,look,animations}.lua` |
| Quickshell | `Appearance.qml` in the panel tree |
| Terminal | `config/kitty/theme.conf`, `~/.config/starship.toml` |
| Greeter | SDDM artwork under the theme tree |
| GTK/Qt | `~/.config/gtk-3.0/gtk.css` / qt5ct or kdeglobals |

Figma is a mirror surface, not a source: the same `theme/*.json` become Figma variable
collections and text styles so designs can be built on the real tokens. Mirror one way only —
never copy a Figma value back into `theme/*.json` by hand. Procedure: the `figma_mcp_design` skill and its tokens-and-modes reference.

## Procedure

1. **Measure drift first**: `./scripts/theme/apply-theme.py --check` from `~/.dotfiles`.
   It reports every generated file that no longer matches the source, without writing.
2. **Edit the source, never the output**: change `theme/*.json` (palette, radii, gaps, blur,
   font family). One value, one place.
3. **Regenerate**: `./scripts/theme/apply-theme.py`. Then re-run `--check`; it must be clean.
4. **Assert the tokens that matter landed** with `scripts/token_sync.py --theme
   theme/colors.json --key surface.border --key accent.primary --check
   config/hypr/theme.lua`. Name the keys: completeness is not checkable (a Hyprland theme
   file owns two colours by design; a terminal theme emits a 256-colour cube), and
   `apply-theme.py --check` is what proves everything was regenerated.
5. **Check the surfaces that can fail silently**: a QML panel that binds to a property the
   regeneration removed renders blank; `quickshell -p <panel>/test.qml` prints
   `Configuration Loaded` or the QML error. Kitty needs a new window to repaint.
6. **Keep contrast honest**: after changing the palette, run the contrast ratios
   (`accessibility_and_contrast_auditing`) for text-on-surface pairs. A pretty palette that
   fails 4.5:1 is a legibility bug on a laptop screen in daylight.
7. **Record the variables** you touched in the commit body, so the next person knows what the
   regeneration rewrote.

## Pitfalls

- **Hand-editing `Appearance.qml` or any generated file.** The next run deletes it; worse, a
  hand-added block can break the bindings the panel depends on (this already took the
  launcher down once).
- **Two sources of truth** (`theme.json` plus a hardcoded hex in a QML file). The hardcoded
  one wins visually and rots.
- **Dynamic theming without the generator**: writing matugen/pywal calls into the pipeline
  on a box where they are not installed produces empty templates.
- **Fonts changed but not installed**: `fc-match <name>` returning `DejaVuSans` means the
  theme points at a font the system does not have.
- **Forgetting the greeter**: SDDM runs outside the session and keeps the old colours until
  its files are regenerated.
- **Blur and opacity cost real frames** on this iGPU; measure before raising them globally.

## Verification

```text
cd ~/.dotfiles && ./scripts/theme/apply-theme.py --check && python3 <skill_dir>/scripts/token_sync.py --theme theme/colors.json --key surface.border --key accent.primary --check config/hypr/theme.lua
```

`apply-theme.py --check` exits clean (no file out of sync), `token_sync` reports every named
token present in the target, and the panel you touched starts with `Configuration Loaded` and
no QML errors.
