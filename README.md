# Dotfiles

Personal Arch Linux dotfiles for Hyprland + Quickshell.

> **This branch (`development`) is the live desktop.** `ui/rewrite` was squash-merged
> into `master` through PR #25 and that work merged back here; the branch no longer
> exists. Every surface is rebuilt from the Figma file: wallpaper layer, launcher,
> bar, calendar, volume and its OSD, AI spend, brightness and its OSD, wifi, monitor,
> battery and the session/power panel. Generated files come from `theme/*.json`
> through `scripts/theme/apply.py` — never edited in place.

## Branches

- `development` — the live desktop tree (this branch).
- `master` — release history; squash-merged PRs, one squash commit ahead of
  `development` by design.
- `skills` — orphan branch holding only the Hermes user skills, checked out at
  `~/.local/share/hermes/skills`.

## Structure

- `config/` — application configuration (symlinked to `~/.config/`)
- `scripts/` — helper scripts
- `theme/` — theme tokens (palette, look, motion, scale, typography, icons) and the
  templates `apply.py` renders from
- `wallpapers/` — wallpaper assets
- `etc/` — system configs (copied to `/etc/` by install scripts)
- `hosts/` — host-specific overrides
- `docs/` — notes and guides
  - `wifi-iwd-to-networkmanager.md` — why stopping iwd killed the wifi, and the order
    that hands the radio to NetworkManager without leaving the machine offline
- `packages/` — package lists

## Setup

```bash
git clone git@github.com:joscarranzs/my-archlinux.git ~/.dotfiles
cd ~/.dotfiles
# symlink configs (manual or via stow). Two entries are skipped: config/hermes
# (the agent reads it from ~/.hermes) and config/systemd, because the live
# ~/.config/systemd also holds the CLI-written hermes-gateway.service, so only
# the hand-written drop-in is linked below.
for d in ~/.dotfiles/config/*; do
  case "$(basename "$d")" in hermes|systemd) continue ;; esac
  ln -s "$d" ~/.config/
done
ln -s ~/.dotfiles/config/systemd/user/xdg-desktop-portal.service.d \
  ~/.config/systemd/user/xdg-desktop-portal.service.d
ln -s ~/.dotfiles/scripts ~/.scripts
ln -s ~/.dotfiles/theme ~/.theme
ln -s ~/.dotfiles/wallpapers ~/.wallpapers

# Hermes plugin (reopen) is versioned at config/hermes/plugins/reopen;
# symlink it into ~/.hermes/plugins/ (not copy) so it stays editable in this tree.

# apply theme (the generator is a script, not an executable)
python3 scripts/theme/apply.py --check
python3 scripts/theme/apply.py
```

## Skills

Skills live in `~/.hermes/skills` as a plain directory: the bundled set was dropped
with `hermes skills opt-out --remove`, which also leaves the marker
`~/.hermes/.no-bundled-skills` so neither the installer nor `hermes update` seeds
them again (`hermes skills opt-in` reverses it). The profile starts with the
hand-written skills plus the one bundled skill the CLI protects (`hermes-agent`),
and nothing in `~/.hermes/skills` is **versioned anywhere yet**.

The orphan `skills` branch is **empty** (2026-12-09): one root commit, no tree, the
previous library and its 26 commits dropped. New skills go there under
`config/hermes/skills/<category>/<name>/`. Attach it as a worktree — the symlink,
not a copy, is what keeps edits in the branch:

```bash
git worktree prune && git worktree add ~/.local/share/hermes/skills skills
mkdir -p ~/.local/share/hermes/skills/config/hermes/skills
rm -rf ~/.hermes/skills          # a real dir would make ln -sfn nest inside it
ln -sfn ~/.local/share/hermes/skills/config/hermes/skills ~/.hermes/skills
python3 scripts/skills/validate-user-skills.py \
  --tree ~/.local/share/hermes/skills/config/hermes/skills
```

`rm -rf` first is deliberate: `ln -sfn` onto an existing directory creates the
link *inside* it instead of replacing it. The dropped library is not gone: it
lives in the local tag `skills-archive-2026-12-09` (`git show skills-archive-2026-12-09:config/hermes/skills/...`).

## Session context

`scripts/session/context.py`, exposed as `context` in `~/.local/bin`, stores
verified session state in `~/.hermes/session-state.db` (never committed). The
subcommands are the workflow: `open`, `capture`, `pending`, `close`, `resume`.

