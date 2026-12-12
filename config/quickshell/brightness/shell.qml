import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The brightness panel: opened by the brightness glyph in 03 · Top Bar, closed by
// Escape, by a click outside, or by the same glyph.
//
// The panel draws and reports intent; this file owns the side effect — the
// level — so nothing in the drawing spawns a process. Writes go through logind
// (`SetBrightness` on the session object): sysfs is root-owned here and
// brightnessctl/light are not installed, so logind is the only path that does not
// need a password.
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

    // The display a click selected; "" follows the compositor's focused output.
    property string selected: ""

    // The drag sends a level per frame; the machine gets one per sendMs, always
    // the latest. Coalescing here keeps a drag from spawning forty processes.
    property int pendingLevel: -1

    readonly property string helper: Quickshell.env("HOME") + "/.scripts/session/brightness-state.py"

    readonly property var displays: state.displays || []

    readonly property var target: {
        const list = shell.displays
        if (shell.selected) {
            for (let i = 0; i < list.length; i++)
                if (list[i].name === shell.selected)
                    return list[i]
        }
        for (let i = 0; i < list.length; i++)
            if (list[i].active)
                return list[i]
        return list.length > 0 ? list[0] : ({})
    }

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

    function requestLevel(percent) {
        // The floor is a token, not an opinion: writing 0 turns this panel's
        // output black and there is no brightness keybind yet to undo it.
        pendingLevel = Math.max(Appearance.brightnessMin, Math.min(100, Math.round(percent)))
        send.restart()
    }

    function choose(name) {
        selected = name
    }

    function step(direction) {
        requestLevel((target.level === undefined ? 0 : target.level) + direction * Appearance.brightnessStep)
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
                    console.log("brightness: unreadable state: " + e)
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

    Timer {
        id: send
        interval: Appearance.brightnessSendMs
        onTriggered: {
            if (shell.pendingLevel < 0)
                return
            const device = shell.target
            const percent = shell.pendingLevel
            shell.pendingLevel = -1
            if (!device || !device.name || !device.max)
                return
            const raw = Math.round(device.max * percent / 100)
            // busctl takes the signature, then one argument per letter: ssu is
            // subsystem, device name, absolute level in the device's own range.
            brightness.command = ["busctl", "call", "org.freedesktop.login1",
                                  "/org/freedesktop/login1/session/auto",
                                  "org.freedesktop.login1.Session", "SetBrightness",
                                  "ssu", "backlight", device.name, String(raw)]
            brightness.running = true
        }
    }

    Process {
        id: brightness
        command: []
    }

    // ── the IPC the bar and a test share ────────────────────────────────────
    IpcHandler {
        target: "brightness"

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

        // Read-back for a script: "60" (the level of the driven display).
        function level(): string {
            return shell.target.level === undefined ? "?" : String(shell.target.level)
        }

        function displays(): string {
            return (shell.displays || []).map(d => d.label + (d.name === shell.target.name ? "*" : "")).join(", ")
        }

        // The same path the slider uses, so a test does not need a pointer.
        function set(percent: int): void {
            shell.requestLevel(percent)
        }

        // The same path a row click takes.
        function choose(name: string): void {
            shell.choose(name)
        }

        function up(): void {
            shell.step(1)
        }

        function down(): void {
            shell.step(-1)
        }
    }

    // ── the click outside ───────────────────────────────────────────────────
    ClickAway {
        active: shell.opened
        onDismissed: shell.close()
    }

    // ── the panel ───────────────────────────────────────────────────────────
    PanelWindow {
        id: win

        visible: shell.opened || shell.closing
        onVisibleChanged: Qt.callLater(() => {
            if (win.visible && shell.opened)
                shell.entered = true
        })

        readonly property int slack: Appearance.panelSlack
        readonly property int panelWidth: Appearance.brightnessWidth
        readonly property int panelHeight: panel.implicitHeight

        implicitWidth: panelWidth + 2 * slack
        implicitHeight: panelHeight + 2 * slack
        color: "transparent"

        // Centred like the launcher and the other panels: one axis for every
        // panel.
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
        WlrLayershell.namespace: "quickshell:brightness"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        BrightnessPanel {
            id: panel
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
            height: panel.implicitHeight
            shown: shell.opened
            state: shell.state
            selected: shell.selected
            onLevelRequested: (percent) => shell.requestLevel(percent)
            onDisplayRequested: (name) => shell.choose(name)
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
                } else if (event.key === Qt.Key_Up || event.key === Qt.Key_Right) {
                    shell.step(1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Down || event.key === Qt.Key_Left) {
                    shell.step(-1)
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
