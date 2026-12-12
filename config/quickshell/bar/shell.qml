import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The bar: one strip per output, four ruled sections, anchored to the bottom of
// the screen. Its separating rule therefore sits at the top of the strip, not the
// bottom, so the line faces the windows instead of the screen edge.
//
// Nothing here opens a panel yet — the glyphs are the documented ones and the
// click targets arrive with the panels. What is live: the workspaces, the date
// and clock, the battery, all fed by one helper that speaks a JSON line per
// change.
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
                bottom: true
                left: true
                right: true
            }
            exclusiveZone: implicitHeight

            WlrLayershell.layer: WlrLayer.Top
            WlrLayershell.namespace: "quickshell:bar"

            Bar {
                anchors.fill: parent
                state: shell.state
                attachedTop: false
            }
        }
    }
}
