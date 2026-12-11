---
name: design_tokens_and_handoff
description: Use when exporting assets and token docs for handoff.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Handoff, Tokens, Export, Assets]
    category: design
    requires_toolsets: [file, terminal]
---

# Design tokens and handoff

Turns a finished system into what production and the client actually need: optimised SVG,
WebP/PDF exports, one token source of truth, and a short doc that says what each variable is
for. It does not redesign anything and does not invent tokens the design did not use.

When the destination is a Figma file rather than a repo, ship the same tokens as Figma variable
collections plus text styles (one mode per theme) instead of a JSON-only package — see
`figma_mcp_design` (its tokens-and-modes reference holds the collection layout).

## When to Use

- "prepara la entrega", "exporta los assets", "pasa los tokens a dev"
- The design is approved and now must survive contact with an implementation.
- A developer asks "what spacing scale?" for the third time.
- Assets are shipping at the wrong weight, size, or colour profile.

## Prerequisites

- Approved tokens and finals; `rsvg-convert` and `python3` + `PIL` (both installed);
  `pdfinfo` to verify page geometry.
- The destination's real requirements: framework, naming conventions, breakpoints.

## How to Run

```text
/design-tokens-and-handoff package the pricing system for the frontend team
```

## Quick Reference

| Output | Spec |
|---|---|
| SVG | `viewBox` kept, no metadata, no embedded raster, `fill` from tokens |
| WebP | quality 80–85, sRGB, 1x and 2x, no upscaling |
| PDF | CMYK for print, sRGB for screen, bleed 3 mm, fonts embedded |
| Tokens | JSON source of truth + CSS custom properties + a table for humans |
| Icons | one `viewBox` (24), `currentColor`, no hardcoded fills |
| Naming | `color.surface.raised`, `space.4`, `radius.pill` — not `grey2` |

## Procedure

1. **Freeze the source of truth** as `tokens.json`: colour, type, space, radius, shadow, and
   the semantic aliases the UI uses (`color.text.muted` → a primitive). Primitive + semantic
   layers; aliases are what developers consume.
2. **Generate the surfaces from that file** with `scripts/export_tokens.py --json tokens.json
   --css out/tokens.css --md out/tokens.md`: one edit propagates. Never hand-maintain two
   token files.
3. **Optimise SVG without breaking it**: strip editor metadata and `<style>` blobs, keep
   `viewBox`, convert `fill:#abc` to tokens, and verify each file still renders
   (`rsvg-convert -w 96`). Do not run a minifier that rewrites path data blindly on artwork
   you have not diffed.
4. **Export rasters from the vector**, not from a screenshot: `rsvg-convert -w <2x>` for
   crisp output, then `PIL` to WebP at quality 82, sRGB, no upscale beyond the source.
5. **Check weights and dimensions** with `ls -lh` and `PIL.size`; an icon over 10 KB or a
   hero over 400 KB needs another pass.
6. **Name files by role and size**: `icon-search-24.svg`, `hero-pricing-1920.webp`. Version
   suffixes (`-final-v2`) are how asset folders rot.
7. **Write the handoff doc** (max one page): what the system is, how to use the tokens, the
   type scale table, breakpoints, asset list with dimensions, and the things that will break
   if ignored (min logo size, safe area, contrast rules).
8. **State the licence and the source** for every font and stock asset, and what is
   placeholder vs final.

## Pitfalls

- **Two token files** (design and code) that drift within a week. One source, generated
  surfaces.
- **Minified SVG that no longer renders** on some engines after aggressive path rewriting.
- **WebP exported from a JPEG screenshot** — soft edges and no transparency.
- **Skipping `viewBox`** so the SVG cannot scale; it becomes a fixed-size image.
- **Delivery without dimensions or naming rules**, which produces 14 renamed copies in a
  week.
- **Fonts shipped without licence**, or referenced by name in CSS without a fallback stack.
- **PDF at screen DPI** for print, or with RGB black text that prints muddy.

## Verification

```text
python3 <skill_dir>/scripts/export_tokens.py --json tokens.json --css /tmp/t.css --md /tmp/t.md && rsvg-convert -w 96 -o /tmp/x.png out/icon-search-24.svg && ls -lh out/
```

`tokens.css` and `tokens.md` regenerate from the JSON, every SVG rasterises at 96 and 192 px
without error, and the handoff doc lists each asset with its dimensions.
