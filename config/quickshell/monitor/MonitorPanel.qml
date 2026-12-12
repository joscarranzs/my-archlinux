import QtQuick

// The monitor panel as 04 · Panels draws it (frame 95:2): DISPLAYS with one row per
// output, then the scale ladder for the row under the cursor.
//
//   width   312 = 264 of content + 2 × 24
//   height  258 = 2 × 24 + 16 + 15 + 1 + 8 + 2 × 42 + 2 + 16 + 16 + 8 + 44
//
// The frame's own card reads 259 because its hairline sits at 56, one pixel lower
// than the same hairline in wifi (78:2) and bluetooth (86:2), which both give 55.
// Two siblings against one is drift, so the family grid wins: every panel opens at
// the same height and its hairline lands on the same row.
//
// The segmented control is the sheet's five rungs, 100 to 200. This machine runs at
// 133.3 %, which is not one of them, so nothing lights until a rung is chosen —
// marking the nearest one would be a lie about what the output is doing.
Item {
    id: panel

    // [{ name, width, height, scale, focused }]
    property var monitors: []
    property int cursor: 0

    signal focusRequested(string name)
    signal scaleRequested(string name, real scale)

    readonly property var a: Appearance
    readonly property int pad: a.monitorPad
    readonly property int contentWidth: width - 2 * pad
    readonly property int ruleY: pad + a.monitorHeaderHeight + a.monitorRuleGap
    readonly property int rowsTop: ruleY + a.hairline + a.monitorRowsGap

    readonly property int visibleRows: Math.max(1, Math.min(a.monitorMaxRows, listView.count))
    readonly property int listHeight: visibleRows * a.monitorRowHeight + (visibleRows - 1) * a.monitorRowGap

    readonly property int labelY: rowsTop + listHeight + a.monitorLabelGap
    readonly property int segY: labelY + a.monitorLabelHeight + a.monitorSegGap

    // The monitor the scale applies to: the cursor, which starts on the focused one.
    readonly property var target: monitors.length > 0
        ? monitors[Math.max(0, Math.min(monitors.length - 1, cursor))] : ({})

    implicitWidth: a.monitorWidth
    implicitHeight: segY + a.monitorSegHeight + pad

    // ── the card ────────────────────────────────────────────────────────────
    Rectangle {
        anchors.fill: parent
        radius: a.radiusXl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.textInk
    }

    // ── the header ──────────────────────────────────────────────────────────
    Item {
        id: header
        x: panel.pad
        y: panel.pad
        width: panel.contentWidth
        height: a.monitorHeaderHeight

        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: "DISPLAYS"
            color: a.textMuted
            font.family: a.fontSans
            font.pixelSize: a.sizeMicro
            font.weight: Font.Medium
            font.letterSpacing: a.trackingLabel
        }

        // The sheet puts the monitor mark here. Unlike the wifi and bluetooth glyphs
        // it is not a switch: an output has nothing to search for, so it is the
        // panel's own mark and does not answer clicks.
        Text {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            width: a.monitorGlyph
            horizontalAlignment: Text.AlignHCenter
            text: "monitor"
            color: a.textInk
            font.family: a.fontIcons
            font.pixelSize: a.monitorGlyph
            font.weight: Font.DemiBold
        }
    }

    Rectangle {
        x: panel.pad
        y: panel.ruleY
        width: panel.contentWidth
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── the outputs ─────────────────────────────────────────────────────────
    ListView {
        id: listView
        x: panel.pad
        y: panel.rowsTop
        width: panel.contentWidth
        height: panel.listHeight
        clip: true
        spacing: a.monitorRowGap
        model: panel.monitors
        boundsBehavior: Flickable.StopAtBounds
        interactive: false

        onCountChanged: positionViewAtIndex(panel.cursor, ListView.Contain)
        Connections {
            target: panel
            function onCursorChanged() {
                listView.positionViewAtIndex(panel.cursor, ListView.Contain)
            }
        }

        delegate: Item {
            id: row
            required property var modelData
            required property int index

            width: listView.width
            height: a.monitorRowHeight

            readonly property bool selected: index === panel.cursor
            readonly property bool active: modelData.focused === true

            Rectangle {
                anchors.fill: parent
                radius: a.radiusLg
                color: row.selected ? a.accent : "transparent"
            }

            Text {
                x: a.monitorRowPad
                anchors.verticalCenter: parent.verticalCenter
                width: a.monitorGlyph
                horizontalAlignment: Text.AlignHCenter
                text: "monitor"
                color: row.selected ? a.inkOnAccent : a.textInk
                font.family: a.fontIcons
                font.pixelSize: a.monitorGlyph
                font.weight: Font.DemiBold
            }

            Text {
                x: a.monitorTextX
                anchors.verticalCenter: parent.verticalCenter
                width: row.width - a.monitorTextX - a.monitorCheckInset - a.monitorGlyph
                elide: Text.ElideRight
                text: modelData.name + " · " + modelData.width + " × " + modelData.height
                color: row.selected ? a.inkOnAccent : a.textInk
                font.family: a.fontSans
                font.pixelSize: a.sizeCaption
            }

            Text {
                x: row.width - a.monitorCheckInset - a.monitorGlyph / 2
                anchors.verticalCenter: parent.verticalCenter
                visible: row.active
                text: "check"
                color: row.selected ? a.inkOnAccent : a.textInk
                font.family: a.fontIcons
                font.pixelSize: a.monitorGlyph
                font.weight: Font.DemiBold
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: row.active ? Qt.ArrowCursor : Qt.PointingHandCursor
                onClicked: if (!row.active) panel.focusRequested(modelData.name)
            }
        }
    }

    // ── the scale ladder ────────────────────────────────────────────────────
    Text {
        x: panel.pad
        y: panel.labelY
        height: a.monitorLabelHeight
        verticalAlignment: Text.AlignVCenter
        text: "SCALE"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    Rectangle {
        id: segmented
        x: panel.pad
        y: panel.segY
        width: panel.contentWidth
        height: a.monitorSegHeight
        radius: a.radiusFull
        color: "transparent"
        border.width: a.hairline
        border.color: a.textInk

        Row {
            x: a.monitorSegPad
            anchors.verticalCenter: parent.verticalCenter
            spacing: a.monitorSegItemGap

            Repeater {
                model: a.monitorSteps

                Item {
                    id: segment
                    required property var modelData
                    required property int index

                    // 1 % of tolerance: the compositor rounds a scale to its own
                    // precision, so 1.25 arrives as 1.2500000 whatever was sent.
                    readonly property bool active: panel.target.scale !== undefined
                        && Math.abs(panel.target.scale - modelData) < 0.01

                    width: (segmented.width - 2 * a.monitorSegPad
                            - (a.monitorSteps.length - 1) * a.monitorSegItemGap) / a.monitorSteps.length
                    height: a.monitorSegItemHeight

                    Rectangle {
                        anchors.fill: parent
                        radius: a.radiusFull
                        color: segment.active ? a.accent : "transparent"
                    }

                    Text {
                        anchors.centerIn: parent
                        text: Math.round(segment.modelData * 100)
                        color: segment.active ? a.inkOnAccent : a.textInk
                        font.family: a.fontSans
                        font.pixelSize: a.sizeMicro
                        font.weight: Font.Medium
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: panel.scaleRequested(panel.target.name, segment.modelData)
                    }
                }
            }
        }
    }
}
