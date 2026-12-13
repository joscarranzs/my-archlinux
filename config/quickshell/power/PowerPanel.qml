import QtQuick

// The session and power panel, as 07 · Session & Power draws it (frame 137:27,
// 320 × 364).
//
//   header   SESSION left, the machine's uptime right, both on the 24 pad
//   320      = 272 of content + 2 × 24, and 364 = 24 + 16 + 16 + 1 + 18
//              + 3 × 44 + 22 + 23 + 1 + 18 + 22 + 22 + 1 + 11 + 22 + 15
//
// Five rows on a 44 pitch — lock, log out, suspend, restart — then a rule and the
// shut-down row on its own, then a second rule and the keyboard legend. The tag on
// each row's right rail states what the row costs, not what it does: the panel
// already says "Suspend" once, and a row whose tag repeated the label would be ink
// spent on nothing.
//
// The card takes its data as one property and emits intent as a signal: no
// service, no process, no timer, so the probe can render it from fixtures.
Item {
    id: panel

    // {uptime, windows, apps, battery, kernel} — formatted by power-state.py.
    property var state: ({})
    property int cursor: 0

    signal requested(string action)

    readonly property var a: Appearance
    readonly property int pad: a.powerPad
    readonly property int contentWidth: width - 2 * pad

    readonly property int ruleY: pad + a.powerHeaderHeight + a.powerRuleGap
    readonly property int rowsY: ruleY + a.hairline + a.powerRowsGap
    // The rule between Restart and Shut down: the destructive action is set apart
    // from the ones that only cost a session.
    readonly property int groupRuleY: rowsY + 3 * a.powerRowPitch + a.powerRowHeight
        + a.powerGroupRuleGap
    readonly property int footerRuleY: groupRuleY + a.hairline + a.powerGroupGap
        + a.powerRowHeight + a.powerFooterRuleGap
    readonly property int footerY: footerRuleY + a.hairline + a.powerFooterGap

    implicitWidth: a.powerWidth
    implicitHeight: footerY + a.powerKeyHeight + a.powerPadBottom

    // No card in this panel scrolls, so the list is a plain array and the wheel is
    // the keyboard's own `next`/`prev`.
    readonly property var rows: [
        { glyph: "lock", label: "Lock", action: "lock", tag: "SCREEN OFF" },
        { glyph: "logout", label: "Log out", action: "logout", tag: panel.state.windows || "" },
        { glyph: "bedtime", label: "Suspend", action: "suspend", tag: panel.state.battery || "" },
        { glyph: "restart_alt", label: "Restart", action: "restart", tag: panel.state.kernel || "" },
        { glyph: "power_settings_new", label: "Shut down", action: "shutdown",
          tag: panel.state.apps || "", danger: true }
    ]

    readonly property var legend: [
        { key: "↑↓", label: "select" },
        { key: "⏎", label: "run" },
        { key: "Esc", label: "close" }
    ]

    // Absolute, off the frame: the four session rows share one pitch and the fifth
    // starts after the group rule, 19 px under it.
    function rowY(index) {
        return index < 4 ? rowsY + index * a.powerRowPitch
            : groupRuleY + a.hairline + a.powerGroupGap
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
        height: a.powerHeaderHeight
        verticalAlignment: Text.AlignVCenter
        text: "SESSION"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeLabel
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    // The uptime is the machine's, not the session's: it counts the same boot the
    // shut-down row would end.
    Text {
        anchors.right: parent.right
        anchors.rightMargin: panel.pad
        y: panel.pad
        height: a.powerHeaderHeight
        verticalAlignment: Text.AlignVCenter
        text: panel.state.uptime || ""
        color: a.textMuted
        font.family: a.fontMono
        font.pixelSize: a.sizeHint
        font.letterSpacing: a.trackingHint
    }

    Rectangle {
        x: panel.pad
        y: panel.ruleY
        width: panel.contentWidth
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── the rows ────────────────────────────────────────────────────────────
    Repeater {
        model: panel.rows

        Item {
            id: row
            required property var modelData
            required property int index

            x: panel.pad
            y: panel.rowY(index)
            width: panel.contentWidth
            height: panel.a.powerRowHeight

            readonly property bool selected: index === panel.cursor
            readonly property bool danger: modelData.danger === true
            // The run is measured off the font: Material fills its em unevenly, so
            // one pixel size for five glyphs draws five weights.
            readonly property real optics: (panel.a.iconOptics || {})[modelData.glyph] || 1

            // The band is the cursor and the hover, the same one the monitor and
            // wifi rows draw: an overlay of 8 % ink under the pointer, the ink fill
            // under the keyboard.
            Rectangle {
                anchors.fill: parent
                radius: panel.a.radiusLg
                color: row.selected ? panel.a.accent : panel.a.textInk
                opacity: row.selected ? 1 : (area.containsMouse ? 0.08 : 0)

                Behavior on opacity {
                    NumberAnimation {
                        duration: panel.a.motionFast
                        // A named easing: a bound bezier curve silently animates
                        // linearly on this build.
                        easing.type: Easing.OutQuint
                    }
                }
            }

            Text {
                width: panel.a.powerGlyph
                height: row.height
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: row.modelData.glyph
                color: row.selected ? panel.a.inkOnAccent
                    : (row.danger ? panel.a.danger : panel.a.textInk)
                font.family: panel.a.fontIcons
                font.pixelSize: Math.round(panel.a.powerGlyph * row.optics)
                font.weight: Font.DemiBold
            }

            Text {
                id: label
                x: panel.a.powerGlyph + panel.a.powerTextGap
                anchors.verticalCenter: parent.verticalCenter
                width: Math.max(0, row.width - x
                    - (tagRow.visible ? tagRow.width + panel.a.powerTextGap : 0))
                text: row.modelData.label
                elide: Text.ElideRight
                color: row.selected ? panel.a.inkOnAccent
                    : (row.danger ? panel.a.danger : panel.a.textInk)
                font.family: panel.a.fontSans
                font.pixelSize: panel.a.sizeRow
            }

            // The right rail: what the row costs.
            Text {
                id: tagRow
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                text: row.modelData.tag || ""
                visible: text !== ""
                color: row.selected ? panel.a.inkOnAccent
                    : (row.danger ? panel.a.danger : panel.a.textMuted)
                font.family: panel.a.fontSans
                font.pixelSize: panel.a.sizeOverline
                font.weight: Font.Medium
                font.letterSpacing: panel.a.trackingTag
            }

            MouseArea {
                id: area
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: panel.requested(row.modelData.action)
            }
        }
    }

    // ── the rules ───────────────────────────────────────────────────────────
    Rectangle {
        x: panel.pad
        y: panel.groupRuleY
        width: panel.contentWidth
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    Rectangle {
        x: panel.pad
        y: panel.footerRuleY
        width: panel.contentWidth
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── the legend ──────────────────────────────────────────────────────────
    // Three key/label pairs centred as one group; the cap is sized from its own
    // glyph, because "↑↓" and "Esc" are not the same width.
    Row {
        y: panel.footerY
        anchors.horizontalCenter: parent.horizontalCenter
        height: panel.a.powerKeyHeight
        spacing: panel.a.powerLegendGap

        Repeater {
            model: panel.legend

            Row {
                id: entry
                required property var modelData
                height: panel.a.powerKeyHeight
                spacing: panel.a.powerKeyGap

                Rectangle {
                    width: keyLabel.implicitWidth + 2 * panel.a.powerKeyPad
                    height: panel.a.powerKeyHeight
                    radius: panel.a.radiusSm
                    color: "transparent"
                    border.width: panel.a.hairline
                    border.color: panel.a.surfaceRaisedHigh

                    Text {
                        id: keyLabel
                        anchors.centerIn: parent
                        text: entry.modelData.key
                        color: panel.a.textInk
                        font.family: panel.a.fontMono
                        font.pixelSize: panel.a.sizeSmall
                    }
                }

                Text {
                    y: Math.round((entry.height - implicitHeight) / 2)
                    text: entry.modelData.label
                    color: panel.a.textMuted
                    font.family: panel.a.fontSans
                    font.pixelSize: panel.a.sizeMicro
                    font.weight: Font.Medium
                    font.letterSpacing: panel.a.trackingHint
                }
            }
        }
    }
}
