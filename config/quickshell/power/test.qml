import Quickshell
import QtQuick
import "components"
import "."

// Preview the power menu in a floating window (no compositor layer-shell).
//
// The rows only record the intent here instead of executing it: a preview that
// ran the shell's handlers would shut the machine down on a stray click.
ShellRoot {
    id: root

    Appearance { id: appearance }

    property string lastAction: "none"

    FloatingWindow {
        implicitWidth: panel.width + appearance.spacingMedium * 2
        implicitHeight: panel.height + appearance.spacingMedium * 2
        title: "Power panel preview"

        Rectangle {
            anchors.fill: parent
            color: appearance.surface

            PowerPanel {
                id: panel

                anchors.centerIn: parent
                appearance: appearance

                onSuspendRequested: root.lastAction = "suspend"
                onRebootRequested: root.lastAction = "reboot"
                onPowerOffRequested: root.lastAction = "poweroff"
                onDismissRequested: Qt.quit()

                Component.onCompleted: requestFocus()
            }

            Text {
                anchors.bottom: parent.bottom
                anchors.right: parent.right
                anchors.margins: appearance.spacingSmall
                text: "last: " + root.lastAction
                color: appearance.textMuted
                font.family: appearance.uiFont
                font.pixelSize: appearance.fontSizeSmall
            }
        }
    }

    Connections {
        target: Quickshell
        function onLastWindowClosed() { Qt.quit() }
    }
}
