import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The top bar: one 1440 × 40 strip per output, four ruled sections.
//
// Nothing here opens a panel yet — the icons are the documented eight glyphs and
// the click targets arrive with the panels. What is live: the workspaces, the
// date and clock, the focused window, and the CPU/RAM rings, all fed by one
// helper process that speaks one JSON line per change.
ShellRoot {
    id: shell

    property var state: ({})

    readonly property string helper: Quickshell.env("HOME") + "/.scripts/session/bar-state.py"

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
                    console.log("bar: unreadable state: " + e)
                }
            }
        }

        // The helper exits when the compositor socket goes away; a bar that
        // stays up on a dead feed should try again rather than freeze.
        onExited: retry.start()
    }

    Timer {
        id: retry
        interval: 2000
        onTriggered: feed.running = true
    }

    Component.onCompleted: feed.running = true

    Variants {
        model: Quickshell.screens

        PanelWindow {
            id: win
            required property var modelData

            screen: modelData
            implicitHeight: Appearance.barHeight
            color: "transparent"

            anchors {
                top: true
                left: true
                right: true
            }
            exclusiveZone: implicitHeight

            WlrLayershell.layer: WlrLayer.Top
            WlrLayershell.namespace: "quickshell:bar"

            Bar {
                anchors.fill: parent
                state: shell.state
            }
        }
    }
}
