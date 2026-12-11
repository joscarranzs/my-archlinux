# Composition recipes (Figma Plugin API)

Copy-paste building blocks for `use_figma`. All of them assume fonts are loaded and containers
get explicit fills — the two failure modes that make a first attempt look broken.

```js
const F = { reg: {family:'Inter', style:'Regular'}, med: {family:'Inter', style:'Medium'} };
for (const x of Object.values(F)) await figma.loadFontAsync(x);
```

Inter is the default because it ships in the distro repos and in Figma. Swap the family only when
the user picks another one, and re-verify both sides before designing against it.

const rgba = h => ({ r: parseInt(h.slice(1,3),16)/255, g: parseInt(h.slice(3,5),16)/255,
                     b: parseInt(h.slice(5,7),16)/255 });
const col = h => [{ type:'SOLID', color: rgba(h) }];

const txt = (chars, font, size, color, o = {}) => {
  const n = figma.createText();
  n.fontName = font; n.characters = chars; n.fontSize = size; n.fills = col(color);
  if (o.track !== undefined) n.letterSpacing = { unit:'PIXELS', value:o.track };
  if (o.case) n.textCase = o.case;
  return n;
};
const vstack = (gap, name) => { const f = figma.createAutoLayout('VERTICAL', {itemSpacing:gap}); f.name=name; f.fills=[]; return f; };
const hstack = (gap, name) => { const f = figma.createAutoLayout('HORIZONTAL', {itemSpacing:gap}); f.name=name; f.fills=[]; return f; };
```

## Number with a superscript degree

Baseline alignment is wrong for `°`; it sits on the baseline and reads as a separate glyph.
Compose a plain frame and offset the degree upward by ~10% of the number size.

```js
const degreeNum = (numStr, size, degStr, degSize, color) => {
  const f = figma.createFrame(); f.name = 'degree-num'; f.fills = [];
  const n = txt(numStr, F.med, size, color, { track: -Math.round(size*0.035) });
  f.appendChild(n); n.x = 0; n.y = 0;
  const d = txt(degStr, F.med, degSize, color);
  f.appendChild(d); d.x = Math.round(n.width) + 2; d.y = Math.round(size*0.10);
  f.resize(Math.round(n.width + d.width + 2), Math.round(n.height));
  return f;
};
```

## Progress ring (track + arc)

One full ring for the track, one `arcData` ellipse for the value, both filled — stroke weight
on an ellipse cannot produce a flat-capped arc.

```js
const ring = (d, pct, ink, track, label) => {
  const f = figma.createFrame(); f.fills = []; f.resize(d, d);
  const t = figma.createEllipse(); t.resize(d, d); t.fills = col(track);
  t.arcData = { startingAngle: 0, endingAngle: Math.PI*2, innerRadius: 0.86 };
  f.appendChild(t);
  const a = figma.createEllipse(); a.resize(d, d); a.fills = col(ink);
  a.arcData = { startingAngle: -Math.PI/2,
                endingAngle: -Math.PI/2 + Math.PI*2*pct, innerRadius: 0.86 };
  f.appendChild(a);
  const l = label(); f.appendChild(l);                 // measure AFTER append
  l.x = (d - l.width)/2; l.y = (d - l.height)/2;
  return f;
};
```

`innerRadius` is the ring thickness as a fraction of the radius: 0.86 = thin hairline ring,
0.80 = the chunky ring used in instrument-panel references.

## Tick ring and arc — always SVG

`node.rotation` pivots on the top-left corner, so rectangles rotated into a ring fan out
instead of staying radial. Generate the geometry in Python/JS and hand it to
`figma.createNodeFromSvg`; place live text on top afterwards.

```python
def tick_ring(cx, cy, r_in, r_out, n, color, width=2, start=-90, span=360):
    parts = [f'<circle cx="{cx}" cy="{cy}" r="{r_in-12}" fill="#292929"/>']
    for i in range(n):
        a = math.radians(start + (i/(n if span==360 else n-1))*span)
        parts.append(
            f'<line x1="{cx+math.cos(a)*r_in:.2f}" y1="{cy+math.sin(a)*r_in:.2f}" '
            f'x2="{cx+math.cos(a)*r_out:.2f}" y2="{cy+math.sin(a)*r_out:.2f}" '
            f'stroke="{color}" stroke-width="{width}"/>')
    return '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" '
           'viewBox="0 0 200 200">' + ''.join(parts) + '</svg>'