Catalog-installed plugins are **not** tracked here: their provenance and update
records live in `~/.hermes/plugins/.install-metadata.json`, which is `{}` on this
install — nothing from the catalog is installed right now. Reinstall one with
`hermes plugins install <name>`. The Hermes hub index cache (`.hub/`, ~52 MB) is
ignored on purpose.

`~/.hermes/config.yaml` is **not** tracked here either, and that is deliberate: the
agent rewrites it on almost every `hermes config set`, so a symlink into this
repository would commit a machine-specific, constantly changing file. What is
versioned is the part a human edits — `config/hermes/skins/` and
`config/hermes/SOUL.md`, the latter symlinked into `~/.hermes/SOUL.md` so an
install cannot overwrite it.
Restoring a machine means reinstalling Hermes and re-applying the few settings
that matter (`hermes config set browser.engine auto`, model and provider), not
copying a 112 KB file full of paths and comments.

The Neovim config is **not** tracked here and is not a submodule: it lives in its
own repository, `joscarranzs/neovim-config`. Clone it separately:

```bash
git clone git@github.com:joscarranzs/neovim-config.git ~/.config/nvim
```

The editor keeps its own colourscheme (`~/.config/nvim/theme.lua`, hand-owned):
the desktop palette is pitched for large surfaces, and its muted accents do not
survive as running text. `apply.py` does not touch that file.

## Theme

Colors, look, motion, scale, type and icons are defined in `theme/`. Edit any JSON and run:

```bash
python3 scripts/theme/apply.py --check   # what drifted
python3 scripts/theme/apply.py           # render
```

## Hyprland

Config entry point: `config/hypr/hyprland.lua`. In the live session, reload and
read the errors:

```bash
hyprctl reload && hyprctl configerrors
```

`hyprland --verify-config -c ~/.config/hypr/hyprland.lua` also parses a file
without a session, but it **runs the config**: the `exec_cmd` lines launch the
bar, the wallpaper renderer and the captive-portal watcher as a side effect. Use
it when the compositor is not up; their locks keep the duplicates out.

## Idle / Lock / Suspend

logind does not act on the lid (`etc/systemd/logind.conf.d/00-suspend.conf`):
`HandleLidSwitch*`, `HandleSuspendKey` and `IdleAction` are `ignore`, because
logind freezing `user.slice` before anything can lock is what made the desktop
flash on every resume. The lid is owned by the Hyprland switch bind instead:

```
lid close -> scripts/session/lock-and-suspend.sh -> lock -> wait for the lock
surface's marker -> systemctl suspend
```

`locked = true` on that bind means a second lid close while locked still
suspends. Manual `systemctl suspend` works but skips the lock; route it through
the script if the session must be locked first.

**The lid is broken and permanently open (2026-12).** The hinge no longer opens
or closes the panel, so `switch:on:Lid Switch` never fires: the flow above is
correct but unreachable, and shutdown is manual. Nothing needs changing for that
— leave the bind in place, it costs nothing and comes back to life on a machine
whose lid works. A mini PC with an external monitor is planned; when it arrives,
this whole section, `lock-and-suspend.sh` and the logind drop-ins lose their
subject and should be revisited as one piece.

Idle is handled by **hypridle** (`config/hypr/hypridle.conf`, user unit
`hypridle.service`), which only locks — it never sleeps the machine:

- Battery: lock after 9 min (`timeout = 540`, conditional on `scripts/session/on-battery.sh`).
- AC power: lock after 24 min (`timeout = 1440`).
- Hibernation is disabled system-wide via `etc/systemd/*` drop-ins.

```bash
sudo pacman -S --needed hypridle
sudo ./scripts/system/install-power-policy.sh
systemctl --user enable --now hypridle.service
```

`install-power-policy.sh` copies the `etc/systemd/*` drop-ins into place. logind
only reads them at start, so **reboot** to apply them. Never
`systemctl restart systemd-logind` on a live graphical session: it terminates the
session and drops you back to the greeter.

## Lockscreen

The Quickshell lockscreen lives in `config/quickshell/lockscreen/` and locks the
session through `ext-session-lock-v1`, authenticating with PAM
(`pam/password.conf`). `hypridle` starts it through `scripts/session/lockscreen.sh`
on idle, and `SUPER + CTRL + L` locks on demand.

Preview it in a floating window without locking the session:

```bash
quickshell -p ~/.config/quickshell/lockscreen/test.qml
```

## App Launcher

The Quickshell app launcher lives in `config/quickshell/launcher/` and opens with `SUPER + SPACE`
(`~/.scripts/session/launcher.sh`). It shows a centered, scrimmed panel with a search field and
a grid of installed applications (Material Symbols Rounded icons, Catppuccin Latte palette).

