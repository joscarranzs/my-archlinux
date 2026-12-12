import Quickshell
import Quickshell.Wayland
import QtQuick

// Probe: the states this pack cannot be put into on demand.
//
//   quickshell -p config/quickshell/battery/test.qml
//
// Three copies of the panel side by side, driven by fixtures instead of by upower:
// the sheet's own numbers while discharging, a charge in progress, and a machine
// whose helper has not answered yet. The card only draws what it is handed, so this
// is the same code the real panel runs.
ShellRoot {
    id: probe

    readonly property var fixtures: [
        {
            usage: ({
                present: true, percent: 82, state: "discharging", seconds: 15120,
                secondsFull: 0, health: 94, cycles: 214, glyph: "battery_android_5"
            }),
            profile: "balanced", cursor: 0
        },
        {
            usage: ({
                present: true, percent: 46, state: "charging", seconds: 0,
                secondsFull: 2400, health: 65.4, cycles: 0, glyph: "battery_android_bolt"
            }),
            profile: "power-saver", cursor: 1
        },
        {
            usage: ({ present: false, percent: -1, state: "unknown", glyph: "battery_unknown" }),
            profile: "", cursor: 0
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

        implicitWidth: 3 * Appearance.batteryWidth + 2 * 40
        implicitHeight: 400
        color: Appearance.surface
        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:battery-probe"

        Row {
            x: 20
            y: 20
            spacing: 40

            Repeater {
                model: probe.fixtures

                BatteryPanel {
                    required property var modelData
                    width: Appearance.batteryWidth
                    height: implicitHeight
                    usage: modelData.usage
                    profile: modelData.profile
                    cursor: modelData.cursor
                }
            }
        }
    }
}
