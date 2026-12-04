---
name: utp-docs
description: Use when writing UTP documents or presentations.
version: 1.2.0
author: joscarranzs
platforms: [linux]
prerequisites:
  commands: [python3, chromium, pdftoppm, pdftotext]
  python: [docx, pptx, PIL, lxml]
metadata:
  hermes:
    tags: [utp, university, docx, pptx, thesis, graduation, presentations]
    category: documents
    requires_toolsets: [terminal]
---

# UTP documents and presentations

Build graduation reports (DOCX) and decks (PPTX) that follow the Universidad
Tecnológica de Panamá templates instead of a generic academic look. The scripts encode
the faculty rules, so the artefact is correct by construction and verifiable without
Office.

## When to use

- Informe final, anteproyecto or propuesta de trabajo de graduación.
- Sustentación or class deck that must carry UTP branding.
- Anything graded on page size, margins, font, numbering or `Figura C.N` captions.

## Workflow

1. **Ask the two things the format depends on**: faculty (`civil`, `electrica`,
   `industrial`, `mecanica`, `sistemas`) and type (`informe`, `anteproyecto`,
   `propuesta`, modality `teorico` / `teorico-practico` / `practica`).
2. Write the content as Markdown; chapter skeleton in `references/structure.md`.
3. Build `out/informe.docx` with `scripts/utp_doc.py` or `out/deck.pptx` with
   `scripts/utp_deck.py`.
4. Verify **always**: `scripts/utp_verify.py out/informe.docx --faculty fisc`, same for
   the deck, and look at the rendered slides. Never ship one you have not seen.
5. Open the DOCX once in Word/LibreOffice and hit F9 on the indices (the TOC fields are
   inserted empty on purpose).

Before editing a builder run `scripts/utp_selftest.py`: it builds every example,
validates each artefact and renders the cover.

## Hard rules

| Rule | Value |
| --- | --- |
| Page | Letter 8.5 × 11 in, one side |
| Margins | left 1.5 + top 1.5 in (FII/FIE/FISC/FIM); FIC left 1.5, top 1; right and bottom 1 in always |
| Font | 12 pt black, one of Times New Roman / Arial / Arial Narrow / Courier New, one style throughout |
| Spacing | double, blank line between paragraphs |
| Numbering | roman preliminaries from the cover (i, not printed), arabic body from 1, centred at the bottom, none on chapter openings |
| Captions | figure **below** (`Figura C.N: Título. Fuente: …`), table **above** with the source under it |
| Abstract | 200–250 words, 3–5 keywords, alphabetical, only the first capitalised |
| Writing | impersonal, past tense, short sentences, no first person |

Sources, per-faculty conflicts and the rest of the norm: `references/format-spec.md`.

## Decks

The six official models are 16:9 and carry their design as picture backgrounds; the
builder clones the template's own content slide, so artwork, watermark and bottom band
stay official. Default `model 1`, `color lila`.

1. Describe the deck as a JSON spec (exact control) or Markdown (bullets and figures).
2. `utp_deck.py spec.json -o out/deck.pptx`.
3. Look at it: `deckcraft-cli render out/deck.pptx --all --scale 2 out/prev`. Deliver the
   PDF too, it is what the reader sees: `deckcraft-cli convert out/deck.pptx out/deck.pdf`.
4. `utp_verify.py out/deck.pptx` — zero errors, and **read the warnings**: `text
   overflows` means text left its box, `document properties still carry the template
   sample` means the deck ships the template's own title.

`references/deck-layouts.md` is the layout manual: the two boxes, what a lead or a footer
costs in height, all ten slide kinds, the card sizes measured per column count, and the
recipes that work. The body is 11.5 × 3.97 in and that number decides what fits.

- `cards` over `bullets` when the content is a set of things, not an argument. One idea
  per slide, six items maximum, numbers over prose.
- A cover with campus, faculty, degree, subject and members uses `cover.blocks`
  (`references/presentation-templates.md`, `examples/cover-full-metadata.json`).
- Sustentación: 12–18 slides, 20–30 min (FIE suggests 30, the Reglamento caps it at 1 h).

## Pitfalls

- **No LibreOffice here.** A DOCX cannot be rendered on this host: verify by reading it
  back, and do not claim it "looks right" without opening it somewhere.
- Never rebuild slides from a blank presentation: the background lives on the slide, the
  layout or the master depending on the model. Clone the template's content slide.
- A rewritten cover title can vanish: renderers leave `schemeClr bg1` unresolved after
  `python-pptx` touches it. `build_cover` pins those runs to explicit RGB.
- **The template's sample metadata ships in the file** (`title = Informe de Becas…`,
  `author = ciditic`). `set_document_properties()` clears it from the spec and
  `utp_verify.py` fails when it survives.
- `deckcraft-cli render` honours paragraph spacing; `utp_preview.py` is the fallback but
  drops `spcBef`, so cramps there are a preview artefact, not a deck bug.
- `gallery` never cover-crops — a cropped screenshot loses its first column and the
  meaning with it. Icons, the opposite: trim and resize them to fill the canvas
  (`utp_icons.py` does) or they render at half the size asked for.
- The 2015 template is 4:3 with `Calisto MT`: legacy, not for new work. Figures must
  exist at build time; the builder warns instead of shipping a broken link.

## Files

- `scripts/utp_doc.py` — Markdown → DOCX: cover, preliminaries, chapters, captions.
- `scripts/utp_deck.py` — Markdown/JSON → PPTX on an official template.
- `scripts/utp_md.py` · `scripts/utp_fit.py` — deck dialect and font-metric fitting.
- `scripts/utp_verify.py` · `utp_selftest.py` — validator and example regression run.
- `scripts/utp_icons.py` · `scripts/utp_preview.py` — icons and Chromium preview.
- `scripts/utp_templates.py` — downloads and caches the official templates.
- `references/format-spec.md` — normative document spec, with sources.
- `references/structure.md` — chapter skeletons per modality and document type.
- `references/presentation-templates.md` — models, colours, cover geometry, JSON spec.
- `references/deck-layouts.md` — layout manual: boxes, space budget, every kind, recipes.
- `assets/logo-utp.jpg` — UTP seal, for documents that must embed the logo.
- `examples/` — document spec, Markdown deck, full-metadata cover, every-layout deck.
