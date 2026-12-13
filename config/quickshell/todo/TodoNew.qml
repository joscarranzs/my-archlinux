import QtQuick

// The todo panel's new-task state, as 04 · Panels draws it (frame 116:50, dark
// 116:68): the title field, the four category pills and SAVE.
//
//   width   312 = 264 of content + 2 × 24
//   height  297 = 24 + 16 + 16 + 1 + 11 + 16 + 8 + 42 + 16 + 16 + 8 + 2×28 + 16
//                 + 35 + 24
//
// Same card as the list state, one screen shorter: the two frames agree on 297, which
// is why the list's 308 is read as slack rather than as a measurement.
Item {
    id: panel

    property string title: ""
    property int category: 0
    // A create takes the CLI about four seconds: the button says so and takes no second
    // press, which is how two identical cards got made.
    property bool busy: false

    signal titleEdited(string text)
    signal categoryPicked(int category)
    signal saved()
    signal cancelled()

    readonly property var a: Appearance
    readonly property int pad: a.todoPad
    readonly property int contentWidth: width - 2 * pad

    readonly property int ruleY: pad + a.todoHeaderHeight + a.todoHeaderGap
    readonly property int titleY: ruleY + a.hairline + a.todoLabelGap
    readonly property int inputY: titleY + a.todoHeaderHeight + a.todoFieldGap
    readonly property int categoryY: inputY + a.todoInputHeight + a.todoInputGap
    readonly property int tagsY: categoryY + a.todoHeaderHeight + a.todoFieldGap
    readonly property int saveY: tagsY + a.todoTagRowPitch + a.todoTagHeight + a.todoSaveGap

    readonly property bool ready: title.trim() !== ""

    readonly property var categories: [1, 2, 3, 4]
    readonly property var categoryNames: ["", "URGENT", "IMPORTANT", "NECESSARY", "OPTIONAL"]

    function categoryTone(value) {
        if (value === 1)
            return a.danger
        if (value === 2)
            return a.warning
        if (value === 3)
            return a.success
        return a.surfaceRaisedHigh
    }

    // The frame washes every pill at 14 %, which is too quiet to carry "this one is
    // picked": the selected pill takes the same tone at 30 % and the ink label.
    function toneWash(value) {
        const tone = categoryTone(value)
        return Qt.rgba(tone.r, tone.g, tone.b, 0.30)
    }

    implicitWidth: a.todoWidth
    implicitHeight: saveY + a.todoSaveHeight + a.todoPadBottom

    // Called by the shell once the state is on screen: a field that is drawn but not
    // focused looks broken, and Quickshell lays the window out after the swap.
    function focusTitle() {
        field.forceActiveFocus()
    }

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
        text: "NEW TASK"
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

    // ── the title ───────────────────────────────────────────────────────────
    Text {
        x: panel.pad
        y: panel.titleY
        height: a.todoHeaderHeight
        verticalAlignment: Text.AlignVCenter
        text: "TITLE"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeLabel
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    // The frame draws the focused field: 2 px stroke, no fill, the caret at the inset.
    Rectangle {
        id: input
        x: panel.pad
        y: panel.inputY
        width: panel.contentWidth
        height: a.todoInputHeight
        radius: a.radiusFull
        color: "transparent"
        border.width: a.border
        border.color: a.textInk


        TextInput {
            id: field
            anchors.left: parent.left
            anchors.leftMargin: panel.a.todoInputPad
            anchors.right: parent.right
            anchors.rightMargin: panel.a.todoInputPad
            anchors.verticalCenter: parent.verticalCenter
            clip: true
            text: panel.title
            color: panel.a.textInk
            selectionColor: panel.a.textInk
            selectedTextColor: panel.a.surfaceRaised
            font.family: panel.a.fontSans
            font.pixelSize: panel.a.sizeRow
            // The property is the source of truth; the field edits a draft it is handed
            // and reports back, so a refresh does not fight the caret.
            readOnly: panel.busy
            onTextChanged: if (text !== panel.title) panel.titleEdited(text)
            onAccepted: if (panel.ready && !panel.busy) panel.saved()

            // The key handlers live on the item that has the focus: the shell's `keys`
            // item is a *sibling* of the Loader, and QML propagates keys up the parent
            // chain, so Escape and ↑/↓ never reached it while this field was focused —
            // the form had no way back except SAVE or clicking outside.
            Keys.onPressed: (event) => {
                if (event.key === Qt.Key_Escape) {
                    panel.cancelled()
                    event.accepted = true
                } else if (event.key === Qt.Key_Down) {
                    panel.categoryPicked(Math.min(4, panel.category + 1))
                    event.accepted = true
                } else if (event.key === Qt.Key_Up) {
                    panel.categoryPicked(Math.max(0, panel.category - 1))
                    event.accepted = true
                }
            }

            Text {
                anchors.verticalCenter: parent.verticalCenter
                visible: field.text === "" && !field.activeFocus
                text: "Short description"
                color: panel.a.textMuted
                font.family: panel.a.fontSans
                font.pixelSize: panel.a.sizeRow
            }
        }
    }

    // ── the category ────────────────────────────────────────────────────────
    Text {
        x: panel.pad
        y: panel.categoryY
        height: a.todoHeaderHeight
        verticalAlignment: Text.AlignVCenter
        text: "CATEGORY"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeLabel
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    // Two rows of two, left-packed with one gap: the frame's own construction, so the
    // pills keep their own widths instead of sharing a column.
    readonly property font pillFont: Qt.font({
        family: a.fontSans,
        pixelSize: a.sizeHint,
        weight: Font.Medium,
        letterSpacing: a.trackingHint
    })

    TextMetrics { id: pillMetric0; font: panel.pillFont; text: panel.categoryNames[1] }
    TextMetrics { id: pillMetric1; font: panel.pillFont; text: panel.categoryNames[2] }
    TextMetrics { id: pillMetric2; font: panel.pillFont; text: panel.categoryNames[3] }
    TextMetrics { id: pillMetric3; font: panel.pillFont; text: panel.categoryNames[4] }

    function pillWidth(index) {
        const metrics = [pillMetric0, pillMetric1, pillMetric2, pillMetric3]
        return metrics[index].advanceWidth + 2 * a.todoTagPad
    }

    function pillX(index) {
        if (index === 0 || index === 2)
            return panel.pad
        return panel.pad + pillWidth(index - 1) + a.todoTagGap
    }

    Repeater {
        model: panel.categories

        Item {
            id: pill
            required property int modelData
            required property int index

            readonly property bool picked: panel.category === modelData

            x: panel.pillX(index)
            y: panel.tagsY + (index >= 2 ? a.todoTagRowPitch : 0)
            width: panel.pillWidth(index)
            height: a.todoTagHeight

            Rectangle {
                anchors.fill: parent
                radius: panel.a.radiusFull
                // The tone lives on the stroke; the 14 % wash is the only thing that
                // says "picked", so the row keeps its four colours when nothing is.
                color: pill.picked ? panel.toneWash(pill.modelData) : "transparent"
                border.width: panel.a.hairline
                border.color: panel.categoryTone(pill.modelData)
            }

            Text {
                anchors.centerIn: parent
                text: panel.categoryNames[pill.modelData]
                color: pill.picked ? panel.a.textInk : panel.a.textMuted
                font: panel.pillFont
            }

            MouseArea {
                anchors.fill: parent
                enabled: !panel.busy
                cursorShape: panel.busy ? Qt.ArrowCursor : Qt.PointingHandCursor
                onClicked: panel.categoryPicked(pill.modelData)
            }
        }
    }

    // ── SAVE ────────────────────────────────────────────────────────────────
    // Disabled while the title is empty: the frame draws that state as a hairline
    // stroke instead of the ink one, and the label dims with it.
    Rectangle {
        id: save
        x: panel.pad
        y: panel.saveY
        width: panel.contentWidth
        height: a.todoSaveHeight
        radius: a.radiusFull
        color: "transparent"
        border.width: a.hairline
        border.color: panel.ready && !panel.busy ? panel.a.textInk : panel.a.surfaceRaisedHigh

        Text {
            anchors.centerIn: parent
            text: panel.busy ? "SAVING" : "SAVE"
            color: panel.ready && !panel.busy ? panel.a.textInk : panel.a.textMuted
            font.family: panel.a.fontSans
            font.pixelSize: panel.a.sizeLabel
            font.weight: Font.Medium
            font.letterSpacing: panel.a.trackingTag
        }

        MouseArea {
            anchors.fill: parent
            enabled: panel.ready && !panel.busy
            cursorShape: panel.ready && !panel.busy ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: panel.saved()
        }
    }
}