```

Density that reads as a clean gauge: 30–44 ticks, length 14–18 px, 8–20 px gap from the disc.
Denser than that turns into a solid halo; longer than 24 px at 200 px diameter reads as a sun.

## Cards that do not clip

```js
const card = (name, note) => {
  const c = vstack(14, 'Card / ' + name);
  c.counterAxisSizingMode = 'FIXED'; c.resize(420, 40);   // resize FIRST
  c.primaryAxisSizingMode = 'AUTO';                      // then hug vertically
  c.paddingTop = 22; c.paddingBottom = 22; c.paddingLeft = 22; c.paddingRight = 22;
  c.cornerRadius = 10; c.strokes = col('#D3DACD'); c.strokeWeight = 1;
  const stage = figma.createFrame(); stage.name = 'stage';
  stage.resize(376, 176); stage.fills = [];              // fixed stage = equal card heights
  c.appendChild(stage);
  c.appendChild(txt(name, F.med, 12, '#292929'));
  c.appendChild(txt(note, F.reg, 11, '#6B7269', { track: 0.3 }));
  return stage;
};
```

A fixed-height stage per card is what keeps a primitives grid aligned when captions differ in
length.

## Chip with a trailing remove mark

The mark is a text node, not an icon-font glyph: a ligature icon carries an advance box several
times its stroke width, which reserves dead space and sits off the letters' optical centre.

```js
const chip = (label, kind, y) => {
  const c = figma.createAutoLayout('HORIZONTAL', { itemSpacing: 5 });
  c.counterAxisAlignItems = 'CENTER';
  c.paddingTop = 7; c.paddingBottom = 7; c.paddingLeft = 12;
  c.paddingRight = kind === 'removable' ? 10 : 12;
  c.cornerRadius = 999; c.fills = kind === 'on' ? col('#292929') : [];
  c.strokes = col('#292929'); c.strokeWeight = 1;
  const t = txt(label, F.med, 10, kind === 'on' ? '#EBF1E5' : '#292929',
                { track: 1, case: 'UPPER' });
  c.appendChild(t);
  if (kind === 'removable') c.appendChild(txt('×', F.reg, 13, '#292929'));
  c.resize(c.width, 28); c.counterAxisSizingMode = 'FIXED';   // equal height across the set
  c.y = y; return c;
};
```

Apply the same construction to inline `+`/`−`, field suffixes and keycap separators: a text
glyph at label-adjacent size aligns on the baseline for free, an icon font does not.

## Keycap row

Hugging stacks drift when assembled by coordinates. One auto-layout row, keys as frames with a
mono label, `+` as a text node between them, `counterAxisAlignItems: 'CENTER'`.

## OSD bar (volume / brightness)

Ink pill 340×64, radius 16: icon 22 px at x=20, 216×6 track at x=56 with `opacity: 0.22` on the
ink paint, filled segment on top, value in mono at the right edge. Two stacked per card (full and
zero) reads better than one.

## Centred text in a plain frame

Text width is only known after `appendChild`; centring before that uses a stale `width` and the
label drifts. Append, then `node.x = (parent.width - node.width)/2`.

## Inline-link underline

The rule is a sibling rectangle, not a text decoration. Place it below the text box
(`y = text.y + text.height + 1`) and size it to `text.width`. Computing it from the box bottom
minus 1–2 px puts the line through the descenders, which reads as strikethrough on any string
with a `g`, `p` or `y`.

```js
const t = txt('Read the panel documentation', F.reg, 15, '#292929');
stage.appendChild(t); t.x = 0; t.y = 0;
const u = figma.createRectangle();
stage.appendChild(u);
u.resize(Math.round(t.width), 1); u.fills = col('#292929');
u.x = Math.round(t.x); u.y = Math.round(t.y + t.height + 1);
```

## Specimen sheet skeleton

1440 wide, padding 72, `itemSpacing` 40–48, sections in this order: header (eyebrow, 56 px title,
14 px subtitle) → hairline → colour swatches (312 px cards, 4 per row, 84 px chips) → type rows
(sample + spec label, hairline under each) → primitives (420 px cards, 3 per row) → applied
concept panel (1296 wide). Every section starts with a numbered micro-label (`01`, `COLOR`).

Section indices come from the sheet's existing order, not from the title string: a section added
later takes the next free number (`13` after `12`) and both its label text and its frame name get
that number. Deriving the index from `title.split('·')[0]` produced sections labelled `ESTADOS`
with no number at all, next to properly numbered neighbours.

## Status strip (top bar / chrome band)

The strip that survives review is a triptych on one baseline, not a set of modules that each follow
their own logic. What gets rejected: zones composed on different vertical systems (stacked left,
single-tier centre, stacked right) and an invented instrument (a minute ruler) that says nothing the
bar had to say. Both read as "no le veo forma ni coherencia".

- One baseline for every cluster: `y = (H − cluster.height)/2`, then audit that every cluster's
  centre equals `H/2` before screenshotting.
- One construction per module type. If labels sit above values on the left, they sit above values on
  the right too. The hero (the clock) is the only single-tier item and it is centred on the axis.
- Form comes from the grid: at 1440, 12 columns of 120, full-height 1 px rules at the 3 and 9
  boundaries (x = 360 and 1080) at ~35 % ink, clusters on 24 px margins.
- Three type sizes at most: label 11 Inter Medium `+1.4`, value 13 JetBrains Mono, clock 20.
  Height 40 holds them; 52 only when two stacked tiers are genuinely needed (and then every zone
  stacks, or the strip falls apart).
- One accent: the inverted active cell. Nothing else inverts.
- **Approved 40 px strip (1440).** Sections `brand 0–80 | workspaces 81–329 | centre | tray 1111–1440`,
  PAD 30, full-height 1 px rules, and *one gap value solved from symmetry* so the composed centre
  group lands on `x = 720`: five 28 px cells and eight 20 px glyphs give
  `g = (281 − 220)/3 ≈ 20.33`, which makes both side sections 362.33 wide. Solve the gap; never
  hand-place the clock. What the centre section holds has flip-flopped, so take the user's words
  literally: date + clock against the **left** inner pad, level rings against the **right** inner
  pad, focused-app module on the axis between them (see "Section with two ends" below). A single
  axis-centred row of clock + metrics was rejected twice — once as "juntos" and once as "muy
  separados entre sí" for the 40 px pair gap.
  Note the icon sheet and the strip disagree on glyph size (24 px in `Icon set / bar modules`,
  20 px in the dark specimen); 20 px with a ≥20 px gap is what this user accepted after rejecting
  24 px as "muy grandes y muy compactados".
- **Level module = label + ring with the value inside.** `Ring / track + arc` at 28 px,
  `innerRadius 0.80`, track at 14 % ink, arc from −90° clockwise, value mono 9 centred inside.
  26 px with 8 px text clips the `%`; the sheet keeps every number *inside* the ring, so do not put
  the value outside and call it the same primitive.
- **The ring's frame must be larger than its ellipse.** A `28` ellipse inside a `32` frame with
  2 px of air on each side renders whole; an ellipse that reaches its frame's edge loses the arc
  ends, and any later `y` nudge pushes the paint out of the frame and the frame clips it ("el aro
  se ve recortado"). Same reason a `BASELINE` auto-layout row is the wrong host for a graphic
  module: the row hugs the text height and clips the taller child. Place rings, blocks and glyph
  groups with computed absolute coordinates inside the section, not inside an auto-layout.

```js
const rule = (x) => { const r = figma.createRectangle(); r.resize(1, H);
  r.fills = col('#292929'); r.opacity = 0.35; bar.appendChild(r); r.x = x; r.y = 0; return r; };

