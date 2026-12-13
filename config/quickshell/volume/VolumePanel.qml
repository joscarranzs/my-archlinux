import QtQuick

// The volume panel as 04 · Panels draws it: the level on one line (label left,
// value right), the slider under it, a hairline, then one row per output with
// the active one inverted.
//
// Sizes come from theme/scale.json (volume block); the drawing solves to the
// frame:
//
//   width   312 = 264 of content + 2 × 24
//   height  243 = 2 × 24 + 16 + 20 + 3 + 17 + 1 + 8 + 3 × 42 + 2 × 2
//
// The panel reports what the user asked for — a level, an output — and the shell
// runs the command. It draws the level it is given, and while a drag is in
// progress it draws the drag.
Item {
    id: panel

    property bool shown: false

    // {"level": 65, "muted": false, "sink": "…", "sinks": [{"name", "label", "active"}]}
    property var state: ({})

    signal volumeRequested(int percent)
    signal sinkRequested(string name)

    readonly property var a: Appearance

    readonly property int pad: a.volumePad
    readonly property int contentWidth: width - 2 * pad
    readonly property int headerBottom: pad + a.volumeHeaderHeight
    readonly property int trackY: headerBottom + a.volumeHeaderGap
    readonly property int ruleY: trackY + a.volumeTrackHeight + a.volumeRuleGap
    readonly property int rowsTop: ruleY + a.hairline + a.volumeRowsGap
    readonly property int rowPitch: a.volumeRowHeight + a.volumeRowGap

    readonly property var sinks: state.sinks || []
    readonly property int rows: Math.max(1, sinks.length)
    readonly property int level: state.level === undefined ? 0 : state.level
    readonly property bool muted: state.muted === true

    // -1 when nothing is being dragged; the track then follows the machine.
    property int dragLevel: -1
    readonly property int shownLevel: dragLevel >= 0 ? dragLevel : level

    // The preview outlives the release: the machine takes a moment to answer, and
    // dropping the drag on mouse-up made the knob jump back to the old level for
    // that moment. It is cleared when the state agrees, or by the hold timer.
    onStateChanged: if (dragLevel >= 0 && Math.abs((state.level === undefined ? -100 : state.level) - dragLevel) <= 1) {
        dragLevel = -1
        hold.stop()
    }

    Timer {
        id: hold
        interval: a.volumeSendMs * 6
        onTriggered: panel.dragLevel = -1
    }

    implicitWidth: a.volumeWidth
    implicitHeight: rowsTop + rows * a.volumeRowHeight + (rows - 1) * a.volumeRowGap + pad

    // ── the card ────────────────────────────────────────────────────────────
    Rectangle {
        anchors.fill: parent
        radius: a.radiusXl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.textInk
    }

    // ── the level line ──────────────────────────────────────────────────────
    // The number is always the level, muted or not: it is the level that comes
    // back when the sink unmutes, and replacing it with a word was hiding it.
    // Mute is said in the label, which is the row's state, not its value.
    Text {
        x: panel.pad
        y: panel.pad
        width: panel.contentWidth
        height: a.volumeHeaderHeight
        verticalAlignment: Text.AlignVCenter
        text: panel.muted ? "VOLUME · MUTED" : "VOLUME"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    Text {
        x: panel.pad
        y: panel.pad
        width: panel.contentWidth
        height: a.volumeHeaderHeight
        horizontalAlignment: Text.AlignRight
        verticalAlignment: Text.AlignVCenter
        text: panel.shownLevel
        color: a.textInk
        font.family: a.fontMono
        font.pixelSize: a.sizeCaption
    }

    // ── the slider ──────────────────────────────────────────────────────────
    Item {
        id: slider
        x: panel.pad
        y: panel.trackY - (a.volumeKnob - a.volumeTrackHeight) / 2
        width: panel.contentWidth
        height: a.volumeKnob

        readonly property real travel: width - a.volumeKnob
        // The sheet puts the knob's centre at the fraction of the *content*
        // width (65 % of 264 is 172, and that is where the frame draws it), so
        // only the two ends are clamped, where the knob would hang off the track.
        readonly property real knobX: Math.min(Math.max(width * panel.shownLevel / 100,
                                                        a.volumeKnob / 2),
                                               width - a.volumeKnob / 2)

        // The sheet's track is #C9CFC4 on paper: 1.38:1. The palette's
        // surface/line is #1D1F1E on this card — 1.04:1, invisible — so the
        // substitute is surface/raisedHigh at 1.21:1, the nearest step that still
        // reads as an empty track.
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width
            height: a.volumeTrackHeight
            radius: a.radiusXs
            color: a.surfaceRaisedHigh
        }

        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: slider.knobX
            height: a.volumeTrackHeight
            radius: a.radiusXs
            // Muted dims the level instead of hiding it: the fill still says how
            // far the sink is set, and the label says why nothing comes out.
            color: panel.muted ? a.textMuted : a.accent
        }

        Rectangle {
            x: slider.knobX - width / 2
            anchors.verticalCenter: parent.verticalCenter
            width: a.volumeKnob
            height: a.volumeKnob
            radius: a.radiusFull
            color: panel.muted ? a.textMuted : a.accent
        }

        MouseArea {
            anchors.fill: parent
            // The knob is 16 wide and the track is thin: the whole strip is the
            // target, not the 3 px line.
            anchors.margins: -a.spaceSm
            cursorShape: Qt.PointingHandCursor

            // mx is MouseArea-local; the margin the target extends by maps one to
            // the other. The ends are the clamped ends of the knob's travel.
            function levelAt(mx) {
                const x = Math.max(0, Math.min(slider.width, mx + a.spaceSm))
                if (x <= a.volumeKnob / 2)
                    return 0
                if (x >= slider.width - a.volumeKnob / 2)
                    return 100
                return Math.round(x / slider.width * 100)
            }

            // A click is a drag of zero length: both send, so a pointed click sets
            // the level instead of previewing it and falling back.
            onPressed: (mouse) => {
                panel.dragLevel = levelAt(mouse.x)
                panel.volumeRequested(panel.dragLevel)
            }
            onPositionChanged: (mouse) => {
                if (!pressed) return
                panel.dragLevel = levelAt(mouse.x)
                panel.volumeRequested(panel.dragLevel)
            }
            onReleased: hold.restart()
            onCanceled: hold.restart()
        }
    }

    // ── the rule ────────────────────────────────────────────────────────────
    Rectangle {
        x: panel.pad
        y: panel.ruleY
        width: panel.contentWidth
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── the outputs ─────────────────────────────────────────────────────────
    Column {
        x: panel.pad
        y: panel.rowsTop
        width: panel.contentWidth
        spacing: a.volumeRowGap

        Repeater {
            model: panel.sinks

            Item {
                required property var modelData

                width: parent.width
                height: a.volumeRowHeight

                Rectangle {
                    anchors.fill: parent
                    radius: a.radiusLg
                    color: modelData.active ? a.accent : "transparent"
                }

                Text {
                    x: a.volumeRowPad
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - 2 * a.volumeRowPad - a.volumeGlyph - a.spaceMd
                    elide: Text.ElideRight
                    text: modelData.label
                    color: modelData.active ? a.inkOnAccent : a.textInk
                    font.family: a.fontSans
                    font.pixelSize: a.sizeCaption
                }

                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: a.volumeRowPad
                    anchors.verticalCenter: parent.verticalCenter
                    visible: modelData.active
                    text: "check"
                    color: a.inkOnAccent
                    font.family: a.fontIcons
                    font.pixelSize: a.volumeGlyph
                    font.weight: Font.DemiBold
                }

                MouseArea {
                    anchors.fill: parent
                    cursorShape: modelData.active ? Qt.ArrowCursor : Qt.PointingHandCursor
                    enabled: !modelData.active
                    onClicked: panel.sinkRequested(modelData.name)
                }
            }
        }
    }
}