- Preview in a floating window: `quickshell -p ~/.config/quickshell/launcher/test.qml`
- Launch on demand: `~/.scripts/session/launcher.sh`
- Search filters apps live (name, generic name, keywords, comment).
- `↑↓←→` navigate, `Enter` launches (auto-launches on a single match), `Esc` closes.
- Clicking the scrim also closes the launcher.

Icons use Material Symbols Rounded with `wght 700, GRAD 0, opsz 24, FILL 0`.

## Status bar

A Quickshell bar pinned to the top edge: workspace dots on the left, the date
and clock in the middle, and the system readings on the right.

```bash
quickshell -n -p ~/.config/quickshell/bar/test.qml   # preview over the wallpaper
~/.scripts/session/bar.sh                            # live bar (also starts with the session)
```

Hyprland starts it from `config/hypr/hyprland.lua` as an `exec-once`, right after
the wallpaper. The script waits for the Wayland socket, takes a lock in
`$XDG_RUNTIME_DIR` so a second copy exits instead of stacking a second bar, and
respawns the renderer when it crashes (a clean exit or SIGHUP/SIGINT/SIGTERM is
honoured). To restart it by hand: kill the renderer, or the wrapper and
`~/.scripts/session/bar.sh`.

- `config/quickshell/bar/Bar.qml` — the composition (workspace strip, clock,
  status cluster), reusable by the preview and the live shell.
- `config/quickshell/bar/components/` — `WorkspaceStrip`, `BarClock`,
  `StatusItem`, `StatusCluster`, `BarSeparator`, generated `MaterialIcon`.
- Geometry lives in `theme/look.json` (`bar.height`, `bar.margin`, `bar.padX`,
  `bar.itemGap`, `bar.dotSize`, `bar.dotActiveWidth`, ...) and the type sizes in
  `theme/typography.json` (`sizes.barClock`, `barLabel`, `barValue`); the
  generated `Appearance.qml` is the only place QML reads them from.
- One accent per surface: the active workspace is a gold pill, the clock is
  bone white, everything else is muted ink behind hairlines.
- Wired to live state: workspace strip (Hyprland), clock, volume and backlight
  (`AudioOutput`, `Brightness`), wifi (`NetworkState`), token spend (`TokenUsage`)
  and the pack (`BatteryState`, read from upower). The monitor glyph and
  notifications are still placeholders.

## Wallpaper

`scripts/session/switch-wallpaper.sh` picks the desktop background: it scans
`~/.wallpapers/current` and copies the chosen image over `default-background`,
which is the file `config/quickshell/wallpaper/shell.qml` renders.

```bash
~/.scripts/session/switch-wallpaper.sh          # cycle to the next image
~/.scripts/session/switch-wallpaper.sh FILE     # jump to a specific image
quickshell -p ~/.config/quickshell/wallpaper/test.qml   # preview, no layer-shell
```

`test.qml` renders the same `default-background` painting in a floating window,
so you can check a wallpaper and its gold hairline frame without touching the
live surface.

## Web app panel

`SUPER + SHIFT + W` opens a Quickshell panel that turns a site into a desktop
application: it asks for a name, a URL and an optional icon, then writes a
freedesktop entry that Chromium opens as its own window.

- **Icon**: a Dashboard Icons name (`youtube`), an image URL, or a local path.
  Names and URLs are downloaded to `~/.local/share/icons/webapps/<slug>.<ext>`,
  because a desktop entry cannot point at the network. Catalogue links in any
  format (png/webp/svg) resolve to the PNG copy of the same name, and the
  variant is yours to pick (`github` vs `github-light`). Leave it empty for the
  generic internet icon.
- **Draft**: the form state is written to
  `$XDG_RUNTIME_DIR/quickshell-webapp-draft.json` while you type. Closing the
  panel keeps the draft, and because the runtime directory is tmpfs it never
  survives a logout or reboot. `DISCARD` clears it.
- **Entries**: `~/.local/share/applications/webapp-<slug>.desktop`, with
  `chromium --app=<url> --class=webapp-<slug>` so window rules can target it.
- **Manage**: the `INSTALLED` button in the header switches the same card to
  the list of installed web apps. Each row shows the icon, name and host with
  a delete action; deleting removes the entry and the icon downloaded for it
  (an icon kept outside the webapps icon dir is left alone).