// five 28 px workspace cells, pitch 32, the active one inverted
const ws = figma.createAutoLayout('HORIZONTAL', { itemSpacing: 4 }); ws.fills = [];
ws.counterAxisAlignItems = 'CENTER'; bar.appendChild(ws); ws.x = 24;
for (let k = 0; k < 5; k++) {
  const cell = figma.createAutoLayout('HORIZONTAL');
  cell.fills = k === active ? col('#292929') : [];
  cell.primaryAxisAlignItems = 'CENTER'; cell.counterAxisAlignItems = 'CENTER';
  ws.appendChild(cell);
  cell.appendChild(txt(String(k + 1).padStart(2, '0'), monoMed, 13,
                       k === active ? '#EBF1E5' : '#292929'));
  cell.resize(28, 28);
}
ws.y = (H - ws.height) / 2;
```

### Section with two ends

A ruled section can carry two clusters pinned to its inner pads. Do not centre the pair and do not
let them touch: `left.x = section.x + PAD`, `right.x + right.w = section.right − PAD`. Measure both
clusters first, lay the right one out backwards from the right pad, then centre the elastic third
module (here the focused app) on the axis at `W/2` if it fits in the void.

```js
const RIGHT = sectionRight - PAD;                       // 1077 - 30
const total = (lc.width + GAPLR + BOX) + GAP + (lr.width + GAPLR + BOX);
let x = RIGHT - total;
lc.x = x; x += lc.width + GAPLR;                        // label CPU
rc.x = x; x += BOX + GAP;                               // ring 32
lr.x = x; x += lr.width + GAPLR;                        // label RAM
rr.x = x;                                               // x + BOX === RIGHT
```

`GAPLR = 9` (label to ring), `GAP = 20` (CPU to RAM). A 40 px pair gap inside a cluster reads as
"muy separados entre sí"; the pair is one module, so keep it tight and let the void stay in the
middle of the section.

### Focused-app module (logo + app + window title)

Three parts on one axis, and the glyph at the same size as the tray glyphs — a 16 px glyph beside
13 px text reads "el logo se ve pequeño".

```js
const icon  = txt('terminal', symbol, 20, ink);          // Material Symbols Rounded 600
const name  = txt('kitty',   F.med,  13, ink, { track: -0.2 });   // app name, ink
const title = txt('dotfiles — nvim', F.reg, 13, muted);           // window title, muted
const w = icon.width + 8 + name.width + 10 + title.width;          // gaps: glyph→name 8, name→title 10
let x = W/2 - w/2;
```

Hierarchy is size + colour, not a fourth type size: 13 Medium ink for the app, 13 Regular muted
for the title. When the user names a focus block, they expect all three parts ("logo + nombre app +
título"), so do not ship glyph + name and wait to be told.

### Section plan for a ruled strip

Compute the plan first, keep the content width in the object you read later, and let the elastic
module eat the remainder. `resize` with a field the object does not carry throws NaN and rolls back
the whole call.

```js
const plan = [
  { k:'power', c:20 }, { k:'ws', c:156 }, { k:'media', c:36+10+(136+8+66) },
  { k:'datetime', c:179 }, { k:'cpu', c:59 }, { k:'ram', c:59 }, { k:'sys', c:220 },
];
const PAD = 32;
const slack = W - (plan.reduce((a,s) => a + s.c, 0) + plan.length*PAD*2 + (plan.length - 1));
plan.find(s => s.k === 'media').c += slack;              // elastic module
const pos = {}; let x = 0;
plan.forEach((s, i) => {
  pos[s.k] = { x, c: s.c, w: s.c + PAD*2 };              // keep `c`, later code reads it
  x += pos[s.k].w;
  if (i < plan.length - 1) { rule(x); x += 1; }
});
```

### Media module (now playing)

Cover tile + two text rows + progress line. Times sit to the right of the track, vertically
centred on it, never on top of it.

```js
const mx = pos.media.x + PAD, blockW = pos.media.c - 46, trackW = blockW - 8 - 66;
const cover = figma.createRectangle(); cover.resize(36, 36); cover.fills = col('#292929');
bar.appendChild(cover); cover.x = mx; cover.y = (H - 36)/2;
const note = txt('music_note', symbol, 18, '#EBF1E5'); bar.appendChild(note);
note.x = mx + (36 - note.width)/2; note.y = (H - note.height)/2;
txt('MADVILLAIN', F.med, 11, '#646B62', { track:1.4 }).x; // at mx+46, y 9
// title 13 mono at y 23, eq marks 2 px wide / 6-11-8 tall right after the title
bar.appendChild(progress(trackW));                        // 1 px track 22 %, 2 px fill, 3 px head
```

### Segmented gauge (CPU / RAM / any level)

Rejected as the bar's level module — a bare `%` next to it reads flat. Keep it for panels where a
stacked label + value + scale has room; on a strip use the ring primer above.

Twenty 2×8 px bars on a 3 px pitch: resolution 5 %, reads as an instrument where a bare number
reads as a placeholder. Empty segments at 25 % ink, lit at 100 %. Label 11 above, value mono 15
below, meter at `y = H − 14`.

```js
const gauge = (label, pct, x) => {
  txt(label, F.med, 11, '#646B62', { track:1.4, case:'UPPER' });
  txt(pct + '%', monoReg, 15, '#292929');
  const lit = Math.round(parseFloat(pct)/5);
  for (let i = 0; i < 20; i++) seg(x + i*3, H - 14, 2, 8, i < lit ? 1 : 0.25);
};
```

### Brand mark from simple-icons

`curl -sfL https://cdn.simpleicons.org/archlinux/292929 -o arch.svg` gives a 24-viewBox path.
Strip the trademark subpath (the second `M22.898…` segment) and inline the path into
`createNodeFromSvg` with an explicit `width`/`height`, since `currentColor` does not survive the
import:

