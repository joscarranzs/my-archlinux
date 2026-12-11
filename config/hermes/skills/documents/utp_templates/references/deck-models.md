# Official UTP presentation models

Published at <https://utp.ac.pa/plantillas-para-presentaciones-de-la-utp> under *Identidad
Visual*; the university offers them free for faculties, teachers, researchers, staff and
students. Files live under `/plantillas_utp/plantilla/`.

## Models

| Model | Slide size | Colour variants | When to use |
|---|---|---|---|
| `institucional2015` | 4:3, 16 layouts | — | formal defence on an old projector; the richest layout set |
| `modelo1` | 16:9, 11 layouts | lila / vino | default choice: cover plus one clean content layout |
| `modelo2` | 16:9 | lila / vino | image-led cover, section breaks |
| `modelo3` | 16:9 | lila / vino | sidebar band, dense text |
| `modelo4` | 16:9 | lila / vino | minimal, wide margins |
| `modelo5` | 16:9, 11 layouts | lila / vino | light cover, few elements; fastest to fill |
| `modelo6` | 16:9 | lila / vino | two-column content |

`lila` is the purple variant, `vino` the wine-red one. Both are official; the course or the
faculty usually states which. Do not recolour the master.

## URLs

```
https://utp.ac.pa/plantillas_utp/plantilla/plantilla-institucional-2015.pptx
https://utp.ac.pa/plantillas_utp/plantilla/plantilla-utp-modelo{N}-{lila|vino}.pptx   N = 1..6
```

All 13 return `application/vnd.openxmlformats-officedocument.presentationml.presentation`
(verified). The page's own links for the `vino` column point at the `lila` file — a copy-paste
error on their site; the `-vino` files exist and are different (112 004 vs 113 230 bytes for
modelo5). Use the URLs above, not the ones the HTML prints.

**The server answers 403 to a default urllib/requests user agent.** Send a browser UA and a
`Referer` of the templates page, or `curl -O` works as is. `scripts/utp_templates.py get`
already sets both.

## Working with them

`assets/utp_deck_modelo5_lila.pptx` is the ready-made base: modelo5 lila with both sample
slides removed, the master and all 11 layouts kept, and one cover carrying bracketed
placeholders. The official modelo5 cover has **no FISC seal**; the asset adds it top-right as a
PNG taken from the guide's own header.

```bash
python3 scripts/utp_templates.py deck OUT.pptx --titulo "..." --nombre "..." \
    --cargo "..." --asignatura "..." --facilitador "..."
```

For any other model:

1. `python3 scripts/utp_templates.py get modelo5 --color vino` caches into
   `~/.local/share/utp-templates/`.
2. Open the file, keep the master and layouts, delete the sample slides.
3. Add slides from the layout gallery (Title and Content, Section Header, Comparison…). Drawing
   a text box on top of a blank layout loses the footer and the header band.
4. Verify the aspect ratio before pasting figures: a 4:3 figure on a 16:9 slide leaves bands.

## Do not

- Crop, recolour or rebuild the UTP/FISC seals.
- Mix two models in one deck.
- Ship a deck with the sample placeholders still on the slides.
