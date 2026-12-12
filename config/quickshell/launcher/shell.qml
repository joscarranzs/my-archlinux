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
    property var index: []

    readonly property string indexer: Quickshell.env("HOME") + "/.scripts/session/launcher-index.py"

    // Load once at start so the first open (and `ipc call launcher run`) has the
    // list already; opening again re-reads it to catch a fresh install.
    Component.onCompleted: scan.running = true

    function show() {
        opened = true
        scan.running = true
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

        visible: shell.opened || shell.closing
        onVisibleChanged: Qt.callLater(() => {
            if (win.visible && shell.opened)
                shell.entered = true
        })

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
            apps: shell.index
            onLaunchRequested: (app) => shell.launch(app)
            onCloseRequested: shell.close()
        }
    }
}
