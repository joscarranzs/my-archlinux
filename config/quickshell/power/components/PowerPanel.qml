import QtQuick
import QtQuick.Layouts
import ".."

// The power menu: three ends -- suspend, restart, shut down -- and nothing else.
//
// Hibernation is not a missing fourth row: the desktop has no swap configured, so
// a hibernate entry would be a button that either does nothing or silently
// suspends. Lid-close suspend is not here either: the lid switch is dead on this
// machine and the bind that used to own that flow is gone.
//
// Holds no window policy (no scrim, no layer-shell) so the real overlay and the
// preview draw the same pixels, and it executes nothing itself: every row raises
// a signal and the shell decides what that means. That is what lets the harness
// press every row without shutting the machine down.
Rectangle {
    id: panel

    // The one list of ends. Order is least to most destructive: the pointer meets
    // suspend first and shut down last, which is where a habitual "just press
    // Enter" lands on the recoverable option.
    readonly property var actions: [
        { id: "suspend", glyph: "bedtime", label: "Suspend", destructive: false },
        { id: "restart", glyph: "restart_alt", label: "Restart", destructive: false },
        { id: "poweroff", glyph: "power_settings_new", label: "Shut down", destructive: true }
    ]

    property Appearance appearance: Appearance {}
    property int selected: 0

    signal suspendRequested()
    signal rebootRequested()
    signal powerOffRequested()
    signal dismissRequested()

    // Room the plaque has: the layer surface's own size, injected by the shell.
    // 0 means unmeasured -- a preview or a harness -- and the token sizes stand.
    property real availableWidth: 0
    property real availableHeight: 0
    readonly property real viewportMargin: appearance.spacingXl
    readonly property real frameWidth: availableWidth > 0
        ? Math.max(appearance.contentPad * 4, availableWidth - viewportMargin * 2)
        : appearance.powerWidth
    readonly property real frameHeight: availableHeight > 0
        ? Math.max(appearance.contentPad * 4, availableHeight - viewportMargin * 2)
        : layout.implicitHeight + appearance.contentPad * 2

    // Same footer bleed as every other plaque: the band hangs below the layout by
    // the padding minus the frame, so its rule can reach the plaque's inner edge.
    readonly property real footerBleed: appearance.contentPad - appearance.borderWidth

    width: Math.min(appearance.powerWidth, frameWidth)
    height: Math.min(layout.implicitHeight + appearance.contentPad * 2, frameHeight)
    clip: true
    color: appearance.surfaceContainer
    radius: appearance.shapeExtraLarge
    border.color: appearance.gilt
    border.width: appearance.borderWidth

    function requestFocus() {
        keyCatcher.forceActiveFocus();
    }

    function move(delta) {
        const count = panel.actions.length;
        panel.selected = (panel.selected + delta + count) % count;
    }

    // The key map lives here, not in the Keys handler, so it can be asserted
    // without synthesising events: the harness calls the same function the
    // keyboard does. Returns whether the key was consumed.
    function handleKey(key) {
        if (key === Qt.Key_Escape) {
            panel.dismissRequested();
        } else if (key === Qt.Key_Down || key === Qt.Key_Tab) {
            panel.move(1);
        } else if (key === Qt.Key_Up || key === Qt.Key_Backtab) {
            panel.move(-1);
        } else if (key === Qt.Key_Return || key === Qt.Key_Enter) {
            panel.trigger(panel.selected);
        } else {
            return false;
        }
        return true;
    }

    function trigger(index) {
        const action = panel.actions[index];
        if (action === undefined)
            return;
        if (action.id === "suspend")
            panel.suspendRequested();
        else if (action.id === "restart")
            panel.rebootRequested();
        else if (action.id === "poweroff")
            panel.powerOffRequested();
    }

    // Entrance: the plaque fades in and lifts its last few pixels rather than
    // popping. The lift rides a transform, not `y`: the plaque is anchored
    // (centerIn) by its shell, and a translate moves the paint without fighting
    // the anchor.
    opacity: 0
    Behavior on opacity {
        NumberAnimation {
            duration: appearance.motionEntranceDuration
            easing: appearance.motionEntranceEasing
        }
    }
    property real entranceLift: appearance.motionEntranceOffset
    Behavior on entranceLift {
        NumberAnimation {
            duration: appearance.motionEntranceDuration
            easing: appearance.motionEntranceEasing
        }
    }
    transform: Translate {
        y: panel.entranceLift
    }
    Component.onCompleted: {
        entranceLift = 0;
        opacity = 1;
    }

    // Keeps scrim clicks from passing through the plaque.
    MouseArea {
        anchors.fill: parent
    }

    Flickable {
        id: scroller

        x: appearance.contentPad
        y: appearance.contentPad
        width: panel.width - appearance.contentPad * 2
        height: Math.min(layout.implicitHeight + panel.footerBleed,
                         Math.max(0, panel.height - appearance.contentPad))
        contentWidth: width
        contentHeight: layout.implicitHeight + panel.footerBleed
        clip: true
        boundsBehavior: Flickable.StopAtBounds

        ColumnLayout {
            id: layout

            width: scroller.width
            spacing: appearance.spacingMedium

            // A label, not a row: a gilt dash and small tracked caps, the same
            // header the launcher wears. Titled inside the card it read as a
            // fourth, disabled option; out here it is chrome.
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: appearance.headerHeight

                Rectangle {
                    id: headerRule

                    anchors.left: parent.left
                    anchors.verticalCenter: parent.verticalCenter
                    width: appearance.ruleWidth
                    height: appearance.ruleThickness
                    color: appearance.gilt
                }

                Text {
                    anchors.left: headerRule.right
                    anchors.leftMargin: appearance.spacingSmall
                    anchors.verticalCenter: parent.verticalCenter
                    text: "POWER"
                    color: appearance.textMuted
                    font.family: appearance.uiFont
                    font.weight: appearance.fontWeightUi
                    font.variableAxes: appearance.fontVariableAxesUi
                    font.pixelSize: appearance.fontSizeSmall
                    font.letterSpacing: appearance.letterSpacingLabel
                }
            }

            // The card is the list, and it carries no header of its own: the three
            // rows are the whole content.
            PanelCard {
                id: endsCard

                Layout.fillWidth: true
                appearance: panel.appearance

                Repeater {
                    model: panel.actions

                    delegate: PowerAction {
                        required property var modelData
                        required property int index

                        appearance: panel.appearance
                        glyph: modelData.glyph
                        label: modelData.label
                        destructive: modelData.destructive
                        selected: panel.selected === index
                        onActivated: panel.trigger(index)
                    }
                }
            }

            // --------------------------------------------------------- footer
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: panel.appearance.footerHeight + panel.appearance.contentPad
                    - panel.appearance.borderWidth
                Layout.bottomMargin: -(panel.appearance.contentPad - panel.appearance.borderWidth)

                Rectangle {
                    anchors.top: parent.top
                    width: parent.width
                    height: panel.appearance.hairline
                    color: panel.appearance.outline
                    opacity: panel.appearance.opacityFrame
                }

                RowLayout {
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: panel.appearance.spacingMedium

                    LegendRow {
                        appearance: panel.appearance
                        key: "\u2191\u2193"
                        label: "select"
                        tracked: true
                    }

                    LegendRow {
                        appearance: panel.appearance
                        key: "\u21b5"
                        label: "run"
                        tracked: true
                    }

                    LegendRow {
                        appearance: panel.appearance
                        key: "Esc"
                        label: "close"
                        tracked: true
                    }
                }
            }
        }
    }

    // Nothing here is editable, so an invisible item owns the keys instead of
    // relying on the window.
    Item {
        id: keyCatcher

        anchors.fill: parent
        focus: true

        Keys.onPressed: (event) => {
            event.accepted = panel.handleKey(event.key);
        }
    }
}
