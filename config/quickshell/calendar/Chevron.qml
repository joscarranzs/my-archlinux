import QtQuick

// One end of the month line: a 16 px glyph in the header's 19 px box, the hover
// wash and the click target. Two of them sit on the same row, so the geometry
// and the states are written once instead of twice.
Item {
    id: chevron

    // The month title carries a click-to-reset MouseArea across the whole header and
    // is declared after this chevron, so it stacked on top of it and "previous month"
    // ran "back to today". The right chevron is declared after the title and worked.
    z: 1

    property string glyph: "chevron_left"

    signal triggered()

    readonly property var a: Appearance

    width: a.calendarIcon
    height: a.calendarHeaderHeight

    Rectangle {
        anchors.fill: parent
        anchors.margins: -a.spaceXs
        radius: a.radiusSm

        // surface/hover is #222220 against the card's #222222 — two levels, which
        // reads as no hover at all. The wash is the card's ink at 8 %: visible on
        // the dark fill and still a state, not a block.
        color: a.textInk
        opacity: area.containsMouse ? 0.08 : 0

        Behavior on opacity {
            NumberAnimation {
                duration: a.motionFast
                easing.type: Easing.BezierSpline
                easing.bezierCurve: a.curveStandard
            }
        }
    }

    Text {
        anchors.centerIn: parent
        text: chevron.glyph
        color: a.textInk
        font.family: a.fontIcons
        font.pixelSize: a.calendarIcon
        font.weight: Font.DemiBold
    }

    MouseArea {
        id: area
        anchors.fill: parent
        anchors.margins: -a.spaceXs
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: chevron.triggered()
    }
}
