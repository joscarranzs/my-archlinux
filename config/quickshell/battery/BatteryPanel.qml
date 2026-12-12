import QtQuick

// The battery panel as 04 · Panels draws it (frame 100:2, dark 100:25): the level,
// the pack's own track, the three power profiles and three ruled readouts.
//
//   width   312 = 264 of content + 2 × 24
//   height  348 = 2×24 + 16 + 16 + 1 + 11 + 38 + 12 + 26 + 14 + 16 + 14 + 15
//                 + 19 + 38 + 2×36 + 26 + 1 + 23
//
// Every step is a token (Appearance.battery*); this file only places them. It holds
// no service, no Process and no timer, so a probe can render it from a fixture.
//
// Two marks carry the profile row, and they are different questions: the ink is the
// profile the daemon is running, the underline is what `↵` would apply. A click
// applies at once, so after a click they coincide; after `←` `→` only the underline
// moves, which is the difference between "selected" and "in effect".
Item {
    id: panel

    // One line of battery-state.py: percent, state, seconds, secondsFull, health,
    // cycles, present, glyph.
    property var usage: ({})
    // powerprofilesctl's own name for the profile the daemon is running.
    property string profile: ""
    // powerprofilesctl's own names, left to right as the sheet draws them.
    property var profiles: ["balanced", "power-saver", "performance"]
    property int cursor: 0

    signal profileRequested(string profile)

    readonly property var a: Appearance
    readonly property int pad: a.batteryPad
    readonly property int contentWidth: width - 2 * pad

    readonly property int ruleY: pad + a.batteryHeaderHeight + a.batteryRuleGap
    readonly property int levelY: ruleY + a.hairline + a.batteryLevelGap
    readonly property int trackY: levelY + a.batteryLevelHeight + a.batteryTrackGap
    readonly property int labelY: trackY + a.batteryTrackHeight + a.batteryLabelGap
    readonly property int optionY: labelY + a.batteryLabelHeight + a.batteryOptionGap
    readonly property int underlineY: optionY + a.batteryUnderlineGap
    readonly property int rowsY: optionY + a.batteryRowGap

    readonly property int percent: usage.percent === undefined ? -1
        : Math.max(0, Math.min(100, usage.percent))
    readonly property bool present: usage.present === true
    readonly property string state: usage.state === undefined ? "unknown" : usage.state
    readonly property bool charging: state === "charging" || state === "pending-charge"
    readonly property string mark: usage.glyph === undefined ? "battery_unknown" : usage.glyph

    readonly property int level: present && percent >= 0 ? percent : -1

    // upower answers 0 when it is not estimating, so a zero prints a dash: the panel
    // reports what the pack says and never a rounded guess.
    readonly property int seconds: charging
        ? (usage.secondsFull === undefined ? 0 : usage.secondsFull)
        : (usage.seconds === undefined ? 0 : usage.seconds)

    readonly property var rows: [
        { label: charging ? "Time to full" : "Time remaining", value: panel.duration(panel.seconds) },
        { label: "Health", value: panel.percentage(usage.health) },
        { label: "Cycles", value: usage.cycles > 0 ? String(usage.cycles) : "—" }
    ]

    function duration(total) {
        if (!total || total <= 0)
            return "—"
        const h = Math.floor(total / 3600)
        const m = Math.round((total % 3600) / 60)
        if (h <= 0)
            return m + " min"
        return h + " h " + (m < 10 ? "0" + m : String(m)) + " min"
    }

    function percentage(value) {
        if (value === undefined || value <= 0)
            return "—"
        return Math.round(value) + " %"
    }

    implicitWidth: a.batteryWidth
    implicitHeight: rowsY + 2 * a.batteryRowPitch + a.batteryRowRule + a.hairline
        + a.batteryPadBottom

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
        x: panel.pad
        y: panel.pad
        width: panel.contentWidth
        height: a.batteryHeaderHeight

        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: "BATTERY"
            color: a.textMuted
            font.family: a.fontSans
            font.pixelSize: a.sizeLabel
            font.weight: Font.Medium
            font.letterSpacing: a.trackingLabel
        }

        // The pack's own state, so the mark and the bar's glyph agree (one table in
        // scripts/session/battery_glyphs.py answers both).
        Text {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            text: panel.mark
            color: a.textInk
            font.family: a.fontIcons
            font.pixelSize: a.batteryGlyph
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

    // ── the level ───────────────────────────────────────────────────────────
    Text {
        id: levelText
        x: panel.pad
        y: panel.levelY
        height: a.batteryLevelHeight
        text: panel.level >= 0 ? String(panel.level) : "—"
        color: a.textInk
        font.family: a.fontSans
        font.pixelSize: a.sizeAmount
        font.weight: Font.Medium
    }

    // Baseline-aligned against the number, so a three-digit level carries its mark
    // with it instead of sitting on a fixed x the way the frame's 82 does.
    Text {
        anchors.left: levelText.right
        anchors.leftMargin: a.batteryMarkGap
        anchors.baseline: levelText.baseline
        text: "%"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
    }

    // ── the pack's track ────────────────────────────────────────────────────
    // The sheet's construction: an outlined pill with the fill inset inside it, so
    // the fill never touches the stroke at either cap.
    Rectangle {
        id: track
        x: panel.pad
        y: panel.trackY
        width: panel.contentWidth
        height: a.batteryTrackHeight
        radius: a.radiusFull
        color: "transparent"
        border.width: a.hairline
        border.color: a.textInk

        Rectangle {
            x: a.batteryTrackInset
            y: a.batteryTrackInset
            width: panel.level > 0
                ? Math.round((track.width - 2 * a.batteryTrackInset) * panel.level / 100) : 0
            height: track.height - 2 * a.batteryTrackInset
            radius: a.radiusFull
            color: a.textInk
        }
    }

    // ── the power profiles ──────────────────────────────────────────────────
    Text {
        x: panel.pad
        y: panel.labelY
        height: a.batteryLabelHeight
        verticalAlignment: Text.AlignVCenter
        text: "PROFILE"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeLabel
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    Repeater {
        model: panel.profiles

        Item {
            id: option
            required property string modelData
            required property int index

            // 264 / 3: the labels start on a three-column grid, so the underline
            // travels with its label and no option reflows when the cursor moves.
            x: panel.pad + index * a.batteryOptionPitch
            y: panel.optionY
            width: a.batteryOptionPitch
            height: panel.underlineY + a.batteryUnderlineHeight - panel.optionY

            readonly property bool applied: panel.profile !== "" && panel.profile === modelData
            readonly property bool selected: index === panel.cursor

            Text {
                id: optionLabel
                width: parent.width
                text: option.modelData === "power-saver" ? "Saver"
                    : option.modelData === "balanced" ? "Balanced" : "Performance"
                // A profile the daemon is not running is muted; the selected one is
                // ink even before it is applied, because that is the one `↵` takes.
                color: option.applied || option.selected ? panel.a.textInk : panel.a.textMuted
                font.family: panel.a.fontSans
                font.pixelSize: panel.a.sizeSmall
                font.weight: Font.Medium
            }

            Rectangle {
                x: 0
                y: panel.underlineY - panel.optionY
                width: optionLabel.implicitWidth
                height: panel.a.batteryUnderlineHeight
                visible: option.selected
                color: panel.a.textInk
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: panel.profileRequested(option.modelData)
            }
        }
    }

    // ── the readouts ────────────────────────────────────────────────────────
    Repeater {
        model: panel.rows

        Item {
            id: row
            required property var modelData
            required property int index

            x: panel.pad
            y: panel.rowsY + index * panel.a.batteryRowPitch
            width: panel.contentWidth
            height: panel.a.batteryRowHeight

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: row.modelData.label
                color: panel.a.textInk
                font.family: panel.a.fontSans
                font.pixelSize: panel.a.sizeRow
            }

            Text {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                text: row.modelData.value
                color: panel.a.textInk
                font.family: panel.a.fontSans
                font.pixelSize: panel.a.sizeRow
            }

            Rectangle {
                y: panel.a.batteryRowRule
                width: parent.width
                height: panel.a.hairline
                color: panel.a.surfaceRaisedHigh
            }
        }
    }
}
