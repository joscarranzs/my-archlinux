# Bar panel patterns (Ocaso / Omarchy-style)

Approved grammar for the bar-anchored panels on the `Bar Panels` page of the Figma file. Derived from the Omarchy panel study (`references/omarchy_ui_language.md`) and the user's reviews. The library is flat, sharp and glyph-anchored; every value below is bound to `Color` variables (Light default, Dark via explicit mode).

## Page layout

- One page (`Bar Panels`) holds every panel family. Panels are added below earlier rows, never by clearing the page.
- 448-wide cards: columns at 528 px pitch (80 px gutter), variants in Light row then Dark row. Row pitch ≥600 px so taller variants (Limited Access 473 px, volume 478 px) never reach the next row's labels.
- A page-level mono 22 px / +1.4 `text/inkMuted` label sits above each frame at `y - 56`, repeating the frame name (`Bar Panels · Volume · No Apps · Light`). Frame name and label string must be identical.
- Append a new family at `max(card.y + card.height of existing frames) + 260`, never at a hardcoded y: card heights change as labels, rows or variants are added, and labels sit 56 px above their frame.

## Card shell and type

| Element | Spec |
| --- | --- |
| Card | 448 wide, hug height, padding 24, gap 18, fill `surface/raised`, stroke 2 `accent/primary`, radius 0 |
| Hero title | Inter Semi Bold 20 / lh 120, `text/ink` |
| Hero subtitle | IBM Plex Mono Regular 10, ls 1.2, `text/inkMuted` (uppercase state/interface) |
| Hero right | 36×36 square button (fill `accent/primary`, 24 icon `onAccent/primary`), or a value + 24 icon (`72%` + sun) |
| Section header | IBM Plex Mono Medium 10, ls 1.6, `text/inkMuted`; optional right value Mono Medium 12 `text/ink` or muted (`NONE`, `OFF`, `N/A`) |
| Rows | 400×40, padding L/R 12, gap 12, centered; selected fill `surface/hover` + trailing 24 check; unselected `text/inkMuted` |
| Details row | label Mono Regular 10 ls 1.2 `text/inkMuted` left; value Mono Medium 12 `text/ink` right (muted for `NONE`) |
| Status message | under a `STATUS` header, Inter Regular 15 `text/inkMuted`, one line |

## Icons

- Every icon in a panel family is 24×24 with 2 px strokes, bound fills/strokes; only the 36×36 button frame wraps one. Never mix 44/20/16 boxes.
- No decorative icon left of the hero title. The right side carries the family's anchor glyph (volume mute button, Wi-Fi toggle, Ethernet button, brightness % + sun).
- No duplicated state cues: a single right-side glyph/button and at most one text state label; avoid repeating the state in subtitle + section right + message unless each is a different fact.
- Icons are replaced in place (`old.remove(); parent.insertChild(index, new)`) so auto-layout order stays.

## Reusable pieces

- Slider (400×20): track 400×6 `surface/line`, fill `round(400*pct)×6` `accent/tertiaryInk`, knob 16×16 at `fillW - 8` fill `accent/primary` stroke 2 `surface/raised`; both at y aligned to 20 frame.
- Check / signal / lock / Wi-Fi / Ethernet / sun / eye SVG paths: 24×24, stroke 2 (eye 1.8). Signal strength draws only the active bars (2/3/4) in the same 24 box.
- Prompt field (400×48): fill `surface/base`, stroke 2 (`accent/primary`, error `signal/red`), padding L 14 / R 10; placeholder Inter Regular 15 `text/inkMuted`; eye icon 24 at right. Error state: eight 8 px dots, error line mono Medium 10 ls 1.4 `signal/red`.
- Buttons: `CONNECT` 104×36 and `OPEN PORTAL` 120×32 filled `accent/primary`, mono Medium 11/10 `onAccent/primary`, radius 0; `CANCEL` 70×36 ghost text mono Medium 11 `text/inkMuted`.

