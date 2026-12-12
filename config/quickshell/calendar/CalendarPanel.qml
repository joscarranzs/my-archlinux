import QtQuick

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
    readonly property int columns: a.calendarColumns
    // Monday first, as the sheet draws it: getDay() is Sunday-first, so the
    // Sunday column shifts to the end of the week.
    readonly property int lead: (month.getDay() + columns - 1) % columns
    readonly property int daysInMonth: new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate()
    readonly property int rows: Math.max(a.calendarMinRows, Math.ceil((lead + daysInMonth) / columns))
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

    // The open and the close are this surface's own, from the motion tokens: the
    // compositor's layer slide travels the surface's height, so a 312 px panel
    // and a 728 px launcher covered the same 200 ms at different speeds.
    opacity: shown ? 1 : 0
    scale: shown ? 1 : a.panelRestScale
    transformOrigin: Item.Center

    Behavior on opacity {
        NumberAnimation {
            duration: panel.shown ? a.panelInMs : a.panelOutMs
            easing.type: Easing.BezierSpline
            easing.bezierCurve: panel.shown ? a.panelInCurve : a.panelOutCurve
        }
    }

    Behavior on scale {
        NumberAnimation {
            duration: panel.shown ? a.panelInMs : a.panelOutMs
            easing.type: Easing.BezierSpline
            easing.bezierCurve: panel.shown ? a.panelInCurve : a.panelOutCurve
        }
    }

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
    // surface/raised with the 1 px ink edge the sheet draws and the launcher
    // already uses. The palette's surface/border is 1.21:1 on this fill, so as an
    // outline it is decoration that cannot be seen.
    Rectangle {
        anchors.fill: parent
        radius: a.radiusXl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.textInk
    }

    // ── the month line ──────────────────────────────────────────────────────
    // Positioned off `width`, not `implicitWidth`: the panel is 312 today, and a
    // caller that sizes it otherwise would otherwise leave the glyph off the edge.
    Chevron {
        x: panel.pad
        y: panel.pad
        glyph: "chevron_left"
        onTriggered: panel.shift(-1)
    }

    Text {
        x: panel.pad
        y: panel.pad
        width: panel.width - 2 * panel.pad
        height: a.calendarHeaderHeight
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: panel.monthNames[panel.month.getMonth()] + " " + panel.month.getFullYear()
        color: a.textInk
        font.family: a.fontSans
        font.pixelSize: a.sizeCaption
        font.weight: Font.Medium

        // The title is the way back to the month you are in, without a button the
        // sheet does not draw. The chevrons come later in the stack, so their own
        // targets win where the boxes meet.
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: panel.reset()
        }
    }

    Chevron {
        x: panel.width - panel.pad - a.calendarIcon
        y: panel.pad
        glyph: "chevron_right"
        onTriggered: panel.shift(1)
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
                // The sheet's 8 px cell radius is radius.lg; a second token for
                // the same number is one more way for the two to drift.
                radius: a.radiusLg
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
