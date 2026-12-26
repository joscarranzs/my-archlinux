# Omarchy UI/UX reference

Condensed study of the Omarchy desktop for the Arch UI design proposal: the brief is to replicate its minimalist, functional concept (not its colours — the Figma file keeps only the Ocaso palette, Light default).

Primary sources: repo `omacom/omarchy` (renamed from `basecamp/omarchy`), branch `quattro`; `manual/01-welcome-to-omarchy.md`, `manual/08-navigation.md`, `manual/09-the-top-bar.md`, `manual/10-hotkeys.md`, `manual/39-themes.md`, `manual/41-fonts.md`, `manual/46-shell-plugins.md`; `docs/omarchy-shell.md`, `docs/theming.md`, `docs/menu.md`, `docs/notifications.md`; `shell/Commons/Style.qml`, `shell/Commons/Color.qml`, `default/themed/shell.toml.tpl`, `shell/Ui/*.qml`, `config/omarchy/shell.json`.

## Architecture

- One long-lived Quickshell process (`omarchy-shell`) renders the bar, panels, overlays, menus, notifications, OSD, lock screen and background services as plugins.
- Plugin kinds: bar-widget, bar, panel, overlay, menu, service. Bar and everything else are themable together because they share one process and one token model.
- Hyprland owns tiling, windows, active-border gradient and corner rounding; the shell mirrors `decoration:rounding` as `Style.cornerRadius` and halves Hyprland's `general:gaps_out` for shell edge margins.

## Aesthetic and tokens

- Defaults: corner radius 0, no shadows, no blur, flat fills, 1 px hairline borders, single monospace family everywhere (JetBrainsMono Nerd Font; system-wide via fontconfig), text-first density.
- Type ladder at base 12 px: caption 10, body-small 11, body 12, subtitle 13, title 14, heading 16, display 24, display-large 28; icons 11/14/18. User can scale base size; spacing scales with font by default.
- Spacing: xxs 2, xs 3, sm 4, md 6, lg 8, xl 10, xxl 12, xxxl 14, huge 18. Control gap 8; control padding 10×6; input vertical padding 7; control and popup row height 28; panel gap 14; panel padding 18; popup padding 14; dropdown width 240; searchable dropdown 260; number field 120; searchable popup min height 220.
- Bar: horizontal 26 px thick (vertical 28); icon canvas 16, status slot 21, icon font 13; background inherits theme background with alpha.
- Panel section header: caption size, bold, dimmed foreground (darker 1.4), top padding ~15% of size. Panel separator: 1 px rule, foreground at alpha 0.12.

## Interactive state model

- States are alpha overlays on the foreground plus hairline borders, not separate accent colours: normal fill 0.04; hover / keyboard-cursor fill 0.08; selected fill 0.18; pressed fill 0.22; text-selection fill 0.35.
- Border widths: normal 1 px alpha 0.4; hover-cursor 1 px alpha 0.25; focus 1 px alpha 0.25 (mirrors hover-cursor by default); selected border 0 by default (1 px alpha 1.0 if a theme enables it).
- Paint priority for every control: pressed > activeFocus > hasCursor/hover > selected > active > idle.
- Touchpad scroll factor 3.0; animation easing token easeOut [0.23, 1.0, 0.32, 1.0, …], toggle colour animation 120 ms.

## Components in the kit (`shell/Ui`)

