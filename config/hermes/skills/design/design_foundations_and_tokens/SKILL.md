---
name: design_foundations_and_tokens
description: Use when defining color, type, spacing and shape tokens.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: design
    tags: [Design, Tokens, Color, Typography]
    related_skills: [layout_and_component_craft, ux_flows_and_accessibility_qa]
---

# Design foundations and tokens

Defines the reusable token layer of an interface: semantic color for light and dark, type scale, spacing, radii, elevation, motion and icon sizes. It does not lay out screens or audit finished flows; the sibling skills cover those.

## When to Use

- "define the palette", "create the type scale", "set spacing and radii"
- A codebase has raw hex colors, ad-hoc px paddings or one-off border radii.
- Light and dark themes must stay in sync and pass contrast checks.

Don't use for: grids and component states (`layout_and_component_craft`); auditing delivered screens (`ux_flows_and_accessibility_qa`).

## Prerequisites

Python 3 stdlib for `scripts/contrast_audit.py`. A translation tool only if the repo already uses one; the templates here are plain DTCG JSON.

## How to Run

Copy `templates/tokens.json` into the repo's token source and edit values there. Build the pair manifest from `templates/contrast-pairs.json` and run the gate after any palette edit:

```
python3 scripts/contrast_audit.py templates/tokens.json templates/contrast-pairs.json
```

## Quick Reference

| Concern | Rule | Detail |
| --- | --- | --- |
| Color roles | semantic aliases over primitives | `references/color-system.md` |
| Type scale | 5 roles x 3 sizes, 16px body base | `references/type-space-shape.md` |
| Spacing / shape | 4px base, 8px rhythm, 0-28px radii | `references/type-space-shape.md` |
| Icons / motion | 24px grid, 100-300ms tokens | `references/type-space-shape.md` |
| File format | DTCG `$value` / `$type` / aliases | `references/token-formats.md` |

## Procedure

1. Inventory every literal color, font size, gap, radius and shadow already shipped; name it before allowing new values. Done when the list covers the whole UI.
2. Build primitive ramps (neutral 50-950 plus accent, danger, success, warning, info) and declare the semantic pairs in the manifest. Done when the audit script reports every pair PASS in both themes.
3. Map semantic roles per theme: `bg.canvas`, `surface.*`, `text.primary|muted`, `border.subtle|strong`, `accent.*`, `focus.ring`, `disabled.*`. Follow `references/color-system.md`; done when no component references a primitive.
4. Define type roles (display, headline, title, body, label) with size, line height, track and weight as composite tokens. Done when every text style in the UI matches a role.
5. Put space, radius, elevation, icon size and motion on fixed ladders; no component invents a between-steps value. Done when components consume `var(--...)` (or platform equivalents) only.
6. Emit both themes from the same semantic names and check forced-colors and reduced-motion fallbacks. Done when one attribute or media query flips the theme, per `references/token-formats.md`.

## Pitfalls

- Contrast is measured on the composited background; translucent text over media needs a solid scrim.
- Focus rings count as non-text UI: 3:1 against adjacent colors and a 2px perimeter (WCAG 2.4.13, AAA companion to 2.4.7).
- APCA is research, not a WCAG 2.2 requirement; claim conformance with the sRGB ratio.
- Disabled controls are exempt from contrast minimums but must remain legible.
- Pure white on pure black vibrates on OLED; use near-black surfaces.
- More than four type sizes in one view means the scale is leaking; reassign roles.

## Verification

`scripts/contrast_audit.py` exits 0 with every pair PASS, and a repo search for hex literals or px values in component files finds none outside the token source (layout widths may stay in px).
