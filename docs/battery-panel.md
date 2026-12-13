# Battery panel — spec from the sheet

From `04 · Panels`, frame **Battery panel / 312 × 348** (light `100:2`, dark
`100:25`). Every number below is the frame's own coordinate, at 100 %.

## Layout

| element | x | y | w × h |
|---|---|---|---|
| `BATTERY` header | 24 | 24 | 58 × 16 |
| glyph (`battery_android_full` in the sheet) | 265 | 22.5 | 16 × 19 |
| hairline | 24 | 56 | 264 × 1 |
| level `82` | 24 | 68 | 40 × 38 |
| `%` | 68 | 74 | 10 × 13 |
| progress box | 24 | 118 | 264 × 26 |
| progress fill (inset 5) | 29 | 123 | 208 × 16 |
| `PROFILE` label | 24 | 158 | 54 × 16 |
| options `Balanced` / `Saver` / `Performance` | 24 / 112 / 200 | 188 | 15 tall |
| underline of the active option | 24 | 207 | 54 × 2 |
| `Time remaining` / value | 24 / right 288 | 226 | 17 tall |
| hairline | 24 | 252 | 264 × 1 |
| `Health` / value | 24 / right 288 | 262 | 17 tall |
| hairline | 24 | 288 | 264 × 1 |
| `Cycles` / value | 24 / right 288 | 298 | 17 tall |
| hairline | 24 | 324 | 264 × 1 |

Derived: pad 24 both sides (content 264 = 312 − 48); panel bottom padding 24
(last hairline at 324 in a 348 frame). Header → hairline gap 16. Level block
38 tall starting 12 below the rule. Progress box 26 with the track 16 inside
(5 px padding). `PROFILE` sits 14 below the progress box. Option pitch: 88 and
88 between the three labels (see the type note: the build justifies them), and a
2 px underline 19 below their top. Rows are a 36 pitch
with a hairline 26 below each label's top (label 17 tall, rule 10 below it).

## Type

Read off the nodes, not off the `instrument/*` styles — the frame is drawn with
loose overrides, so these are the sizes the sheet actually asks for:

- `BATTERY`, `PROFILE`: 11, `Inter Medium`, +1.4 tracking, muted — the `label` step.
- `82`: 32, `Inter Medium` — the `amount` step; the sheet's 38 px box is a 32 px
  face's line box.
- `%`: 11, `Inter Medium`, muted, baseline-aligned with the number (top at 74 in a
  38 px line box that starts at 68). Not `caption` (13) as an earlier read of this
  frame had it.
- `Balanced` / `Saver` / `Performance`: 12, `Inter Medium`; the active one in ink
  with a 2 px underline as wide as its own label, the others muted, no underline.
  The sheet starts them at 24 / 112 / 200 (a 264/3 = 88 pitch); the built surface
  justifies them instead — equal gaps, first flush left, last flush right — because
  the pitch leaves 43 px after `Balanced` and 60 px after `Saver` and stops
  `Performance` at 275 while every rule and value in the card closes on 288.
- Row labels and values: 14, `Inter Regular` — the `row` step, and regular weight
  rather than the medium the profile row uses. Values right-aligned to 288.

## Behaviour the sheet does not draw

- **The glyph follows the state**: `battery_android_full` here, and the font's
  **horizontal** family supplies the rest — `battery_android_0` … `_6` by band,
  `battery_android_bolt` while charging, `battery_android_full` when topped up — so
  the mark keeps the frame's horizontal battery instead of switching to the
  portrait `battery_6_bar` set. `battery_alert` under the critical threshold and
  `battery_unknown` when upower has no device are the font's vertical drawings and
  the one shape that does not match. The thresholds live in
  `scripts/session/battery_glyphs.py`, one table, so the bar's glyph and the
  plaque's mark agree.
- **The profile row is interactive**: `powerprofilesctl get` for the current
  profile, `set <name>` on click / `↵`. The three labels are the daemon's
  `power-saver`, `balanced` and `performance`, shown as Saver / Balanced /
  Performance. `←` `→` move the selection, `↵` applies, `Esc` closes.
- **Time remaining** is `time to empty` while discharging and `time to full`
  while charging (the label changes with it); a zero from upower means it is not
  estimating, and the value prints a dash — never a guess.
- **Health** is `capacity` (measured against design). On this pack upower's
  composite reports 0 while the device reports ~65 %, so the device is read
  directly, not `UPower.displayDevice`.
- **Standby numbers**: the sheet's 82 % / 4 h 12 min / 94 % / 214 cycles are
  placeholders; the pack here reports 65.4 % health with no cycle count, so the
  Cycles row must fall back to a dash rather than printing 0.
