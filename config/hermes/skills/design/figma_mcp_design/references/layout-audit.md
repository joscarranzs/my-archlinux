# Alignment audit: measure, then fix

Specimen sheets and screens drift out of alignment silently — a card one stage-height taller, a
cluster 28 px short of the margin, a knob at 63% of its track. Do not eyeball a screenshot for
this: dump the geometry, assert the invariants in Python, and fix only what fails. Same pass for
sheets (grids of cards) and screens (absolute layouts).

## 1. Dump the geometry

One `use_figma` call per page, returning plain numbers — no vision, no guessing:

```js
const grids = sheet.children.filter(c => c.type === 'FRAME' && !c.name.startsWith('Section'));
return grids.map(g => ({ name: g.name, cards: g.children.filter(c => c.type === 'FRAME').map(c => ({
  n: c.name, x: Math.round(c.x), y: Math.round(c.y), w: Math.round(c.width), h: Math.round(c.height),
  stage: c.findOne(s => s.name === 'stage') ? Math.round(c.findOne(s => s.name === 'stage').height) : null
})) }));
```

For screens, return every child of every 1440-wide frame with `x / y / w / h`. Write both dumps
to the workspace and analyse them in Python — the checks below are three-line loops over a list
of dicts, not a conversation with the model.

## 2. The invariant checks

| Check | Fails when |
|---|---|
| Row heights | Cards sharing a `y` have different `h` or `stage` |
| Grid columns | `x` is not `0, 438, 876` (420 + 18 gap) in a wrap grid |
| Overflow | Any child satisfies `x < 0` or `x + w > stage.width` |
| Near-centre | `\|item centre − stage centre\|` between 3 and 40 px |
| Margins | `min(x)` ≠ `W − max(x + w)` on header/footer rows |
| Vertical centres | More than one distinct `y + h/2` among items on one chrome line |
| Band centres | A label-over-value stack and the tab or readout beside it end 1 px apart — measure the *value* text's centre, not the container's |
| Rhythm | Gaps between same-`x` siblings differ by more than 2 px |

Ignore hits that are the composition itself: a colour grid at 312 + 16 pitch, the metrics column
of a panel mock, deliberately right-aligned drawers, fixed component widths inside their stage.

## 3. Fixes, in this order

**Rows first — equalise stage heights per row.** Cards with different stages cannot close on one
baseline. Group by `Math.round(c.y)`, take the max stage in the group, `stage.resize(w, max)`.
Card height follows because the card hugs its children. Re-dump afterwards and assert zero rows
with more than one height.

**Then centre fixed-width components.** A 340 px OSD, notification or media card sitting at
`x = 0` inside a 376 px stage leaves 36 px of dead space on the right. Set
`x = (stage.width − w) / 2`. Anything narrower than ~92% of the stage and left-flush is almost
always this bug.

**Then normalise vertical rhythm.** Restack a *column* of siblings with one gap:

```js
const kids = stage.children.slice().sort((a, b) => a.y - b.y);
let y = 0; for (const k of kids) { k.y = Math.round(y); y += k.height + gap; }
```

That loop is only safe on a true column. It sorts by `y`, so a horizontal row (four 44 px power
buttons sharing `y = 64`) gets stacked into a vertical tower and the card ends 449 px tall inside
a 300 px stage. Before restacking, group by `Math.round(k.x)` and only touch groups with more
than one member; rows keep their `y` and get re-spaced on `x` (`i * pitch`).

**Then margin symmetry and optical centring.** Footer rows must satisfy
`max(x + w) === W − margin` for the trailing icon and `min(x) === margin` for the leading text;
shifting a cluster of three by `1240 − last.x` is routine. Vertically, compute `y` as a float:
`y = (barH − item.height) / 2`. Rounding to integers puts a 15 px text node at centre 17 and a
22 px glyph at 16 — a 1 px jitter that reads as sloppy across a whole bar. Fractional `y` is
legal in Figma and lands everyone on 16.

**Details that follow the same rule:** an underline is `text.y + text.height + 1`, never
`text.height − 2` (which strikes through the descenders); labels under glyphs are centred per
glyph (`label.x = g.x + (g.width − label.width) / 2`), not on a fixed pitch, because 16 and 32 px
icons have different widths.

## 4. Re-verify

Re-run the dump and print the three counters — uneven rows, overflow, off-centre items — plus a
screenshot of each touched grid. "0 filas con alturas distintas y 0 elementos fuera de su stage"
is the claim to make, with the numbers behind it.

## 5. Spacing between finished specimens

A deliverable page is specimens plus mono captions; each pair is a unit. Reposition the whole board
from one map (`{frameName: [x, y]}` and `{caption text: [x, y]}`) in a single call, then measure.
The naive gap loop lies: `b.y − (a.y + a.h)` between two side-by-side columns returns a tiny
positive number and reports crowding that is not there. Only compare pairs that overlap on the
other axis:

```js
const overlapX = Math.min(a.x + a.w, c.x + c.w) - Math.max(a.x, c.x);
const overlapY = Math.min(a.y + a.h, c.y + c.h) - Math.max(a.y, c.y);
if (overlapX > 20) verticalGap = (a.y < c.y ? c.y - (a.y + a.h) : a.y - (c.y + c.h));
if (overlapY > 20) horizontalGap = (a.x < c.x ? c.x - (a.x + a.w) : a.x - (c.x + c.w));
```

Report the two minima (they should be the column gutter and the caption gap) and assert zero
intersections after moving. Also align the two columns that share shape on the same row `y` values
so the dark pair sits on one line; a calendar column with a different item count can keep its own
rhythm, and the reply should say so rather than leaving it unexplained.

## What not to touch

Composition frames (a panel concept, a dark specimen) are not grids: their internal pitch is
designed, not derived. Audit them for overflow and margin only, and say so in the reply instead
of forcing them onto the card grid.
