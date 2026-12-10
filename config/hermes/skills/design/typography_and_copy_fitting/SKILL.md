---
name: typography_and_copy_fitting
description: Use when type scale, pairing or copy fitting is the job.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Typography, Type-Scale, Copy-Fitting, Legibility]
    category: design
    requires_toolsets: [file, terminal]
---

# Typography and copy fitting

Pick a pairing, compute a modular scale, set line-height per size, and make the real copy fit
its box without truncation or overflow. It does not choose colours or compose the layout
(`visual_hierarchy_and_layout`).

## When to Use

- "qué tipografías combinan", "calcula la escala", "no me cabe el texto"
- Text overflows, wraps ugly, or breaks at a different size than designed.
- A piece must scale from 375 px to 1920 px without a second typographic system.
- Before setting type in SVG, HTML/CSS, or a print file.

## Prerequisites

- The actual copy, or a hard character count. "Lorem ipsum" hides every fitting problem.
- `python3` with `PIL` for real font metrics (installed); `fc-list` for what this box has.
- The token file from `brand_and_asset_auditing` when a brand typeface is mandatory.

## How to Run

```text
/typography-and-copy-fitting fit the hero headline into 640x220 at 1280 wide
```

## Quick Reference

| Decision | Default |
|---|---|
| Scale ratio | 1.125 dense UI, 1.2 editorial, 1.25 marketing, 1.333/1.5 display |
| Body size | 16–18 px screen, 9.5–11 pt print; never below 14 px / 8 pt |
| Line-height | 1.5 body, 1.3–1.4 subhead, 1.0–1.15 display |
| Measure | 45–75 characters per line; 66 is the sweet spot |
| Pairing | Contrast in structure: geometric sans + serif, or single family at 2 extremes |
| Tracking | −1 to −3% on display, +1 to +3% on small caps/labels |
| Fitting order | size → tracking → line breaks → copy edit → abbreviation |

## Procedure

1. **Confirm the real copy and the box.** Width and height in px (or mm), plus the maximum
   number of lines allowed. Without the box, fitting is guesswork.
2. **Pick the pairing by structure, not by vibe**: one neutral body family, one display with
   a different skeleton (sans + serif) or the same family at two weights. Two similar
   humanist sans fight each other.
3. **Generate the scale** with `scripts/type_scale.py --base 16 --ratio 1.25 --steps 6`, and
   round to whole pixels; a 15.36 px step is a rendering artefact, not a decision.
4. **Set line-height per size**, not globally: display 1.0–1.15, body 1.5. Line-height is a
   function of measure and size, so smaller text needs relatively more.
5. **Measure before believing**: `scripts/type_scale.py --fit --text "..." --font <path> --box
   640x220 --max-lines 3` returns the largest size that fits. PIL metrics are the real
   widths; a character-count estimate is off by 15–25% between fonts.
6. **Fit in the cheapest order**: reduce size → adjust tracking → rewrite line breaks
   (manual `<br>` or `text-wrap: balance`) → edit the copy → abbreviate last. Shrinking to
   8 px to keep a long headline is a copy problem wearing a type costume.
7. **Check the extremes**: longest word, all caps, accented and wide glyphs (W, M, Ñ), and
   the smallest viewport. Overflow usually comes from the longest single word, not the
   average line.
8. **Check legibility at final size**: body ≥ 14 px on screen, caption ≥ 12 px, and at
   reading distance for print. Then run `accessibility_and_contrast_auditing`.

## Pitfalls

- **Two typefaces with the same skeleton** (two geometric sans): reads as a mistake, not a
  pairing.
- **More than three sizes in one piece.** The hierarchy collapses into noise.
- **Global line-height** applied to display text: headlines get airy and loose.
- **Faux bold/italic** from a family lacking that weight — ship the real face or use a
  different one.
- **Text as an image** to avoid fitting: it breaks accessibility, zoom, and translation.
- **Fitting by character count.** Fonts differ by 20% in width; measure glyphs.
- **Licence ignored.** A trial font in a client deliverable is a legal problem, not a
  styling one.

## Verification

```text
python3 <skill_dir>/scripts/type_scale.py --text "<real copy>" --box <WxH> --max-lines <n> --font <path>
```

Reports a fitting size for the real string, and the rendered result shows no clipped glyph,
no orphan word on its own line, and a measure inside 45–75 characters.