```js
const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="20" height="20">'
          + '<path d="' + D + '" fill="#292929"/></svg>';
const mark = figma.createNodeFromSvg(svg);
```

### Solid transport controls

A pause glyph can arrive as a fallback box at SemiBold 600; two rectangles always render.

```js
rect(x,     24, 3, 12);   // pause bar a
rect(x + 6, 24, 3, 12);   // pause bar b
```

A label and a value at different sizes share a baseline only through auto-layout. Hand-set `y`
values land on line boxes and the pair drifts 1–3 px:

```js
const pair = figma.createAutoLayout('HORIZONTAL', { itemSpacing: 6 });
pair.fills = []; pair.counterAxisAlignItems = 'BASELINE';
pair.appendChild(txt('VOL', F.med, 11, '#646B62', { track: 1.4 }));
pair.appendChild(txt('65', monoReg, 13, '#292929'));
```

Equal cells, not ragged pairs: `pair.resize(76, pair.height)` on every readout, `itemSpacing = 8` in
that cluster, then `cluster.x = W - 24 - cluster.width`. Ragged widths look accidental beside the
even pitch of the workspace cells.

Centre the clock, not the text node's left edge: `clock.x = 720 - clock.width/2`.

### Tick row (scale ornament)

Only where the position of a value is part of the information (a gauge, a progress band). On a bar
that needs nothing but the clock, a minute ruler reads as decoration and gets rejected.

