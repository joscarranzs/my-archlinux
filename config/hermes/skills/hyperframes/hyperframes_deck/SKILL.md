---
name: hyperframes_deck
description: Use when an HTML deck must become a PDF or PPTX.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Slides, Deck, PDF, PPTX]
    category: hyperframes
    requires_toolsets: [terminal, file]
---

# Deck from HTML slides

Builds a presentation as HTML, one `<section>` per slide, exports it losslessly to PDF with
Chromium, and converts to PPTX only when the recipient must edit — with the caveat that a
conversion is a rebuild, not a copy. It does not animate the video version
(`hyperframes_motion_and_speed_ramps`).

## When to Use

- "hazme una presentación/ppt", "un deck para el cliente", "esto en PowerPoint"
- Content must be presented live, printed, or handed over as slides.
- A video or page exists and the same material needs a deck form.
- Someone asks for `.pptx` and expects the layout to survive.

## Prerequisites

- `chromium` (present) for PDF, `libreoffice`/`soffice` (present) for PPTX/ODP, `pdfinfo` and
  `pdftoppm` (poppler) to count pages and inspect them.
- `scripts/deck_to_pdf.py` for the export.

## How to Run

```text
/hyperframes-deck build a 10-slide deck from this outline and export the PDF
```

## Quick Reference

| Task | Command |
|---|---|
| Export PDF | `python3 scripts/deck_to_pdf.py deck.html --out deck.pdf` |
| Page count | `pdfinfo deck.pdf \| rg Pages` |
| Pages to images | `pdftoppm -png -r 60 deck.pdf /tmp/slide` |
| PPTX via LibreOffice | `soffice --headless --convert-to pptx deck.pdf` — rebuild, see step 6 |
| Editable PPTX | `uv run --with python-pptx python build_deck.py` |
| Slide size | 16:9 → 1280×720 px or 13.333×7.5 in, margin 0 |
| One slide preview | `chromium --headless --screenshot=/tmp/s.png --window-size=1280,720 deck.html#s3` |

## Procedure

1. **One slide, one idea.** A title plus at most three supporting lines. A wall of text is a
   document, not a slide.
2. **Write the slides as sections**, in order, in one HTML file: `<section class="slide">` with
   a heading and its content. Keep the content fluid inside a fixed frame.
3. **Set the print rules**: `@page { size: 13.333in 7.5in; margin: 0 }`, `box-sizing: border-box`
   everywhere and `.slide { width: 1280px; height: 720px }` with `break-before: page` on
   `.slide + .slide`. The exporter compares the page count with the number of sections, which
   catches a split or merged slide — it cannot see content that overflows inside the fixed
   height, so step 5 is not optional.
4. **Export with the script** — it injects that print CSS into a temp copy, runs Chromium
   headless and checks the page count matches the number of sections.
5. **Look at every page**: `pdftoppm -png -r 60` then `vision_analyze` on the images. Overflowing
   text, orphan headings and cut tables are what a deck review is for.
6. **Decide the PPTX path honestly.** `soffice --headless --convert-to pptx deck.pdf` is a
   conversion, not a copy: open the result on one slide before promising anything, because what
   LibreOffice produces from a PDF is neither the original layout nor editable text at the same
   positions. If the client will edit, rebuild with `python-pptx` (one slide object per section,
   real text boxes) and say what changed.
7. **Speaker notes** live in `<aside class="notes">` and are exported with the script's
   `--notes` flag into a `.md` next to the PDF — PDF itself carries no notes.
8. **Name and version** `deck-v3.pdf` by date, not `final-final`, and keep the HTML as the
   source for the next revision.

## Pitfalls

- **Print CSS missing**: Chromium falls back to Letter portrait and every slide is cropped.
- **`height` on the slide smaller than its content**: in the browser it looks fine, in the PDF
  it is cut or overlaps, and the page count does not change. Only the page images show it —
  hence `pdftoppm` + vision on every slide.
- **Font not embedded/permitted**: the PDF substitutes and the layout shifts. Use a font the
  machine has (`fc-match <name>`).
- **Promising a faithful PPTX** from an HTML or PDF source; it is a rebuild either way, so say so
  before accepting the job.
- **Animations expected in the PDF**: there are none; a deck is static by definition.
- **Links and anchors inside slides** that only work in the browser.
- **16:9 mixed with 4:3** across slides, which crops half of them.

## Verification

```text
python3 <skill_dir>/scripts/deck_to_pdf.py deck.html --out /tmp/deck.pdf && pdfinfo /tmp/deck.pdf | rg Pages
```

The page count equals the number of `.slide` sections, and the rendered page images show no cut
text. If a slide needed scrolling to read in the browser, it will be cut in the PDF.
