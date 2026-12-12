import QtQuick

// The bluetooth toast as 06 · OSD draws it (frames 88:2 and 88:7): a 312 × 78 card
// with a state dot, one line that says what happened, one line that says what to do
// about it, and the action on the right.
//
//   dot      8 at (19, 21)
//   title    14 px at (39, 15)
//   subtitle 12 px at (39, 37)
//   action   11 px, right-aligned in the 24 pad at y 29
//
// The card is the same surface as the panels (surface/raised, 1 px edge); the edge
// only turns signal/red in the error state, and the dot follows the edge, because
// the sheet draws both toasts monochrome and the palette's one accent is the ink.
Item {
    id: toast

    property string kind: "connected"   // connected · error
    property string title: ""
    property string subtitle: ""
    property string action: ""

    signal actionRequested()

    readonly property var a: Appearance
    readonly property bool failed: kind === "error"

    implicitWidth: a.bluetoothToastWidth
    implicitHeight: a.bluetoothToastHeight

    Rectangle {
        anchors.fill: parent
        radius: a.radiusXxl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: toast.failed ? a.danger : a.textInk
    }

    Rectangle {
        x: a.bluetoothToastDotX
        y: a.bluetoothToastDotY
        width: a.bluetoothToastDot
        height: a.bluetoothToastDot
        radius: a.radiusFull
        color: toast.failed ? a.danger : a.textInk
    }

    Text {
        x: a.bluetoothToastTextX
        y: a.bluetoothToastTitleY
        width: toast.width - a.bluetoothToastTextX - a.bluetoothPad
        elide: Text.ElideRight
        text: toast.title
        color: a.textInk
        font.family: a.fontSans
        font.pixelSize: a.bluetoothToastTitleSize
        font.weight: Font.Medium
    }

    Text {
        x: a.bluetoothToastTextX
        y: a.bluetoothToastSubY
        width: toast.width - a.bluetoothToastTextX - a.bluetoothPad
        elide: Text.ElideRight
        text: toast.subtitle
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeSmall
    }

    Text {
        id: actionLabel
        visible: toast.action !== ""
        anchors.right: parent.right
        anchors.rightMargin: a.bluetoothPad
        y: a.bluetoothToastActionY
        text: toast.action
        // The sheet keeps the action in ink even on the error toast: the red is the
        // edge and the dot, not the sentence that fixes it.
        color: a.textInk
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: a.trackingValue
    }

    MouseArea {
        anchors.fill: actionLabel
        anchors.margins: -a.spaceSm
        enabled: actionLabel.visible
        cursorShape: Qt.PointingHandCursor
        onClicked: toast.actionRequested()
    }
}
