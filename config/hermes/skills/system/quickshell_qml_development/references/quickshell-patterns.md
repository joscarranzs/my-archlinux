# Quickshell patterns and debugging

Docs for the installed version: https://quickshell.org/docs/v0.3.2/ (QML Language, Size and Position, FAQ, type reference).

## Config selection

- Named config: `~/.config/quickshell/<name>/shell.qml`, run with `qs -c <name>`.
- Path config: `qs -p <dir-or-file>`.
- A top-level `~/.config/quickshell/shell.qml` would be the `default` config and hide subdirectories; this machine keeps named configs (`bar`, `lock`, `power`, `wifi`, ...) each with its own `shell.qml`.

## Reactive bindings

```qml
Item {
  property int clicks: 0
  Text { text: `clicks: ${clicks}` }        // automatic binding
}

// Restore/attach at runtime
boundText.text = Qt.binding(() => `pressed: ${theButton.pressed}`)

// Remove a binding: assign a plain value
boundText.text = "static now"
```

- Bindings re-evaluate when any property they read changes; function calls inside bindings keep reactivity.
- Imperative assignment inside a handler breaks the binding with no warning.
- `Qt.binding` returns a binding; assign it to the property. `Binding { target.x: expr }` is the declarative form.

## Signals

```qml
Button { id: btn; onClicked: root.doSomething() }

Connections {
  target: SomeSingleton
  function onSomeSignal(arg: string) { console.log(arg); }
}
```

- Property change signals: `on<Property>Changed`.
- Singleton signals need `Connections`; local objects can use direct handlers or `.connect(fn)`.

## Window and sizing basics

```qml
PanelWindow {
  anchors { top: true; left: true; right: true }
  implicitHeight: 32
  color: "transparent"
  Rectangle { anchors.fill: parent; radius: 8; color: "#1d1f1e" }
}
```

- Rounded windows: transparent `PanelWindow` + inner rounded `Rectangle` (FAQ).
- Surface format: an opaque background colour selects an opaque surface; set `surfaceFormat` (opaque=false) if transparency is needed.
- Container pattern: `implicitWidth: child.implicitWidth + margin * 2`, child fills parent; `WrapperItem`, `WrapperRectangle`, `WrapperMouseArea` and `MarginWrapperManager` implement it.
- Never drive implicit size from `childrenRect`: binding loop.
- Layouts: `RowLayout`/`ColumnLayout` over `Row`/`Column` for pixel alignment; default layout spacing is 5 px.
- Per-screen instances: `Variants { model: Quickshell.screens; PanelWindow { property var modelData; screen: modelData } }`.
- Conditional display: `visible` or a `Loader`/`LazyLoader` (unloads to save memory).

## Processes and I/O

```qml
import Quickshell.Io

Process {
  id: proc
  command: ["sh", "-c", "volume-state.sh"]
  running: true
  stdout: StdioCollector { onStreamFinished: root.value = this.text }
}
```

- `StdioCollector` → whole output as one string at finish; `SplitParser` → one datum per line for long-running commands.
- `Process` with `running: true` restarts on reload; avoid a process per widget.

## Hyprland service

```qml
import Quickshell.Hyprland

Text { text: Hyprland.focusedWorkspace ? Hyprland.focusedWorkspace.name : "-" }

Connections {
  target: Hyprland
  function onRawEvent(event) { /* HyprlandEvent */ }
}
```

Members (v0.3.2): `monitors`, `workspaces`, `toplevels` (ObjectModel), `activeToplevel`, `focusedWorkspace`, `focusedMonitor`, `eventSocketPath`, `requestSocketPath`, `usingLua` (true in Hyprland Lua mode; dispatcher syntax changes), `dispatch(request)`, `monitorFor(screen)`, `refreshMonitors()`, `refreshToplevels()`, `refreshWorkspaces()`, signal `rawEvent(event)`.

## IpcHandler

```qml
IpcHandler {
  target: "power"
  function toggle(): void { ... }
  function setLevel(level: int): void { ... }
  signal changed(level: int)
}
```

- Typed parameters/returns are mandatory for registration: `string`, `int`, `bool`, `real`, `color` (and `void` return).
- `qs ipc -c <name> show` lists targets; `qs ipc -c <name> call <target> <fn> [args]`; `qs ipc -c <name> prop get <target> <prop>`.
- IPC signals: `qs ipc wait` (one) / `qs ipc listen` (many).

## Debugging

- Run foreground (`qs -c <name>`), read warnings about zero-size items and binding loops.
- Probe configs: `timeout 10 qs -p <dir>` then `pgrep -af qs` / `pkill -f 'qs -p <dir>'`.
- One process for all widgets; check memory with `ps -o pid,rss,comm -C quickshell`.
- Quickshell logs go to stdout of the instance; under systemd user services use `journalctl --user -u <unit> -f`.
- Known Qt bug: transparent Rectangle with `border` set makes the area invisible (QTBUG-137166); add `border.width: 0` workaround.
