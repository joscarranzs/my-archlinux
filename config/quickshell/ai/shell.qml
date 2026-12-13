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

        visible: shell.opened

        readonly property int slack: Appearance.panelSlack
        readonly property int panelWidth: Appearance.aiWidth
        readonly property int panelHeight: Appearance.aiHeight

        implicitWidth: panelWidth + 2 * slack
        // As tall as the launcher's box: the compositor picks a layer's slide
        // direction from the window, not from the card inside it, so a short
        // window comes up from the bottom while this one drops in from the top.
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

        // Input only over the card: the bands above and below are padding for
        // the slide and would otherwise swallow the click that dismisses.
        mask: Region { item: panel }

        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:ai"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        AiPanel {
            id: panel
            x: win.slack
            y: Math.round((win.implicitHeight - height) / 2)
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
