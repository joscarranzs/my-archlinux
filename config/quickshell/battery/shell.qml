import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The battery panel: the pack's level and readouts, and the power profile it runs.
//
// Two sources, both of them other people's daemons: `upower` through
// scripts/session/battery-state.py (one JSON line per change — this MSI's BAT1
// publishes no power_now and no design_capacity, so sysfs cannot report the drain
// rate or the health) and `powerprofilesctl`, which answers the running profile in
// one word and takes the profile as its argument.
//
// The glyph the header draws comes out of the same helper, and the bar reads its own
// glyph from the same table (battery_glyphs.py), so the two surfaces cannot disagree
// about what the pack is doing.
ShellRoot {
    id: shell

    property bool opened: false
    property int cursor: 0
    property var usage: ({})
    property string profile: ""

    readonly property var profiles: ["balanced", "power-saver", "performance"]

    function ingest(line) {
        try {
            usage = JSON.parse(line)
        } catch (e) {
            // A helper that dies mid-line must not take the surface with it.
        }
    }

    function syncCursor() {
        const at = profiles.indexOf(profile)
        if (at >= 0 && !opened)
            cursor = at
    }

    function show() {
        opened = true
        syncCursor()
        profileRead.running = true
        keys.tries = 0
        focusRetry.running = true
    }

    function close() {
        if (opened)
            opened = false
    }

    function move(delta) {
        cursor = Math.max(0, Math.min(profiles.length - 1, cursor + delta))
    }

    function apply(name) {
        if (!name)
            return
        // The cursor follows what was applied, so a click or `↵` settles the two
        // marks on one option instead of leaving the underline on the old profile.
        const at = profiles.indexOf(name)
        if (at >= 0)
            cursor = at
        profileSet.command = ["powerprofilesctl", "set", name]
        profileSet.running = true
    }

    Process {
        id: feed
        command: ["python3", Quickshell.env("HOME") + "/.scripts/session/battery-state.py"]
        // Started at load, not on open: a panel that answers nothing until someone
        // clicks it looks like a broken data source to anything that reaches it first.
        running: true
        stdout: SplitParser {
            onRead: (line) => shell.ingest(line)
        }
    }

    Process {
        id: profileRead
        command: ["powerprofilesctl", "get"]
        // At load, not on open: a probe that reaches the panel before anyone clicks
        // it must not read an empty profile name.
        running: true
        stdout: StdioCollector {
            id: profileOut
            onStreamFinished: {
                const name = profileOut.text.trim()
                if (name) {
                    shell.profile = name
                    shell.syncCursor()
                }
            }
        }
    }

    Process {
        id: profileSet
        command: []

        stderr: StdioCollector {
            id: profileError
        }

        onExited: (code) => {
            if (code !== 0) {
                console.log("battery: profile failed: " + profileError.text)
                return
            }
            // The daemon's answer is the truth, not the name that was sent: read it
            // back instead of assuming the profile took.
            profileRead.running = true
        }
    }

    IpcHandler {
        target: "battery"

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

        // The helper's own line, so a probe can read every field the panel drew.
        function state(): string {
            return JSON.stringify(shell.usage)
        }

        function profileName(): string {
            return shell.profile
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

        // The same path a click takes.
        function set(name: string): void {
            shell.apply(name)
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
        readonly property int panelWidth: Appearance.batteryWidth
        readonly property int panelHeight: panel.implicitHeight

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
        WlrLayershell.namespace: "quickshell:battery"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        BatteryPanel {
            id: panel
            x: win.slack
            y: Math.round((win.implicitHeight - height) / 2)
            width: win.panelWidth
            height: panel.implicitHeight
            usage: shell.usage
            profile: shell.profile
            profiles: shell.profiles
            cursor: shell.cursor
            onProfileRequested: (name) => shell.apply(name)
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
                } else if (event.key === Qt.Key_Right) {
                    shell.move(1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Left) {
                    shell.move(-1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                    shell.apply(shell.profiles[shell.cursor])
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
