import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The bar: one strip per output, four ruled sections, anchored to the bottom of
// the screen. Its separating rule therefore sits at the top of the strip, not the
// bottom, so the line faces the windows instead of the screen edge.
//
// Two feeds, one per source: the compositor and the battery through bar-state.py,
// the audio level through volume-state.py. The speaker glyph is the level's
// variant, so the bar reads it rather than owning a second poller.
ShellRoot {
    id: shell

    property var state: ({})
    property var audio: ({})

    readonly property string helper: Quickshell.env("HOME") + "/.scripts/session/bar-state.py"
    readonly property string audioHelper: Quickshell.env("HOME") + "/.scripts/session/volume-state.py"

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

    // The audio feed: one JSON line per change from PipeWire.
    Process {
        id: audioFeed
        command: ["python3", shell.audioHelper]

        stdout: SplitParser {
            onRead: (line) => {
                if (!line || line[0] !== "{")
                    return
                try {
                    shell.audio = JSON.parse(line)
                } catch (e) {
                    console.log("bar: unreadable audio: " + e)
                }
            }
        }

        onExited: audioRetry.start()
    }

    Timer {
        id: audioRetry
        interval: 2000
        onTriggered: audioFeed.running = true
    }

    Component.onCompleted: {
        feed.running = true
        audioFeed.running = true
    }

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
                audio: shell.audio
                attachedTop: false
            }
        }
    }
}
