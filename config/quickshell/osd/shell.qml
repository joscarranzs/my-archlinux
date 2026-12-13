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
    property var state: ({})

    readonly property string helper: Quickshell.env("HOME") + "/.scripts/session/volume-state.py"

    function flash() {
        opened = true
        hide.restart()
    }

    // One detached write per press, not one reused Process: `running = true` on a
    // process that is still running only queues a single trailing run, so a press
    // that lands during the previous `wpctl` was collapsed — and the write is
    // relative, so the skipped step was never made up. Held keys moved less than
    // the presses said. Same reason the todo panel keeps one process per action.
    function step(dir) {
        const sign = dir === "down" ? "-" : "+"
        Quickshell.execDetached(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@",
                                 Appearance.osdStep + "%" + sign])
        flash()
    }

    // The toggle has the same shape as the step: two quick presses must be two
    // toggles, and a reused Process drops the middle one.
    function mute() {
        Quickshell.execDetached(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"])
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

        visible: shell.opened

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
            y: win.slack
            width: win.osdWidth
            height: win.osdHeight
            state: shell.state
        }
    }
}
