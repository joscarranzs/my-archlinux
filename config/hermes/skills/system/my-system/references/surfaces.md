# Surfaces and session chain

## Quickshell (`~/.dotfiles/config/quickshell/`)

One QML app per surface, each with a `test.qml` for a floating preview and a wrapper in
`~/.scripts/session/<surface>.sh` to toggle it live.

`bar` · `battery` · `brightness` · `calendar` · `kanban` · `launcher` · `lockscreen` · `monitor`
· `power` · `tokens` · `volume` · `wallpaper` · `webapp` · `wifi`

Shared rules: geometry and type sizes come from `theme/look.json` and `theme/typography.json`
through the generated `Appearance.qml` — never hardcode a pixel; every panel is a card on a scrim
with one gold accent; layer-shell surfaces do not receive wheel events (verified on the volume
panel), so scrolling is never an input.

Things that will bite:

- Duplicated service files are deliberate. `bar/services/BatteryState.qml` and
  `battery/services/BatteryState.qml` are copies: Quickshell does not register a symlinked
  component in a directory's synthetic qmldir. Change one, copy it to the other.
- `BatteryState` is a plain component, not a singleton: inside `pragma Singleton` the UPower
  service is created before the D-Bus side exists and every field stays 0.
- Toggle scripts take a lock in `$XDG_RUNTIME_DIR`; `bar.sh` also respawns the renderer on crash and
  exits cleanly on a clean exit or SIGHUP/INT/TERM. To restart the bar by hand, kill the renderer
  and re-run `~/.scripts/session/bar.sh`.

## Session start (order)

`hyprland.lua` `exec_cmd`s, in order: wallpaper renderer → bar → captive-portal watcher. Each
waits for the Wayland socket and takes a lock, so a manual run never stacks a second copy. XWayland
runs with `force_zero_scaling` and `GDK_SCALE=1`, because the GTK file chooser otherwise scales
twice.

Monitor: `eDP-1` 1920x1080@60, scale **1.333 explicit**. Leaving the scale implicit makes the
desktop fall back to 1.0 on next login. `~157 DPI` is why 1.333 and not 1.5.

## Boot and power

SDDM on Wayland → Hyprland → Quickshell. `hypridle.service` (user unit) locks on idle: battery
540 s, AC 1440 s, gated by `scripts/session/on-battery.sh`. Hibernation is disabled by drop-ins
installed with `scripts/system/install-power-policy.sh`; logind only reads them at boot.

Lockscreen authenticates with PAM (`pam/password.conf`) over `ext-session-lock-v1`. `locked = true`
on the lid bind means a second lid close while locked still suspends — irrelevant while the lid is
broken.

## Wifi and captive portal

NetworkManager owns `wlan0` with `wpa_supplicant`; `Quickshell.Networking` reads it reactively.
Scanning runs only while the panel is open. No auto-connect, and deliberately **no disconnect or
forget** action — wifi is the only uplink.

`scripts/session/captive-portal.sh` watches `nmcli monitor` for `Connectivity is now 'portal'`,
resolves the redirect, opens it with `xdg-open`, toasts, and re-probes every 15 s while gated.
`status` / `open` subcommands; log at `$XDG_RUNTIME_DIR/captive-portal.log`.

## Wallpaper and web apps

`switch-wallpaper.sh` cycles `~/.wallpapers/current` into `default-background`, which
`quickshell/wallpaper/shell.qml` renders with a gold hairline frame. Web apps are freedesktop
entries `webapp-<slug>.desktop` launched as `chromium --app=<url> --class=webapp-<slug>`; icons are
downloaded into `~/.local/share/icons/webapps/` because a desktop entry cannot point at the network.