## Panel inventory

### Calendar (600×494, both modes)
Hero: calendar icon 24 + `December 19` Inter Bold 52 (`text/ink`); year rail `2026` + 6 px track (`surface/line`) fill 97% `accent/tertiaryInk` + `97%`; 6 fixed weeks ISO week numbers column (`W` header, `M T W T F S S`), cells 64×36 radius 0, weekend/out-month dimmed (`text/inkMuted`/`text/inkFaint`), today = Inter Bold + 2 px `accent/tertiaryInk` outline; month nav chevrons + `DECEMBER`. No variants defined yet.

### Volume (448×482 base)
Hero: `Built-in Speakers` + `PipeWire / 48 kHz`; right 36×36 mute button (glyph 24). `OUTPUT` 64% slider; `INPUT` 38% slider; `DEVICES` rows (`Built-in Speakers` selected + check, `HDMI / DisplayPort` muted); `APPS` rows `Firefox 42%` and `Spotify 78%` each with own slider.
Variants: `No Apps` (omit APPS block, card hugs; never show an empty apps section), `Muted` (outlined button + crossed-speaker glyph, `OUTPUT` right reads `MUTED`, slider keeps remembered 64%), `No Input` (`INPUT` right `NONE` + line `No input device`).

### Monitor (single external display, 448×455 base)
Hero: Inter Semi Bold 20 title = monitor model (`MSI PRO MP242 E14C`), subtitle mono `HDMI-A-1 / 1920×1080 / 144 HZ`, right 36×36 `accent/primary` button with a 24 px monitor glyph; one display means no picker and no LAYOUT section.
Sections: `BRIGHTNESS` 72% slider, `TEXT SIZE` `12 px` slider (50%), `SCALE` chips `100% / 125% / 150%` (100% selected), `RESOLUTION` chips `1920×1080 / 1600×900 / 1280×720` (first selected), `REFRESH RATE` chips `60 Hz / 120 Hz / 144 Hz` (144 Hz selected).
Variants (Light/Dark): `No Backlight` (`BRIGHTNESS / N/A` muted + `No backlight control on this display`, rest identical), `No Displays` (`Display / NO OUTPUTS / DRM`, disabled outlined hero button with `text/inkFaint` glyph, `STATUS / N/A` + `No displays detected`).
No multi-monitor layout, picker or rotate variant: the target setup is one fixed external monitor on a mini PC. Add them only if a second display arrives.

