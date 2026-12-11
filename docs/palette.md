# Grafito palette

`theme/palette.json` is the colour source of truth for this desktop: two modes,
`dark` and `light`, `dark` as the default. It mirrors the Figma `Color`
collection token for token, so a value can be traced back to the design file —
and it completes that collection where the file was thin.

The theme is **Grafito**. The Figma collection still names its modes `Instrument
Light` / `Instrument Dark`: those are the design file's, not this tree's. The
`slug` field (`grafito`) is what every generated file name is built from, so
renaming the theme is editing `name` and `slug` here and re-rendering — nothing
else in the repo spells it out.

Render it:

```bash
python3 scripts/theme/apply.py            # the default mode (dark), into the repo
python3 scripts/theme/apply.py --mode light
python3 scripts/theme/apply.py --check    # exit 1 on drift
python3 scripts/theme/apply.py --deploy   # copy to ~/.config for a live look
```

`apply.py` writes the terminal scheme (`config/kitty/theme.conf`), the GTK3 and
GTK4 named colours, the Hyprland border colours and the two herdr themes. It
asserts the contrast invariants below before writing, so a palette edit that
breaks legibility fails loudly instead of shipping.

## What came from Figma as drawn

The 47 tokens of the collection, both modes, unmodified except the entries in
the next section.

## What was changed, and why

The collection was authored around the dark mode; the light mode inherited
values that do not work on paper. Measured on `surface/base` (`#EBF1E5` light,
`#161916` dark), WCAG relative luminance:

| token | Figma light | now | why |
|---|---|---|---|
| `text/inkMuted`, `accent/secondary`, `accent/neutral` | `#6B7269` 4.31:1 | `#676E65` | secondary text is used at 11–13 px; 4.31 is below the 4.5 AA floor |
| `reading/comment` (light) | `#9AA294` 2.29:1 | `#5B6258` 5.47:1 | comments were painted at the faint step, unreadable in a terminal and in code views |
| `reading/comment` (dark) | `#6E756A` 3.73:1 | `#7C8478` 4.58:1 | same, against the dark base |
| `signal/orange` (light) | `#A9762F` 3.43:1 | `#875808` 5.32:1 | a filled orange tag could not carry paper text |
| `signal/yellow` (light) | `#8A7A2E` 3.72:1 | `#72630F` 5.20:1 | same |
| `ansi/*` (light) | the dark ramp | rebuilt | see below |
| `ansi/black` (dark) | `#161916` 1.00:1 | `#5E675A` 3.01:1 | the slot equalled the background, so anything drawn in it vanished |
| `ansi/brightBlack` (dark) | `#6E756A` 3.73:1 | `#7C8478` 4.58:1 | it is the dim/comment slot in most TUIs |
| `text/disabled` | — | added | the collection has no disabled step; `inkFaint` is decorative and cannot stand in |
| `surface/scrim` | — | added | overlays and OSD backdrops need one; ink at 40 % light, black at 60 % dark |
| `border/focus` | — | added | focus needs a boundary at 3:1; the hairlines are decorative by design |

The rest of the light ANSI ramp is the dark ramp's hue with its lightness
solved per mode: hue and saturation are kept from the dark values (where the
ramp was designed), lightness moves until the slot clears 4.5:1 on that mode's
base. Normal slots land at 4.6–5.7:1, bright slots at 7.0–8.7:1. Where a slot
duplicates a semantic token it uses that token instead, so the terminal red and
`signal/red` are one colour, not two.

In light mode the `white` slots carry dark ink (`ansi/white #676E65`,
`ansi/brightWhite #3E443E`). That is deliberate: a literal white is invisible on
paper, and every light terminal scheme that stays readable does the same.

## Second pass: substance

The first pass only fixed what failed. The second one rebuilt the palette so it stops
reading as a grey floor with a few accents:

- **Signals carry chroma now.** Each was placed in OKLCH at the *minimum* lightness that
  clears 4.75:1 against its base, then given as much chroma as that lightness allows
  before leaving sRGB — around C 0.10–0.11 at L 0.50 in light, C 0.13 at L 0.62 in dark.
  Pastel stops being an accident of the contrast floor and becomes a defended value.
- **Dark surfaces take the paper's tint.** `#161916` measured C 0.007 — a grey with a
  green whisper, which is why dark looked flat next to light. They keep the drawn
  lightness and carry C 0.012–0.016 at hue 141, so elevation reads as ink under a lamp.
- **Two rungs were missing between “surface” and “state”.** `surface/hover` and
  `surface/pressed` sit at fixed steps below the base (light L 0.925 / 0.912, dark
  0.268 / 0.300). Controls no longer invent their own blend.
