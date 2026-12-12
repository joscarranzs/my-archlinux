import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The volume capsule: raised by the media keys, gone by itself.
//
// It owns the key actions as well as the drawing — `step` and `mute` run the
// sink, so the keybind only has to reach this process through
// scripts/session/volume-keys.sh — and it reads the same PipeWire feed the panel
// does, so the capsule and the panel can never disagree.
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
    property var state: ({})

    readonly property string helper: Quickshell.env("HOME") + "/.scripts/session/volume-state.py"

    function flash() {
        opened = true
        hide.restart()
    }

    function step(dir) {
        const sign = dir === "down" ? "-" : "+"
        move.command = ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@",
                        Appearance.osdStep + "%" + sign]
        move.running = true
        flash()
    }

    function mute() {
        muteProcess.running = true
        flash()
    }

    Component.onCompleted: feed.running = true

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
                    console.log("osd: unreadable state: " + e)
                }
            }
        }

        onExited: retry.start()
    }

    Timer {
        id: retry
        interval: 2000
        onTriggered: feed.running = true
    }

    // The capsule goes by itself; the keybind does not have to close it.
    Timer {
        id: hide
        interval: Appearance.osdHideMs
        onTriggered: shell.opened = false
    }

    Process {
        id: move
        command: []
    }

    Process {
        id: muteProcess
        command: ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]
    }

    IpcHandler {
        target: "osd"

        function up(): void {
            shell.step("up")
        }

        function down(): void {
            shell.step("down")
        }

        function toggleMute(): void {
            shell.mute()
        }

        function flash(): void {
            shell.flash()
        }

        function hide(): void {
            shell.opened = false
        }

        function status(): string {
            return shell.opened ? "open" : "closed"
        }

        function level(): string {
            return (shell.state.level === undefined ? "?" : shell.state.level)
                + (shell.state.muted ? " muted" : "")
        }
    }

    PanelWindow {
        id: win

        visible: shell.opened || shell.closing
        onVisibleChanged: Qt.callLater(() => {
            if (win.visible && shell.opened)
                shell.entered = true
        })

        readonly property int slack: Appearance.panelSlack
        readonly property int osdWidth: Appearance.osdWidth
        readonly property int osdHeight: Appearance.osdHeight

        implicitWidth: osdWidth + 2 * slack
        implicitHeight: osdHeight + 2 * slack
        color: "transparent"

        // Above the bar, centred on the output: out of the way of whatever is
        // being watched, and on the same axis as the panels.
        anchors {
            bottom: true
            left: true
        }
        margins {
            bottom: Appearance.barHeight + Appearance.spaceLg
            left: Math.round((win.screen.width - win.osdWidth) / 2) - win.slack
        }

        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:volume-osd"
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

        // Transient: a click belongs to whatever is under the capsule.
        mask: Region {}

        VolumeOsd {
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
            width: win.osdWidth
            height: win.osdHeight
            state: shell.state
        }
    }
}
