# Ocaso palette

`theme/palette.json` is the colour source of truth for this desktop: two modes,
`dark` and `light`, `dark` as the default. Nothing paints a colour it was not
given: every surface below is generated from this file by `scripts/theme/apply.py`,
and its `slug` (`ocaso`) builds every generated file name, so renaming the theme
is editing `name` and `slug` and re-rendering.

Render it:

```bash
python3 scripts/theme/apply.py            # the default mode (dark), into the repo
python3 scripts/theme/apply.py --mode light
python3 scripts/theme/apply.py --check    # exit 1 on drift
python3 scripts/theme/apply.py --deploy   # copy to ~/.config for a live look
```

## Where the colours come from

**Dark is [Grudbox](https://github.com/ankur311sudo/grudbox) as shipped** (credits
to @imbypass): background `#131515`, foreground `#F1E4C2`, and its sixteen ANSI
slots verbatim — `#f16e65`, `#b6c36f`, `#ef944d`, `#a5cab8`, `#e9869a`, `#8ecd84`,
`#e5d5b1` and their brights. Warm cream on near-black green, every hue at low
chroma: a quiet forest at dusk.

The repo names more than `colors.json`. `walker.css` carries a `#222222`
background and a `#1D1F1E` border; `btop.theme` builds every box and divider on
`#A89984`; `hyprland.conf` sets `col.active_border = #A89984` and
`col.inactive_border = #1D1F1E`. Those are used **verbatim**, not re-derived:

| Token | Value | Source in the repo |
|---|---|---|
| `surface/base` | `#131515` | kitty, waybar, gtk, hypr |
| `surface/raised` | `#222222` | walker's background |
| `surface/line` | `#1D1F1E` | walker's border |
| `surface/border` | `#1D1F1E` | hypr's inactive border |
| `border/window` | `#A89984` | hypr's active border |
| `border/focus` | `#A89984` | btop's main foreground |
| `surface/borderStrong` | `#A89984` | btop's boxes and dividers |
| `text/ink` | `#F1E4C2` | foreground |
| `text/inkSoft` | `#E5D5B1` | its "white" |
| `text/inkMuted` | `#A89984` | btop's main foreground |
| `accent/tertiary` | `#A5CAB8` | its blue |
| `accent/neutral` | `#8ECD84` | its cyan |
| `signal/*` | the five hues | its red, yellow, bright-yellow, green, magenta |
| `ansi/*` | all sixteen | its terminal ramp |

What the repo does not name is derived from its own two anchors, `#131515` and
`#A89984`, and marked as such: `surface/cursorline` (halfway to `#222222`),
`surface/hover` 10 %, `surface/raisedHigh` 12 % of `#A89984` over `#222222`,
`surface/selection` 14 %, `surface/pressed` 18 %, `text/inkFaint` 55 %,
`text/disabled` 42 %, `text/inkBright` (its foreground lifted 45 % toward white),
`accent/primaryInk`/`Deep`, and the five washes at 14 %.

**Light is derived, and the file says so.** Grudbox only ships a dark set, so light
is the same forest at noon: its foreground becomes the paper (`#F1E4C2`), the ink is
an olive of the same family (`#2B2C21`), surfaces are mixes of the two (raised and
raisedHigh lift toward white instead), and the five signals are solved in OKLCH at
the minimum lightness that clears 4.75:1 on that paper, keeping Grudbox's hues —
`#9A453F`, `#934F0F`, `#835A04`, `#5E6804`, `#984357`. The light ANSI ramp is solved
the same way, which is why `ansi/white` is a dark grey on paper and `brightWhite` is
darker than `white`.

Nothing here pretends to be extracted: dark is Grudbox, light is a derivation, the
surface percentages are a rule, and `text/inkMuted` in light was nudged to `#666351`
because the plain mix landed at 3.45:1.

## Invariants

`apply.py` refuses to write a palette that breaks these, in either mode:

| Pair | Floor |
|---|---|
| `text/ink`, `inkBright`, `inkSoft`, `inkMuted` on `surface/base` | 4.5:1 |
| `signal/*` on `surface/base` | 4.5:1 |
| `ansi/*` normal and bright on `surface/base` (black excluded) | 4.5:1 |
| `border/focus`, `surface/borderStrong` on `surface/base` | 3:1 |

One deliberate exception: `ansi/brightBlack` is Grudbox's `#393939`, 1.59:1 on its
background. It is kept because the theme ships it and TUIs use that slot for
decoration; anything that has to be read takes `reading/comment` (a 72 % mix).

Measured in force: `text/ink` 14.50:1 in both modes (its own foreground and
background inverted); `text/inkMuted` 4.68 light and 6.59 dark; `border/window`
6.59 dark, 14.50 light; signals 5.00–6.44 light and 6.25–9.34 dark.

## Deliberately faint

Never information on their own, so no text floor applies:

- `surface/line` and `surface/border` 1.28:1 light, 1.11:1 dark — the theme's own
  hairline, which is what makes its windows look drawn rather than boxed.
