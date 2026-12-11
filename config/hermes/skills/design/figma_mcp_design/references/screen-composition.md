# Composing full screens (greeters, shells, panels)

Specimen sheets prove the system; screens prove it survives real content. This is the anatomy
that worked on this machine's SDDM greeter, plus the variant bookkeeping the user expects.

## Resolution and framing

- Derive the logical size from the hardware, do not guess: `hyprctl monitors -j` gives
  `width`, `height`, `scale`. A 1920×1080 panel at `scale 1.3333` is designed at **1440×810**.
  Designing in physical pixels makes every later measurement wrong by 33%.
- One frame per screen, named `<Surface> / <Layout> · <mode>` (`SDDM / A · light`). Layout letters
  (A, B) stay stable across modes; the mode is the suffix. That naming is what lets a later
  session diff light against dark without opening both.
- Give every screen frame a 1 px stroke — hairline on light, paper at ~14% opacity on ink. Without
  it a paper screen inside a paper section has no edge and reads as one canvas.
- Caption under each frame: mono 12, muted, ~18 px below, placed inside the section rather than
  floating on the page.

## Content that reads as real

Use the actual machine, not lorem: hostname (`arch · farline`), weekday and date, a real clock,
the account's initials and name, the session string the user actually runs
(`Hyprland (Wayland)`), keyboard layout, and the power triple (sleep / reboot / shutdown).
A greeter is judged on whether it looks like this machine's boot, not on the shape of the box.

## Two layouts worth offering

Centred (safe, matches a specimen sheet):

| y | Element |
|---|---|
| 44 | host, mono 12 tracked, left 56 · date, 11 uppercase, right 56 |
| 150 | clock 176 regular, tracking −8 |
| 372 | date line, 14 muted |
| 436 | avatar 96 filled, initials in paper |
| 554 | name 22 medium |
| 592 | field 340×54, radius 999, dots 18 + reveal |
| 664 | button 340×50, filled, label 12 uppercase +1.6 |
| 742 | hairline, full width − 112 |
| 762 | footer: session pill 280×44 left · layout mono centred · three 44 px circles right |

Editorial (more character, hides the wallpaper): clock 208 flush left at y=204, meta stack under
it, a 1 px vertical divider at x=780, login block on a 464 column at x=880 (label, outline avatar
72, name 30, email, field ×56, filled button ×52, session + power row), hint line at y=706.

Inverted mode is not a recolour of the same three colours: it is the same geometry with the
substrate swapped — surface becomes ink, text becomes paper, borders drop to 12–25% paper,
filled controls invert (paper fill, ink label), and muted text stays above ~4.5:1.

## Variants: group by mode, not by row

This user wants the same screen split into two blocks, one light and one dark, instead of four
frames interleaved in a row. Use Figma sections:

```js
const light = figma.createSection(); light.name = 'SDDM · Light'; light.resize(1440, 1740);
light.x = 0; light.y = -140;
light.appendChild(frameA); frameA.x = 0; frameA.y = 0;      // coordinates become section-local
light.appendChild(frameB); frameB.x = 0; frameB.y = 880;
```

Layouts stack vertically inside their mode section (0 and 880), captions at `y + 826`. Sections
move with their contents, survive on the page as the only top-level nodes, and read as two
blocks in the layer list — which is the point.

## Swapping the family across an existing sheet

When the chosen family changes after the sheet exists, do not rebuild it: load the target styles
once, walk `sheet.findAll(n => n.type === 'TEXT')`, map the current style to the closest target
style (`Medium` → `Medium`, everything else → `Regular`), and return the count so the reply can
state how many nodes changed. Text styles created earlier need the same treatment separately.

## Wallpaper stand-in for lock screens and desktop context

A lock screen or shell has no meaning on an empty canvas, and there is rarely a wallpaper asset.
Build an out-of-focus backdrop out of blurred ellipses instead of importing a bitmap:

```js
const f = figma.createFrame(); f.resize(W, H); f.fills = col(base);
for (const [x, y, w, h, c, o, r] of blobs) {      // 3–4 blobs, radius 170–220
  const e = figma.createEllipse(); e.resize(w, h); e.x = x; e.y = y;
  e.fills = colA(c, o); e.effects = [{ type: 'LAYER_BLUR', radius: r, visible: true }];
  f.appendChild(e);
}
```

Keep the blobs oversized and off-canvas (`y: -140`) so no hard edge shows inside the frame. This
reads as a blurred photo at 1:1 and costs no assets; say in the reply that the real lock screen
gets its blur from the compositor, not from this stand-in.

Because the backdrop is light or dark by chance, translucent surfaces over it are fragile: at
`paper 0.55` a light screen over a dark wallpaper loses the clock, and a hint at 45% muted is the
first thing to disappear. Flag the scrim alpha as the value that will need tuning per wallpaper.

## Shell chrome: bar anatomy

Two layouts cover the ask. Flush strip: height 32, `padX 16`, workspaces as 6 px dots with the
active one a 20 px pill, a 1 px separator, window title in mono 11, clock dead centre as
`THU 12:04` (day 10 muted, time 12), then the right cluster. Floating capsules: bar width
`W − 24` inset 12/10, height 36, radius 12, four outlined capsules
26 px tall — workspaces, title, centred clock, status — with the status capsule laid out from
its right edge.

