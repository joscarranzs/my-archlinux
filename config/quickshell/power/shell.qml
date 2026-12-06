import Quickshell
import Quickshell.Wayland
import QtQuick
import "components"
import "."

// On-demand power menu (Quickshell).
//
// Launched by scripts/session/power.sh (a click on the power glyph in the bar),
// closed by Esc or a scrim click. The plaque itself runs nothing: it raises the
// intent and this shell turns it into a command, which is also why the harness
// can press every row without ending the session.
ShellRoot {
    id: root

    Appearance { id: appearance }

    // One place that knows what "suspend" means. Sleeping has to be fail-closed:
    // lock-and-suspend.sh locks the session, waits for the lock surface's marker
    // and only then sleeps, aborting if the locker never confirms. A bare
    // `systemctl suspend` here would resume into an unlocked desktop.
    function run(command) {
        Qt.quit();
        Quickshell.execDetached(command);
    }

    PanelWindow {
        id: window

        anchors {
            top: true
            bottom: true
            left: true
            right: true
        }
        color: "transparent"

        // -1 ignores the bar's reserved strip, so the scrim covers the whole
        // screen and the plaque centers on the output, not on the usable area.
        exclusiveZone: -1
        WlrLayershell.namespace: "quickshell:power"
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.OnDemand

        Rectangle {
            anchors.fill: parent
            color: Qt.rgba(0, 0, 0, appearance.scrimOpacity)
            // The scrim rides the plaque's entrance: one driver, so a slow first
            // frame cannot present the backdrop without the plaque in front of it.
            opacity: panel.opacity

            MouseArea {
                anchors.fill: parent
                onClicked: Qt.quit()
            }
        }

        PowerPanel {
            id: panel

            anchors.centerIn: parent
            availableWidth: window.width
            availableHeight: window.height
            appearance: appearance

            onSuspendRequested: root.run([Quickshell.env("HOME") + "/.scripts/session/lock-and-suspend.sh"])
            onRebootRequested: root.run(["systemctl", "reboot"])
            onPowerOffRequested: root.run(["systemctl", "poweroff"])
            onDismissRequested: Qt.quit()

            Component.onCompleted: requestFocus()
        }
    }
}
