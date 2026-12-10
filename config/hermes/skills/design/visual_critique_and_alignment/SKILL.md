---
name: visual_critique_and_alignment
description: Use when judging a rendered design with vision.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Visual-QA, Vision, Alignment, Artifacts]
    category: design
    requires_toolsets: [file, coding]
---

# Visual critique and alignment

Inspects a rendered piece with `vision_analyze` and with pixel measurements, and reports
what is actually wrong: misalignment, clipped text, generative artefacts, unbalanced weight.
It does not redesign and it does not trust the model's opinion on exact colours.

## When to Use

- "revisa cómo quedó", "se ve raro", "esto está torcido?"
- After any export: SVG, screenshot, generated image, PDF render.
- Before delivery, always once — a second pair of eyes is cheap, a reprint is not.
- A VLM said "looks good" and something is visibly off.

## Prerequisites

- The rendered artifact at final resolution (PNG/JPG), not a thumbnail.
- `vision_analyze` for semantic checks; `python3` + `PIL` for measurements and colour sampling.

## How to Run

```text
/visual-critique-and-alignment inspect ~/out/hero-1920.png and report what breaks
```

## Quick Reference

| Check | Method |
|---|---|
| Text clipped / vanished | zoom regions at the edges with `vision_analyze(region=...)` |
| Alignment | compare element edges against the grid coordinates you designed |
| Exact colour | sample pixels with PIL, never ask the VLM |
| Generative artefacts | hands, text-in-image, repeated patterns, warped straight lines |
| Balance | blur/scale to 25% and check the visual centre of mass |
| Bleed / margins | measure in px against the print spec |
| Contrast | ratio from sampled hexes (`accessibility_and_contrast_auditing`) |

## Procedure

1. **Look at the whole image first**, unzoomed, and write the one-sentence impression. That
   is the design's hierarchy working or not.
2. **Zoom the edges at full resolution** — the four corners and the four mid-edges —
   `vision_analyze(region=[x1,y1,x2,y2])` on the original pixels. Clipped descenders and
   cut glyphs live there.
3. **Measure alignment with PIL**, not by eye: find the bounding box of the dark pixels in a
   row/column band and compare with the intended grid value. A 3 px offset is invisible to
   the VLM and obvious to a measurement.
4. **Sample the real hexes** (`Image.getpixel`) at the text centre and the background. Report
   both; run the contrast formula. VLM colour names are approximate and unreliable.
5. **Hunt generative artefacts** deliberately: fingers/count of limbs, letterforms inside
   imagery, repeated texture seams, inconsistent light direction, warped straight edges.
6. **Check the squint balance**: downscale to 25%, look at where the mass sits. A heavy
   corner with nothing balancing it is a composition finding, not a nit.
7. **Report as a list with coordinates and severity**: `cropped / unbalanced / artefact /
   off-grid` + where + what to change. One line per finding; no essays.
8. **Re-inspect only the fixed regions** to confirm, not the whole piece again.

## Pitfalls

- **Asking the VLM for exact colours or pixel positions.** It hallucinates both; sample and
  measure instead.
- **Judging a thumbnail** and then discovering the text is 8 px in the real file.
- **Saying "looks good" with no checks run.** A critique without a list is a mood.
- **Missing the platform crop**: the piece may be right and still get clipped by the story UI
  (see `responsive_and_format_adaptation`).
- **Confusing taste with defect.** "I would use more air" is not a finding; "caption sits 6 px
  off the grid" is.
- **Reviewing a re-render from memory** instead of the current file (check mtime).

## Verification

```text
python3 -c "from PIL import Image; im=Image.open('<file>'); print(im.size, im.mode)"
```

The report lists at least the four edge zooms, one pixel-sampled colour pair, and one
measured alignment; and the file inspected has a newer mtime than the last change.
