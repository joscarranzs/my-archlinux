import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The monitor panel: the outputs the compositor reports, and the scale ladder for
// the row under the cursor.
//
// Reads `Quickshell.Hyprland`, which streams the compositor's own state — no
// process, no polling: a scale change comes back as an event and the panel redraws
// itself with the new value.
//
// Writes go through the Lua API, because this Hyprland parses `keyword` arguments as
// Lua (`hyprctl keyword monitor …` answers "unknown request"): a scale is
// `hyprctl eval 'hl.monitor({ output = "eDP-1", scale = 1.25 })'`, and focusing an
// output is `hyprctl dispatch 'hl.dsp.focus({monitor = "eDP-1"})'`. Only the scale is
// sent, so the mode and the position the config chose are left alone.
ShellRoot {
    id: shell

    property bool opened: false
    // The window stays mapped while the exit plays, so closing eases out instead of
    // popping: visible = opened || closing, and the panel offset animates home.
    property bool closing: false

    // `entered` is what the panel animates toward. It flips a frame after the
    // surface maps: an animation that starts while the layer is still unmapped
    // plays out where nobody sees it, and the panel looks like it popped.
    property bool entered: false

    onOpenedChanged: {
        if (opened) {
            closing = false
            // Reopened while the exit was still playing: the surface never left, so
            // no visible change fires and `entered` has to be raised here.
            Qt.callLater(() => {
                if (opened)
                    entered = true
            })
        } else {
            closing = true
            entered = false
            exitTimer.restart()
        }
    }

    // Holds the surface for the length of the exit, then lets it go.
    Timer {
        id: exitTimer
        interval: Appearance.panelExitMs + 20
        onTriggered: shell.closing = false
    }
    property int cursor: 0

    readonly property var monitors: {
        const list = Hyprland.monitors.values || []
        const focused = Hyprland.focusedMonitor ? Hyprland.focusedMonitor.name : ""
        return list.map(m => ({
            "name": m.name,
            "width": m.width,
            "height": m.height,
            "scale": m.scale,
            "focused": m.name === focused
        }))
    }

    readonly property var target: monitors.length > 0
        ? monitors[Math.max(0, Math.min(monitors.length - 1, cursor))] : ({})

    function show() {
        opened = true
        keys.tries = 0
        focusRetry.running = true
        // The cursor starts on the output the user is looking at.
        for (let i = 0; i < monitors.length; i++)
            if (monitors[i].focused) {
                cursor = i
                break
            }
    }

    function close() {
        if (opened)
            opened = false
    }

    function move(delta) {
        if (monitors.length === 0)
            return
        cursor = Math.max(0, Math.min(monitors.length - 1, cursor + delta))
    }

    function focusOutput(name) {
        focus.command = ["hyprctl", "dispatch",
                         "hl.dsp.focus({monitor = \"" + name + "\"})"]
        focus.running = true
    }

    function applyScale(name, scale) {
        if (!name)
            return
        scaleProcess.command = ["hyprctl", "eval",
                                "hl.monitor({ output = \"" + name + "\", scale = " + scale + " })"]
        scaleProcess.running = true
    }

    Process {
        id: focus
        command: []
    }

    Process {
        id: scaleProcess
        command: []

        stderr: StdioCollector {
            id: scaleError
        }

        onExited: (code) => {
            if (code !== 0) {
                console.log("monitor: scale failed: " + scaleError.text)
                return
            }
            // The compositor does not push a scale change into the module's model, so
            // the panel would keep drawing the old rung until something else moved.
            // The module's own refresh re-reads `hyprctl monitors` and the binding
            // follows.
            Hyprland.refreshMonitors()
        }
    }

    IpcHandler {
        target: "monitor"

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

        // "name:WxH:scale:focused" per output.
        function list(): string {
            return shell.monitors.map(m => m.name + ":" + m.width + "x" + m.height
                + ":" + m.scale + ":" + (m.focused ? "focused" : "-")).join(", ")
        }

        function cursorIndex(): int {
            return shell.cursor
        }

        function down(): void {
            shell.move(1)
        }

        function up(): void {
            shell.move(-1)
        }

        function select(name: string): void {
            shell.focusOutput(name)
        }

        // The same path a segment takes, on the row under the cursor.
        function scale(value: real): void {
            shell.applyScale(shell.target.name, value)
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

        visible: shell.opened || shell.closing
        onVisibleChanged: Qt.callLater(() => {
            if (win.visible && shell.opened)
                shell.entered = true
        })

        readonly property int slack: Appearance.panelSlack
        readonly property int panelWidth: Appearance.monitorWidth
        readonly property int panelHeight: panel.implicitHeight

        implicitWidth: panelWidth + 2 * slack
        implicitHeight: panelHeight + 2 * slack
        color: "transparent"

        anchors {
            top: true
            left: true
        }
        margins {
            top: Math.round((win.screen.height - win.panelHeight) / 2) - win.slack
            left: Math.round((win.screen.width - win.panelWidth) / 2) - win.slack
        }

        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:monitor"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        MonitorPanel {
            id: panel
            x: win.slack
            // The panel drops in from above. A layer surface's slide direction is
            // chosen by the compositor from where the surface sits, so the offset is
            // drawn here, where it is the same for every panel.
            y: win.slack + (shell.entered ? 0 : -Appearance.panelEnterOffset)
            opacity: shell.entered ? 1 : 0
            Behavior on y {
                NumberAnimation {
                    duration: shell.opened ? Appearance.panelEnterMs : Appearance.panelExitMs
                    // Named easings, not the token bezier: Qt falls back to linear
                    // when the curve arrives as a bound value, and a linear drop reads
                    // as a slide. This pair is the nearest name to decel and accel.
                    easing.type: shell.opened ? Easing.OutQuint : Easing.InCubic
                }
            }
            Behavior on opacity {
                NumberAnimation {
                    duration: shell.opened ? Appearance.panelEnterMs : Appearance.panelExitMs
                    // Named easings, not the token bezier: Qt falls back to linear
                    // when the curve arrives as a bound value, and a linear drop reads
                    // as a slide. This pair is the nearest name to decel and accel.
                    easing.type: shell.opened ? Easing.OutQuint : Easing.InCubic
                }
            }
            width: win.panelWidth
            height: panel.implicitHeight
            monitors: shell.monitors
            cursor: shell.cursor
            onFocusRequested: (name) => shell.focusOutput(name)
            onScaleRequested: (name, scale) => shell.applyScale(name, scale)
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
                    shell.focusOutput(shell.target.name)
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
