import QtQuick
import QtQuick.Layouts
import ".."

// One end of the menu: a glyph, a label, and the hover recipe every clickable
// object on this desktop shares (one rung up the tonal ladder plus a gilt
// hairline; press steps it back down to base).
//
// `selected` is the keyboard cursor and paints the exact same state as hover, so
// the two ways of pointing at an action cannot read as two different objects.
// `destructive` only tints the glyph: shutting down is the last row of the menu,
// not a different kind of button.
Rectangle {
    id: root

    property Appearance appearance: Appearance {}
    property string glyph: ""
    property string label: ""
    property bool selected: false
    property bool destructive: false

    signal activated()

    readonly property bool lit: root.selected || mouse.containsMouse

    Layout.fillWidth: true
    Layout.preferredHeight: root.appearance.powerRowHeight
    implicitHeight: root.appearance.powerRowHeight
    radius: root.appearance.shapeLarge
    // Transparent at rest: the card is the fill, the row only lights on top of
    // it, and a row that painted its own resting fill would draw a stack of
    // boxes inside one card.
    color: mouse.pressed
        ? root.appearance.pressFill
        : (root.lit ? root.appearance.hoverFill : "transparent")
    border.width: root.appearance.borderWidth
    border.color: root.lit ? root.appearance.gilt : "transparent"

    Behavior on color {
        ColorAnimation {
            duration: root.appearance.motionControlDuration
            easing: root.appearance.motionControlEasing
        }
    }
    Behavior on border.color {
        ColorAnimation {
            duration: root.appearance.motionControlDuration
            easing: root.appearance.motionControlEasing
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: root.appearance.cardPad
        anchors.rightMargin: root.appearance.cardPad
        spacing: root.appearance.cardPad

        MaterialIcon {
            icon: root.glyph
            iconSize: root.appearance.powerMarkSize
            iconColor: root.destructive ? root.appearance.danger : root.appearance.accentInk
        }

        Text {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignVCenter
            text: root.label
            color: root.appearance.text
            elide: Text.ElideRight
            font.family: root.appearance.uiFont
            font.weight: root.appearance.fontWeightUi
            font.variableAxes: root.appearance.fontVariableAxesUi
            font.pixelSize: root.appearance.fontSizeBody
            font.letterSpacing: root.appearance.letterSpacingCaption
        }
    }

    MouseArea {
        id: mouse

        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.activated()
    }
}