Ticks stand on the bottom hairline, elapsed and future differ in opacity, and a 2 px cursor marks
the current value. Use `n - 1` intervals so the last tick lands exactly on the zone edge.

```js
const start = 503, end = 1156, n = 60, sp = (end - start) / (n - 1), minute = 45;
for (let i = 0; i < n; i++) {
  const r = figma.createRectangle(), h = i % 5 ? 6 : 11;
  r.resize(1, h); r.fills = [{ type:'SOLID', color: rgba('#292929'), opacity: i > minute ? 0.22 : 1 }];
  bar.appendChild(r); r.x = start + i*sp; r.y = H - h;
}
```

## Panel surface (paper card, light/dark pair)

A panel is the sheet's popover container — paper fill, 1 px ink border, radius 12 — sized from its
content, never from a round number. Build one `build(theme, y)` function and call it twice; a
palette object per theme keeps the two frames identical in geometry.

```js
const T = {
  Light: { panel:'#EBF1E5', border:'#292929', ink:'#292929', muted:'#6B7269', onAccent:'#EBF1E5', mode: mLight },
  Dark:  { panel:'#161916', border:'#EBF1E5', ink:'#E8EDE3', muted:'#9AA294', onAccent:'#161916', mode: mDark },
};
const W = PAD*2 + GRID_W;                       // solved, not picked
const f = figma.createFrame();
f.name = 'Calendar panel / ' + W + ' × ' + H + ' / ' + label;   // no `V1 ·` prefix — one version only
f.fills = [solid(th.panel)]; f.strokes = [solid(th.border)];
f.strokeWeight = 1; f.strokeAlign = 'INSIDE'; f.cornerRadius = 12;
f.setExplicitVariableModeForCollection(colorColl, th.mode.modeId);   // both frames, not just dark
```

Calendar end to end (tokens `calendar/cell 36`, `calendar/gap 2`, `content/pad 24`):

- `PITCH = CELL + GAP` = 38; seven columns give `GRID_W = 7*36 + 6*2 = 264`; panel 312 wide,
  290 tall (`24 + 19 + 13 + 12 + 10 + 5*38 − 2 + 24`).
- Nav row 19 tall: `chevron_left` at `PAD`, month Inter Medium 13 centred across `GRID_W`,
  `chevron_right` at `W − PAD − 16`; glyph nodes get `align:'CENTER'` and `lineHeight` = row height.
- Weekday row 12 tall at `PAD + NAV_H + 13`: single letters, Inter Medium 10, tracking 0.8, muted,
  every node `width = CELL` and centred on the cell — not `cell.x + 12`, which is off centre for
  narrow letters.
- Day cells 36×36, radius 8, no fill; number Inter Regular 12 with `textAutoResize = 'NONE'`,
  `resize(CELL, 15)`, `align CENTER`, `y = (CELL − 15)/2`. Place them from the real month
  (`new Date(y, m, 1).getDay()`, Monday-first `offset = (dow + 6) % 7`), not from the prototype's
  invented day positions.
- Today: the cell frame takes the ink fill and the number switches to `onAccent`, the same inversion
  as the bar's active workspace cell.
- Caption under each frame: JetBrains Mono Medium 10 `#A3A7AD` at `frame.y + H + 12`,
  `<Vn> · <component> · <key metric> · <theme>`, next frame 48 px below the caption.
- Audit before claiming it: 31 cells on one pitch, `x − PAD` a multiple of 38, five distinct rows,
  `contentBottom === H − PAD`, chevrons at `PAD` and `W − PAD − 16`.

## Control + list panel (volume / brightness / wifi)

The sheet documents the OSD capsule but no bar panel, so these are composed from primitives and
every number is a token or a solved sum. Same 312 frame (`GRID_W 264 + 2 × content/pad 24`), same
caption rule as the calendar.

