import QtQuick

// The todo panel's list state, as 04 · Panels draws it (frame 116:2, dark 116:26):
// the open/done tabs over the task rows, each with its category pill.
//
//   width   312 = 264 of content + 2 × 24
//   height  121 + n × 44, capped at `maxRows` — four rows are 297, which is what the
//           sheet's own new-task frame agrees the card is worth. The list frame reads
//           308: 11 px nothing is drawn in.
//
// Rows are the `hermes kanban` cards `kanban-feed.py` returns. The card owns no data:
// it draws what it is handed and reports the row that was clicked.
Item {
    id: panel

    // [{ id, title, status, category, priority }] from kanban-feed.py.
    property var tasks: []
    // Which tab: "open" or "done".
    property string view: "open"
    property int cursor: 0
    // A mutation is in flight; the rows do not take clicks while it is.
    property bool busy: false
    // The action in flight is the one CLEAR starts: the list is what changes, so the
    // word itself is the only place the wait can show.
    property bool clearing: false
    // The last failure in one line. The sheet has no error state; an empty board and an
    // unreadable board looked identical, which is what made a failure look like "my tasks
    // are gone".
    property string error: ""

    signal toggled(string id)
    signal tabRequested(string view)
    signal clearRequested()
    signal wheeled(int delta)

    readonly property var a: Appearance
    readonly property int pad: a.todoPad
    readonly property int contentWidth: width - 2 * pad

    readonly property var openTasks: tasks.filter(t => t.status !== "done")
    readonly property var doneTasks: tasks.filter(t => t.status === "done")
    readonly property var visibleTasks: view === "open" ? openTasks : doneTasks

    readonly property int ruleY: pad + a.todoHeaderHeight + a.todoHeaderGap
    readonly property int tabY: ruleY + a.hairline + a.todoTabGap
    readonly property int underlineY: tabY + a.todoUnderlineGap
    readonly property int secondRuleY: underlineY + a.todoUnderlineHeight + a.todoRuleGap
    readonly property int rowsY: secondRuleY + a.hairline + a.todoRowGap
    readonly property int rowPitch: a.todoRowPitch
    readonly property int visibleRows: Math.min(visibleTasks.length, a.todoMaxRows)

    readonly property var tabLabels: ["Todo " + openTasks.length, "Done " + doneTasks.length]

    // Category 1..4 as the sheet draws them: C1 urgent, C2 important, C3 necessary,
    // C4 optional. Category 0 is "not classified" and draws no pill at all.
    readonly property var categoryNames: ["", "URGENT", "IMPORTANT", "NECESSARY", "OPTIONAL"]

    function categoryTone(category) {
        if (category === 1)
            return a.danger
        if (category === 2)
            return a.warning
        if (category === 3)
            return a.success
        return a.surfaceRaisedHigh
    }

    function categoryInk(category) {
        return category >= 1 && category <= 3 ? a.textInk : a.textMuted
    }

    function toneWash(category) {
        const tone = categoryTone(category)
        return Qt.rgba(tone.r, tone.g, tone.b, 0.14)
    }

    // Unclassified cards sort last; inside a category the highest priority wins, and
    // on a tie the title decides, so the order does not move between polls.
    function ordered(list) {
        return list.slice().sort(function (x, y) {
            const cx = x.category >= 1 && x.category <= 4 ? x.category : 9
            const cy = y.category >= 1 && y.category <= 4 ? y.category : 9
            if (cx !== cy)
                return cx - cy
            if ((y.priority || 0) !== (x.priority || 0))
                return (y.priority || 0) - (x.priority || 0)
            return String(x.title).localeCompare(String(y.title))
        })
    }

    readonly property var rows: ordered(visibleTasks)

    implicitWidth: a.todoWidth
    // The last row contributes its box, not a whole pitch: four rows end at 273 in the
    // sheet, and 273 + 24 is the 297 the new-task frame also draws.
    implicitHeight: rowsY + (Math.max(1, visibleRows) - 1) * rowPitch + a.todoBox
        + a.todoPadBottom

    // ── the card ────────────────────────────────────────────────────────────
    Rectangle {
        anchors.fill: parent
        radius: a.radiusXl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.textInk
    }

    // ── the header ──────────────────────────────────────────────────────────
    Text {
        x: panel.pad
        y: panel.pad
        height: a.todoHeaderHeight
        verticalAlignment: Text.AlignVCenter
        // The panel's name, or what failed: the header is the one line that is always on
        // screen, so the reason goes there rather than a bare "ERROR".
        text: panel.error !== "" ? panel.error : "TODO"
        width: panel.error !== "" ? panel.contentWidth - 64 : implicitWidth
        elide: Text.ElideRight
        color: panel.error !== "" ? a.danger : a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeLabel
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    Text {
        anchors.right: parent.right
        anchors.rightMargin: panel.pad
        y: panel.pad
        height: a.todoHeaderHeight
        verticalAlignment: Text.AlignVCenter
        text: panel.openTasks.length + " OPEN"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeLabel
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    Rectangle {
        x: panel.pad
        y: panel.ruleY
        width: panel.contentWidth
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── the tabs, and CLEAR on the same line ────────────────────────────────
    // Two labels of changing width ("Todo 4" today, "Todo 14" tomorrow), so the
    // second one is placed from the first one's measured width, not from an x.
    readonly property font tabFont: Qt.font({
        family: a.fontSans,
        pixelSize: a.sizeSmall,
        weight: Font.Medium
    })

    TextMetrics { id: tabMetric0; font: panel.tabFont; text: panel.tabLabels[0] }
    TextMetrics { id: tabMetric1; font: panel.tabFont; text: panel.tabLabels[1] }

    Repeater {
        model: [0, 1]

        Item {
            id: tab
            required property int modelData
            required property int index

            readonly property bool active: (index === 0 ? "open" : "done") === panel.view

            x: panel.pad + (index === 0 ? 0 : tabMetric0.advanceWidth + panel.a.todoTabPitch)
            y: panel.tabY
            width: index === 0 ? tabMetric0.advanceWidth : tabMetric1.advanceWidth
            height: panel.underlineY + panel.a.todoUnderlineHeight - panel.tabY

            Text {
                text: panel.tabLabels[tab.index]
                color: tab.active ? panel.a.textInk : panel.a.textMuted
                font: panel.tabFont
            }

            Rectangle {
                y: panel.underlineY - panel.tabY
                width: parent.width
                height: panel.a.todoUnderlineHeight
                visible: tab.active
                color: panel.a.textInk
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: panel.tabRequested(index === 0 ? "open" : "done")
            }
        }
    }

    // CLEAR is a control, not a word: the sheet draws it as bare text and on the running
    // surface that read as decoration — it was pressed, nothing happened, and there was no
    // shape to say it could be pressed. Same construction as SAVE: a hairline pill that
    // takes the row's height, goes ink while the CLI works, and fades when the Done list
    // is empty and there is nothing for it to do.
    Item {
        id: clear
        anchors.right: parent.right
        anchors.rightMargin: panel.pad
        y: panel.tabY - 3
        width: clearPill.width
        height: clearPill.height

        readonly property bool live: panel.doneTasks.length > 0 && !panel.busy
        readonly property bool hot: hover.hovered && live
        // Inert for two different reasons and the same look: nothing done, or another
        // action is still in flight. A control that is live-looking while disabled is the
        // other half of "CLEAR does nothing".
        readonly property bool dim: panel.doneTasks.length === 0
            || (panel.busy && !panel.clearing)

        Rectangle {
            id: clearPill
            width: clearText.implicitWidth + 2 * panel.a.todoTagPad
            height: panel.a.todoTagHeight + 2
            radius: panel.a.radiusFull
            color: clear.hot ? panel.a.surfaceHover : "transparent"
            border.width: panel.a.hairline
            border.color: clear.dim ? panel.a.surfaceLine
                : (panel.clearing ? panel.a.textInk : panel.a.surfaceRaisedHigh)

            Text {
                id: clearText
                anchors.centerIn: parent
                text: panel.clearing ? "CLEARING" : "CLEAR"
                color: clear.dim ? panel.a.textFaint
                    : (panel.clearing ? panel.a.textInk : panel.a.textMuted)
                font.family: panel.a.fontSans
                font.pixelSize: panel.a.sizeHint
                font.weight: Font.Medium
                font.letterSpacing: panel.a.trackingTag
            }
        }

        MouseArea {
            id: clearHit
            anchors.fill: parent
            enabled: clear.live
            hoverEnabled: true
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: panel.clearRequested()

            HoverHandler { id: hover }
        }
    }

    Rectangle {
        x: panel.pad
        y: panel.secondRuleY
        width: panel.contentWidth
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── the rows ────────────────────────────────────────────────────────────
    Item {
        id: list
        x: panel.pad
        y: panel.rowsY
        width: panel.contentWidth
        height: (Math.max(1, panel.visibleRows) - 1) * panel.rowPitch + panel.a.todoBox
        // Without this the fifth row is drawn past the card's bottom border and the
        // scrolled offset paints a row over the tabs — a plain Item does not clip.
        clip: true

        // Only the first `maxRows` rows are ever on screen; the offset follows the
        // cursor, so the keyboard walks the list and the card keeps its height.
        readonly property int offset: Math.max(0, Math.min(panel.cursor * panel.rowPitch,
            Math.max(0, panel.rows.length * panel.rowPitch - panel.a.todoBox - height)))

        Column {
            width: parent.width
            y: -list.offset

            Repeater {
                model: panel.rows

                Item {
                    id: row
                    required property var modelData
                    required property int index

                    width: list.width
                    height: panel.rowPitch

                    readonly property bool done: modelData.status === "done"
                    readonly property bool selected: index === panel.cursor
                    // A card that exists on screen but not on the board yet: it has no id,
                    // so it says so in the id's slot.
                    readonly property bool pending: String(modelData.id).indexOf("pending-") === 0
                    // Two cards can carry the same title — the board allows it — so the
                    // row shows the tail of its id the way a log line does. Four hex
                    // characters, mono, muted: it reads as an identifier, not as a word.
                    readonly property string shortId: String(modelData.id).replace(/^t_/, "").slice(-4)
                    readonly property int category: modelData.category || 0
                    readonly property string tag: panel.categoryNames[row.category] || ""

                    // The cursor, drawn. `selected` was computed and never painted, so
                    // ↑/↓ moved a cursor nobody could see and Enter completed whatever
                    // card it happened to sit on. Same band the monitor and wifi rows
                    // use, and the ink flips under it.
                    Rectangle {
                        anchors.fill: parent
                        radius: panel.a.radiusLg
                        color: row.selected ? panel.a.accent : "transparent"
                    }

                    Rectangle {
                        id: box
                        x: panel.a.todoRowInset
                        width: panel.a.todoBox
                        height: panel.a.todoBox
                        radius: panel.a.todoBoxRadius
                        color: row.done ? (row.selected ? panel.a.inkOnAccent : panel.a.textInk)
                            : "transparent"
                        border.width: panel.a.todoBoxStroke
                        border.color: row.selected ? panel.a.inkOnAccent
                            : (row.pending ? panel.a.textMuted : panel.a.textInk)

                        Text {
                            anchors.centerIn: parent
                            visible: row.done
                            text: "check"
                            color: row.selected ? panel.a.accent : panel.a.surfaceRaised
                            font.family: panel.a.fontIcons
                            font.pixelSize: panel.a.todoBox - 6
                            font.weight: Font.DemiBold
                        }
                    }

                    Text {
                        id: title
                        anchors.left: box.right
                        anchors.leftMargin: panel.a.todoTextGap
                        anchors.verticalCenter: box.verticalCenter
                        width: Math.max(0, row.width - x - idLabel.width
                            - (pill.visible ? pill.width + panel.a.todoTextGap : 0)
                            - 2 * panel.a.todoTextGap - panel.a.todoRowInset)
                        text: row.modelData.title
                        elide: Text.ElideRight
                        color: row.selected ? panel.a.inkOnAccent
                            : (row.pending || row.done ? panel.a.textMuted : panel.a.textInk)
                        font.family: panel.a.fontSans
                        font.pixelSize: panel.a.sizeCaption
                    }

                    Text {
                        id: idLabel
                        anchors.right: pill.visible ? pill.left : parent.right
                        anchors.rightMargin: pill.visible ? panel.a.todoTextGap
                            : panel.a.todoRowInset
                        anchors.verticalCenter: box.verticalCenter
                        text: row.pending ? "saving" : row.shortId
                        color: row.selected ? panel.a.inkOnAccent : panel.a.textMuted
                        font.family: row.pending ? panel.a.fontSans : panel.a.fontMono
                        font.pixelSize: panel.a.sizeHint
                        font.letterSpacing: panel.a.trackingValue
                    }

                    // Unclassified cards carry no pill rather than an invented label.
                    Rectangle {
                        id: pill
                        anchors.right: parent.right
                        anchors.rightMargin: panel.a.todoRowInset
                        anchors.verticalCenter: box.verticalCenter
                        visible: row.tag !== ""
                        width: pillLabel.implicitWidth + 2 * panel.a.todoTagPad
                        height: panel.a.todoTagHeight
                        radius: panel.a.radiusFull
                        color: row.selected || row.done ? "transparent" : panel.toneWash(row.category)
                        border.width: panel.a.hairline
                        border.color: row.selected ? panel.a.inkOnAccent
                            : (row.done ? panel.a.surfaceRaisedHigh : panel.categoryTone(row.category))

                        Text {
                            id: pillLabel
                            anchors.centerIn: parent
                            text: row.tag
                            color: row.selected ? panel.a.inkOnAccent
                                : (row.done ? panel.a.textMuted : panel.categoryInk(row.category))
                            font.family: panel.a.fontSans
                            font.pixelSize: panel.a.sizeHint
                            font.weight: Font.Medium
                            font.letterSpacing: panel.a.trackingHint
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: panel.toggled(row.modelData.id)
                    }
                }
            }
        }

        WheelHandler {
            onWheel: (event) => panel.wheeled(event.angleDelta.y > 0 ? -1 : 1)
        }
    }

    // The sheet draws four tasks and no empty state: a card with nothing in it needs
    // one line rather than a blank body.
    Text {
        x: panel.pad + panel.a.todoRowInset
        y: panel.rowsY
        visible: panel.rows.length === 0
        width: panel.contentWidth - panel.a.todoRowInset
        text: panel.error !== "" ? panel.error
            : (panel.view === "open" ? "Nothing open" : "Nothing done")
        color: panel.error !== "" ? panel.a.danger : panel.a.textMuted
        elide: Text.ElideRight
        font.family: panel.a.fontSans
        font.pixelSize: panel.a.sizeCaption
    }
}