- **Five washes.** `signal/<role>Wash` is the signal at 14 % over the base — the tag
  recipe the sheet documents (1 px stroke in the hue, 14 % fill, label in ink). They are
  declared non-text, so the 4.5 floor does not apply to them and the label over a wash is
  still `text/ink`.
- **ANSI rebuilt on the new signals**, normal slots at 4.75:1 and bright ones at 7:1,
  with the four neutral slots taken from the text ladder instead of solved.

The palette is 57 tokens per mode. The table above records the first pass; where the two
disagree, `theme/palette.json` is the value in force.

## Deliberately faint

These never carry information on their own, so they do not meet a text floor:

- `surface/line` 1.24:1 light, 1.37:1 dark — hairlines.
- `surface/border` 1.62:1 light, 1.72:1 dark — hairlines and dividers.
- `surface/selection` 1.18 / 1.49 — a wash, always paired with `text/ink`.
- `text/inkFaint` 2.29 / 3.73 — decoration and micro-labels only.
- `accent/tertiary` 2.82 light, `accent/quaternary` 1.96 light — swatches and marks.
- `text/disabled` — inactive controls are exempt from contrast requirements.

A control boundary that has to be seen uses `surface/borderStrong` (ink, 12.6:1)
or `border/focus`.

## Drift

The Figma collection is the design; this file is what the desktop reads. A
change that lands in Figma has to be copied here (and `--check` catches anything
that was not), because nothing reads the Figma API at runtime.

## Look and motion

`theme/` holds three files and nothing else visual is written by hand:

| File | Renders | Holds |
|---|---|---|
| `palette.json` | `hypr/theme.lua`, kitty, GTK3/4, herdr | colour, two modes |
| `look.json` | `hypr/look.lua` | gaps, border size, rounding, opacity, blur/shadow/dim |
| `motion.json` | `hypr/animations.lua` | bezier curves and per-leaf durations in ms |

`config/hypr/hyprland.lua` only loads the three generated files: it declares
structure (layout, binds, window rules, environment) and no visual value.

`look.json` takes its numbers from the Figma collections where they exist:
`Spacing/xs` 4 for `gaps_in`, `Spacing/sm` 8 for `gaps_out`, `Metrics/border/width`
1, `Radius/md` 6 for window rounding. Opacity, blur, shadow and dim are decisions,
not extractions: ink on paper has no veils, and this box is an iGPU where blur and
shadows cost a compositor pass. Every one of them carries its reason in the file's
`provenance` block.

`motion.json` is entirely proposed — the Figma file has no motion. Durations are
milliseconds and the renderer converts to Hyprland's deciseconds (`200` → `speed 2`);
curves are cubic-bezier control points. Retiming the desktop means editing this file
and re-running the renderer, never touching the generated Lua.

## Applications

Every application that reads colours from a file gets one generated by `apply.py`
from the same two-mode palette. No app keeps a hand-written copy.

| App | Generated file | Runtime path | Applies |
|---|---|---|---|
| kitty | `config/kitty/theme.conf` | `~/.config/kitty/` | new terminal |
| GTK3 / GTK4 | `config/gtk-*/gtk.css` + `settings.ini` | `~/.config/gtk-*/` | app restart |
| Hyprland | `config/hypr/{theme,look,animations}.lua` | `~/.config/hypr/` | `hyprctl reload` |
| herdr | `config/herdr-app/themes/<slug>-*.json` | `~/.config/herdr-app/themes/` | herdr restart |
| yazi | `config/yazi/theme.toml` | in place (symlinked repo) | next launch |
| Hermes | `config/hermes/skins/<slug>-*.yaml` | `~/.hermes/skins/` | live, ~1 s |
| starship | `config/starship.toml` | `~/.config/starship.toml` | new prompt |
| wallpaper | `wallpapers/<slug>-*.svg`, `active.svg/png` | `~/.wallpapers/` (symlink) | wallpaper restart |

Hermes is the one surface that repaints while running: `hermes config set
display.skin grafito-dark` (or `grafito-light`) switches it without a restart. The skin is generated
with the same role map as everything else, so a palette edit plus a deploy repaints
the agent too.

`~/.config/herdr-app/themes/` is a real directory, not a symlink to the repo, because
herdr also ships its own themes there — `--deploy` copies ours next to them, and the
`instrument-light` / `instrument-dark` names in `settings.json` are wiring, not values.

Not themed here, and why: Chromium draws its own chrome and ignores GTK colours;
neovim keeps its colours in its own repository (`joscarranzs/neovim-config`); the
SDDM greeter lives in `/usr/share/sddm/themes` and needs root plus the QML surface
that the UI rebuild has not produced yet; the Quickshell panels are next.
