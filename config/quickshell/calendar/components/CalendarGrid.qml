import QtQuick
import ".."

// Weekday header plus the fixed grid of day cells.
//
// The cells arrive already computed (see services/CalendarMath.qml), so this
// component only decides how a day looks. The index of the selected cell is a
// plain int because selection is the only state the panel owns.
Column {
    id: grid

    property Appearance appearance: Appearance {}
    // The panel's frame was shorter than the month, so the cells give way: the
    // height this column was handed by the layout is the only honest number, and
    // a month that cannot show its last week is not a calendar.
    property bool fit: false
    readonly property real cellSize: {
        if (!fit)
            return appearance.cellSize;
        const room = height - appearance.weekdayHeight - spacing
            - (appearance.rows - 1) * appearance.cellGap;
        return Math.max(appearance.todayDot * 3,
            Math.min(appearance.cellSize, Math.floor(room / appearance.rows)));
    }
    property var cells: []
    property int selectedIndex: -1

    signal dayActivated(int index)

    spacing: appearance.spacingSmall

    WeekdayRow {
        appearance: grid.appearance
        cellSize: grid.cellSize
    }

    Grid {
        // A Column leaves x alone: centring here is what keeps a month whose
        // cells were shrunk from hugging the plaque's left edge.
        x: Math.round((grid.width - implicitWidth) / 2)
        columns: grid.appearance.columns
        rowSpacing: grid.appearance.cellGap
        columnSpacing: grid.appearance.cellGap

        Repeater {
            model: grid.cells

            delegate: DayCell {
                required property var modelData
                required property int index

                appearance: grid.appearance
                cellSize: grid.cellSize
                dayNumber: modelData.day
                inMonth: modelData.inMonth
                today: modelData.today
                selected: grid.selectedIndex === index
                onActivated: grid.dayActivated(index)
            }
        }
    }
}
