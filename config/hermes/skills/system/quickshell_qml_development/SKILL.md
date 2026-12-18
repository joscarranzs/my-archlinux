---
name: quickshell_qml_development
description: Use when building or debugging Quickshell QML panels.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: system
    tags: [Quickshell, QML, Wayland, Hyprland, Panels]
    related_skills: [hyprland_config_engineering, wayland_desktop_optimization]
---

# Quickshell QML Development

Builds and debugs bars, panels and widgets in QML on Quickshell 0.3.2, covering reactive bindings, signal handling, IPC control and the Hyprland service. Docs for the installed series are at `quickshell.org/docs/v0.3.2/`; configs live per name under `~/.config/quickshell/<name>/shell.qml` and run with `qs -c <name>` (or `qs -p <path>`).

## When to Use

- Creating a bar, panel or widget; a property stops updating; a window is invisible or mis-sized.
- Wiring a panel to Hyprland workspaces/windows or toggling it from a keybind via `qs ipc`.
- Debugging QML warnings such as zero-size items or binding loops.

Don't use for: compositor options/binds (`hyprland_config_engineering`); Quickshell C++ plugin work.

## Prerequisites

`qs` on PATH (`qs --version` → 0.3.2), a config directory with `shell.qml`, a running Wayland session for real panels, `qs ipc` for control. Theme colours in the dotfiles come from `scripts/theme/apply.py`-generated `Appearance.qml`; edit the theme JSON and regenerate instead of hardcoding.

## How to Run

Write a small component under the config directory → run `qs -c <name>` in a terminal (or a probe with `timeout`) → read console warnings → drive state with `qs ipc -c <name> call ...` → stop the probe. Patterns in `references/quickshell-patterns.md`; minimal runnable panel in `templates/shell.qml`.

## Quick Reference

```qml
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import QtQuick

ShellRoot {
  Variants {
    model: Quickshell.screens
    PanelWindow {
      property var modelData
      screen: modelData
      anchors { top: true; left: true; right: true }
      implicitHeight: 32
      Text { text: Hyprland.focusedWorkspace ? Hyprland.focusedWorkspace.name : "-" }
    }
  }
  IpcHandler {
    target: "panel"
    property bool open: false
    function toggle(): void { open = !open; }
  }
}
```

```bash
qs -c <name>                         # run named config; qs -p <dir> by path
qs ipc -c <name> show                # list registered targets/functions
qs ipc -c <name> call panel toggle
qs ipc -c <name> prop get panel open
timeout 10 qs -p /path/to/probe; pkill -f 'qs -p /path/to/probe'
```

## Procedure

1. **Scope one component.** A bar or panel is one `PanelWindow` (or `Variants` over `Quickshell.screens` for every output) inside the config's `shell.qml`; shared widgets go in their own QML files imported with `import qs.<path>` or relative paths.
2. **Size from the inside out.** `implicitWidth`/`implicitHeight` flow child→parent; parent width/height flow back via anchors. Use `anchors`, `WrapperItem`/`WrapperRectangle` or layouts rather than `childrenRect`, which creates binding loops. A zero-sized Item is invisible — Quickshell logs a warning.
3. **Keep bindings reactive.** Property expressions re-evaluate when dependencies change. An imperative assignment (`rect.color = "red"` inside a handler) permanently severs that binding; restore with `Qt.binding(() => expr)` if it must stay dynamic. Use `Component.onCompleted` for one-time non-reactive writes.
4. **Handle signals explicitly.** Direct handlers (`onClicked`, `onWidthChanged`) when the object is local; `Connections { target: Singleton; function onSomeSignal(a) { ... } }` for singletons and services; keep parameter types explicit in functions.
5. **Run processes through the Io module.** `Process` (with `command`, `running`) reads scripts; `StdioCollector` captures the whole output, `SplitParser` emits line by line for long-running streams. Poll only what cannot be event-driven.
6. **Integrate with Hyprland.** `import Quickshell.Hyprland`; read `Hyprland.monitors`, `.workspaces`, `.toplevels`, `.focusedWorkspace`, `.focusedMonitor`; act with `Hyprland.dispatch(request)`; map via `Hyprland.monitorFor(screen)`; subscribe with `Connections { target: Hyprland; function onRawEvent(event) {} }`. `Hyprland.usingLua` is true on Hyprland 0.57 — dispatcher syntax differs from hyprlang; check it before dispatching. Call `refreshMonitors/refreshToplevels/refreshWorkspaces` when an action does not emit an event.
7. **Expose control with IpcHandler.** Unique `target`; functions with typed arguments and return types (`string`, `int`, `bool`, `real`, `color`); inspect with `qs ipc show`, call with `qs ipc call`, read properties with `qs ipc prop get`. Bind Hyprland keys to `qs ipc -c <name> call <target> <fn>` instead of spawning another instance.
8. **Debug, then clean up.** Run the config, read stdout for binding loops/zero sizes, toggle and confirm state via IPC; run probe configs with `timeout` and `pkill` so no orphan surface stays mapped; never run two instances of the same config — toggle the running one.

## Pitfalls

- Imperative assignment destroys a QML binding silently; use `Qt.binding` or a property alias.
- `childrenRect` in `implicitWidth`/`implicitHeight` is the classic binding loop; use implicit sizes and anchors/wrappers.
- `Hyprland.usingLua` is false until the service initialises, and true on this 0.57 box; wrong dispatch syntax fails quietly.
- A config with no `shell.qml` root or a duplicate `IpcHandler` target fails at load; targets must be unique per instance.
- Per-widget processes waste memory (FAQ): one Quickshell process for the config, `Loader`/`LazyLoader` for hidden widgets.
- Test configs stay mapped if you forget to stop them: use `timeout` and verify with `pgrep -af qs`.
- Hardcoded colours bypass the generated `Appearance.qml`; change the theme JSON and re-run `apply.py`.

## Verification

The panel loads without binding-loop or zero-size warnings, `qs ipc -c <name> show` lists the handler, `qs ipc ... call` changes visible state, and switching Hyprland workspaces updates the widget with no manual refresh.