Keyboard: `Tab` moves between fields, `Enter` creates, `Esc` closes (keeping the
draft); in the installed list `Esc` goes back to the form first.

```bash
~/.scripts/session/webapp.sh                            # open the panel
quickshell -p ~/.config/quickshell/webapp/test.qml      # preview, no layer-shell
~/.scripts/session/webapp.py create '{"name":"Notion","url":"notion.so"}'  # same path, from a shell
~/.scripts/session/webapp.py clear                      # drop the session draft
~/.scripts/session/webapp.py list                       # installed web apps, as JSON
~/.scripts/session/webapp.py delete <slug>              # remove one entry and its icon
```

## Calendar panel

`SUPER + C` opens a month grid on a scrim: the visible month, today marked with
the accent and a dot, a selected day, and the neighbouring months' days dimmed so
the grid never shows holes.

- **Month only, for now.** There are no events on this surface; that is a later
  layer, not a placeholder to be faked with sample data.
- **Fixed 6×7 grid**, so stepping to a month that would fit in five rows does not
  resize the panel and move the frame under the pointer.
- **Monday-first** derived from `Date` (`(getDay() + 6) % 7`), never from the
  locale. The visible month is anchored on the 1st, so stepping back from the
  31st cannot skip a month.
- **One accent**: today owns the gold. A selected day is a raised fill plus a
  hairline, and hover is the neutral state layer (`look.opacity.stateLayer`).

Keyboard: `←` `→` change month, `T` returns to today, `Esc` closes. Clicking a
day selects it; the header chevrons do the same as the arrow keys.

```bash
~/.scripts/session/calendar.sh                        # open the panel
quickshell -p ~/.config/quickshell/calendar/test.qml  # preview, no layer-shell
```

## Volume panel

Click the speaker glyph in the bar to open the output level: current percentage,
a draggable slider, the device name and a `MUTED` flag when the output is silent.

- **Reads PipeWire through Quickshell's service**, not `wpctl`: the value is live,
  a level change costs zero processes, and the panel cannot show a number the
  mixer already moved past. `services/AudioOutput.qml` is the single place that
  reads or writes it.
- **The glyph is the mute button.** It already means "sound" to anyone looking at
  it, and a separate MUTE control on a 300 px plaque is one element too many. It
  turns red when muted, and so does the `MUTED` flag in the header — the
  percentage keeps showing the level while silent, which otherwise reads as a
  broken panel.
- **The slider drags, it does not just click,** and the whole strip is the hit
  area: a 6 px track is not a target.
- Hover is the shared state layer — accent at `look.opacity.stateLayer`, the same
  recipe as the launcher tile.

Keyboard: `↑` `↓` step by `look.volume.step`, `M` toggles mute, `Esc` closes.

```bash
~/.scripts/session/volume.sh                        # open the panel (also a toggle)
quickshell -p ~/.config/quickshell/volume/test.qml  # preview, no layer-shell
```

## Brightness panel

`SUPER + SHIFT + B` (`SUPER + B` is the browser) opens the backlight level:
percentage, a draggable slider and the device node the panel is driving.

- **Writes through logind, not sysfs.** `/sys/class/backlight/*/brightness` is
  `root:root 0644`, so a panel cannot write it, and neither `brightnessctl` nor
  `light` is installed here. `services/Brightness.qml` calls
  `SetBrightness` on `/org/freedesktop/login1/session/auto`, which needs no
  polkit prompt from an active local session. `/session/self` does not exist on
  this host.
- **Reads sysfs, never its own request.** `SetBrightness` returns nothing, so the
  plaque shows what the kernel reports; the write is throttled to one `busctl`
  spawn per 60 ms while dragging instead of one per mouse event.
- **The level has a floor** (`look.brightness.minimum`, 5 %): a screen at 0 % is a
  screen the user cannot see to bring it back up. Both the slider and the arrow
  keys stop there.
- **The glyph is decoration, not a button.** A backlight has no mute, so unlike
  the volume plaque it has no hover state and no click handler.
- The slider is `components/LevelSlider.qml`, a deliberate copy of the volume
  control: a relative import across surface directories does not resolve reliably
  in this build.

Keyboard: `↑` `↓` step by `look.brightness.step`, `Esc` closes. The wheel does
nothing on purpose — layer-shell surfaces do not receive it (verified on the
volume panel).

```bash
~/.scripts/session/brightness.sh                        # open the panel (also a toggle)
quickshell -p ~/.config/quickshell/brightness/test.qml  # preview, no layer-shell
```

## Wifi panel

