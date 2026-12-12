import QtQuick
import Quickshell

// The calendar as 04 · Panels draws it: the month and its two chevrons on one
// ruled line, the weekday initials under them, then a seven-column grid of 36 px
// cells on a 2 px pitch with today inverted.
//
// Every size is a token (theme/scale.json, calendar block); this file keeps the
// sheet's grid and the calendar arithmetic. The drawing solves to the frame:
//
//   width   312 = 7 × 36 + 6 × 2 + 2 × 24        (cells, gaps, pads)
//   height  290 = 2 × 24 + 19 + 13 + 12 + 10 + 188
//
// The frame only shows December 2026, which fits five rows. A month that needs
// six (31 days starting on a Sunday) is 38 px taller rather than losing a day:
// the panel height follows the grid, and the minimum stays at the sheet's five.
Item {
    id: panel

    property bool shown: false
    property date today: new Date()

    readonly property var a: Appearance

    // One month at a time, anchored to its first day so stepping never overflows
    // a 31st into the next month.
    property date month: new Date(today.getFullYear(), today.getMonth(), 1)

    readonly property int pad: a.calendarPad
    readonly property int cell: a.calendarCell
    readonly property int pitch: cell + a.calendarCellGap
    readonly property int columns: 7
    // Monday first, as the sheet draws it: getDay() is Sunday-first.
    readonly property int lead: (month.getDay() + 6) % 7
    readonly property int daysInMonth: new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate()
    readonly property int rows: Math.max(5, Math.ceil((lead + daysInMonth) / columns))
    readonly property int gridWidth: columns * cell + (columns - 1) * a.calendarCellGap
    readonly property int gridHeight: rows * cell + (rows - 1) * a.calendarCellGap
    readonly property int gridTop: pad + a.calendarHeaderHeight + a.calendarHeaderGap
                                   + a.calendarWeekdayHeight + a.calendarGridGap

    readonly property var monthNames: ["January", "February", "March", "April", "May", "June",
                                       "July", "August", "September", "October", "November", "December"]
    readonly property var weekdayNames: ["M", "T", "W", "T", "F", "S", "S"]

    readonly property var days: {
        var out = []
        for (var d = 1; d <= daysInMonth; d++) {
            var slot = lead + d - 1
            out.push({ day: d, col: slot % columns, row: Math.floor(slot / columns) })
        }
        return out
    }

    implicitWidth: a.calendarWidth
    implicitHeight: gridTop + gridHeight + pad

    onShownChanged: if (shown) reset()

    function shift(delta) {
        month = new Date(month.getFullYear(), month.getMonth() + delta, 1)
    }

    function reset() {
        today = new Date()
        month = new Date(today.getFullYear(), today.getMonth(), 1)
    }

    function isToday(day) {
        return day === today.getDate()
            && month.getMonth() === today.getMonth()
            && month.getFullYear() === today.getFullYear()
    }

    // ── the card ────────────────────────────────────────────────────────────
    // surface/raised over the desktop, the hairline in surface/raisedHigh: the
    // sheet's own edge measures 1.24:1 against its paper and this pair 1.21:1,
    // so the outline reads at the same weight without borrowing the sheet's ink.
    Rectangle {
        anchors.fill: parent
        radius: a.radiusXl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.surfaceRaisedHigh
    }

    // ── the month line ──────────────────────────────────────────────────────
    Item {
        id: previous
        x: panel.pad
        y: panel.pad
        width: a.calendarIcon
        height: a.calendarHeaderHeight

        Rectangle {
            anchors.fill: parent
            anchors.margins: -a.spaceXs
            radius: a.radiusSm
            color: a.surfaceHover
            opacity: previousArea.containsMouse ? 1 : 0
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
            text: "chevron_left"
            color: a.textInk
            font.family: a.fontIcons
            font.pixelSize: a.calendarIcon
            font.weight: Font.DemiBold
        }

        MouseArea {
            id: previousArea
            anchors.fill: parent
            anchors.margins: -a.spaceXs
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: panel.shift(-1)
        }
    }

    Text {
        x: panel.pad
        y: panel.pad
        width: panel.implicitWidth - 2 * panel.pad
        height: a.calendarHeaderHeight
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: panel.monthNames[panel.month.getMonth()] + " " + panel.month.getFullYear()
        color: a.textInk
        font.family: a.fontSans
        font.pixelSize: a.sizeCaption
        font.weight: Font.Medium

        // The title is the way back to the month you are in, without a button
        // the sheet does not draw.
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: panel.reset()
        }
    }

    Item {
        id: next
        x: panel.implicitWidth - panel.pad - a.calendarIcon
        y: panel.pad
        width: a.calendarIcon
        height: a.calendarHeaderHeight

        Rectangle {
            anchors.fill: parent
            anchors.margins: -a.spaceXs
            radius: a.radiusSm
            color: a.surfaceHover
            opacity: nextArea.containsMouse ? 1 : 0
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
            text: "chevron_right"
            color: a.textInk
            font.family: a.fontIcons
            font.pixelSize: a.calendarIcon
            font.weight: Font.DemiBold
        }

        MouseArea {
            id: nextArea
            anchors.fill: parent
            anchors.margins: -a.spaceXs
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: panel.shift(1)
        }
    }

    // ── weekday initials ────────────────────────────────────────────────────
    Repeater {
        model: panel.columns

        Text {
            required property int index

            x: panel.pad + index * panel.pitch
            y: panel.pad + a.calendarHeaderHeight + a.calendarHeaderGap
            width: panel.cell
            height: a.calendarWeekdayHeight
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            text: panel.weekdayNames[index]
            color: a.textMuted
            font.family: a.fontSans
            font.pixelSize: a.sizeHint
            font.weight: Font.Medium
            font.letterSpacing: a.trackingHint
        }
    }

    // ── the grid ────────────────────────────────────────────────────────────
    // Cells that belong to the neighbouring month are not drawn: the frame leaves
    // those slots empty, and a greyed 30 would be content the panel does not own.
    Repeater {
        model: panel.days

        Item {
            required property var modelData

            x: panel.pad + modelData.col * panel.pitch
            y: panel.gridTop + modelData.row * panel.pitch
            width: panel.cell
            height: panel.cell

            readonly property bool current: panel.isToday(modelData.day)

            Rectangle {
                anchors.fill: parent
                radius: a.calendarDayRadius
                color: parent.current ? a.accent : "transparent"
            }

            Text {
                anchors.fill: parent
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: modelData.day
                color: parent.current ? a.inkOnAccent : a.textInk
                font.family: a.fontSans
                font.pixelSize: a.sizeSmall
                font.weight: Font.Normal
            }
        }
    }
}