- `surface/selection` 1.36 / 1.23, `surface/hover`, `surface/pressed` — washes.
- `text/inkFaint` 2.49 light, 2.86 dark — decoration and micro-labels only.
- `signal/*Wash` — 14 % of the signal over the base, the tag recipe (1 px stroke in
  the hue, 14 % fill, label in ink). Never text.
- `text/disabled` — inactive controls are exempt.

A boundary that has to be seen uses `surface/borderStrong` (ink, 11.19:1) or
`border/focus`.

## Look and motion

`theme/` holds five files and nothing else visual is written by hand:

| File | Renders | Holds |
|---|---|---|
| `palette.json` | `hypr/theme.lua`, kitty, GTK3/4, herdr, Hermes, yazi, starship, wallpapers | colour, two modes |
| `look.json` | `hypr/look.lua` | gaps, rounding, opacity, blur/shadow/dim (compositor only) |
| `scale.json` | `hypr/look.lua` (border) + `quickshell/*/Appearance.qml` | stroke widths, radii, spacing |
| `typography.json` | `quickshell/*/Appearance.qml` (sizes), `kitty.conf`, herdr `settings.json` | families and the size ladder |
| `motion.json` | `hypr/animations.lua` | bezier curves and per-leaf durations in ms |
| `templates/wallpaper.svg` | `wallpapers/<slug>-*.svg` + `active.*` | the desktop composition |
| `templates/starship.toml` | `config/starship.toml` | the prompt |

`config/hypr/hyprland.lua` only loads the generated files: it declares structure
(layout, binds, window rules, environment) and no visual value.

`look.json` keeps the numbers the Figma sheet documents (`Spacing/xs` 4 for
`gaps_in`, `Spacing/sm` 8 for `gaps_out`, `Radius/md` 6 for window rounding).
`scale.json` holds what every surface shares: `stroke.hairline` 1 and
`stroke.border` 2, the `Radius` and `Spacing` steps. The border is **one token** —
the compositor draws a window edge with it and a Quickshell panel draws its own
frame with the same 2 px, so the two never disagree. Opacity, blur, shadow, dim and
the whole of `motion.json` are decisions, not extractions, and carry their reason in
the files.

Every Quickshell surface reads its values from `Appearance.qml`, generated next to
each `shell.qml` from palette + scale + motion + typography: colours, `hairline`,
`border`, `radius*`, `space*`, `fontMono`/`fontIcons`, `size*` and
`motionFast/Base/Slow`. The terminal's family and size and herdr's three type keys
are written into their configs by `apply.py` from `typography.json`, so no app picks
its own font either. A panel that writes a hex or a
stroke of its own is drift, and the file is regenerated (never hand-edited) exactly
like the Lua.

## Applications

Every application that reads colours from a file gets one generated by `apply.py`
from the same two-mode palette. No app keeps a hand-written copy.

| App | Generated file | Runtime path | Applies |
|---|---|---|---|
| kitty | `config/kitty/theme.conf` | `~/.config/kitty/` | new terminal |
| GTK3 / GTK4 | `config/gtk-*/gtk.css` + `settings.ini` | `~/.config/gtk-*/` | app restart; portals need `systemctl --user restart xdg-desktop-portal{,-gtk}` |
| Hyprland | `config/hypr/{theme,look,animations}.lua` | `~/.config/hypr/` | `hyprctl reload` |
| herdr | `config/herdr-app/themes/<slug>-*.json` | `~/.config/herdr-app/themes/` | herdr restart |
| yazi | `config/yazi/theme.toml` | in place (symlinked repo) | next launch |
| Hermes | `config/hermes/skins/<slug>-*.yaml` | `~/.hermes/skins/` | live, ~1 s |
| starship | `config/starship.toml` | `~/.config/starship.toml` | new prompt |
| wallpaper | `wallpapers/<slug>-*.svg`, `active.*` | `~/.wallpapers/` (symlink) | wallpaper restart |

GTK loads `gtk.css` once per process, and the file chooser belongs to
`xdg-desktop-portal-gtk`, which lives for the whole session: after a palette change
it keeps painting the previous sheet (measured: the old navy `#2E3035` next to the new
`#222222`). Restarting the two portal units is what clears it — the same reason a GTK
app opened before the change looks wrong until it is reopened.

Hermes is the one surface that repaints while running: `hermes config set
display.skin ocaso-dark` (or `ocaso-light`) switches it without a restart.

`~/.config/herdr-app/themes/` is a real directory, not a symlink, because herdr
ships its own themes there; `--deploy` copies ours next to them, and `apply.py`
writes the two theme names into `settings.json` from the slug — wiring, not values.

Not themed here, and why: Chromium draws its own chrome and ignores GTK colours;
neovim keeps its colours in its own repository (`joscarranzs/neovim-config`); the
SDDM greeter lives in `/usr/share/sddm/themes` and needs root plus a QML surface
the rebuild has not produced yet; the Quickshell panels are next.

## Drift

The palette is the design; every file above is generated from it. A value changed
anywhere else is drift, and `--check` reports it by file name.
