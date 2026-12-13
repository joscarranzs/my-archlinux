import Quickshell
import Quickshell.Wayland
import QtQuick

// Preview harness: the lock content in a plain layer surface, so the layout can
// be screenshotted without locking the session. Not part of the session.
ShellRoot {
    PanelWindow {
        anchors.top: true
        anchors.left: true
        implicitWidth: 1440
        implicitHeight: 810
        color: "#000000"
        exclusiveZone: -1

        // No keyboard focus: a preview that steals the keyboard is a preview that
        // freezes the desktop it is running on.
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

        Lock {
            anchors.fill: parent
        }
    }
}
