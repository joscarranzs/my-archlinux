import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The session and power panel: five actions, and the facts that say what each of
// them costs.
//
// The data is one helper, `scripts/session/power-state.py`, run on open and at load:
// it prints a single JSON line (uptime, window count, distinct app count, battery,
// kernel) and exits, because every one of those changes slowly and a stream would be
// a process for nothing.
//
// Nothing here touches the machine until a row is confirmed: the panel only builds
// the argv, and `dryRun(name)` answers it over IPC so the mapping can be proven
// without rebooting the laptop.
ShellRoot {
    id: shell

    property bool opened: false
    property int cursor: 0
    property var state: ({})

    readonly property var actions: ["lock", "logout", "suspend", "restart", "shutdown"]

    readonly property var commands: ({
        lock: [Quickshell.env("HOME") + "/.scripts/session/lock.sh"],
        // This Hyprland parses a dispatcher argument as Lua, so `dispatch exit` is
        // not the call the keybind sends — the same form hyprland.lua uses.
        logout: ["hyprctl", "dispatch", "hl.dsp.exit()"],
        suspend: ["systemctl", "suspend"],
        restart: ["systemctl", "reboot"],
        shutdown: ["systemctl", "poweroff"]
    })

    function ingest(text) {
        if (!text)
            return
        try {
            state = JSON.parse(text)
        } catch (e) {
            // A helper that dies mid-line must not take the surface with it.
            console.log("power: unreadable state")
        }
    }

    function refresh() {
        if (!snapshot.running)
            snapshot.running = true
    }

    function show() {
        opened = true
        // Lock is the first row and the default: the harmless one.
        cursor = 0
        refresh()
        keys.tries = 0
        focusRetry.running = true
    }

    function close() {
        if (opened)
            opened = false
    }

    function move(delta) {
        cursor = Math.max(0, Math.min(actions.length - 1, cursor + delta))
    }

    function current() {
        return actions[cursor]
    }

    // The argv a row would run. Exposed over IPC on purpose: the actions end the
    // session, so the mapping is proven by reading it back, never by firing it.
    function command(name) {
        return (commands[name] || []).join(" ")
    }

    function run(name) {
        const argv = commands[name]
        if (!argv)
            return
        // Closed first: a layer surface left mapped while the session goes down is
        // what a compositor restart draws over the login screen.
        close()
        Quickshell.execDetached(argv)
    }

    Process {
        id: snapshot
        command: ["python3", Quickshell.env("HOME") + "/.scripts/session/power-state.py"]
        // At load too, not only on open: a probe that reaches the panel before
        // anyone clicks it must not read an empty header.
        running: true
        stdout: StdioCollector {
            id: snapshotOut
            onStreamFinished: shell.ingest(snapshotOut.text)
        }
    }

    IpcHandler {
        target: "power"

        function toggle(): void {
            if (shell.opened) shell.close()
            else shell.show()
        }

        function open(): void {
            shell.show()
        }

        function close(): void {
            shell.close()
        }

        function status(): string {
            return shell.opened ? "open" : "closed"
        }

        function state(): string {
            return JSON.stringify(shell.state)
        }

        function cursorIndex(): int {
            return shell.cursor
        }

        function next(): void {
            shell.move(1)
        }

        function prev(): void {
            shell.move(-1)
        }

        // What the row under the cursor would run, without running it.
        function dryRun(name: string): string {
            return shell.command(name)
        }

        function size(): string {
            return panel.implicitWidth + "x" + panel.implicitHeight
        }
    }

    ClickAway {
        active: shell.opened
        onDismissed: shell.close()
    }

    PanelWindow {
        id: win

        visible: shell.opened

        readonly property int slack: Appearance.panelSlack
        readonly property int panelWidth: Appearance.powerWidth
        readonly property int panelHeight: panel.implicitHeight

        implicitWidth: panelWidth + 2 * slack
        // As tall as the launcher's box: the compositor picks a layer's slide
        // direction from the window, not from the card inside it.
        implicitHeight: Appearance.launcherHeight + 2 * Appearance.panelSlack
        color: "transparent"

        anchors {
            top: true
            left: true
        }
        margins {
            top: Math.round((win.screen.height - win.implicitHeight) / 2)
            left: Math.round((win.screen.width - win.panelWidth) / 2) - win.slack
        }

        // Input only over the card: the bands above and below are padding for the
        // slide and would otherwise swallow the click that dismisses.
        mask: Region { item: panel }

        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:power"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        PowerPanel {
            id: panel
            x: win.slack
            y: Math.round((win.implicitHeight - height) / 2)
            width: win.panelWidth
            height: panel.implicitHeight
            state: shell.state
            cursor: shell.cursor
            onRequested: (action) => shell.run(action)
        }

        Item {
            id: keys
            anchors.fill: parent
            focus: shell.opened
            property int tries: 0

            Keys.onPressed: (event) => {
                if (event.key === Qt.Key_Escape) {
                    shell.close()
                    event.accepted = true
                } else if (event.key === Qt.Key_Down) {
                    shell.move(1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Up) {
                    shell.move(-1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                    shell.run(shell.current())
                    event.accepted = true
                }
            }
        }

        Timer {
            id: focusRetry
            interval: Appearance.panelFocusRetryMs
            repeat: true
            running: false

            onTriggered: {
                keys.forceActiveFocus()
                if (keys.activeFocus || ++keys.tries > Appearance.panelFocusTries)
                    running = false
            }
        }
    }
}
