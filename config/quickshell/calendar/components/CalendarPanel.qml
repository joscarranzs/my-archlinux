import QtQuick
import QtQuick.Layouts
import ".."

// The calendar plaque itself: frame, month header, day grid and footer.
//
// Holds no window policy (no scrim, no layer-shell), so the real overlay and the
// preview draw exactly the same pixels and a layout fix lands in both. Month
// state lives in services/CalendarMath.qml; this component only reports the
// intents the panel cannot decide for itself.
Rectangle {
    id: panel

    property Appearance appearance: Appearance {}
    property string monthLabel: ""
    property var cells: []
    property int selectedIndex: -1

    signal dayActivated(int index)
    signal monthPrevious()
    signal monthNext()
    signal todayRequested()

    // The panel owns the keyboard, so the window asks it for focus once it exists.
    function requestFocus() {
        keyCatcher.forceActiveFocus();
    }

    // The plaque is never narrower than its own footer: the legend is the
    // widest fixed row on the surface, and the text scale grows it while the
    // width token does not. At rest the token still wins, so nothing moves.
    // Room the plaque has: the layer surface's own size, injected by the shell.
    // A compositor scale shrinks the logical screen (1920x1080 at 1.75x is
    // 1097x617); a plaque sized by its tokens alone runs off the edge there.
    // 0 means unmeasured -- a preview or a harness -- and the token sizes stand.
    property real availableWidth: 0
    property real availableHeight: 0
    readonly property real viewportMargin: appearance.spacingXl
    readonly property real frameWidth: availableWidth > 0
        ? Math.max(appearance.contentPad * 4, availableWidth - viewportMargin * 2)
        : Math.max(appearance.panelWidth, legendRow.implicitWidth + appearance.contentPad * 2)
    readonly property real frameHeight: availableHeight > 0
        ? Math.max(appearance.contentPad * 4, availableHeight - viewportMargin * 2)
        : appearance.panelHeight

    height: Math.min(appearance.panelHeight, frameHeight)

    // Tight: the frame is shorter than the plaque's own height, so six rows of
    // the token cell no longer fit. The month loses a few pixels per row instead
    // of losing its last week: a calendar that cannot show the whole month is not
    // a calendar. At rest `tight` is false, the grid keeps the token and the
    // plaque is pixel-for-pixel what it always was.
    readonly property bool tight: panel.height < appearance.panelHeight
    // The board narrows with the cells the grid had to shrink, so the plaque
    // keeps hugging its month instead of leaving a gutter on one side.
    readonly property real boardWidth: appearance.contentPad * 2
        + appearance.columns * monthGrid.cellSize + (appearance.columns - 1) * appearance.cellGap

    width: Math.min(Math.max(panel.tight ? panel.boardWidth : appearance.panelWidth,
                             legendRow.implicitWidth + appearance.contentPad * 2), frameWidth)
    // Nothing the frame cuts away is painted outside the plaque.
    clip: true
    color: appearance.surfaceContainer
    radius: appearance.shapeExtraLarge
    // Edge: gilt (accent.tertiary) at look.borders.width — the plaque's frame.
    border.color: appearance.gilt
    border.width: appearance.borderWidth

    // Entrance: the plaque fades in and lifts its last few pixels rather than
    // popping. The lift rides a transform, not `y`: the plaque is anchored
    // (centerIn) by its shell, and a translate moves the paint without fighting
    // the anchor. Reduced motion zeroes the offset in apply-theme.py, so no
    // branch on the flag belongs here.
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

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: appearance.contentPad
        spacing: appearance.spacingSmall

        MonthHeader {
            Layout.fillWidth: true
            Layout.preferredHeight: appearance.headerHeight
            appearance: panel.appearance
            title: panel.monthLabel
            onPrevious: panel.monthPrevious()
            onNext: panel.monthNext()
        }

        CalendarGrid {
            id: monthGrid

            Layout.fillWidth: true
            Layout.fillHeight: true
            appearance: panel.appearance
            fit: panel.tight
            cells: panel.cells
            selectedIndex: panel.selectedIndex
            onDayActivated: (index) => panel.dayActivated(index)
        }

        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: appearance.footerHeight + appearance.contentPad
                - appearance.borderWidth
            // The band runs from its rule to the plaque's inner bottom edge, and the
            // legend centres inside it: pinned to the content margin it sat glued to the
            // rule with a pocket of dead space under it.
            Layout.bottomMargin: -(appearance.contentPad - appearance.borderWidth)

            Rectangle {
                anchors.top: parent.top
                width: parent.width
                height: panel.appearance.borderWidth
                color: panel.appearance.outline
            }

            // The keys, as keys: one cap each, the tracked label beside it. The cap
            // recipe is generated (components/LegendRow.qml), so this footer and the
            // kanban's legend cannot drift into two different objects.
            RowLayout {
                id: legendRow

                anchors.horizontalCenter: parent.horizontalCenter
                anchors.verticalCenter: parent.verticalCenter
                spacing: panel.appearance.spacingMedium

                LegendRow {
                    appearance: panel.appearance
                    key: "←→"
                    label: "month"
                    tracked: true
                }

                LegendRow {
                    appearance: panel.appearance
                    key: "T"
                    label: "today"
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

    // The panel has no text input, so an invisible item owns the focus and routes
    // the keys instead of relying on the window.
    Item {
        id: keyCatcher

        anchors.fill: parent
        focus: true

        Keys.onPressed: (event) => {
            if (event.key === Qt.Key_Escape) {
                Qt.quit();
            } else if (event.key === Qt.Key_Left) {
                panel.monthPrevious();
            } else if (event.key === Qt.Key_Right) {
                panel.monthNext();
            } else if (event.key === Qt.Key_T) {
                panel.todayRequested();
            } else {
                return;
            }
            event.accepted = true;
        }
    }
}
