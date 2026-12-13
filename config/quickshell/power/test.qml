import Quickshell
import Quickshell.Wayland
import QtQuick

// Probe: the panel at every cursor position, and with no data at all.
//
//   quickshell -p config/quickshell/power/test.qml
//
// The card draws what it is handed, so these three are the same code the real
// panel runs: the sheet's own numbers on the first row, the cursor on the
// destructive row, and the state before the helper has answered.
ShellRoot {
    id: probe

    readonly property var fixtures: [
        {
            state: ({ uptime: "UP 3 D 14 H", windows: "12 WINDOWS", apps: "12 APPS",
                      battery: "BAT 82 %", kernel: "KERNEL 6.12" }),
            cursor: 0
        },
        {
            state: ({ uptime: "UP 3 D 14 H", windows: "12 WINDOWS", apps: "12 APPS",
                      battery: "BAT 82 %", kernel: "KERNEL 6.12" }),
            cursor: 4
        },
        {
            state: ({}),
            cursor: 2
        }
    ]

    PanelWindow {
        anchors {
            top: true
            left: true
        }
        margins {
            top: 100
            left: 100
        }

        implicitWidth: 3 * Appearance.powerWidth + 2 * 40
        implicitHeight: 440
        color: Appearance.surface
        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:power-probe"

        Row {
            x: 20
            y: 20
            spacing: 40

            Repeater {
                model: probe.fixtures

                PowerPanel {
                    required property var modelData
                    width: Appearance.powerWidth
                    height: implicitHeight
                    state: modelData.state
                    cursor: modelData.cursor
                }
            }
        }
    }
}