- Button: base for every clickable thing; supports text, icon, tooltip, selected/active/hasCursor/focusable/bordered; reserves the largest border width any state paints so layout never shifts; radius = corner radius; keyboard Return/Enter/Space activate.
- ToggleSwitch: track height max(22, round(controlHeight × 0.55)); width = trackHeight × 1.9; knob inset ≥ border + 1; square knob when corners are sharp, pill when rounded; cursor ring drawn outside the track; checked state changes knob position, track fill and border token; busy state blocks clicks without flicker.
- Toggle: labelled row, title subtitle 13 / description caption 10, trailing ToggleSwitch, whole row clickable.
- TextField: 30 px implicit height for dialogs, can compress to 22–26; focus/hover share cursor state; password reveal; selection tint.
- Dropdown / SearchableDropdown: trigger row uses control focus chrome; popup anchored below with popup surface background and border; keyboard Enter/Space opens, Esc closes, j/k or arrows move, Enter selects.
- ButtonGroup: mutually exclusive chips; single tab stop, h/l or arrows inside; selected chip is initial cursor.
- PopupCard: bar-anchored flyout with padding 14, default content 280×200, Hyprland focus-grab click-outside close, margin = Style.gapsOut.
- HeroButton: 34×34 square, grey 12% fill, accent border on hover/focus, heading-size glyph.
- ConfirmDialog: scrim = background at 0.7; selected row fill = foreground 0.08 with accent text; left/right or h/l switches, Enter confirms, Esc cancels.
- Notification Toast card: base width 380 (min 160, max 560), grouped into decks by source, collapsed deck shows front card, hover fans out; pointer pauses deck timers; 5/8 s lifetimes by priority.
- PanelHero, PanelActionButton, PanelSlider, NumberField, MultiSelect, PanelToolTip complete the reusable kit.

## Desktop structure and behaviour

- Top bar sections: left = Omarchy logo (opens menu) + workspaces; center = status indicators, clock (default `dddd HH:mm`, alt `d MMMM 'W'ww yyyy`), world clock, weather, update badge; right = tray, keyboard layout, agents, bluetooth, audio, network, display, power (extra widgets like media/mic appear when configured).
- Every bar widget answers left, right, middle click and often scroll (audio left = panel, right = mute, scroll = volume; display scroll = brightness; network left = panel; etc.) and opens an operating panel, not a readout. Hotkeys exist for every panel (`Super+Ctrl+` planes).
- Dock at bottom with pinned apps; empty workspace shows bar + dock; menu on `Super+Space`, apps grid `Super+Alt+Space`, system menu `Super+Escape`, keymap viewer `Super+K`.
- Keyboard first: every surface has Tab/j/k/arrow/Enter/Esc navigation; hotkeys sit on planes: `Super+key` system, `Super+Shift+key` apps, `Super+Ctrl+key` panels/menus, `Super+Ctrl+Alt+key` quick actions/notices.
- Notifications: one NotificationServer daemon inside shell; cards top-right in decks per source, action buttons, DND indicator in bar, history up to 100 rows/24 h, fullscreen suppresses popups.
- Menus are data-driven (`default/omarchy/omarchy-menu.jsonc`) with user overlays and runtime guards; searchable.

## Theming plumbing

- `colors.toml` carries `primary.background/foreground` and normal/bright ANSI 16 colours; templates in `default/themed/*.tpl` generate terminal, editors, browser and shell files. `shell.toml` sections: bar, hyprland, controls, spacing, font, popups, tooltip, notifications, launcher, menu.
- Foundational roles: foreground, background, accent, urgent, warning (theme yellow), muted. Popup borders default to the Hyprland active-border gradient; tooltip background alpha 0.97; launcher scrim 0.5; dialog scrim 0.7; menu/notification cards use the theme background and gradient border.
- Core palette in `shell/Commons/Color.qml` defaults: foreground #cacccc, background #101315, accent #cacccc, urgent #a55555, warning #c4a35a, muted #707880.

## Login screen (source: `default/splash/ui/*.qml`)

Omarchy's greeter (greetd + Quickshell, no SDDM in its repo) and boot-unlock splash share one layout (`Splash.qml`, `Password.qml`, `Layouts.qml`, `Keyboard.qml`, `Eye.qml`, `Logo.qml`, `greeter.qml`):