```js
const W = 312, PAD = 24, CW = W - 2*PAD, ROW = 42, GAP = 2;
// label row  [PAD, PAD]      micro label Inter Medium 11 / +1.4, muted
// value       right-aligned at PAD + CW − 15, JetBrains Mono Regular 12 ("valor mono")
// slider      track CW×3 r2 at y=60 (centre 61.5), fill = CW*pct, knob 16 at y = 60 + 1.5 − 8
// hairline    CW×1 surface/line at y=80
// rows        y = 89 + i*(ROW + GAP), CW×ROW, radius 8, gap 2
```

- Row internals: icon 16 at `x = 10` with `lineHeight 19`, label Inter Regular 13 at `x = 36`
  (`y = (ROW − 16)/2`), trailing glyph at `CW − 26`, active `check` at `CW − 50`. Cap label width
  at 160 so it cannot run under the trailing column.
- Active row = ink fill + `onAccent` label and glyphs (the bar's active workspace inversion), never
  a tint of the ink.
- No slider (a network list): label row 24–40, hairline at 56, rows from 65; four rows give
  `312 × 263`. With slider and three rows `312 × 243`; with slider and two rows `312 × 199`.
- Light track `#C9CFC4` exists only in the light palette; the dark stand-in is `surface/line`
  `#2E332D` (1.37:1 versus 1.38:1 — quote both).

### States of the same panel

| state | field / module | height |
|---|---|---|
| credential | `Input` 42 tall, radius 999, stroke 2 when focused, dots + 1×18 caret at `18 + text.width + 2`; `Button` pill 35 tall at the right pad | 209 |
| connecting | field at stroke 1, spinner `Ring / track + arc` 22 stroke 2.5 at `[PAD, 150]`, status 11 muted at `PAD + 34`, `Loading` bar 264×4 with an 84 segment at y=194 | 222 |
| error | field stroke 1 `signal/red`, message 11 `signal/red` at 6 px under the field, `CONNECT` kept for retry at y=169 | 228 |

Header for all three: `chevron_left` 16 at `[PAD, 22.5]` + SSID Inter Medium 13 at `[PAD+24, 24]`,
hairline 56, micro label at 68. Build one `shell(label, y, H)` that returns the frame and an `add`
helper, then let each state add its own module — three separate builders duplicate the header and
drift by a pixel.

Pill widths and the caret both come from the label's measured width, so create the text with
`textAutoResize = 'WIDTH_AND_HEIGHT'`, read `width`, then fix the frame: `btnW = width + 40`,
label at `x = 20, y = 11`.

## Beyond the eight documented glyphs

`lock` and `lock_open` render fine at 16 / weight 600 and are the shortest way to show network
security, but they are outside `Icon set / bar modules`. Probe them like any other glyph (screenshot
at 88 px, ink bounding box) and disclose the addition in the reply. Emoji, shapes or a hand-drawn
SVG padlock do not match the family.

## List without a second status column (bluetooth, pickers)

A list whose rows carry only a selection state puts the `check` in the trailing slot itself
(`x = CW − 26`) instead of reserving the 24 px the wifi list needs for its lock column — an empty
reserved slot reads as a missing glyph. Same 312 × 263 for four rows, same header rule (micro label
left, family glyph 16 at `CW − 16` right), same 24 px end pads, icon at 10 and label at 36 capped at
160 so both families stack identically. Only the glyph and the absent security column differ; say
that in the reply instead of describing it as a new construction.

## Feedback toast (success / error)

The sheet's `Toast` is the surface for anything transient — a connection landing, a failure with a
retry. 312 × 78, radius 16, and the only place a filled ink block carries two lines of text:

| part | geometry | success | error |
|---|---|---|---|
| frame | 312 × 78, r16 | ink fill | no fill, 1 px `signal/red` |
| dot | 8 px at `[20, 22]` | `onAccent` | `signal/red` |
| title | 14 Medium at `[40, 16]`, lh17 | `onAccent` | ink |
| subtitle | 12 Regular at `[40, 38]`, lh15 | `onAccent` | muted |
| action | 11 Medium, `x = W − 20 − width`, `y = 30` | `onAccent` | ink |

- `y = 30` is the card's value: the action sits between the two lines, not centred on the frame.
  Centring it on `H` drops it onto the subtitle's baseline and the right side reads bottom-heavy.
- Size the action from its measured width and place it backwards from the right pad; a fixed box
  leaves `Retry` floating 30 px off the edge.
- Two texts share the band, so measure before shipping: the subtitle's right edge must clear
  `action.x − 24`. The copy gets shorter, the action does not move.
- **A theme-labelled frame wears that theme's surface.** The success toast in `Light` is paper with
  an ink hairline and ink marks; in `Dark` it is `#161916` with a paper hairline and paper marks.
  Reserving the ink fill for the success state made the `Light` specimen a dark pill and the `Dark`
  one a light pill, which came back as "pones light y dark donde no es". The accent inversion belongs
  only to surfaces the sheet itself draws inverted (the OSD capsule, the bar's active cell), and
  even there the caption has to say so.

## Launcher as a ruled index (not an icon grid)

The accepted launcher concept drops the tile grid entirely: a query block, a numbered index, and a
preview column behind a vertical rule. 728 × 400, panel surface, radius 12, pad 24.

| part | geometry |
|---|---|
| header | `LAUNCHER` micro label at `[24,24]`, `24 APPS` mono 11 right-aligned |
| query | ink block 680×44 r8 at `y=52`, `onInk` text 15 Medium at `[16,13]`, 1×18 caret at `16 + text.width + 2`, `⏎` hint mono 12 at 0.7 opacity in the right pad |
| hairline | 680 wide at `y=108` |
| index rows | 6 × 36 from `y=116`, left column 424 wide: mono index 11 muted at `x=10`, name 13 at `x=40`, category micro 9 / +1.2 right-aligned at `LEFT−10`, hairline under each |
| selected row | same box, ink fill r6, `onInk` labels, category at 0.7 opacity |
| divider | 1×240 at `x=456`, from 108 to 348 |
| preview | micro `SELECTED` at `[cx,116]`; glyph 44 centred; name 20 Medium centred at 204; `WEB · FREQUENT` micro 9 centred at 232; two label/val rows of 35 from 257 (label 12 muted left, value mono 11 right) |
| footer | hairline at 348, keycaps 22 tall with 10 Medium tracked labels centred as a group |

Row height 36 with a hairline each and no icon column is what makes it read as an index rather
than an app drawer; the only inverted blocks are the query and the selected row, so the accent
stays meaningful. The preview column is the half the incumbent launcher cannot express — launch
count and recency belong there, not as a second line inside the row.

## Tag levels (signal colours at badge size)

A priority tag cannot take its signal colour as text: at 10 px on paper, `signal/orange` measures
3.43:1 and `signal/yellow` 3.72:1 — under 4.5. Keep the hue in the 1 px stroke plus a 14 %
(`barTrack`) wash and leave the label in ink, which lands at 15:1 on every tint. `red` (5.28) and
`purple` (6.13) would pass as text; two coloured and two not reads as a mistake, so tint all of
them or none.

| level | light | dark |
|---|---|---|
| URGENT | `#9C4A3C` | `#C9877A` |
| IMPORTANT | `#A9762F` | `#C9A06A` |
| NECESSARY | `#8A7A2E` | `#C6BC85` |
| OPTIONAL | none — `surface/border` + muted label | same |

```js
const tag = (txt, hue, x, y, active) => {
  const label = txtNode(txt, 'Inter', 'Medium', 10, hue ? th.ink : th.muted, { ls: 0.8, lh: 12 });
  const w = Math.round(label.width + 14);
  const f = figma.createFrame(); f.resize(w, 20); f.cornerRadius = 999;
  f.fills = hue ? [solid(hue, 0.14)] : [];
  f.strokes = [solid(hue || th.edge)]; f.strokeWeight = 1; f.strokeAlign = 'INSIDE';
  f.appendChild(label); label.x = 7; label.y = 4;
  f.x = x; f.y = y; return f;
};
// in a list: right-align to PAD + CW - 10
```

OPTIONAL carries no hue on purpose: the ramp ends in neutral rather than in a fourth colour, and
the absence of urgency is what the row is saying. Quote the failing ratios in the reply — tinted
text is a one-line change the user can still ask for, but it is measurably worse.

## Board map for a panel page

One surface family per column, and the page is laid out from a single map rather than per-piece
offsets:

- `x = 72` for the first column, then `x = prev.x + 340 + 160` — 340 is the widest specimen, so the
  constant is measured from it; 312-wide families leave a slightly wider visual gutter, which is the
  cost of one constant and worth it.
- Rows inside a column: light specimen at `y = 72`, caption at `y + H + 16` (13 tall), next specimen
  at `captionY + 13 + 96`. Dark twins reuse the rows their siblings occupy in other columns
  (`72 / 261 / 629 / 818` for a family with an OSD plus a panel) so the dark band reads straight
  across the page; a family with one specimen per theme goes `72` then `460`.
- Re-space the whole board from one `{name: [x, y]}` map plus one `{caption: [x, y]}` map in a single
  call, then compute the tightest **real** gap — only pairs that overlap on the other axis — and
  quote it, because a naive `y`-delta across unrelated columns reports an overlap that is not there.
- Captions are page-level texts derived from the frame name (`/` → ` · `). After a mass rebuild,
  regenerate every caption from its frame instead of patching them one by one, and assert
  `frames.length === texts.length` with no duplicated string before reporting the board — a
  name-matching delete takes the captions with it and the page ships unlabelled.

## Notifications panel — a display surface

The bar's notification panel only reports; it does not open or act on anything. The sheet's card
ships `Undo` and `Details`, and copying them in earns "el panel no abre notificaciones, solo
muestra". What it shows per item is exactly three things: title, one short line, and the app it came
from. 340 wide (`notification/width`), pad 18, one global action at the bottom.

| part | geometry |
|---|---|
| header | micro label at `[18,18]`, count mono (`3 NEW`) right-aligned |
| hairline | 304 wide at `y=42` |
| entry | 44 tall from `y=52`, hairline under each: icon 20 at `x=18`, title 14 Medium at `x=48` (`top+5`), app micro 9 / +1.2 muted right-aligned at `top+7`, description 12 muted at `x=48` (`top+23`) |
| action | `CLEAR ALL` — full 304 width, 35 tall, radius 999, 1 px `surface/line`, label 11 Medium +1.3 centred |

- **A leading glyph centres on the text block, not on the title line.** The block runs from the title
top to the description bottom (`5 → 38` of a 44 entry, centre `21.5`), so `icon.y = top + 9.5` for a
24 px line box. Aligning it to the title reads "están alineados con el título de notificación,
 pero deberían estar en medio"; the fix is half a pixel off if you compute it, six off if you eye it.
- App names are uppercase micro in the gutter of an earlier variant and right-aligned tags in this
one; both work, but the right-aligned tag must not fight the title — cap the title's width and keep
≥24 px between them.
- Three entries give `340 × 249`; the empty state takes the sheet's `Empty state` (`search_off` 40,
title 16 Medium, body 13, `Clear filter` pill).

### Scrollable variant

Sixty-plus pixels of content over the token height means a clipped viewport plus the `Scrollbar`
primitive, never a taller panel:

```js
const view = figma.createFrame();      // clips, so entries die at the edge instead of under the footer
view.fills = []; view.clipsContent = true;
view.resize(W, 148);                   // 42 → 190 between the header rule and the footer rule
frame.appendChild(view); view.x = 0; view.y = 42;
// track: 6 wide, r3, surface/line, at x = W − 8, 4 px inset top and bottom
// thumb:  6 wide, r3, ink, height = trackH * view.height / contentH
```

- The half-visible entry at the clipping edge is the affordance — do not trim it to a whole row.
- Thumb maths must land on the same ratio as the content: 6 × 44 = 264 of content in a 148 viewport
  gives `78 / 140 = 0.56`, the same 0.56 the viewport represents.
- The global action stays **outside** the viewport (hairline at 190, button at 196), or it scrolls
  away with the list it is supposed to clear.

## Session & power panel

320 wide (`power/width`), pad 24. Five actions ordered least to most destructive so a habitual
`⏎` lands on the recoverable one: Lock, Log out, Suspend, Restart, Shut down.

| part | geometry |
|---|---|
| header | `SESSION` micro at `[24,24]`, uptime mono 10 (`UP 3 D 14 H`) right-aligned |
| hairline | 272 wide at `y=56` |
| rows | 44 tall from `y=64`: glyph 16 (`lineHeight 19`) at `x=24`, label 14 Regular at `x=50`, both centred on the row |
| destructive | hairline at 252, then `power_settings_new` + label in `signal/red` (5.28:1 paper, 6.1:1 dark) |
| footer | hairline at 316, keycaps at 328 (`select` / `run` / `close`) |

`24 + 16 + 16 + 4×44 + 12 + 44 + 12 + 22 + 14 = 364` — six pages of token arithmetic in the reply
beats a round number. The affirm dialog for the destructive action is the sheet's `Confirm`
(`#9C4A3C` filled pill for the verb, text `Cancel` left), not a second panel.

## Panel chrome conventions

- **Two short tabs are a group, not halves.** `Todo 4` at the left pad and `Done 14` at `x = pad +
  label.width + 32`, with the global text action (`CLEAR`) right-aligned on the same line. Splitting
  two labels across `CW/2` leaves a void in the middle and reads "muy separados y mal distribuidos".
- **The panel's single primary button is full width**, 35 tall, radius 999, label centred
  (`textAutoResize = 'NONE'`, `resize(CW, 13)`, `textAlignHorizontal = 'CENTER'`). It mirrors the
  input above it and anchors the form; a hugging pill at the right pad reads unfinished. Secondary
  and destructive actions stay as 10–11 px text buttons.
- **The legend sits low.** Keycaps 22 tall at 14 px above the bottom edge and 16 below their hairline;
  pinned to the same 24 px content pad it leaves a dead pocket under the rule and the user asks for it
  to come down (twice now: launcher and session).
