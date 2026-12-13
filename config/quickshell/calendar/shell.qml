import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The calendar window: a floating overlay above the bar, centred on the output,
// opened by the clock in 03 · Top Bar and closed by Escape or by the same click.
//
// It is its own Quickshell config, like the launcher, so the bar holds a process
// it must not own and `qs ipc -c calendar call calendar toggle` is the one entry
// the click and the keybind share.
ShellRoot {
    id: shell

    property bool opened: false

    function show() {
        opened = true
        keys.tries = 0
        focusRetry.running = true
    }

    function close() {
        if (!opened)
            return
        opened = false
    }

    IpcHandler {
        target: "calendar"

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

        // What the panel is showing, so a screenshot pass can drive it without
        // clicking: "December 2026".
        function month(): string {
            return panel.monthNames[panel.month.getMonth()] + " " + panel.month.getFullYear()
        }

        // The same entries the chevrons and the arrow keys use, so a script can
        // walk to a six-row month and measure the panel without a pointer.
        function next(): void {
            panel.shift(1)
        }

        function previous(): void {
            panel.shift(-1)
        }

        function today(): void {
            panel.reset()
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

        visible: shell.opened

        // One logical pixel of slack: at this output's 1.3333 scale the surface
        // edge falls inside a device pixel and the compositor clips a 1 px outline
        // that sits on it. Inside the buffer, both edges share the phase.
        readonly property int slack: Appearance.panelSlack
        readonly property int panelWidth: Appearance.calendarWidth
        // The height follows the grid: a six-row month is 38 px taller than the
        // frame, and the centre has to be taken from the panel it actually is.
        readonly property int panelHeight: panel.implicitHeight

        implicitWidth: panelWidth + 2 * slack
        // As tall as the launcher's box: the compositor picks a layer's slide
        // direction from the window, not from the card inside it, so a short
        // window comes up from the bottom while this one drops in from the top.
        implicitHeight: Appearance.launcherHeight + 2 * Appearance.panelSlack
        color: "transparent"

        // Floating, centred on the output — the same placement the launcher uses,
        // so every panel in this desktop lands on the same axis.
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
        WlrLayershell.namespace: "quickshell:calendar"
        // Only while it is open: a hidden overlay that keeps the keyboard would
        // swallow the session's keys.
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        CalendarPanel {
            id: panel
            x: win.slack
            y: Math.round((win.implicitHeight - height) / 2)
            width: win.panelWidth
            height: panel.implicitHeight
            shown: shell.opened
        }

        // A layer surface is mapped after Component.onCompleted, so the first
        // forceActiveFocus can report false; retry until the key layer takes it.
        // The id is `keys`: an id named `focus` next to the `focus` property is a
        // name the next reader has to resolve twice.
        Item {
            id: keys
            anchors.fill: parent
            focus: shell.opened
            property int tries: 0

            Keys.onPressed: (event) => {
                if (event.key === Qt.Key_Escape) {
                    shell.close()
                    event.accepted = true
                } else if (event.key === Qt.Key_Left) {
                    panel.shift(-1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Right) {
                    panel.shift(1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Home || event.key === Qt.Key_T) {
                    panel.reset()
                    event.accepted = true
                }
            }
        }

        Timer {
            id: focusRetry
            // Derived from the theme's own timing, not a stopwatch of its own.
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

    // The panel's "today" has to survive midnight: the window can stay hidden for
    // days, so the date is re-read once an hour (60 × 60 × 1000 ms, unit
    // arithmetic rather than a stopwatch literal).
    Timer {
        interval: 60 * 60 * 1000
        repeat: true
        running: true
        triggeredOnStart: true
        onTriggered: panel.today = new Date()
    }
}