- Centered five-band theme wordmark; the password field sits 40 px below it and is centered on screen. Field 286×48, 2 px border in `foreground`, fill = background tinted 5 % black; lock glyph outside the field's left edge, 15 px gap, 80 % of field height; eye toggle inside the field, right margin 16 px, 14 px tall, crossed when password is hidden; locked dots are 7 px circles on a 12 px pitch starting 20 px in; revealed password is 20 px mono.
- Failure turns border, lock, dots and eye to the theme `error` red; typing clears it. Submit replaces the field with a 300×10 progress bar on a 10 % foreground tint, filled in accent.
- Bottom-right margin 32 px shows the active keyboard layout label plus a drawn 14 px keyboard glyph only when more than one layout exists; Shift+Tab or click cycles layouts; Tab toggles password reveal; Esc dismisses.
- No username, avatar, session picker, clock, dock or power controls on the login surface — it is password-only for the one user greetd's config names.

### SDDM proposal decisions (approved after review)

- Page `SDDM`: two 1920×1080 frames side by side, `SDDM · Light` and `SDDM · Dark`, identical structure, every paint bound to Ocaso `Color` variables (Light default, Dark via explicit mode). Flat `surface/base` background, no wallpaper art, no shadows.
- Center stack (stable geometry): official Arch emblem 396×396 at x=762, y=288, fill `accent/primary`; password field 400×64 at x=760, y=728, 2 px `accent/primary` border, radius 0, `surface/raised` fill, 8 dots 9 px on a 16 px pitch from x+28, lock 24×28 outside left with 18 px gap, crossed eye 26×18 inside right with 20 px margin. No overline, no theme wordmark, no power icon: the distro mark is the only brand element.
- Footer: mono `SESSION  /  HYPRLAND` 11 px at 48 px bottom-left; `US` + drawn keyboard icon bottom-right.
- Feedback variants (Light/Dark, same 1920×1080 geometry): `Error` (red border/lock/eye `signal/red`, placeholder `Password`, captions centred `WRONG PASSWORD / TRY AGAIN`), `Caps Lock` (normal field + dots, `CAPS LOCK IS ON` `signal/yellow` below), `Authenticating` (field replaced by 340×8 track `surface/line` with 136 px `accent/tertiary` fill + `AUTHENTICATING` caption).
- Page grid: columns = variant, rows Light then Dark; 2200 px x-pitch, 1500 px y-pitch; page-level mono 22 px labels repeat each frame name above it.

### Lock Screen proposal decisions (approved after review)

- Page `Lock Screen`: two 1920×1080 frames `Lock Screen · Light` / `Lock Screen · Dark`, flat `surface/base`, explicit modes. Same central stack as SDDM (Arch emblem 396 at 762,288; field 400×64 at 760,728) with centred placeholder `Enter password` (Inter Regular 16, `text/inkMuted`) and no lock/eye icons.
- Do not put the password field over a logo or translucent watermark; an oversized faint Arch watermark behind the field was rejected. Background stays plain; if a session wallpaper is shown later it lives behind the same stack.
- Feedback variants (Light/Dark): `Error` (red border, text inside field is italic Inter `Wrong password` in `signal/red`; no icon changes), `Caps Lock` (normal field with placeholder + `CAPS LOCK IS ON` `signal/yellow` below), `Authenticating` (field shows `Checking...` in `text/ink`).

### Launcher page (Figma, page id 256:2)

