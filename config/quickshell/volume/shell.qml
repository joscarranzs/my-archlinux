import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The volume panel: opened by the speaker glyph in 03 · Top Bar, closed by Escape,
// by a click outside, or by the same glyph.
//
// The panel draws and reports intent; this file owns the two side effects — the
// level and the default output — so nothing in the drawing spawns a process.
ShellRoot {
    id: shell

    property bool opened: false
    property var state: ({})

    // The drag sends a level per frame; the machine gets one per sendMs, always
    // the latest. Coalescing here keeps a drag from spawning forty processes.
    property int pendingLevel: -1

    readonly property string helper: Quickshell.env("HOME") + "/.scripts/session/volume-state.py"

    function show() {
        opened = true
        keys.tries = 0
        focusRetry.running = true
        feed.running = true
    }

    function close() {
        if (!opened)
            return
        opened = false
    }

    function requestVolume(percent) {
        pendingLevel = percent
        send.restart()
    }

    function setSink(name) {
        sink.command = ["pactl", "set-default-sink", name]
        sink.running = true
    }

    Component.onCompleted: feed.running = true

    // ── the machine ─────────────────────────────────────────────────────────
    Process {
        id: feed
        command: ["python3", shell.helper]

        stdout: SplitParser {
            onRead: (line) => {
                if (!line || line[0] !== "{")
                    return
                try {
                    shell.state = JSON.parse(line)
                } catch (e) {
                    console.log("volume: unreadable state: " + e)
                }
            }
        }

        // The helper exits with the audio server; a panel on a dead feed should
        // come back rather than freeze on the last level it saw.
        onExited: retry.start()
    }

    Timer {
        id: retry
        interval: 2000
        onTriggered: feed.running = true
    }

    Timer {
        id: send
        interval: Appearance.volumeSendMs
        onTriggered: {
            if (shell.pendingLevel < 0)
                return
            volume.command = ["pactl", "set-sink-volume",
                              shell.state.sink || "@DEFAULT_SINK@",
                              shell.pendingLevel + "%"]
            volume.running = true
            shell.pendingLevel = -1
        }
    }

    Process {
        id: volume
        command: []
    }

    Process {
        id: sink
        command: []
    }

    // ── the IPC the bar and a test share ────────────────────────────────────
    IpcHandler {
        target: "volume"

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


        // Read-back for a script: "65" or "65 muted".
        function level(): string {
            return (shell.state.level === undefined ? "?" : shell.state.level)
                + (shell.state.muted ? " muted" : "")
        }

        function sinks(): string {
            return (shell.state.sinks || []).map(s => s.label + (s.active ? "*" : "")).join(", ")
        }

        // The same path the slider uses, so a test does not need a pointer.
        function set(percent: int): void {
            shell.requestVolume(Math.max(0, Math.min(100, percent)))
        }

        // The same path a row click takes, so the output list can be exercised
        // without a pointer.
        function choose(name: string): void {
            shell.setSink(name)
        }

        function mute(): void {
            muteProcess.running = true
        }
    }

    Process {
        id: muteProcess
        command: ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]
    }

    // ── the click outside ───────────────────────────────────────────────────
    ClickAway {
        active: shell.opened
        onDismissed: shell.close()
    }

    // ── the panel ───────────────────────────────────────────────────────────
    PanelWindow {
        id: win

        visible: shell.opened

        readonly property int slack: Appearance.panelSlack
        readonly property int panelWidth: Appearance.volumeWidth
        readonly property int panelHeight: panel.implicitHeight

        implicitWidth: panelWidth + 2 * slack
        implicitHeight: Appearance.launcherHeight + 2 * Appearance.panelSlack
        color: "transparent"

        // Centred like the launcher and the calendar: one axis for every panel.
        anchors {
            top: true
            left: true
        }
        margins {
            top: Math.round((win.screen.height - win.implicitHeight) / 2)
            left: Math.round((win.screen.width - win.panelWidth) / 2) - win.slack
        }

        // The window is as tall as the launcher's so the compositor slides it the
        // same way, and the input region hugs the card: without the mask the bands
        // above and below would swallow the clicks meant to dismiss the panel.
        mask: Region { item: panel }

        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:volume"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        VolumePanel {
            id: panel
            x: win.slack
            y: Math.round((win.implicitHeight - height) / 2)
            width: win.panelWidth
            height: panel.implicitHeight
            shown: shell.opened
            state: shell.state
            onVolumeRequested: (percent) => shell.requestVolume(percent)
            onSinkRequested: (name) => shell.setSink(name)
        }

        Item {
            id: keys
            anchors.fill: parent
            focus: shell.opened
            property int tries: 0

            Keys.onPressed: (event) => {
                const current = panel.shownLevel
                if (event.key === Qt.Key_Escape) {
                    shell.close()
                    event.accepted = true
                } else if (event.key === Qt.Key_Up) {
                    shell.requestVolume(Math.min(100, current + 5))
                    event.accepted = true
                } else if (event.key === Qt.Key_Down) {
                    shell.requestVolume(Math.max(0, current - 5))
                    event.accepted = true
                } else if (event.key === Qt.Key_M) {
                    muteProcess.running = true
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
