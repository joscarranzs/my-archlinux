import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The AI panel: what the two providers have left. Opened by the neurology glyph in
// 03 · Top Bar, closed by Escape, by a click outside, or by the same glyph.
//
// The numbers come from scripts/session/tokens.py, which owns every network call
// and its caching; this file only runs it and hands the JSON to the drawing. The
// refresh period is the payload's own ttl, so the panel and the helper cannot
// disagree about how fresh the reading is.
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
    property var data: ({})

    readonly property string helper: Quickshell.env("HOME") + "/.scripts/session/tokens.py"
    readonly property int ttlMs: (data.ttl_seconds === undefined ? 60 : data.ttl_seconds) * 1000

    function show() {
        opened = true
        keys.tries = 0
        focusRetry.running = true
        refresh.running = true
    }

    function close() {
        if (!opened)
            return
        opened = false
    }

    // One read at start so the first open is not a blank panel.
    Component.onCompleted: refresh.running = true

    Process {
        id: refresh
        command: ["python3", shell.helper]

        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    shell.data = JSON.parse(text)
                    tick.interval = shell.ttlMs
                    tick.restart()
                } catch (e) {
                    console.log("ai: unreadable usage: " + e)
                }
            }
        }
    }

    // Re-read while the panel is open, at the helper's own cadence.
    Timer {
        id: tick
        interval: shell.ttlMs
        onTriggered: if (shell.opened) refresh.running = true
    }

    IpcHandler {
        target: "ai"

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

        // A one-line read-back for a script: credit, spent, and the three windows.
        function summary(): string {
            const nous = shell.data.nous || {}
            const go = shell.data.go || {}
            if (nous.balance_usd === undefined)
                return "no data"
            const windows = (go.windows || []).map(w => w.key + " " + w.percent + "%").join(", ")
            return "$" + nous.balance_usd.toFixed(2) + " left · spent " + windows
        }

        // Sizes as the compositor sees them, for when a surface is up but empty.
        function probe(): string {
            return "win " + win.width + "x" + win.height
                + " panel " + panel.width + "x" + panel.height
                + " opacity " + panel.opacity
                + " opened " + shell.opened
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
        readonly property int panelWidth: Appearance.aiWidth
        readonly property int panelHeight: Appearance.aiHeight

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
        WlrLayershell.namespace: "quickshell:ai"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        AiPanel {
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
            height: win.panelHeight
            shown: shell.opened
            usage: shell.data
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