Source: `shell/plugins/dock/AppGrid.qml` + `manual/08-navigation.md` (apps grid opened from the dock button or Super+Alt+Space). Frames are the PANEL ONLY: 904×696 launcher card, no desktop background and no scrim (removed on the user's direction); page grid x-pitch 984, y-pitch 956, rows = base pair, Light variants, Dark variants; mono 22 px labels 56 px above each frame.

- Geometry: card 904×696, fill `surface/raised`, stroke 2 `accent/primary`, padding 32, gap 24; search field 840×48 (fill `surface/base`, stroke 2 accent, 24 px magnifier, Inter 16, placeholder `Search apps…` in `text/inkMuted`, typed text `text/ink`); grid 840×560 = 7 columns × 4 rows of 120×134 cells, fixed height like Omarchy's visibleRows.
- Cell: 56×56 tile (unselected fill `surface/base` + 1 px `surface/line`, selected fill `accent/primary`), 2-letter monogram IBM Plex Mono Medium 16 (`text/inkMuted` / `onAccent/primary`); label box 112×38 (Inter Regular 13, wraps to 2 lines, no fill when selected: the user rejected a highlight box behind the label; version caption removed on the user's direction (not needed) so selection is the accent tile alone).
- Page has 10 frames: base `Launcher · Light/Dark`; variants `Search` (query `te`, filtered list keeps card height), `No Results` (`No apps match “minecraft”` centred in the 560 area), `Menu` (Terminal selected, popup 208 wide with Open / Remove from Dock / — / Uninstall), `Uninstall` (440 wide dialog `Do you want to uninstall Blender?` with CANCEL / UNINSTALL floating over the card, no scrim).

### OSD page (Figma, page id 267:2)

Source: `shell/plugins/osd/Osd.qml` + `OsdModel.js`. Frames are the overlay card only (no desktop background): hug height (60), padding 16, gap 16, fill `surface/raised`, stroke 2 `accent/primary`, radius 0; page grid x-pitch 340, rows 0 / 220 / 440 (base pair, Light variants, Dark variants), mono 22 labels 56 px above.

- Progress form (Volume, Brightness): 24 px glyph `text/ink`, bar 142×6 (`surface/line` track + `accent/tertiaryInk` fill at the value share), value Mono Medium 14 `text/ink` (`50%`, `72%`).
- Message form (Message, Media): 24 px glyph + message Inter Semi Bold 15 `text/ink`; card hugs the text (`Screenshot saved` 207 wide, `M83 · Midnight City` 219 wide).
- Variants (Light/Dark): `Brightness` (sun, 72%), `Muted` (crossed speaker, track empty, `MUTED`), `Message` (camera glyph), `Media` (note glyph).

### Notifications page (Figma, page id 261:2)

Source: `shell/plugins/notifications/Toast.qml` + `DeedButton.qml` + `manual/12-notices.md`. Frames are the toast card ONLY (no desktop background, no scrim); page grid x-pitch 460, y-pitch 320, rows = base pair, Light variants, Dark variants; mono 22 labels 56 px above each card.

- Card: width 380, hug height, fill `surface/raised`, stroke 2 `accent/primary` (`signal/red` for `Critical`), radius 0; content row padding 16, gap 12, icon tile 40×40 (fill `surface/base`, 1 px `surface/line`, first letter of the app in Mono Medium 16 `text/inkMuted`; critical: tile `signal/red` + `onAccent/primary` letter); text column gap 4: headline row = title Inter Semi Bold 15 `text/ink` (wraps) + age stamp Mono Regular 10 `text/inkMuted` (`2m`, `now`), body Inter Regular 13 `text/inkMuted` (wraps, max 2 lines).
- Action bar (only when the app sends buttons): hairline 1 px `surface/line` then a 36-high row split in equal segments (max 3), vertical 1 px rules between them, labels Mono Medium 11 uppercase `text/ink` centred; a single action spans the full width. Verification codes use the `COPY CODE` deed.
- Progress strip: 3 px full-width track `surface/line` + `accent/tertiaryInk` fill, sits above the action bar (or at the card bottom); in the mock 1 of 3 = 33% (127 px).
- Hover swaps the age stamp for the `✕` close mark in the same right slot. Decks: same-app cards stack; drawn as the front card plus two inset layers behind (8 px / 16 px offsets, 364 / 348 wide, same fill and stroke) showing as two 8 px bottom bands.

## Remaining bar panels (2026-12 study, branch `quattro`, HEAD 9623d41)

Repo now `omacom/omarchy` (old `basecamp/omarchy` redirects and its clone fails on the pack). Clone fresh with `git clone --depth 1 --branch quattro https://github.com/omacom/omarchy.git`; the scratch copy is pruned when idle, so do not assume it exists. Sources: `shell/plugins/panels/{weather,bluetooth,power,monitor,network}/Panel.qml` + `Model.js`, `shell/plugins/osd/Osd.qml`, `default/i18n/en/shell.json`, `default/omarchy/omarchy-menu.jsonc`, `manual/09-the-top-bar.md`, `manual/34-monitors.md`, `manual/36-networking.md`. Panel widths: weather 480, bluetooth/network/power/monitor 380.

### Weather (480, anchored under the widget)
- Hero: condition glyph 64 px, temperature 56 bold + unit `display` 28; right stack: map glyph + location uppercased (click to edit), then 3 stat columns `FEELS` / `WIND` / `HUMID` (caption label, 13 value).
- Location edit: `Search city` field with clear-to-auto and cancel icons, spinner while saving, geocoding suggestion rows (name + `region, country`).
- Separator 12% then a forecast row of 3 future days: condition glyph, `DAY` caption uppercased, hi/lo.
- States seen in code: fetching (`Fetching forecast…`, italic muted), unavailable (`Weather unavailable` as bar right-click notification), forecast omitted when empty. No settings section.

### Bluetooth (380)
- Hero: glyph (dimmed 0.5 when off), `Bluetooth`, caption status bold uppercase (`CONNECTED`/`TURNED OFF`/`No adapter`, otherwise rotating playful phrases while scanning), trailing ToggleSwitch with tooltip; key `b` toggles.
- Sections only when non-empty, separated by 12% rules: `CONNECTED`, `PAIRED`, `AVAILABLE`; list capped at 400 px.
- Row: glyph (connected / idle / group chevron), name, caption status (`45%` battery, `Connecting…`, `Disconnecting…`, `Forgetting…`, `Connected`), right Forget button revealed on hover or cursor. Duplicate names collapse into `Name (2)` groups that expand.
- Empty line: `No Bluetooth adapter` / `Turn Bluetooth on to scan` / `Scanning for devices…`.

### Power (380) — battery panel, not the session menu
- Hero: battery glyph, `Battery`, caption status (`Holding at 80%`, `Fully charged`, rotating charging/discharging phrases, mode label), big percentage `displayLarge` right.
- 8 px progress bar with pulsing fill while charging and a 2 px tick at the charge limit when enforced.
- Stats 2×2: `BATTERY SIZE`, `BATTERY HEALTH`; `TIME LEFT`/`TIME TO FULL` or `CHARGE LIMIT`; `DISCHARGING`/`CHARGING` or `BATTERY STATE` with rate.
- `BATTERY HISTORY`: 24 hourly bars 36 px tall over a 3 px external-power strip, hover per hour (`13:00 – 14:00 used 4%`); totals `SCREEN ON (24h)`, `DEEP SLEEP`, `USED (24h)`, `STANDBY`, plus an S0ix shallow-sleep line.
- `BATTERY SAVER`: charge-limit ToggleSwitch, with an italic `Top up to 100% once` row that slides open when the limit is on; error line in urgent colour.
- `POWER PROFILE`: three equal bordered pills with icons (`Power-saver`, `Balanced`, `Performance`), active = fill.
- Session/power menu is separate (`omarchy-menu.jsonc` → `system.*`): About, Screensaver, Lock, Suspend, Hibernate, Logout, Snapshots, Reboot (Alt → Reboot to BIOS, Ctrl → Reboot into Tiny), Shutdown; `when` guards hide rows, icons + labels, flat text rows.

### Monitor / Display (380)
- Hero: display glyph, title (`Built-in Display` for eDP/LVDS/DSI connectors, else EDID model/make/connector), subtitle specs `1920×1200 · 60 Hz · 161 ppi`; right row of one glyph per display, accent on the shown one, tooltip `Title · NAME`; picker hidden with a single display.
- Sections, each with a 12% rule above and hidden when empty: `BRIGHTNESS` slider + `%` right; `TEXT SIZE` slider with tick stops + `px`; `SCALE` pill grid + current; `RESOLUTION` pill grid + exact mode in header; `REFRESH RATE` pill grid + `Hz`; `LAYOUT` with `Mirror`/`Extend` text links and a proportional arrangement map (arrow keys/drag to move, right-click or `r` for the rotate popup Normal/90/180/270, hint `ctrl+arrows or drag to arrange · r to rotate`).

### Network (380) — covers Wi-Fi, Ethernet and the summary
- Hero: glyph (urgent colour when restricted), title = SSID / `Ethernet (2.5gbit)` / interface / `Disconnected` / `No connection`, caption meta (`CONNECTED` phrase, `LIMITED INTERNET ACCESS`, `NOT CONNECTED`), trailing QR and speed-test icon buttons when applicable plus the ToggleSwitch.
- Captive portal: full-width bordered urgent button `Sign into network`.
- Summary grid, 4 label/value pairs per row, always mounted with `--` placeholders: `PING`, `PACKET LOSS`, `RECEIVING`, `SENDING`, `DOWNLOADED`, `UPLOADED`, `IP ADDRESS`, `GATEWAY` (IP and gateway copy on click).
- `WI-FI BAND` header with an `AUTOMATIC` inline toggle + band pills (2.4/5/6 GHz) that collapse smoothly; `DNS PROVIDER` pills (DHCP, Cloudflare, Quad9, Custom) with tooltips.
- Wi-Fi list capped at 252 px behind a `SCANNING WI-FI…` header: row = signal glyph, SSID, caption status (`Connecting…`, `Connected`, `Disconnecting…`, `Failed`, `Wrong password`), right lock or Forget-on-hover; inline passphrase prompt expands under the row (identity field for enterprise, passphrase with eye, connect/cancel), 180 ms slide; `Hidden` for empty SSID.

### OSD (`shell/plugins/osd`, generic overlay)
- Bottom-centre overlay card, 67 px above the edge, padding 16, gap 16, background 0.97, popups border, cornerRadius; input-transparent layer, auto-hides after 1200 ms.
- Progress form: glyph `displayLarge` in a measured icon column, 142×6 track at 45% alpha with accent fill (140 ms), bold 14 percentage right-aligned.
- Message form (reboot/shutdown/media/status): glyph + bold message, max 190 px (media 325), no bar.

### Decisions taken against these gaps
- Omarchy draws pill chips and rounded bar tracks; the Ocaso cards stay sharp with 2 px accent borders, 448 width, Inter + IBM Plex Mono, and use the option chips / meter row from `bar_panel_patterns.md`.
- `Monitor` was built as a single fixed external display (MSI PRO MP242 E14C): no picker, no LAYOUT section, no rotate variant.
- `Power` was built as the mini-PC card (Beelink SER5 MAX, no battery): POWER PROFILE chips, SYSTEM telemetry rows, SESSION action buttons.
- `AI` was built as a fixed NOUS PORTAL credit section plus a dynamic PLANS list; only the variants the user briefs are kept on canvas.
- Still unbuilt from the brief: Weather, Bluetooth and Network panels centered on the Bar Panels page.

## What to carry into the Figma proposal

- Flat sharp surfaces, one accent, monochrome chrome, hairline 1 px borders, alpha-based states, mono type, dense 28 px controls, panel cards with 14–18 px padding.
- Text-led rows and menus instead of boxed cards; separators at 12% foreground; small-caps-style bold caption labels.
- Desktop composition: 26 px bar with three sections, bar-anchored popups/panels, bottom dock, top-right notification deck, keyboard-first interactions and visible focus state.
- No shadows, gradients (except optional Hyprland border gradient), blur or rounded pills unless the theme's corner radius is non-zero.
- Login/SDDM: one credential field under the official distro mark, tiny corner meta, nothing else; line icons drawn as SVG vectors bound to `accent/primary` / `text/inkMuted`.
