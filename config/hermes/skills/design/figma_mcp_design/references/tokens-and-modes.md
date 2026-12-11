# Tokens: dotfiles JSON → Figma variables

Themes on this machine are authored in `~/.dotfiles/theme/*.json` and propagated by
`~/.dotfiles/scripts/theme/apply-theme.py`. Figma is a mirror surface: read the JSON, never
re-type hexes by hand, and never let Figma become the source of truth.

## Source files

| File | Feeds |
|---|---|
| `theme/colors.json` | `surface.*`, `text.*`, `accent.*`, `onAccent.*`, `signal.*`, `ansi.*`, `reading.*` (nested objects; flatten to `group/key`) |
| `theme/look.json` | `spacing`, `borders.radius`, `borders.width`, `opacity`, control metrics (bar height, field heights, icon sizes, panel widths) |
| `theme/typography.json` | font families + weights, `sizes.*` (incl. icon sizes), `letterSpacing.*` |

Flatten nested colour objects to slash paths (`surface/base`, `text/inkMuted`) so the variable
name is the token name the code already uses.

## Collection layout that works

One collection per dimension, first mode named after the theme:

| Collection | Type | Contents |
|---|---|---|
| `Color` | COLOR | 47 roles above; hex in the variable `description` |
| `Spacing` | FLOAT | xs…xxl, tight, base |
| `Radius` | FLOAT | none→full (full = 9999) |
| `Metrics` | FLOAT | bar, controls, icons, panel widths, border width, calendar/launcher sizes |
| `Opacity` | FLOAT | scrim, backdrop, disabled, stateLayer, barTrack… |
| `Typography` | FLOAT | font sizes only (icon sizes belong to `Metrics`) |
| `Tracking` | FLOAT | letter-spacing values in px |
| `Font` | STRING | `family/ui`, `family/display`, `family/mono`, `family/icons`, `weight/ui` — one mode per theme, so a mono-everything theme and a grotesque one share the same variables |

Colour values go in via `{r, g, b, a}` in 0–1; floats are `Number(v)`; strings are plain.

## Adding a theme = adding a mode, not a second set of variables

`collection.addMode('<Theme Name>')` returns a new `modeId`; loop the same colour map and call
`setValueForMode(modeId, rgba)` per variable. Benefits: one listing, mode-switch previews, and
the screen frames can bind to the same variable ids in both themes. Families that differ per
theme belong in the `Font` collection's modes, not in new variables.

A collection accumulates modes rather than replacing them: a file can hold the original theme,
a mono-light and a mono-dark side by side, and the sheet keeps documenting only the primary.
**A new mode starts empty and any variable you do not set inherits the first mode's value** — so a
half-filled mode shows wrong colours instead of an error. Fill every variable in the new mode in
one call and assert the count against the source (`47`), returning the list of anything missing
(`missing: []`) so the reply can claim it.

## Contrast floor for the muted ink

`#6B7269` on `#EBF1E5` is 4.31:1 — under AA for the 11 px labels this system uses everywhere.
`#646B62` reaches 4.77:1 and is invisible as a change at a glance. Keep `#6B7269` for 13 px and up,
move the 11 px role to the darker value, and say in the reply that the small-text value departs from
the token. Compute the ratio in Python from the two hexes; 4.5 is the floor under 18 px.

## Semantics that must be decided explicitly when mapping a dark theme onto a light reference:

- `accent/primary` = the ink colour in a monochrome system (mono means no accent hue).
- `surface/border` vs `surface/borderStrong`: hairline vs full-strength rule.
- `track` (ring/progress background) has no role in the dark ladder — add a `track` variable
  rather than overloading `surface/line`.
- `ansi/*` usually stays dark in both themes: terminals keep their dark surface. Say so instead
  of silently deriving unreadable light ANSI.
- Focus on a monochrome system cannot be colour-coded: reserve `2px ink ring + 2px paper gap`
  (or fill inversion) and write it in the sheet as a rule.

## Deriving the dark counterpart of a light monochrome system

When the references only exist in light, the dark mode is a design decision, not a filter. The
inversion that holds together:

