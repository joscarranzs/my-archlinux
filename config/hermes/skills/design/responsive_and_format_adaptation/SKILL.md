---
name: responsive_and_format_adaptation
description: Use when one master must fit every aspect ratio.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Responsive, Aspect-Ratio, Formats, Adaptation]
    category: design
    requires_toolsets: [file, terminal]
---

# Responsive and format adaptation

Takes one master and derives every delivery: 16:9, 9:16, 1:1, 4:5, print. Recomposes rather
than scales, keeps the focal point alive in each crop, and moves text instead of shrinking it.
It does not design the master (`visual_hierarchy_and_layout`) or export the files
(`design_tokens_and_handoff`).

## When to Use

- "pásalo a story/banner/cuadrado", "necesito todos los formatos", "en vertical se corta"
- A master exists and four to ten derivatives are due.
- Text disappears under the platform UI in 9:16.
- A printed piece must match its screen version.

## Prerequisites

- The master with its focal point and safe area marked (coordinates matter).
- `scripts/aspect.py` for the crop math; `rsvg-convert` or `PIL` to render the previews.

## How to Run

```text
/responsive-and-format-adaptation adapt the campaign master to 1:1, 9:16 and 16:9
```

## Quick Reference

| Format | Ratio | Watch out |
|---|---|---|
| Feed square | 1:1 | Text near edges; centre the focal point |
| Feed portrait | 4:5 | Crops the sides of a 16:9 master |
| Story / Reel | 9:16 | ~250 px top and bottom eaten by UI; keep text in the middle 60% |
| Banner / hero | 16:9 | Loses vertical content first |
| Print A4/A3 | 1:1.414 | Bleed 3 mm, safe margin ≥ 5 mm from trim |
| OOH | varies | Reading distance sets the minimum type size |

## Procedure

1. **Mark the master's focal point and safe area once** (x, y in px or %). Every derivative
   inherits those two facts; without them the adaptation is guesswork.
2. **Derive by recomposition, not by scaling.** Scaling a 16:9 into 9:16 shrinks the type
   below legibility. Rebuild the layout at the target ratio using the same grid rules.
3. **Compute the crop with `scripts/aspect.py --from 1920x1080 --to 1080x1920 --focus 0.62,0.38`**
   to get the crop rectangle that keeps the focal point inside the safe area, or the padding
   needed when the target is wider.
4. **Move text, do not resize it.** Same type sizes across formats (or a documented step);
   a headline at 72 px in 16:9 stays 72 px in 1:1 and re-wraps.
5. **Respect each platform's chrome**: story/reel UI covers roughly the top 250 px and bottom
   250 px of 1080×1920 — keep live text inside the middle band.
6. **Check the extremes' extremes**: the most vertical and the most horizontal target. If both
   hold, the middle ones will.
7. **Render previews and compare side by side** (contact sheet) before exporting; a crop that
   looks fine alone often duplicates or drops a secondary element in the set.
8. **Log the derivation table**: target, canvas, crop, type sizes, deviations. That table is
   what `design_tokens_and_handoff` ships.

## Pitfalls

- **Uniform scaling** across ratios, which is how a type block becomes unreadable on mobile.
- **Losing the focal point** in the crop because the safe area was never marked.
- **Text inside the platform UI zone** in 9:16: it is invisible in practice.
- **Cropping the master destructively** instead of working from a copy; keep the master
  untouched at its native ratio.
- **Print treated as a scaled screen**: DPI, bleed and colour profile are different
  constraints, not a resize.
- **Deriving each format independently** so the set no longer looks related.

## Verification

```text
python3 <skill_dir>/scripts/aspect.py --from <master> --to <target> --focus <x,y>
```

For each target, the focal point stays inside the safe area, type sizes match the table, and
no live text lands in a platform chrome zone. Compare the finals in one contact sheet.
