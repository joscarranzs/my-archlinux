# Desktop: Hyprland, Quickshell, lock, theme

## Hyprland is configured in Lua, not hyprland.conf

`~/.config/hypr/` contains `hyprland.lua` (entry point) plus `monitors.lua`, `look.lua`,
`animations.lua`, `looknfeel.lua`, `theme.lua` and `hypridle.conf`. There is **no
`hyprland.conf`**: Hyprland 0.57.2 loads the Lua entry point, and that file uses the `hl.*`
API (`hl.config{...}`, `hl.bind(...)`, `hl.dsp.*`).

Because Hyprland does not auto-load `*.lua`, the entry point walks its satellites:

```lua
local function load(name)
    local ok, err = pcall(dofile, home .. "/.config/hypr/" .. name .. ".lua")
    if not ok then print(name .. ".lua failed: " .. tostring(err)) end
end
load("monitors")
```

Rules that follow from this:

1. A new `.lua` file is inert until added to that `load()` sequence, and `monitors` must stay
   first (`hl.env()` only reaches processes spawned after it).
2. A failure inside a satellite prints `<name>.lua failed: …` and keeps reloading the rest —
   so a broken file is visible in `hyprctl reload` output, not fatal.
3. `hl.config{...}` calls accumulate; there is no "one block wins".

Current shape: `mainMod = SUPER`, `kb_layout = us`, `layout = scrolling`,
`column_width = 1.0`, `fullscreen_on_one_column = true`, `wrap_focus = false`,
`wrap_swapcol = false`. One monitor: `eDP-1`, 1920×1080@60, scale 1.3333 (≈1440×810 logical).

## Binds that matter for repairs

| Bind | Action |
|---|---|
| `SUPER + RETURN` | `kitty` |
| `SUPER + CTRL + RETURN` | `kitty herdr` |
| `SUPER + E` | `nautilus --new-window` |
| `SUPER + B` | `chromium` |
| `SUPER + Q` / `SUPER + M` | close window / exit Hyprland |
| `SUPER + V`, `SUPER + F` | toggle float, fullscreen |
| `SUPER + SPACE` | `~/.scripts/session/launcher.sh` |
| `SUPER + C` | `~/.scripts/session/calendar.sh` |
| `SUPER + N` | `~/.scripts/session/wifi.sh` |
| `SUPER + SHIFT + B` | `~/.scripts/session/brightness.sh` |
| `SUPER + T` | `~/.scripts/session/tokens.sh` |
| `SUPER + SHIFT + W` | `~/.scripts/session/webapp.sh` |
| `SUPER + CTRL + L` | `~/.scripts/session/lockscreen.sh` |
| `PRINT`, `F12` | `omasnap` |
| `switch:on:Lid Switch` | `~/.scripts/session/lock-and-suspend.sh` |

Scripts are referenced through `$HOME/.scripts/…`, never a hardcoded repo path, so the repo
can move.

## The shell is Quickshell, one folder per panel

`~/.config/quickshell/<panel>/` — 13 panels: `bar`, `battery`, `brightness`, `calendar`,
`kanban`, `launcher`, `lockscreen`, `monitor`, `tokens`, `volume`, `wallpaper`, `webapp`,
`wifi`. Each folder is a small shell of its own: `shell.qml`, `Appearance.qml`,
`components/`, `services/`, plus `test.qml` for a standalone render.

How it works:

- Panels are launched by session scripts (`~/.scripts/session/<panel>.sh`), which is also
  how binds summon them; the bar runs persistently (`bar.sh`).
- Cross-panel state (volume, battery, workspaces) comes from `services/` singletons in each
  panel folder plus `hypr-event-stream.py`, which streams Hyprland events into the shell.
- Visual tokens come from `theme/*.json` through the generator; a panel must consume tokens,
  not hex literals. Two panels that hardcode the same colour will drift.
- Quickshell failures are **visible in its stderr**, not in a systemd unit unless the launch
  script is wrapped. Launch a panel by hand (`quickshell -p <dir>`) to read the error.

Editing rules: keep one panel's change inside its folder; if two panels need the same value,
it belongs in the theme or in a service singleton, not copied.

## Lock and idle chain

```
hypridle (540 s on battery / 1440 s on AC)
  → loginctl lock-session
    → Quickshell WlSessionLock (config/quickshell/lockscreen)
lid close → Hyprland bind → lock-and-suspend.sh → lock → marker → systemctl suspend
```

- `hypridle.conf` runs commands through `/bin/sh -c` (v0.1.8), so `$HOME` expands at
  runtime; that is why the paths are portable.
- The battery listener is gated by `condition_cmd = $HOME/.scripts/session/on-battery.sh`.
- Auth is PAM; the lock is fail-closed on the suspend path by design. A lock screen that
  cannot authenticate is a lockout — test PAM changes with a second TTY logged in.
- Verify without closing the lid: `loginctl lock-session`, then type the password.

## Theme pipeline

Sources: `~/.dotfiles/theme/{colors,look,typography,animations}.json`.
Generator: `~/.dotfiles/scripts/theme/apply-theme.py` (templates in
`scripts/theme/templates/`), with `contrast-report.py` and `verify-fonts.sh` alongside.

Flow: edit JSON → run the generator → it writes `config/hypr/{look,theme,animations,looknfeel}.lua`
and the Quickshell token files → `hyprctl reload` → restart the bar.

Do not hand-edit the generated Lua or QML tokens: the next generator run erases it.
Contrast is checked mechanically (`scripts/icon-contrast.py`, `contrast-report.py`), so a
colour change is expected to come with a measured value, not an opinion.
