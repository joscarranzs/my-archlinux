---
name: brand_and_asset_auditing
description: Use when extracting brand tokens from guides or assets.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Brand, Tokens, Palette, Typography]
    category: design
    requires_toolsets: [file, terminal]
---

# Brand and asset auditing

Extracts the exact tokens a brand already owns — hex/rgb palettes, type families and weights,
spacing, radii, grids, logo rules — from a brand book, a CSS/SVG file, or a folder of
assets, and writes them as a machine-readable token file. It never invents a value: anything
the source does not state is marked `missing`.

## When to Use

- "saca los colores/tipografías de esta guía", "qué tokens usa esta web", "audita la marca"
- Before any design or code work that must match an existing identity.
- A PDF brand book, a logo pack, a Figma export, or a live site is the only reference.
- Tokens exist in three places (CSS, SVG, docs) and disagree.

## Prerequisites

- `python3` with `PIL` (installed here) for raster palette sampling; `rsvg-convert` for SVG
  and PDF rasterisation; `fc-list`/`fc-match` for what is actually installed on the box.
- `pdfinfo` for page geometry when the source is a PDF.

## How to Run

```text
/brand-and-asset-auditing extract the palette and type scale from ~/brand/guide.pdf
```

## Quick Reference

| Token | Where it really lives |
|---|---|
| Colour | CSS custom properties, SVG `fill=`, logo PDF, raster pixels |
| Type family | `font-family` stacks, embedded font names in the PDF, `fc-match` |
| Type scale | heading sizes in CSS, measured cap heights in the guide |
| Spacing | `gap`/`padding`/`margin` values, grid gutters |
| Radii / borders | `border-radius`, `stroke-width` |
| Grid | container widths, column counts, breakpoints |
| Logo rules | clear space, minimum size, allowed backgrounds |

## Procedure

1. **Inventory the sources** and label each as authoritative or derived: brand book (text
   values) > design system repo (code) > screenshots (pixels). When they disagree, say which
   one you followed.
2. **Harvest string tokens** from code: `rg -o '#[0-9a-fA-F]{3,8}' --no-filename | sort -u`,
   the same for `rgb(`/`hsl(`, `font-family`, `border-radius`, `gap`. Deduplicate and count
   occurrences, because frequency tells you the real primary without asking.
3. **Sample raster and PDF sources** with `scripts/brand_audit.py <path>`: it clusters
   pixels (median cut via PIL), ignores near-white/near-black background noise, and reports
   hex + share of area. Never eyeball a hex from a screenshot.
4. **Normalise**: lowercase hex, 6 digits (`#abc` → `#aabbcc`), keep alpha 8-digit only when
   the source uses it; name roles (`bg/surface/text/border/accent`) rather than `blue1`.
5. **Measure typography, do not guess**: `fc-match -f '%{family} %{style}\n' <name>` for
   availability; cap height from the guide or from rendered text at a known size
   (`scripts/brand_audit.py --type <image>`).
6. **Record what is missing, explicitly.** A brand guide with no spacing scale is a finding,
   not a licence to invent one — propose values in a separate `proposed` block.
7. **Write `tokens.json`** (source of truth) plus a short `tokens.md` table for humans, and
   note the source file and page/section for every value.
8. **Check contrast before shipping** the palette: `accessibility_and_contrast_auditing`
   decides whether the pair is usable, not the brand book.

## Pitfalls

- **Inventing a "close enough" hex.** Two neighbouring brand colours are a decision the
  brand already made; guessing breaks recognition.
- **Sampling a screenshot with anti-aliasing and compression.** It shifts hues by 5–10%; use
  the vector source or the largest flat area, and report the sample point.
- **Counting CSS variables as colours.** A `--brand-1` reference is not a value; resolve it
  before counting.
- **Ignoring weights.** A family at 300, 500 and 800 is three typefaces in practice: record
  each weight the brand uses.
- **PDF text extracted as glyph soup** when there is no text layer; rasterise and measure
  instead (`rsvg-convert -z 3`).
- **Dropping the licence.** Embedding a commercial font in a web export needs a licence
  check; record what the source says.

## Verification

```text
python3 <skill_dir>/scripts/brand_audit.py <asset-or-dir> --json | head -20
```

Every token in `tokens.json` cites its source, `missing` entries are explicit, and the same
hex does not appear under two different role names.