`SUPER + N` (or a click on the wifi glyph in the bar) opens the wireless panel:
the networks in range with their signal and security, and a passphrase field for
a network that is not saved yet. One 312-wide card, four states: the list, the
passphrase, connecting, and the failure.

- **Reads `nmcli`, not `Quickshell.Networking`.** On 0.3.2 that module's
  `WifiDevice.networks` holds only the network that is up (one row, `known: true`)
  and writing `scannerEnabled` changes nothing, so it cannot fill a picker.
  `scripts/session/wifi-state.py` turns `nmcli` into one JSON line, the same
  source `captive-portal.sh` already watches. NetworkManager is the only owner of
  `wlan0` with `wifi.backend=wpa_supplicant` (iwd is retired and `disabled`, see
  `docs/wifi-iwd-to-networkmanager.md`).
- **Connects only on an explicit selection.** A saved network connects straight
  away; a new secured one opens the passphrase field first. There is no
  auto-connect, and **no disconnect or forget action anywhere in the panel** --
  on a machine whose only uplink is wifi, "forget" is one click from a locked door.
- **The connected network is the first row**, inverted, with `check` for "this is
  the one that is up" and a lock or lock_open for its security. Clicking it does
  nothing: there is nothing to connect to.
- **Signal is four drawn bars**, not a Material glyph: the font only publishes
  three wifi steps, so a 42 % and a 64 % link would look identical.
- **The scanner runs only while the panel is open**: a rescan on open and on `R`,
  and a read every 2 s. Nothing touches the radio while it is closed.
- **A failed attempt is judged by the machine, not by `nmcli`.** `--wait` is a
  deadline: an activation can land after nmcli exits non-zero, so the panel reads
  the state again before calling it a failure. When the attempt did create a
  profile (a new SSID always does), that profile is removed on failure -- it
  holds a secret that does not work and would autoconnect forever.

Keyboard: `↑` `↓` select, `↵` connect (or submit the passphrase), `R` rescan,
`Esc` closes (and cancels the passphrase field first).

```bash
~/.scripts/session/wifi.sh                 # open the panel (also a toggle)
qs ipc -c wifi call wifi list              # ssid:signal:security:known:active
qs ipc -c wifi call wifi attempt "SSID" "psk"   # the same path a click takes
```

## Monitor panel

A click on the monitor glyph in the bar opens the outputs (04 · Panels): one row per
display with its resolution, the focused one inverted and checked, and the scale
ladder for the row under the cursor.

- **Reads `Quickshell.Hyprland`**, which streams the compositor's own state, so
  nothing polls: the row's resolution and scale are bindings on the monitor model.
- **The scale is written through the Lua API.** This Hyprland parses `keyword`
  arguments as Lua (`hyprctl keyword monitor …` answers "unknown request"), so a
  rung sends only the output and the scale —
  `hyprctl eval 'hl.monitor({ output = "eDP-1", scale = 1.5 })'` — and the mode and
  position the config chose are left alone. A row click focuses that output with
  `hl.dsp.focus({monitor = …})`.
- **After a write the panel refreshes the model itself.** The compositor does not
  push a scale change into the module, so without `Hyprland.refreshMonitors()` the
  ladder kept drawing the old rung until something else moved.
- **The five rungs are the sheet's, 100 to 200.** This panel runs at 150 %, the
  third rung, so it lights on open. A live scale off the list — 133.3 %, say —
  lights nothing until a rung is chosen; marking the nearest one would be a lie
  about what the output is doing.
- **The header's monitor mark is not a switch** — unlike the wifi and bluetooth
  glyphs — because an output has nothing to search for.

The card is 258 tall with two outputs: the frame draws its hairline one pixel lower
than wifi and bluetooth do (56 against 55), and the family grid wins, so the panels
open at the same height.

Keyboard: `↑` `↓` select, `↵` focus that output, `Esc` closes.

```bash
~/.scripts/session/monitor.sh              # open the panel (also a toggle)
qs ipc -c monitor call monitor list        # name:WxH:scale:focused
qs ipc -c monitor call monitor scale 1.5    # same path a segment takes
```

## Captive portal (networks with a login page)

Open wifi that gates internet behind a student/user login (university, airport,
hotel) now pops the login page automatically, like a phone does.

- **NetworkManager already detects it.** Arch ships
  `/usr/lib/NetworkManager/conf.d/20-connectivity.conf`
  (`uri=http://ping.archlinux.org/nm-check.txt`); when the probe comes back
  hijacked, NM reports connectivity `portal`. No `/etc` change was needed.
