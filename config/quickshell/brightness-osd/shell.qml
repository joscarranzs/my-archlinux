import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The brightness capsule: raised by the brightness keys, gone by itself.
//
// It owns the key action as well as the drawing — `step` writes the level, so the
// keybind only has to reach this process through scripts/session/brightness-keys.sh
// — and it reads the same sysfs feed the panel does, so the capsule and the panel
// can never disagree. The write goes through logind because sysfs is root-owned;
// see the panel's shell for the reasoning.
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

    // A held key repeats faster than logind answers: the next press computes from
    // the level this process last asked for, not from the feed, or three quick
    // presses all read the same sysfs value and move a single step.
    property int pending: -1

    readonly property string helper: Quickshell.env("HOME") + "/.scripts/session/brightness-state.py"

    readonly property int level: pending >= 0 ? pending
        : (state.level === undefined ? 0 : state.level)

    onStateChanged: if (pending >= 0 && Math.abs((state.level === undefined ? -100 : state.level) - pending) <= 1) {
        pending = -1
        hold.stop()
    }

    // The cache is a preview, not a state: if the machine never agrees, it expires.
    Timer {
        id: hold
        interval: Appearance.osdHideMs * 2
        onTriggered: shell.pending = -1
    }

    function flash() {
        opened = true
        hide.restart()
    }

    function step(direction) {
        if (!shell.state.device || !shell.state.max) {
            flash()
            return
        }
        const delta = (direction === "down" ? -1 : 1) * Appearance.brightnessStep
        const next = Math.max(Appearance.brightnessMin, Math.min(100, shell.level + delta))
        pending = next
        hold.restart()
        const raw = Math.round(shell.state.max * next / 100)
        // busctl takes the signature, then one argument per letter: ssu is
        // subsystem, device name, absolute level in the device's own range.
        move.command = ["busctl", "call", "org.freedesktop.login1",
                        "/org/freedesktop/login1/session/auto",
                        "org.freedesktop.login1.Session", "SetBrightness",
                        "ssu", "backlight", shell.state.device, String(raw)]
        move.running = true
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
                    console.log("brightness-osd: unreadable state: " + e)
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

    IpcHandler {
        target: "brightness-osd"

        function up(): void {
            shell.step("up")
        }

        function down(): void {
            shell.step("down")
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
            return String(shell.level)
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

        // Above the bar, centred on the output — the same axis and the same offset
        // as the volume capsule, so the two never sit at different heights.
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
        WlrLayershell.namespace: "quickshell:brightness-osd"
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

        // Transient: a click belongs to whatever is under the capsule.
        mask: Region {}

        BrightnessOsd {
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
            level: shell.level
        }
    }
}
