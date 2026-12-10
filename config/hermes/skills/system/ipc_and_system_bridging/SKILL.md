---
name: ipc_and_system_bridging
description: Use when wiring a panel to system services.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Quickshell, IPC, D-Bus, PipeWire, UPower]
    category: system
    requires_toolsets: [terminal, file]
---

# IPC and system bridging

Connects a Quickshell surface to the system: Hyprland state, media, audio, battery, network,
notifications — through Quickshell's native modules first, and a small process/socket only when
there is no module. It does not design the surface (`quickshell_qml_architect`).

## When to Use

- "conecta la barra con el volumen/batería/spotify", "por qué no se actualiza"
- A panel shows a stale value until it is reopened.
- A new service must reach the UI (MPRIS, UPower, PipeWire, tray, notifications).
- Choosing between a native module and an external helper script.

## Prerequisites

- `quickshell` modules available in the session; `wpctl` (PipeWire), `upower`, `gdbus`,
  `hyprctl`, `busctl` on the box. `playerctl` is **not installed** — do not build on it.

## How to Run

```text
/ipc-and-system-bridging wire the volume OSD to PipeWire without polling
```

## Quick Reference

| Data | Native path (preferred) | Fallback |
|---|---|---|
| Workspaces, active window, monitors | `Quickshell.Hyprland` (`Hyprland.workspaces`, `.focusedMonitor`) | `hyprctl -j monitors` via `Process` |
| Volume / mute | `Quickshell.Services.Pipewire` | `wpctl get-volume @DEFAULT_AUDIO_SINK@` |
| Media player | `Quickshell.Services.Mpris` | `gdbus call --session --dest org.mpris.MediaPlayer2.<app> ...` |
| Battery / AC | `Quickshell.Services.UPower` | `upower -i $(upower -e \| rg BAT)` |
| Notifications | `Quickshell.Services.Notifications` | `dbus-monitor` (last resort) |
| Tray | `Quickshell.Services.SystemTray` | — |
| Arbitrary command | `Quickshell.Io.Process` | socket/`nc` script |
| File watching | `Quickshell.Io.FileView` with `watchChanges` | `inotifywait` via `Process` |

## Procedure

1. **Search for a native module before writing a bridge.** Quickshell already exposes
   Hyprland, Mpris, UPower, Pipewire, Notifications and SystemTray; a shell script polling the
   same data is a defect, not a solution.
2. **Expose the service once, in a singleton**, and let panels bind to it. Two components
   each opening their own connection double the D-Bus traffic and disagree at the edges.
3. **Bind, never poll.** `property var volume: Pipewire.defaultAudioSink?.audio?.volume`
   updates by itself; a `Timer { interval: 500; ... }` re-reading `wpctl` costs a process per
   tick and drifts.
4. **Use `Process` for one-shot commands**, with `command: ["wpctl", "set-volume", ...]` as
   an array (no shell quoting), and `running: true`. For anything repeated, move to a service.
5. **Handle absence explicitly**: a machine without a battery, MPRIS player or sensor must
   degrade to hiding the widget (`visible: model.count > 0`), not to a binding error. This
   box's lid switch never fires, so anything keyed to it must fail safe.
6. **Keep IPC payloads small**: parse with the tool's `-j` JSON output and read fields in
   QML, rather than capturing human-readable text with regexes.
7. **Test outside the UI**: call the fallback by hand (`wpctl get-volume @DEFAULT_AUDIO_SINK@`,
   `gdbus call ...`) until it returns the value you expect, then wire it. Debugging QML and
   D-Bus at the same time is how afternoons disappear.
8. **Check the socket exists** before assuming a broken panel: Hyprland's request socket lives
   in `$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/`.

## Pitfalls

- **Building on `playerctl`** here: it is not installed. Use the Mpris module or `gdbus`.
- **Polling a D-Bus property** instead of subscribing to `PropertiesChanged`; the value is
  correct and the CPU is not.
- **Shell-string commands** in `Process` (`command: "a | b"`) — no shell runs, so the pipe
  silently does nothing. Use an array or `["sh", "-c", "..."]` deliberately.
- **Parsing localized human output** (`upower -i` labels change with locale). Prefer JSON.
- **Assuming a device exists**: no battery, no backlight, no dGPU on this box — guard it.
- **Permissions**: reading brightness via sysfs fails here (`root:root 0644`); go through
  logind's `SetBrightness`.
- **Leaking connections** on component reload: a bridge recreated per panel open accumulates
  subscriptions until the panel stops responding.

## Verification

```text
wpctl get-volume @DEFAULT_AUDIO_SINK@ ; gdbus introspect --session --dest org.freedesktop.UPower --object-path /org/freedesktop/UPower --only-properties | head
```

The fallback commands return live values, and in the panel the bound property changes within a
second of the underlying change (volume key, track change) with no timer involved.