- `surface/base` becomes a near-black carrying the same hue as the paper (a green-tinted paper
  gives `#161916`, not pure grey); `raised`/`raisedHigh` step up ~8% lightness each.
- `text/ink` becomes the paper value itself, and the ink ramp (`inkSoft` → `inkFaint`) is rebuilt
  by lowering opacity against the new base.
- Borders are **not new hexes**: paper at 12–18% opacity for hairlines, full paper only for the
  strong rule. Inventing dark greys produces a second, unrelated ramp.
- `accent/primary` stays the text colour (mono systems have no accent hue); filled controls invert
  to paper fill with ink labels.
- `signal/*` are lightened so they still clear ~4.5:1 on the dark base; `track` maps to
  `surface/selection` because the light input is too dark to read.
- `ansi/*` must be re-derived on the dark surface (the bright set); leaving the light ANSI values
  is only correct when the terminal keeps its own dark surface in a light theme.

## Documenting a mode inside the sheet

The sheet stays on the primary mode. Add one block for the second: 1296 wide, ink fill, radius 12,
padding 44 — eyebrow, 30 px title, a line of rationale, 8 swatches with hex in mono 10, two type
samples (large numeral with superscript degree, clock), then inverted primitives: filled pill
(paper fill, ink label), outline pills at 45% paper, ring with `track = selection`, progress pill,
tray icons at 90%. That block is what a reader consults instead of switching modes in the UI.

## Reading values back per mode

```js
const colls = await figma.variables.getLocalVariableCollectionsAsync();
const color = colls.find(c => c.name === 'Color');
const mode  = color.modes.find(m => /Instrument Light/.test(m.name));
const vars  = await Promise.all(color.variableIds.map(id => figma.variables.getVariableByIdAsync(id)));
const hex   = v => '#' + [v.r, v.g, v.b].map(x => Math.round(x*255).toString(16).padStart(2,'0')).join('');
return vars.filter(Boolean).map(v => v.name + ' = ' +
  (v.resolvedType === 'COLOR' ? hex(v.valuesByMode[mode.modeId]) : v.valuesByMode[mode.modeId]));
```

Colour modes answer `{r,g,b,a}` in 0–1 — convert before printing or the reply is unreadable. Only
`Color` and `Font` carry more than one mode; `Spacing`, `Radius`, `Metrics`, `Opacity`, `Typography`
and `Tracking` answer for the first mode only, so those numbers are theme-independent by
construction. Do not promise a light/dark split the collections do not have.

## Metrics vocabulary for shell surfaces

The `Metrics` collection already owns the geometry these surfaces need — read it instead of
inventing numbers: `calendar/cell 36`, `calendar/gap 2`, `notification/width 340`, `osd/width 300`,
`power/width 320`, `launcher/cell 112`, `launcher/maxHeight 560`, `lockscreen/cardWidth 400`,
`content/pad 24`, `container/pad 16`, `window/pad 12`, `control/row 46`, `control/button 32`,
`control/buttonLarge 48`, `control/field 36`, `control/fieldHero 52`, `control/fieldCompact 32`,
`control/chip 28`, `control/iconButton 32`, `control/header 30`, `border/width 1`, `hairline 1`,
`icon/xs|sm|md|lg|xl = 15 | 19 | 23 | 29 | 41`. Panels with no metric of their own (the calendar)
are solved: content + 2 × `content/pad`.

## Text styles

`figma.createTextStyle()` needs no node. Name them `type/<role>` (`micro`, `label`, `small`,
`caption`, `body`, `title`, `display`, `clock`, `terminal`) and set `fontName`, `fontSize`,
`letterSpacing {unit:'PIXELS'}`. When the system asks for weight 600 and Figma has no
SemiBold for that family, use Medium and state the substitution in the description.

## Verification

Read every variable back and compare with the JSON:

```python
for c in col.variableIds: v = getVariableById(c); v.valuesByMode[...]
```

Colours must match within 0.002 per channel (Figma stores floats) and the count must equal the
number of tokens in the source file — 47 colours here, not "about 50".