### AI (usage / credits; 448×572 base)
Current canvas state: `Bar Panels · AI · Light/Dark` (base, 4 plans, 448×572, y 13100) plus Light/Dark variants (subtitles `TOKENS THIS WEEK / 1 PLAN DETECTED` and `/ NO PLANS` on the first two):
- `One Plan` — only the OpenCode GO block, 448×296, y 13932 / 14488.
- `No Plans` — credits only, `PLANS / NONE` + `No coding plans detected`, 448×227.
- `API Key Expired` — Gemini block tagged `API KEY`, window rows replaced by `API KEY EXPIRED` in Mono Medium 10 `signal/red`; `Session Expired` — Claude Code keeps `MAX 5X`, rows replaced by `SESSION EXPIRED`; both 448×546, y 15044 / 15850.
- `Credits Full` — Nous `0 / 3,000`, fill hidden, `0 USED SINCE LAST TOP-UP · 3,000 LEFT`, 448×572, y 16656 / 17488; `At Limit` — Claude Code SESSION 100% / 12m, WEEK 96% / 4d 3h, OpenCode SESSION 100% / 25m in `signal/red` (threshold >= 90%).
- `Out of Credits` — Nous `3,000 / 3,000`, header value and 400 px fill `signal/red`, `3,000 USED SINCE LAST TOP-UP · 0 LEFT`, y 18320 / 19152.
The earlier API-key base, `Subscriptions`, `Low Balance` and `Sign-in Required` variants were removed on the user's direction; build only the variants briefed and wait for the next brief.
Two sections: one fixed, one dynamic. Credit conversion is $1.00 = 100 credits (Nous credits always read as credits plus the dollar value).
Hero: Inter Semi Bold 20 `AI Usage`, subtitle mono `TOKENS THIS WEEK / 4 PLANS DETECTED`, right `1.2M` (mono Medium 20) plus a 24 px sparkles glyph bound to `accent/primary`.
`NOUS PORTAL` (fixed; usage credits, not a plan): $1.00 = 100 credits, so $30 = 3,000 credits. Header value = `consumed / funded` in credits (`580 / 3,000`); full-width 400×6 meter whose fill is the CONSUMED share since the last top-up (`round(400 * consumed / funded)` = 77 px for 580/3,000); caption mono 10 `580 USED SINCE LAST TOP-UP · 2,420 LEFT`. Low balance (remaining <= 10% funded): value and meter fill switch to `signal/red`.
`PLANS` (dynamic): header value `4 DETECTED`; one block per detected provider separated by a 1 px `surface/line` rule; every block head = provider name (Inter Regular 15) + tag (Mono Medium 10: the tier alone, `MAX 5X` / `PRO 200` / `GO` / `FREE`; the `LOGIN · ` prefix was removed on the user's direction).
- API-key plans (style kept for reference, not on canvas): no subscription windows exist, so the block carries two detail rows (label Mono Regular 10 left, value Mono Medium 12 right): `TOKENS 30D` and `SPEND 30D` with `≈` before the amount because spend is estimated from the key's sessions (`≈ $6.40`).
- Login subscriptions (variant): window rows with label (Mono Regular 10, fixed 72 px: `SESSION` / `WEEK` / `MONTH`), 204×6 meter filled by used percent, percent (Mono Medium 12, fixed 38 px right, `signal/red` at >= 90%), reset time (Mono Regular 10 inkMuted, fixed 56 px right). Row widths must total 400 (72 + 204 + 38 + 56 + 3×10).

### Power (mini PC, no battery; 448×353 base)
Target hardware is a desktop mini PC (Beelink SER5 MAX, Ryzen 7 7735U, always on AC), so there is no battery percentage, charge limit or 24 h battery chart. Body copy in English.
Hero: Inter Semi Bold 20 `Power`, subtitle mono `RYZEN 7 7735U / AC`, right `18 W` (IBM Plex Mono Medium 20) plus a 24 px bolt glyph bound to `accent/primary`.
Sections: `POWER PROFILE` right `BALANCED`, chips `POWER-SAVER / BALANCED / PERFORMANCE` (order from `omarchy-powerprofiles-list`: power-saver, balanced, performance; middle selected); `SYSTEM` (no header value) detail rows `PACKAGE POWER 18.4 W`, `CPU TEMPERATURE 52 °C`, `SCALING DRIVER amd-pstate-epp`; `SESSION` four equal outlined action buttons `LOCK / SUSPEND / REBOOT / SHUTDOWN` (stroke `surface/line` 1 px, Mono Medium 11 `text/ink`, no fill).
Variants (Light/Dark): `No Profiles` (`POWER PROFILE / N/A` muted + `No power profiles available`), `No Sensors` (`SYSTEM / N/A` muted + `No CPU power or temperature sensors`).

### Option chips (added for Monitor)
Equal-width row (400 wide, gap 8, height 36, radius 0): unselected = no fill, 1 px `surface/line`, IBM Plex Mono Medium 11 `text/inkMuted`; selected = fill `accent/primary`, no stroke, `onAccent/primary` text. Count is 2–4 per row; keep cells wide enough for the longest value (`2560×1600` at 3 columns fits).

### Meter and meter row (added for AI)
- Meter 400×6 (or 204×6 inside a window row): track `surface/line`, fill `accent/tertiaryInk` sized `round(W × pct)`; alarm state (used `>= 90 %`, or credits remaining `<= 10 %`) rebinds both the fill and the percent text to `signal/red`; a zero state hides the fill (`fill.visible = false`).
- Meter row 400×17, gap 10, vertical centre: label 72 px left (Mono Regular 10 `text/inkMuted`), meter 204×6, percent 38 px right (Mono Medium 12), reset 52–56 px right (Mono Regular 10 `text/inkMuted`). Fixed widths + gaps must total exactly 400; no FILL spacer.
- Section blocks inside one card (plan blocks, details groups) are separated by a 1 px `surface/line` rule; sections in the card keep the 18 px gap with no rule.
### Brightness (448×329)
Hero: `Built-in Display` + `eDP-1 / INTERNAL`; right `72%` + 24 sun icon. `BRIGHTNESS` 72% slider; `DISPLAYS` rows (`Built-in Display` selected + check, `DELL U2720Q` muted); `KEYBOARD` 35% slider.
Variants: `No Backlight` (`KEYBOARD / NONE` + `No backlight keyboard`), `External Keyboard` (`EXTERNAL` + `External keyboard / no backlight`), `Unsupported` (`N/A` + `Keyboard backlight not compatible`). Each swaps only the keyboard slider for a muted line; no empty slider.

### Wi-Fi (448×401 base)
Hero: `ArchNet` + `WLAN0 / CONNECTED`; right 36×36 Wi-Fi button. `NETWORKS`: 40 px rows with left 24 signal icon (full=4, 3, 2 bars), SSID, right check (connected) or 24 lock (secured), open networks carry no trailing icon; selected row `surface/hover`. `DETAILS`: `IP ADDRESS 192.168.1.42`, `GATEWAY 192.168.1.1`, `DNS Automatic`.
Variants (all Light/Dark): `Off` (outlined button with crossed Wi-Fi glyph, `WLAN0 / OFF`, `NETWORKS / OFF`, `Turn on Wi-Fi to see networks`), `Disconnected` (no selected row, no details), `Scanning` (`SCANNING FOR NETWORKS`, `Scanning for networks...`), `No Networks` (`No networks found`), `Connecting` (`Studio-5G / WLAN0 / CONNECTING`, row highlighted, no check/details), `Passphrase` (prompt field + `CANCEL`/`CONNECT`), `Wrong Passphrase` (red border, 8 dots, `Wrong passphrase / try again`, same actions), `Limited Access` (`ACTION REQUIRED` + `Sign in to use the internet` + `OPEN PORTAL`, list + details), `No Adapter` (disabled outlined button, `No Wi-Fi Adapter / MISSING`, `No Wi-Fi adapter found`), `Hidden Network` (connected list plus `Hidden network` row with lock).

### Ethernet (alternative, non-Omarchy; 448×363 base)
Hero: `Ethernet` + `ENP3S0 / CONNECTED`; right 36×36 wired-network icon button. `PROFILES`: `Wired connection 1` selected + check, `USB-C Dock` muted. `DETAILS`: IP ADDRESS, GATEWAY, DNS, SPEED (`1000 Mb/s`), MAC (`9C:6B:00:4A:1F:2E`).
Variants: `Disconnected` (outlined button, `ENP3S0 / NO LINK`, `STATUS / No cable connected`), `No IP` (profiles + details with IP/GATEWAY/DNS `NONE` muted, speed/MAC kept), `Connecting` (`ENP3S0 / CONNECTING` + `STATUS / Requesting IP address...`), `No Adapter` (disabled button, `No Ethernet Adapter / MISSING`, `No wired adapter found`), `USB-C Dock` (`ENP0S20U1 / CONNECTED`, `USB-C Dock` selected second row, details IP `.57` / MAC `3A:7C:92:10:B4:6D`).

### Weather (448×276 base)
Hero: 64 px partly-cloudy icon bound to `accent/primary`, `31°` Inter Bold 48 + `C` Inter Medium 22 `text/inkMuted`, spacer, right block `Location` = 16 px pin glyph + place in Mono Medium 11 ls 1.2 `text/inkMuted` (`PANAMA CITY`). Stats row: three FILL columns `FEELS 35°` / `WIND 14 KM/H` / `HUMID 78%` (label Mono Medium 10 ls 1.6 muted, value Mono Medium 12 ink). `FORECAST` section: header + three FILL day cells (`FRI` sun, `SAT` cloud-sun, `SUN` rain): day Mono Medium 10, 24 px glyph `text/ink`, temps `31°` ink + `/ 24°` muted.
Variants (Light/Dark): `Editing` (hero without location; field 400×48 `surface/base` with stroke accent, pin glyph, typed `pan`; two suggestion rows 40 high, city Inter 14 + region Mono 10 muted, 1 px `surface/line` between), `Fetching` (`FORECAST` + status line `Fetching forecast…`), `Unavailable` (icon `text/inkFaint`, temp `—`, `STATUS / N/A` + `Weather unavailable`, no stats).

### Bluetooth (448×344 base)
Hero: `Bluetooth` Inter Semi Bold 20 + subtitle Mono 10 (`ON / 2 CONNECTED`), right 36×36 button: on = fill `accent/primary` + 24 px glyph `onAccent/primary`; off = outlined 1 px `surface/line` + crossed glyph `text/inkMuted`; disabled = outlined + crossed glyph `text/inkFaint`.
Sections: header (no right value except states) + rows 400×40 padding L/R 12 gap 12, 6 px apart: 24 px device glyph (`headset`, `keyboard`, `speaker`, `phone`) `text/inkMuted`, name Inter 15 ink, spacer, right status Mono Medium 11 (battery `72%` ink, `PAIR` in `accent/primary`, `CONNECTING…` ink). Connected/selected rows use fill `surface/hover`.
Variants (Light/Dark): `Off` (outlined button + `TURNED OFF`, `DEVICES / OFF` + `Turn Bluetooth on to scan`), `Scanning` (`ON / SCANNING`, CONNECTED 1 row, AVAILABLE 2 rows with `PAIR`), `Connecting` (`ON / CONNECTING`, PAIRED row Pixel 8 highlighted with `CONNECTING…`), `No Adapter` (disabled button, `NO ADAPTER`, `DEVICES / NONE` + `No Bluetooth adapter`).

### Network summary (448×310 base)
Hero: `ArchNet` Inter Semi Bold 20 + `WLAN0 / CONNECTED` mono 10 ls 1.2, right 36×36 `accent/primary` button with a 24 px Wi-Fi glyph `onAccent/primary`. `SUMMARY` section (no header value): eight detail rows 400×17, label Mono Regular 10 ls 1.2 `text/inkMuted` left, value Mono Medium 12 `text/ink` right, 6 px apart: `PING 12 ms`, `PACKET LOSS 0%`, `RECEIVING 1.2 MB/S`, `SENDING 84 KB/S`, `DOWNLOADED 3.4 GB`, `UPLOADED 412 MB`, `IP ADDRESS 192.168.1.42`, `GATEWAY 192.168.1.1`.
Variant (Light/Dark): `Offline` — title `Network`, subtitle `WLAN0 / NO CONNECTION`, outlined 1 px `surface/line` button with crossed Wi-Fi glyph `text/inkMuted`, `SUMMARY / N/A` muted and every row `--` in `text/inkMuted`.

## Variant rules

- Missing data section: omit it and let the card hug content (No Apps). Missing capability: keep the section header with a muted value on the right plus one plain-language line (No Input, No Backlight, External, Unsupported, No Adapter).
- Distinct failure messages explain the condition; do not leave an empty input, dead slider or silent row.
- Every variant is a full card (same shell) in both modes, named `Bar Panels · <Panel> · <Variant> · Light|Dark`, with its own label above and row placement by variant index.
- Placeholder user-facing copy stays in English; numbers/SSID/interface values are realistic but static.