The right cluster is this user's real module set, in their order: volume, brightness, wifi,
bluetooth, monitor, horizontal battery (`battery_android_full`), psychology (AI), task
(`task_alt`). Render them as Material Symbols Rounded **SemiBold — weight 600**, 16 px, grouped
in four pairs with a 1 px separator at 10–11 px on each side, and size the cluster (or its
capsule) from the measured content. A generic `42°` + three-icon tray is not what they run and
reads as a placeholder.

Render the bar as its own board per mode: full width, bar at the top (
floating variant insets it 12 px), a mono caption under it carrying height, padding and rhythm.
Nothing else — no wallpaper, no window, no skeleton. A desktop scene with a mock window belongs to
the Desktop page and gets drawn when that surface is the ask; putting it behind a bar makes the
component board look like a mixed deliverable, which is what got the first pass thrown out.

**Size every capsule to its measured content.** A fixed 104 px workspace capsule holding an
18 px pill plus three dots leaves ~30 px of dead space at the right, and the bar stops reading as
a grid; measure the last child and resize to `rightmost + padding`. Same for the status capsule:
lay it out from its right edge, then set the width from the content instead of a round number.

**When a container's width changes, rebuild its trailing group from the anchored edge.** Shifting
children that were positioned against the old width leaves the last ones colliding with the icon
next to them; delete and re-add from the right: percentage at `w − 12 − pct.width`, then each icon
at `prev.x − 22`.

**Build chrome once as a function of `(parent, palette, variant, y)`.** Writing the light bar and
then a dark copy by hand guarantees divergence: a fix landed on the light capsule left the dark one
overlapping for two screenshots. Pass the palette object and reuse the same builder for both modes
and for the 1:1 spec frame.

**These two bars are the incumbent UI, not the redesign.** They document what the machine runs
today and are worth keeping as the "before" side. A redesign of the same surface must be derived
from the language's own vocabulary instead of reshuffling the same modules:

| Primitive | Bar use |
|---|---|
| Numbered cells `01–04`, active one an inverted 24×18 pill with the index in paper | workspaces |
| Micro label (7–8 px, tracked +1.2) stacked above a 13 px mono value | `VOL 65`, `BAT 78` |
| Five-segment scale 22×8, filled at 3/5, 6 px after the value | volume, battery |
| 1 px separator at 28% between groups, 12–14 px each side | module groups |
| Full-width tick ruler, one tick per ~24 px, elapsed part inked, rest at 35% | minutes of the hour |
| Icons at 15 px, SemiBold 600, in a single state group — never carrying numeric data | wifi, bt, monitor, AI, task |

A readout is only legitimate if the label/value pair uses the same left edge, the value sits on
the bar's optical centre and the group is closed by a separator; a scale or ruler that encodes
nothing is decoration and will be called out. Build two or three derivations of the *same* surface
so the user can pick a direction, then stop and wait for the verdict before refining any of them.

**Both modes exist before the first surface.** Do not design a screen against a token collection
that only has one mode: check the collection's `modes` list, add the missing one (deriving every
colour role from the existing mode, flagged as derived) and put a sample of it on the Foundations
sheet. Otherwise the surface invents hexes for its dark version and the two stop matching.

### Ruled section row — the direction this user settled on

After the triptych was accepted as "más estructura" but still read as too plain, the ask became
explicit: *each thing its own section*. That is the shape to reach for on a chrome strip now.

- One module per section, every section bounded by a full-height 1 px rule at ~35 % ink.
- Uniform internal padding (32–40 px). Section width = content width + 2 × pad; the plan is
  computed left to right with a cursor, and the one elastic module (the player's progress track)
  absorbs whatever is left over, so the sections always sum to exactly `W`.
- Every module's block is centred on `H/2`; audit `cy` per cluster before screenshotting.
- Inventory that held up: power mark · workspaces · now playing · date + time · CPU · RAM · output
  readouts. The date lives inside the clock's section on one baseline — asking for a date does not
  create an eighth section.
- 56 px is the height that buys a real player (cover 36, two text rows, progress line) next to
  32 px gauges; 40 px only fits single-line modules. State the height change and what it bought.
- Sections do not shrink below their measured content, and a module that can disappear (the player
  when nothing plays) keeps its rule: the neighbours never re-flow.

## Pre-ship checklist

- Run the numeric audit in `references/layout-audit.md` (row heights, overflow, centre offsets,
  margin symmetry) before claiming the work is aligned; report the counters.
- A fix applied to one frame is swept across its siblings (A/B × light/dark × spec). Re-screenshot
  the whole mode section, not just the frame you edited.
- Any measurement that deviates from the token file (`bar height 28` → 32) is stated in the reply as
  a proposal with its reason and the cost of reverting, never slipped in as the new truth.

- Footer hairline clears the button above it (a rule at 742 under a button ending at 724 touches
  it) and the last row keeps ~30 px from the bottom edge.
- Nothing sits closer than 56 px to the frame edges.
- Every invented meta string (uptime, kernel version, IP) is plausible and flagged as invented
  if it is not read from the machine.
- Both modes verified separately with a screenshot — a dark frame can hide a stroke that was
  invisible on paper, and vice versa.
