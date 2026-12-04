# Deck layouts: `utp_deck.py` slide kinds

Every slide is grown from the template's own content slide, so the artwork, the
watermark and the bottom band are the official ones. The builder only adds a title
and a body on top. This file documents the body layouts, the space each one takes
and the limits measured on `model 1` (lila); the other models share the same body
box except model 3 and 4, which indent it.

## The two boxes

| Box | Position (in) | Size (in) | What goes in |
| --- | --- | --- | --- |
| Title | 1.13, 0.36 | 11.50 × 1.07 | one line, 28–34 pt bold, brand colour |
| Body | 0.94, 1.63 | 11.50 × 3.97 | everything else |

Content that does not fit the body is not "a bit tight": it either leaves the slide
or lands on the band. `utp_verify.py` reports both.

### What each extra element costs

| Element | Height taken | Consequence |
| --- | --- | --- |
| `lead` | measured from the text: ~0.58 in for one line, ~0.78 for two, +0.16 of air (`lead_gap` forces a bigger one) | subtract from the cards/gallery area |
| `footer` | 0.70 in (bar 0.52 + 0.18 of air) | same |
| card `kicker` | ~0.16 in inside the card | one text line less |
| card `icon` | `icon_size` + 0.10 in | same |

A 12 pt line is 0.20 in; a 14.5 pt title is 0.25 in. Do the arithmetic before
choosing a layout: a 3-card stack with lead and footer leaves 0.85 in per card,
which is one title plus **one** text line.

## kinds

### `bullets`
Classic body. Auto-fits from 24 pt down to 14 pt.
```json
{"kind": "bullets", "title": "…", "bullets": ["main", {"t": "sub", "level": 1}]}
```

### `twocol`
Two bullet columns, auto-fit from 22 to 13 pt.
```json
{"kind": "twocol", "title": "…", "left": ["…"], "right": ["…"]}
```

### `image`
One picture centred in the body, optional caption below in 10 pt italic.
```json
{"kind": "image", "title": "…", "path": "fig.png", "caption": "Figura 1. …"}
```

### `stats`
Up to three value + label pairs, 54 pt value in brand colour.
```json
{"kind": "stats", "title": "…", "items": [{"value": "30 s", "label": "detección"}]}
```

### `section` / `closing`
Full-bleed brand colour, white title, optional subtitle lines.

### `cards`
The workhorse: rounded white panels on the artwork. Reads better than bullets and
is what a tribunal remembers.

```json
{"kind": "cards", "title": "…", "lead": "…", "columns": 3, "gap": 0.26,
 "cards": [{"kicker": "RESULTADO", "title": "…", "text": "…",
            "icon": "icon-gear.png", "icon_size": 0.7,
            "title_size": 14, "text_size": 11.5, "pad": 0.18}],
 "footer": "…"}
```

- `columns` 1 (stack), 2, 3 or 5. Without it the cards stack and read as wide table
  rows — fine only when each row needs a full-length sentence.
- With a single row the cards are capped at `max_card_height` (2.10 in by default) and
  the group is centred: otherwise three short cards stretch to the footer and look
  empty. Raise it when the cards carry a picture or an icon.
- `icon` draws centred above the title; the PNG should already be trimmed (transparent
  margins cropped and the mark scaled to fill the canvas), otherwise it looks half
  the size you asked for. Generate the set with `scripts/utp_icons.py assets/ --color
  lila` (gear, server, nodes, licence, chart, clock) instead of borrowing a family
  whose stroke weight will not match.
- `kicker` is an 8.5–13 pt letter-spaced label above the title. Use it to put two
  kinds of content on one slide (`RESULTADO` vs `LIMITACIÓN`) instead of splitting
  the message across two slides.
- Title and text are centred horizontally **and** vertically inside the card, with
  `marL`/`indent` zeroed: the cloned body placeholder carries an indent that visibly
  pushes the second line off-centre if you forget it.
- `image` + `image_width` + `image_caption` puts a picture column on the left and the
  cards on the right. The picture is centre-cropped to fill, so use it for photos,
  never for screenshots.

Measured card sizes (body 11.50 in wide, `gap` 0.26):

| Columns | Card width | Safe content |
| --- | --- | --- |
| 1 | 11.50 | title + 2 lines |
| 2 | 5.62 | title + 2 lines at 11.5 pt |
| 3 | 3.66 | title + 1 line, or 2 short ones |
| 5 | 2.14 | title 12.5 pt + 3 lines at 10.5 pt |

### `gallery`
Two or three pictures side by side, each with a caption. **Never** cover-crops: it
scales each image to fit inside its box, so screenshots keep their borders.

```json
{"kind": "gallery", "title": "…", "gap": 0.3,
 "images": [{"path": "ok.png", "caption": "…"}, {"path": "bad.png", "caption": "…"}],
 "note": "…", "note_bar": true}
```
`note_bar` pins the note into a lavender bar at the bottom of the body — the clean way
to close a slide that is mostly pictures. All the pictures in a gallery share one
scale (the tightest fit), because two screenshots at different scales read as two
different sizes even when their boxes match; the block is centred in the leftover
height.

### `table`
Brand-coloured header, zebra rows, bold purple first column.

```json
{"kind": "table", "title": "…", "headers": ["Hora", "+ tiempo", "Evento"],
 "widths": [0.14, 0.14, 0.72],
 "rows": [["23:08:16", "+30 s", "HOST ALERT: node-web DOWN"]],
 "note": "…", "row_height": 0.34, "body_size": 11}
```
`widths` are fractions of the body width and must sum to 1. Without `row_height` the
rows grow to fill the body up to 0.55 in each, so a five-row table is not stranded at
the top with half a slide of white under it; pass `row_height` to force a compact one.

### `refs`
Numbered bibliography, two columns, hanging indent, optional italic note that sits
just under the last entry instead of at the foot of the slide.

```json
{"kind": "refs", "title": "Bibliografía", "columns": 2, "size": 12,
 "items": ["Nagios Enterprises. Nagios Core Documentation. nagios.org/documentation"],
 "note": "…"}
```

## Recipes

- **Explain a concept with a picture**: `cards` with `image` on the left and 3 stacked
  cards (~0.85 in each) on the right. Drop the `lead` if you need the height.
- **Six pieces that fit in a grid**: `cards` with `columns: 3` and 6 cards, no lead,
  no footer: 1.24 in per card.
- **Results vs limitations**: `cards` 2×2 with `kicker` (`RESULTADO` / `LIMITACIÓN`),
  lead and one footer line as the conclusion of the analysis. Four 2×2 cards with
  lead **and** footer leave 1.13 in per card, which is a kicker, a 14 pt title and one
  text line — not two.
- **A real failure, second by second**: `table` with the log lines plus a note that
  carries the headline numbers.
- **Evidence**: `gallery` with the healthy and the broken state, `note_bar` naming the
  cause.
- **Last slide**: `refs`. Eight to ten entries is what fits at 12 pt.

## Density rules

- One idea per slide; if the title needs "y" twice, it is two slides.
- 24 pt is the floor for sentences the room must read; cards and captions may go to
  11 pt because they are scanned, not read aloud.
- Never let the verifier's `text overflows` warning through: it means the text left its
  box, and the render only hides it when the box is inside a bigger rectangle.
- Numbers over prose for results, and say where they come from in the footer or note.
