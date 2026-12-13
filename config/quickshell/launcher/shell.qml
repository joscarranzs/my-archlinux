import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The launcher window and the only place a process is started.
//
// The panel draws and searches; this file owns the two side effects: reading the
// desktop-entry index (once per open, so a fresh install shows up without a
// restart) and launching the chosen app. It also exposes `qs ipc call launcher
// toggle` so Hyprland's keybind can raise it without owning a second process.
ShellRoot {
    id: shell

    property bool opened: false
    property var index: []
    property int focusTries: 0

    readonly property string indexer: Quickshell.env("HOME") + "/.scripts/session/launcher-index.py"

    // Load once at start so the first open (and `ipc call launcher run`) has the
    // list already; opening again re-reads it to catch a fresh install.
    Component.onCompleted: scan.running = true

    function show() {
        opened = true
        scan.running = true
        focusTries = 0
        focusRetry.running = true
    }

    function close() {
        if (!opened)
            return
        opened = false
    }

    function launch(app) {
        close()
        // argv, never a shell string: the desktop entry's field codes are already
        // resolved by the index, and a literal %U would become a file argument.
        Quickshell.execDetached(app.argv)
        // Frecency is written after the command is handed off: a slow disk must
        // not delay the app, and the counter only matters for the next open.
        record.command = ["python3", shell.indexer, "record", app.id]
        record.running = true
    }

    Process {
        id: scan
        command: ["python3", shell.indexer, "list"]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    shell.index = JSON.parse(text).apps
                } catch (e) {
                    console.log("launcher: unreadable index: " + e)
                }
            }
        }
    }

    Process {
        id: record
        command: []
    }

    IpcHandler {
        target: "launcher"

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

        // Headless entry to the same launch path the panel uses, so a script can
        // exercise every desktop entry without typing into the query field.
        function run(id: string): string {
            const app = shell.index.find(a => a.id === id)
            if (!app) return "unknown"
            shell.launch(app)
            return "launched"
        }
    }

    ClickAway {
        active: shell.opened
        onDismissed: shell.close()
    }

    PanelWindow {
        id: win

        visible: shell.opened

        // One logical pixel of transparent slack around the panel. The surface
        // edge falls on a fractional device pixel at this output's 1.3333 scale,
        // and the compositor clips the outline that touches it: the right border
        // rendered at 40 % coverage and read as missing while the left one was
        // solid. With the border inside the buffer both edges share the same
        // sub-pixel phase and draw identically.
        readonly property int slack: Appearance.panelSlack
        readonly property int panelWidth: Appearance.launcherWidth
        readonly property int panelHeight: Appearance.launcherHeight
        implicitWidth: panelWidth + 2 * slack
        implicitHeight: panelHeight + 2 * slack
        color: "transparent"

        // A floating surface centred on the output: the sheet's 728 × 400 has to
        // sit on the optical centre, so the margins are half the leftover space.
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
        WlrLayershell.namespace: "quickshell:launcher"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        LauncherPanel {
            id: panel
            x: win.slack
            y: win.slack
            width: win.panelWidth
            height: win.panelHeight
            shown: shell.opened
            apps: shell.index
            onLaunchRequested: (app) => shell.launch(app)
            onCloseRequested: shell.close()
        }
    }

    // Same retry as the other keyboard surfaces: the surface is mapped a frame after
    // `opened` flips, and a field that misses its focus makes the launcher deaf until
    // a click lands on it.
    Timer {
        id: focusRetry
        interval: Appearance.panelFocusRetryMs
        repeat: true
        running: false

        onTriggered: {
            panel.focusField()
            if (panel.fieldActive || ++shell.focusTries > Appearance.panelFocusTries)
                running = false
        }
    }
}
