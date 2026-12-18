---
name: desktop_visual_and_ui_audit
description: Use when auditing desktop and Quickshell visual glitches.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: system
    tags: [Audit, Visual, Quickshell, Theme, Contrast, Fonts]
    related_skills: [quickshell_qml_development, design_foundations_and_tokens, system_and_dotfiles_functional_audit]
---

# Desktop visual and UI audit

Detects visual faults on the desktop and in the Quickshell panels and themes: overlaps, clipped text, overflow from scale or monitor resolution, misaligned margins and radii, missing fonts and low contrast between light and dark modes. Runtime errors belong to `system_and_dotfiles_functional_audit`; fixes go to the owning config or theme skill.

## When to Use

- "se ve mal", "texto cortado", "paneles solapados", "no se lee", "fuente no carga"
- After changing monitor, scale, resolution or theme mode.
- Reviewing a new panel or a theme regeneration before committing.

Don't use for: journal/systemd/QML runtime errors (`system_and_dotfiles_functional_audit`); editing Hyprland or QML (`hyprland_config_engineering`, `quickshell_qml_development`); defining tokens (`design_foundations_and_tokens`).

## Prerequisites

Wayland session with grim, slurp, hyprctl, qs, fc-list and fc-match. Theme JSONs at `~/.dotfiles/theme/*.json` and the generator `~/.dotfiles/scripts/theme/apply.py`. `vision_analyze` to inspect screenshots.

## How to Run

```
python3 scripts/visual_audit.py
grim -o eDP-1 /tmp/desktop-eDP-1.png
```

Inspect the PNG with `vision_analyze` and walk `references/visual-checklist.md`; record findings in `templates/visual-findings.md`.

## Quick Reference

| Area | Checks | File |
| --- | --- | --- |
| Geometry | layers vs logical monitor bounds, duplicate namespaces, logical size | `scripts/visual_audit.py` |
| Fonts | typography families vs `fc-match`, minimum type size | same |
| Contrast | palette pairs per mode: text 4.5:1, focus 3:1 | same |
| Theme drift | `apply.py --check` | same |
| Manual passes | screenshots per monitor, panels, scale, light/dark | `references/visual-checklist.md` |
| Report | findings table | `templates/visual-findings.md` |

## Procedure

1. Run `scripts/visual_audit.py` for geometry, fonts, contrast and drift; resolve or document each finding. Done when it exits 0 or every exception has a reason.
2. Capture one screenshot per monitor: `grim -o <output> /tmp/desktop-<output>.png`. Inspect with `vision_analyze`: bar edges, tooltips, popups, OSD, lock screen, launcher.
3. Check overlaps and clipping: layer surfaces must fit the logical monitor size (width/scale); duplicate namespaces mean two surfaces (the double-bar bug); long labels (clock, workspace names, track titles) must ellipsize, not push siblings.
4. Check scale and resolution: eDP-1 runs 1920x1080 at 1.5, so logical size is 1280x720; verify crisp 1px strokes, non-blurry icons and popups that fit vertically. Test another scale only through `hyprland_config_engineering`.
5. Check margins and radii against `theme/scale.json` and `theme/look.json`: same spacing step between bar and panel padding, same radius on matching surfaces; a value outside the ladder is a finding.
6. Check fonts: every family in `theme/typography.json` must resolve via `fc-match -f '%{family}\n' "<family>"` to itself; a fallback (DejaVu, Noto) means missing font. Confirm icon ligatures (Material Symbols Rounded) and terminal mono.
7. Check contrast per mode from `palette.json`: text 4.5:1 on base and raised, focus ring 3:1; `text/inkFaint` and `text/disabled` are informational. Toggle mode with `apply.py` and re-check.
8. Write findings in `templates/visual-findings.md` with the owner skill; re-run after fixes.

## Pitfalls

- `hyprctl layers` geometry is in logical pixels: compare against width/scale, not physical resolution.
- Two surfaces with the same namespace are the duplicate-instance bug; kill the stale process instead of resizing panels.
- `apply.py --check` reports drift; generated files (theme.lua, look.lua, animations.lua, Appearance.qml, kitty, Hermes skin) are never edited in place.
- A missing font shows as a fallback in `fc-match`, not as an error; fonts added under `~/.local/share/fonts` may need `fc-cache -f`.
- `text/inkFaint` and disabled text are exempt from 4.5:1; don't fail the audit on them, but check readability.
- Screenshots capture only what is visible; open hidden workspaces, tooltips and popups before capturing.
- A theme switch can change contrast; check both light and dark, not only the active mode.
- A zero-size QML warning that leaves a panel empty is a functional bug first (see `system_and_dotfiles_functional_audit`).

## Verification

`scripts/visual_audit.py` exits 0 or lists only documented exceptions, screenshots at logical size show no clipping or overlap on each monitor, `fc-match` resolves every theme family, palette pairs pass in both modes, and `apply.py --check` reports in sync.
