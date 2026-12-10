---
name: visual_hierarchy_and_layout
description: Use when laying out space with grids and focal points.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Layout, Grid, Hierarchy, Composition]
    category: design
    requires_toolsets: [file]
---

# Visual hierarchy and layout

Structures a canvas so the eye lands where intended: grid math, focal point placement,
proportional scale, intentional negative space. It does not pick colours or typefaces
(`typography_and_copy_fitting`) and does not write copy (`creative_brief_deconstruction`).

## When to Use

- "organiza esto", "no se dónde va el titular", "se ve plano/desordenado"
- Starting a layout with more than three elements.
- A design reads fine at full size and falls apart as a thumbnail — hierarchy problem.
- Before writing any HTML/CSS or SVG for a composition.

## Prerequisites

- Canvas size and safe area from the brief; the destination ratio decides the grid.
- The element inventory with its priority order (what must be seen first, second, third).

## How to Run

```text
/visual-hierarchy-and-layout lay out the pricing hero at 1440x900, CTA first
```

## Quick Reference

| Decision | Rule of thumb |
|---|---|
| Columns | 12 for product UI, 6 for editorial, 4 for posters |
| Gutter | 16–24 px at 1440, 8–12 px at 375 |
| Baseline grid | 4 px (UI) or 8 px; every spacing a multiple of it |
| Focal point | One per canvas, at a thirds intersection or on the optical centre |
| Optical centre | ~50% x, ~48% y — geometric centre looks low |
| Type scale ratio | 1.25 body→h3, 1.333 h2, 1.5 h1 |
| Negative space | ≥ 30% of the canvas for editorial, ≥ 50% for premium |
| Alignment | Everything aligns to something; nothing is centred by accident |

## Procedure

1. **Rank the elements** before placing any: 1 primary, 2 support, 3 detail. If two share
   rank 1, the layout will fight itself.
2. **Choose the grid from the destination**, not from aesthetics: 12 columns for responsive
   UI, 6 for print/editorial, 4 for social where text is short.
3. **Place the focal point first** — on a rule-of-thirds intersection, or on the optical
   centre for symmetrical layouts. Everything else is arranged around it.
4. **Build hierarchy with four levers, in this order**: size, weight/contrast, isolation
   (negative space), colour. Size alone is the blunt one; isolation is the strongest and the
   most forgotten.
5. **Snap all spacing to the baseline grid** (multiples of 4 or 8). Optical nudges are
   allowed at ±1–2 px, documented, not improvised.
6. **Check the squint test**: blur the composition (or step back). If the order is still
   primary → support → detail, the hierarchy works; if everything merges, the contrast is
   insufficient.
7. **Check the thumbnail**, then the 320 px version: text under ~16 px equivalent becomes
   texture, so the thumbnail is a real deliverable, not a preview.
8. **Write the layout as numbers** (boxes in px or `fr` units). Vague layouts cannot be
   reproduced; `vector_and_asset_synthesis` will need these numbers exactly.

## Pitfalls

- **Centring everything.** Centred blocks have no reading path; use it for one element per
  composition, deliberately.
- **Equal visual weight everywhere**, which reads as "no hierarchy" no matter how tidy it is.
- **Margins smaller than 4% of the short side.** On screen it looks cramped; in print it
  bleeds.
- **Grid violated "just this once".** Ten exceptions is a grid that was wrong; fix the grid.
- **Filling space because it is empty.** Negative space is the cheapest way to make one
  element look premium.
- **Designing at the final export size only.** Check at 100%, 50% and thumbnail — hierarchy
  that only works at one zoom is luck.

## Verification

State the grid (columns, gutter, margin), the baseline unit, and the focal point coordinates.
Run the squint test at 25% zoom: the intended order must still read. If two elements tie, one
of them loses size or isolation before the layout is called done.
