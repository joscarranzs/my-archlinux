---
name: quickshell_qml_architect
description: Use when building Quickshell panels in QML.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Quickshell, QML, PanelWindow, Wayland]
    category: system
    requires_toolsets: [terminal, file]
---

# Quickshell QML architect

Builds declarative panels for Quickshell on Wayland: `PanelWindow` with layer-shell anchors and
exclusivity, bars, OSDs, control centres, with reactive bindings and no blocking work on the
render thread. It does not theme them (`ricer_theme_and_token_sync`) or wire services
(`ipc_and_system_bridging`).

## When to Use

- "hazme un panel/barra/osd en quickshell", "esto no se ancla", "el panel se queda en blanco"
- A new surface (bar, dashboard, notification centre) or a redesign of an existing one.
- A panel updates on a timer instead of reacting to a property.
- Anchoring or exclusivity fights with Hyprland gaps.

## Prerequisites

- `quickshell` (installed). `qmllint`/`qmlformat` are **not** on this box: the syntax check is
  `quickshell -p <panel>/test.qml`, which prints `Configuration Loaded` and any QML error.
- The theme singleton that panels bind to (generated `Appearance.qml`).

## How to Run

```text
/quickshell-qml-architect build a top bar with workspace pills and a volume OSD
```

## Quick Reference

| Need | QML |
|---|---|
| Screen surface | `PanelWindow { anchors { top: true; left: true; right: true } }` |
| Reserve space | `exclusiveZone: height` (or `-1` for overlay) |
| Layer | `WlrLayershell.layer: WlrLayer.Top` / `Overlay` for OSD |
| Click-through | `mask: Region { item: null }` or an empty mask region |
| React to a value | `property var v: Service.value` + binding, never a `Timer` poll |
| Run a command | `Process { command: [...] ; running: true }` from `Quickshell.Io` |
| Watch a file | `FileView { path: ...; watchChanges: true }` |
| Per-monitor | `Variants { model: Quickshell.screens }` → `PanelWindow { screen: modelData }` |

## Procedure

1. **Start from a copy of the closest existing panel**, not from a blank file: the repo's
   singleton imports, icon paths and naming are the convention you must match.
2. **Declare the surface first**: anchors, `exclusiveZone` (bar) or `-1` (overlay), layer,
   margins. Get this right before adding content; everything else is layout.
3. **Bind, do not poll.** A value that comes from a service is a `property` binding; a `Timer`
   with a 500 ms interval to refresh a volume level is the classic mistake.
4. **Keep I/O off the render path**: `Quickshell.Io.Process`, `FileView` and socket clients are
   asynchronous. No synchronous HTTP, no `read()` loops, no shell one-liners in a binding.
5. **Model lists with `Repeater`/`Variants`** and stable keys; rebuilding the model every
   second destroys state and costs frames.
6. **Size explicitly where it matters**: `implicitWidth`/`implicitHeight` from content;
   a bar with no height shows nothing and logs nothing.
7. **Smoke test in isolation**: `quickshell -p <panel>/test.qml` for a layer-shell-less
   preview, then the real launch script (`~/.scripts/session/<panel>.sh`). Errors appear on
   stderr — read them, do not guess.
8. **Respect the hardware budget**: this box is a 2-core iGPU laptop; blur, shadows and 60 fps
   animations multiply. Prefer cheap effects and measure with the panel open.

## Pitfalls

- **Anchors on a plain `Item`** do nothing; they only work inside `PanelWindow`.
- **`exclusiveZone` too large** pushes Hyprland windows away from the screen edge and looks
  like a gap bug in the compositor config.
- **Blocking in `Component.onCompleted`** (sync process, `while` loop) freezes the panel and
  the compositor's event loop.
- **Bindings to a property that the theme regeneration removed**: the panel goes blank with
  no error. Verify with `quickshell -p` after every `apply-theme.py` run.
- **One panel per monitor hand-copied** three times; use `Variants` over `Quickshell.screens`.
- **Icons as text without a Nerd Font loaded** render as boxes; check `fc-list | rg -i nerd`.
- **Editing the live panel while it runs**: it holds the old file; restart the panel service
  to see the change.

## Verification

```text
quickshell -p ~/.config/quickshell/<panel>/test.qml
```

Prints `Configuration Loaded` and exits with no `QML` error lines; the live panel then shows
the new surface after a restart, with the bar reserving exactly its height.
