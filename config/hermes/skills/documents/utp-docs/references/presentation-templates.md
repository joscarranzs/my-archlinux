# Official UTP presentation templates

Source: `utp.ac.pa/plantillas-para-presentaciones-de-la-utp`. Thirteen files: six
models in two colours (lila, vino) plus the 2015 institutional one. They are
downloaded and cached by `scripts/utp_templates.py` in `~/.cache/utp-templates`.

## Geometry and artwork

All 2023 models are 16:9, 13.333 × 7.5 in (12192000 × 6858000 EMU). The design is a
1280 × 720 JPEG (exactly 96 dpi of that slide size) used as a *picture background*, and
depending on the model it hangs off the slide (`<p:bg>` in the slide), the layout or the
master — which is why decks are built by cloning the template's own slide instead of
drawing shapes from scratch.

| Model | Slides | Cover | Content slide | Content body box (in) | Title colour | Body text |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | logo top-left, band at the bottom, title on the band | 1.13, 0.36 · 11.50 × 1.07 | 0.94, 1.63 · 11.50 × 3.97 | `#33006F` (lila) / `#51034F` (vino) | black |
| 2 | 3 | full-bleed dark photo, title bottom-right | 1.13, 0.36 · 11.50 × 1.07 + gold rule | 0.94, 2.01 · 11.50 × 3.97 | `#E8D3A2` gold / `#42048A` | white / lavender |
| 3 | 2 | dark left panel with the title | 2.32, 0.37 · 10.48 × 1.07 | 2.47, 1.86 · 10.46 × 3.97 | `#51034F` | black |
| 4 | 2 | light cover, text left | 2.83, 0.78 · 10.04 × 1.07 | 2.64, 2.27 · 10.06 × 3.97 | `#7030A0` / `#51034F` | black |
| 5 | 2 | white with a lila band at the bottom | 1.13, 0.46 · 11.50 × 1.07 | 0.94, 1.73 · 11.50 × 3.97 | `#33006F` / `#620C64` | black |
| 6 | 2 | dark cover | 1.13, 0.46 · 11.50 × 1.07 | 0.94, 1.73 · 11.50 × 3.97 | `#33006F` / `#620C64` | black |

Notes:

- Model 2 is the only one with a dark content area; white text is mandatory there.
- Model 4's cover title is a text box, not a placeholder — the builder handles both.
- Title sizes come from the template (28–34 pt, bold); the body runs at 24 pt.
- The 2015 institutional template is 10 × 7.5 in (4:3) with `Calisto MT`: legacy, only
  for reusing existing material, never for new decks.

## Brand values

| Token | Value | Use |
| --- | --- | --- |
| Lila UTP | `#34006F` (artwork), `#33006F` (title run) | primary accent, section dividers |
| Lila claro | `#42048A` | model 2 accents |
| Vino UTP | `#51034F`, `#620C64` | alternative palette |
| Dorado | `#E8D3A2` | accent on dark backgrounds |
| Lavanda | `#F1ECFE` | body text on dark backgrounds |
| Faculty binding | Civil morado · Eléctrica celeste · Industrial amarillo · Mecánica vino · Sistemas verde | only for the printed thesis |

Typography per the identity manual: Helvetica Neue / Avenir / Gill Sans for content and
Crimson Text for the formal lockup; those are not installed on this host, and the
official templates themselves use Calibri, so decks stay on Calibri (rendered by the
metric-compatible Carlito in previews). Do not mix fonts.

## Rules of use

- Logo unaltered, never redrawn: reuse the template artwork.
- One idea per slide; 24 pt body minimum for a projected room (cards and captions are
  scanned, 11–12 pt is fine there); 6 bullets maximum.
- Section dividers: solid brand colour, white 44 pt title, one-line subtitle.
- Numbers over prose for results: `stats` slides show value + label, not sentences.
- Figures keep their caption below in 14 pt italic with the source.
- Sustentación: 12–18 slides, 20–30 min (FIE recommends 30, the Reglamento caps the
  exposition at 1 h). Rehearse against the report: every slide must have its page.
- No page numbers in the official templates; add them only if the tribunal asks and
  keep them bottom-right at 11 pt.

## Markdown dialect (`utp_md.py`)

```
---
model: 1
color: lila
unit: Facultad de Ingeniería de Sistemas Computacionales
author: Nombre Apellido
date: Diciembre de 2026
---
# Título de la presentación

## [Sección] Marco de referencia

## Título de diapositiva
- punto principal
  - subpunto

## [Imagen] Diagrama de red
fig.png :: Figura 1. Esquema de la red. Fuente: Elaboración propia.

## [Cifras] Resultados
99.2 % :: disponibilidad en 30 días

## [Cierre] Gracias
correo@utp.ac.pa
```

## JSON spec

`{"model":…,"cover":{…},"slides":[…]}` is the canonical form when exact control is
needed (the Markdown dialect covers bullets and figures only). Cover fields:
`title`, `unit`, `author`, `date`, `align`, and the `author_size` / `date_size` knobs.

A cover that has to carry campus, faculty, degree, subject, activity and members does
it with `cover.blocks`: a list of free-positioned groups of lines, each line with its
own `size`, `color`, `bold`, `spacing` (letter-spacing in pt) and `space_before`.
`"unit": null` drops the template's unit box so the block owns that text, and
`"align": "center"` widens and centres the title and author boxes on the slide instead
of on the template's off-centre ones. Working example: `examples/cover-full-metadata.json`.

Every slide kind, its fields and the space it takes: `deck-layouts.md`.

## Reviewing a deck without Office

```
python3 scripts/utp_deck.py spec.json -o out/deck.pptx
deckcraft-cli render out/deck.pptx --all --scale 2 out/prev   # PNGs, honours spacing
deckcraft-cli convert out/deck.pptx out/deck.pdf              # 960x540 pt pages
python3 scripts/utp_verify.py out/deck.pptx
```
`deckcraft-cli` is the faithful renderer installed on this host; the PDF it exports is
what a reader will see, so it is also the file to deliver alongside the PPTX.