- **`scripts/session/captive-portal.sh` watches that state** (`nmcli monitor`,
  line `Connectivity is now 'portal'`), finds where the probe is redirected
  (`curl %{redirect_url}`, fallback `neverssl.com`, then the probe itself for
  transparent interception) and opens it with `xdg-open` (chromium), plus a
  toast. A 60 s cooldown debounces flapping portals, and while the portal holds
  it re-probes every 15 s (bounded) so the state flips to `full` soon after
  login instead of waiting out NM's 300 s interval.
- Autostarts with the session (`hyprland.lua`); the flock makes a second run
  exit, so a manual start never stacks two watchers. The Wayland socket is
  resolved at open time, not at startup, because linger keeps the watcher
  alive across logins.

```bash
~/.scripts/session/captive-portal.sh status  # connectivity + probe + would-open URL
~/.scripts/session/captive-portal.sh open    # force the login page open now
# log: $XDG_RUNTIME_DIR/captive-portal.log
```

Verified with a local fake portal (302 → login page): the browser opened the
redirect target from a systemd user unit with no session env. The live `portal`
transition itself is only provable on the gated network.

## Token panel

`SUPER + T` (or a click on the robot in the bar's status cluster) opens the spend
panel: the prepaid balance, what the wallet has actually spent, and the quota
windows of the coding route.

- **`spent` is `purchased - balance`**, not the portal's `member_spend_usd`
  counter. That field froze at 0.508 404 while the wallet had already lost
  0.752 097, so it under-reports; it is kept as `portal_spent_usd` for diagnosis
  only.
- **`purchased` is derived, not declared.** The first run sets it to
  `round_up(balance + portal_spent)` (19.7563 + 0.5084 -> 20); afterwards it only
  moves when the *balance goes up*, i.e. on a top-up, by that difference.
  Spending never touches it and `spent` never resets.
- **Prepaid vs subscription** is read straight from `balance_usd` and
  `has_subscription`; there is no manual switch to keep in sync.
- `~/.local/state/nous-credits.json` is machine state, not configuration: only
  the helper writes it.
- The feed refreshes on a 60 s TTL. The plaque prints the timestamp of the
  reading (`generated_at`) and prefixes it with `STALE` when the helper could not
  reach the portal, so a cached number never passes for a live one.

Keyboard: `Esc` closes, `R` re-runs the helper instead of waiting for the tick.

```bash
~/.scripts/session/tokens.sh                        # open the panel (also a toggle)
python3 ~/.scripts/session/tokens.py --pretty | head -20
quickshell -p ~/.config/quickshell/tokens/test.qml  # preview, no layer-shell
```

## Battery panel

The battery glyph in the bar opens the pack's plaque (`config/quickshell/battery`,
312 × 348): level, the pack's own track, the three power profiles and three ruled
readouts — time left or time to full, health, cycles.

- **Reads upower over D-Bus, not sysfs.** `/sys/class/power_supply/BAT1` on this
  MSI Modern 14 publishes no `power_now` and no `design_capacity`, so a sysfs
  reader cannot report the drain rate or the health.
  `scripts/session/battery-state.py` streams one JSON line per change
  (`upower --monitor` for the wake-up, `upower -i` for the values) and both the
  panel and the bar read it. A zero `seconds`/`secondsFull` means upower is not
  estimating and the row prints a dash — never a guess.
- **Health is the device's, not the composite's.** `UPower.displayDevice` reports
  0 here while BAT1 reports 65.4 % of design capacity, so the helper reads the
  battery device itself.
- **One glyph table.** `scripts/session/battery_glyphs.py` maps (percent, state,
  present) to a Material name — `battery_android_0` … `_6` by band,
  `battery_android_bolt` charging, `battery_android_full` topped up,
  `battery_alert` under 15 %, `battery_unknown` with no pack — and both `bar-state.py`
  and `battery-state.py` import it, so the bar's 16 px glyph and the plaque's mark
  cannot disagree. The level glyphs are one envelope with the fill changing inside
  it, so they share one optical factor and the icon does not jump when the charge
  crosses a band. `battery_alert` and `battery_unknown` are the font's vertical
  drawings: the one shape that does not match the horizontal family.
- **Cycles falls back to a dash.** This pack answers `charge-cycles: N/A`, so the
  row prints `—` instead of 0. The sheet's 214 is a placeholder.
