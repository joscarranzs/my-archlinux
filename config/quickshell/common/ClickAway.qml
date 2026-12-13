import Quickshell
import Quickshell.Wayland
import QtQuick

// The click that lands outside a panel. It is a layer surface with nothing
// drawn: the panel keeps its own surface and its own slide, and this one only
// takes the pointer, so anywhere that is not the panel closes it.
//
// It is shared by the surfaces that open over the desktop — the launcher, the
// calendar, and the panels after them — so the behaviour is written once.
//
// One window per output: a PanelWindow maps to exactly one screen, so a single
// one left every other monitor with no surface to catch the click and the panel
// stayed open until Esc. The bar spans outputs the same way.
Item {
    id: away

    // Mapped exactly as long as the panel is: no fade of its own, nothing to
    // desynchronise.
    property bool active: false

    signal dismissed()

    Variants {
        model: Quickshell.screens

        PanelWindow {
            required property var modelData

            screen: modelData
            visible: away.active
            color: "transparent"

            anchors {
                top: true
                left: true
                right: true
                bottom: true
            }
            exclusiveZone: -1

            // One layer under the panels, which sit on Overlay: by level, not by the
            // order the two surfaces happen to be created in.
            WlrLayershell.layer: WlrLayer.Top
            WlrLayershell.namespace: "quickshell:click-away"
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

            MouseArea {
                anchors.fill: parent
                onClicked: away.dismissed()
            }
        }
    }
}
