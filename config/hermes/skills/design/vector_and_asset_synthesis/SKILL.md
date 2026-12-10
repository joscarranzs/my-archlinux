---
name: vector_and_asset_synthesis
description: Use when producing SVG, HTML/CSS or generated artwork.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [SVG, HTML-CSS, Raster, Generation]
    category: design
    requires_toolsets: [file, terminal, coding]
---

# Vector and asset synthesis

Produces the actual artwork: hand-authored SVG with clean geometry, HTML/CSS compositions
that render deterministically, and raster images generated with a locked prompt. Consistency
comes from tokens and line weight, not from luck.

## When to Use

- "hazme el SVG", "monta esto en HTML/CSS", "genera la imagen del hero"
- Icons, diagrams, badges, charts, patterns — anything that must stay sharp at any size.
- An image must be generated and then composed with real text on top.
- A raster asset needs a vector counterpart for print or scaling.

## Prerequisites

- `rsvg-convert` (installed) to rasterise SVG at any size; `python3` + `PIL` to inspect
  output; `image_generate` for raster; `browser_exec` for HTML/CSS screenshots.
- Tokens (palette, spacing, stroke width) from `brand_and_asset_auditing`.

## How to Run

```text
/vector-and-asset-synthesis build the pricing diagram as SVG from these tokens
```

## Quick Reference

| Task | Approach |
|---|---|
| Icon/diagram | Hand-written SVG, `viewBox="0 0 24 24"`, `stroke-width` from tokens |
| Pattern | SVG `<pattern>` or CSS `repeating-linear-gradient`, never a big raster |
| Illustration | `image_generate` with the locked prompt, then compose text as SVG/HTML |
| UI piece | HTML/CSS with the grid from `visual_hierarchy_and_layout` |
| Rasterise | `rsvg-convert -w 2400 -o out.png in.svg` |
| Inspect | `python3 -c "from PIL import Image; im=Image.open('out.png'); print(im.size, im.mode)"` |
| Screenshot HTML | `browser_exec` → `new_tab('file:///abs/path.html')` + `capture_screenshot()` |

## Procedure

1. **Start from the token values**, never from a colour picker: fill/stroke hexes and spacing
   come from `tokens.json` so the asset matches the rest of the system.
2. **Author SVG by hand for geometry** (icons, diagrams, charts). Structure:
   `<svg viewBox>` + `<g id="layer-name">` groups + explicit `fill`/`stroke`; no nested
   transform stacks, no editor-exported metadata, no `style=` blobs when attributes will do.
3. **Keep geometry on a grid**: coordinates as integers or half-pixels, strokes centred, and
   `stroke-linejoin="round"` for anything under 2 px to avoid spikes.
4. **Convert text to paths only when required** (print with an unavailable font, or a logo).
   Otherwise keep `<text>`: it stays selectable, translatable and accessible.
5. **Rasterise and inspect** at 1x and 2x, then zoom the same corner in both. Blurry edges at
   2x mean a raster was embedded in the SVG.
6. **For generated raster**, reuse the master prompt verbatim (`art_direction_and_concepting`),
   generate 3–4 variants, and pick from a contact sheet judged with `vision_analyze`. Ask for
   no text, no logo, no UI.
7. **Compose generated images with vector text**, not with text baked into the generation:
   an HTML/SVG overlay at the final size keeps spellings, kerning and translation correct.
8. **Name and layer for the next person**: `logo-mark`, `bg`, `headline`, so the file is
   editable without archaeology.

## Pitfalls

- **Editor-exported SVG** (Figma/Illustrator) full of `<clipPath>`, transforms and inline
  styles: unreadable and dangerous when scripted. Clean it before shipping.
- **`stroke-width` scaled by the viewBox** — a 1 px stroke on a 24 unit box becomes 4 px at
  96 px. Set it against the final size.
- **Rasters embedded inside SVG** that look fine until printed at 300 DPI.
- **Text baked into a generated image**: unusable for translation, accessibility, or a
  spelling fix.
- **One-off hex values** invented per asset; that is how a system drifts into a collection.
- **`<text>` without a fallback stack** renders in a serif on a machine without the font.
- **Ignoring file weight**: an icon set should be KBs, not MBs; check `ls -lh` before
  shipping.

## Verification

```text
rsvg-convert -w 96 -o /tmp/a.png <file>.svg && python3 -c "from PIL import Image; im=Image.open('/tmp/a.png'); print(im.size)"
```

No raster embeds in the SVG (`rg 'image/xlink|base64' <file>` returns nothing), every fill
resolves to a token, and the asset renders at 2x without blur.