- **The profile row has two marks, because it answers two questions.** The ink is
  the profile `powerprofilesctl get` reports; the 2 px underline is what `↵` would
  apply. A click or `↵` settles both on one option (`powerprofilesctl set <name>`,
  then the daemon's answer is read back rather than assumed). The row is justified —
  equal gaps, first label flush left at 24, last flush right at 288 — not on the
  sheet's 88 px pitch, which leaves 43 px after `Balanced`, 60 px after `Saver` and
  stops `Performance` 20 px short of the edge everything else in the card closes on.
  The gaps come from the labels as drawn (`TextMetrics`), so the row re-justifies
  when the type ladder changes.
- **312 × 348 is solved, not picked.** 2×24 pad + 16 header + 16 + 1 + 11 + 38
  level + 12 + 26 track + 14 + 16 + 14 + 15 + 19 profile + 38 + 2×36 rows + 26 +
  1 + 23; every step is a token in `theme/scale.json` (`battery`), emitted into
  `Appearance`.

Keyboard: `←→` move the profile selection, `↵` applies it, `Esc` closes.

```bash
~/.scripts/session/battery.sh                        # start it, or toggle it
qs ipc -c battery call battery open                  # open
qs ipc -c battery call battery state                 # the helper's line, as drawn
qs ipc -c battery call battery set power-saver       # the same path a click takes
quickshell -p ~/.config/quickshell/battery/test.qml  # three states from fixtures
upower -i /org/freedesktop/UPower/devices/battery_BAT1   # the raw reading
```

`test.qml` is the probe for the states this pack cannot be put into on demand:
82 % discharging, 46 % charging and no pack at all, rendered from fixtures by the
same card the panel runs.

## Session and power panel

`SUPER + ESC` opens the session menu (`config/quickshell/power`, 320 wide): lock,
log out, suspend, restart and shut down as five rows, each with the fact that says
what it costs on its right rail.

- **The tag states the consequence, not the action.** `SCREEN OFF`, `N WINDOWS`,
  `BAT 82 %`, `KERNEL 7.3`, `N APPS`: repeating the label in 9 px would be ink spent
  on nothing. A field the machine cannot answer leaves the row untagged instead of
  printing a zero.
- **The header carries the boot's age** (`UP 3 D 14 H`), the same boot the last row
  would end, and `SESSION` closes on the 24 pad while the uptime closes on the right
  one.
- **Shut down sits below a rule of its own**, in `signal/red` with its icon and its
  tag in the same red: the four rows above cost a session, this one costs the machine.
- **320 × 364 closed by the stack**: 24 + 16 + 16 + 1 + 18 + 3×44 + 22 + 23 + 1 + 18 +
  22 + 22 + 1 + 11 + 22 + 15. The 44 pitch is the frame's, and the fifth row starts
  19 px under the group rule.
- **One helper, run twice** — at load and on every open. `power-state.py` prints a
  single JSON line (uptime, windows, distinct app classes, battery, kernel) and
  exits: all five change on the scale of hours, so a stream would be a process for
  nothing.
- **Nothing runs until a row is confirmed.** The shell only builds the argv, and the
  mapping is proven by reading it back — `dryRun(name)` exists for that. Log out goes
  through `hl.dsp.exit()`, the form this Lua-configured Hyprland accepts; `systemctl`
  takes the other three, and lock goes through `lock.sh` so the surface that already
  exists is the one that engages.
- **The cursor is painted**, as on the other lists: the row under the keyboard is an
  accent band with `inkOnAccent` text, and the pointer gets an 8 % ink wash.

Keyboard: `↑↓` select, `↵` run, `Esc` closes. The menu opens on Lock — the harmless
row — so a stray `↵` cannot end the session.

```bash
~/.scripts/session/power.sh                        # start it, or toggle it
qs ipc -c power call power state                   # what the helper answered
qs ipc -c power call power dryRun shutdown         # the argv that row would run
qs ipc -c power call power cursorIndex             # the row the keyboard is on
quickshell -p ~/.config/quickshell/power/test.qml  # three states from fixtures
```

## Type, icons and the display scale

`theme/typography.json` holds the ladder every surface sets type with; its
`display` block says how the ladder answers the compositor scale. No standard
shrinks text as density grows — CSS px, `sp = dp × fontScale` and the GNOME and
Windows scale factors all multiply type 1:1 with geometry — so the factor here is
a density choice, geometric between 1:1 and physical parity on this 157 PPI panel
(`s^-0.2`), floored at 9 px.

| scale | factor | text vs 100 % | boxes vs 100 % | effective density |
|---|---|---|---|---|
| 1x | 1 | 100 % | 100 % | 157 DPI |
| 1.25x | 0.956 | 119 % | 125 % | 126 DPI |
| 1.5x | 0.922 | 138 % | 150 % | 105 DPI |
| 1.75x | 0.894 | 156 % | 175 % | 90 DPI |
| 2x | 0.871 | 174 % | 200 % | 78 DPI |

- **One factor for the whole ladder.** Every role — label, caption, body, clock —
  is multiplied by the same number, so their ratios survive the rounding instead
  of drifting apart; that is what keeps a panel from having three sizes a pixel
  apart that read as accidents.
- **Icons follow the same factor.** `apply.py` scales the `glyph` and `icon`
  entries in `scale.json` too: an icon is drawn against type, not against the box
  it sits in, and an icon that keeps its size while its label shrinks starts to
  outweigh it.
- **The scale is written twice and must agree.** `typography.json` (`display.scale`)
  and the active `hl.monitor` rule in `config/hypr/monitors.lua`;
  `apply.py --check` fails when they disagree. The default is **1.5** — 1280×720
  logical on this panel — with type at 0.922 of the ladder.
- `docs/typography.md` is generated with the whole table — the size of every role
  at every rung — so a question about "what does a caption render at 175 %" is
  read, not recomputed.

### Apps outside the tree (the Craft apps)

The Craft apps are Rust/winit and do not read the theme, so each one is told the
scale in the only way its toolkit listens to. Both answers are per app, in the
app's own config or desktop entry, not in `theme/` — they are not this repo's to
render:

- **WordCraft and GridCraft**: `displayServer = "wayland"` and `uiScale = "auto"`
  in `~/.config/{wordcraft,gridcraft}/config.toml`. Under Wayland they take the
  compositor's fractional scale and stay native (crisp); left alone they start on
  XWayland, where the scale is 1 and the UI reads about a third too small.
- **DeckCraft (0.20.0)**: that build is X11-only — no `displayServer` key, and no
  `uiScale` value that changes anything, so it is launched with
  `WINIT_X11_SCALE_FACTOR=1.5` from a desktop-entry override at
  `~/.local/share/applications/ai.storyteller.deckcraft.desktop`.
- The override only reaches the launcher if `launcher-index.py` honours XDG
  precedence: it keeps the **first** entry per desktop id, with
  `XDG_DATA_HOME` ahead of `/usr/share`. It used to iterate the directories in
  reverse and take the package's copy.

## Panel motion

Every panel drops in from above and fades out on close: 14 px, 200 ms in and
160 ms out, both from `layersIn` / `layersOut` in `theme/motion.json`.

- **The offset is drawn in QML, not by the compositor.** A layer surface's slide
  direction is chosen by Hyprland from where the surface sits, so the OSDs
  (anchored to the bottom) slid up while the panels slid down — two directions for
  one gesture. `hyprland.lua` turns the compositor's layer animation off for those
  namespaces (`quickshell-panels-own-motion`) so the two do not fight.
- **The window outlives the close.** Each shell keeps its surface mapped while
  `closing` is set — the exit is an animation, not a pop — and releases it on a
  timer one frame after the animation ends.
- **`entered` flips after the map.** An animation that starts while the layer is
  still unmapped plays out where nobody sees it and the panel looks like it
  popped; the shell raises `entered` from the window's first visible frame, and
  again on a reopen that arrived mid-exit.

### The bar's wifi glyph

`scripts/session/wifi-bar.py` streams one JSON line per change from `nmcli
monitor` — radio, association, route and the active access point's strength —
and the bar maps it to four different failures on purpose:

| glyph | when |
|---|---|
| `wifi_off` | radio off: nothing will connect |
| `signal_wifi_0_bar` | radio on, not associated: no network in reach |
| `signal_wifi_bad` | associated, `connectivity` is `none`: the access point is up, the internet behind it is not |
| `wifi_find` | associated, captive portal |
| `signal_wifi_1_bar` | associated, below `barWifiWeakSignal` (40 %) |
| `wifi` | associated, reachable |

`connectivity: limited` is deliberately *not* a failure: NetworkManager reports
it while its check is still running and it would flash a failure icon on a
working link right after a reconnect.

The mapping takes its inputs as arguments (`qs ipc -c bar call bar glyphFor
true connected none 54`), so a state the machine is not in can be asked about
without breaking the network.

```bash
~/.scripts/session/wifi-bar.py once        # one snapshot
qs ipc -c bar call bar wifiState           # what the bar believes
qs ipc -c bar call bar glyphs              # volume and wifi glyph, live
```
