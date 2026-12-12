import QtQuick

// The brightness panel as 04 · Panels draws it (frame 73:12): the level on one
// line (label left, value right), the slider under it, a hairline, then one row
// per display that can be dimmed, the one the slider drives inverted.
//
// Sizes come from theme/scale.json (brightness block); the drawing solves to the
// frame:
//
//   width   312 = 264 of content + 2 × 24
//   height  199 = 2 × 24 + 16 + 20 + 3 + 17 + 1 + 8 + 2 × 42 + 2
//
// 199 is the frame's two-display case; the height follows the display count, so
// a single backlight (this laptop) draws 155 and a three-output desk 243.
//
// The panel reports what the user asked for — a level, a display — and the shell
// runs the command. It draws the level it is given, and while a drag is in
// progress it draws the drag.
Item {
    id: panel

    property bool shown: false

    // {"level": 60, "device": "intel_backlight", "max": 120000,
    //  "displays": [{"name", "connector", "label", "level", "max", "active"}]}
    property var state: ({})

    // The display a click selected; "" follows the machine's focused output.
    property string selected: ""

    signal levelRequested(int percent)
    signal displayRequested(string name)

    readonly property var a: Appearance

    readonly property int pad: a.brightnessPad
    readonly property int contentWidth: width - 2 * pad
    readonly property int headerBottom: pad + a.brightnessHeaderHeight
    readonly property int trackY: headerBottom + a.brightnessHeaderGap
    readonly property int ruleY: trackY + a.brightnessTrackHeight + a.brightnessRuleGap
    readonly property int rowsTop: ruleY + a.hairline + a.brightnessRowsGap

    readonly property var displays: state.displays || []
    readonly property int rows: Math.max(1, displays.length)

    // The row the slider drives: the selection if it still exists, else the
    // focused output, else the first one.
    readonly property var target: {
        const list = panel.displays
        if (panel.selected) {
            for (let i = 0; i < list.length; i++)
                if (list[i].name === panel.selected)
                    return list[i]
        }
        for (let i = 0; i < list.length; i++)
            if (list[i].active)
                return list[i]
        return list.length > 0 ? list[0] : ({})
    }

    readonly property int level: target.level === undefined ? 0 : target.level

    // -1 when nothing is being dragged; the track then follows the machine.
    property int dragLevel: -1
    readonly property int shownLevel: dragLevel >= 0 ? dragLevel : level

    // The preview outlives the release: logind takes a moment to answer, and
    // dropping the drag on mouse-up made the knob jump back for that moment. It
    // is cleared when the state agrees, or by the hold timer.
    onStateChanged: if (dragLevel >= 0 && Math.abs((target.level === undefined ? -100 : target.level) - dragLevel) <= 1) {
        dragLevel = -1
        hold.stop()
    }

    Timer {
        id: hold
        interval: a.brightnessSendMs * 6
        onTriggered: panel.dragLevel = -1
    }

    implicitWidth: a.brightnessWidth
    implicitHeight: rowsTop + rows * a.brightnessRowHeight + (rows - 1) * a.brightnessRowGap + pad

    // The level under a pointer, in the panel's own coordinates: the whole strip is
    // the target, so mx is clamped to the slider and the two ends are the clamped
    // ends of the knob's travel.
    //
    // It never answers below the shell's floor. The drag used to preview 0 at the
    // far left while the shell wrote 5, so the number read 0 for the round trip and
    // then jumped — two values for one gesture. The floor belongs to the panel too.
    function levelAt(mx) {
        const x = Math.max(0, Math.min(slider.width, mx))
        const percent = x <= a.brightnessKnob / 2 ? 0
            : x >= slider.width - a.brightnessKnob / 2 ? 100
            : Math.round(x / slider.width * 100)
        return Math.max(a.brightnessMin, percent)
    }

    // ── the card ────────────────────────────────────────────────────────────
    Rectangle {
        anchors.fill: parent
        radius: a.radiusXl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.textInk
    }

    // ── the level line ──────────────────────────────────────────────────────
    Text {
        x: panel.pad
        y: panel.pad
        width: panel.contentWidth
        height: a.brightnessHeaderHeight
        verticalAlignment: Text.AlignVCenter
        text: "BRIGHTNESS"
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
        height: a.brightnessHeaderHeight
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
        y: panel.trackY - (a.brightnessKnob - a.brightnessTrackHeight) / 2
        width: panel.contentWidth
        height: a.brightnessKnob

        // The sheet puts the knob's centre at the fraction of the *content*
        // width (80 % of 264 is 211, and that is where the frame ends the fill),
        // so only the two ends are clamped, where the knob would hang off.
        readonly property real knobX: Math.min(Math.max(width * panel.shownLevel / 100,
                                                        a.brightnessKnob / 2),
                                               width - a.brightnessKnob / 2)

        // The sheet's track is #C9CFC4 on paper: 1.38:1. The palette's
        // surface/line is #1D1F1E on this card — 1.04:1, invisible — so the
        // substitute is surface/raisedHigh at 1.21:1, the nearest step that still
        // reads as an empty track (the same pair the volume panel uses).
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width
            height: a.brightnessTrackHeight
            radius: a.radiusXs
            color: a.surfaceRaisedHigh
        }

        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: slider.knobX
            height: a.brightnessTrackHeight
            radius: a.radiusXs
            color: a.accent
        }

        Rectangle {
            x: slider.knobX - width / 2
            anchors.verticalCenter: parent.verticalCenter
            width: a.brightnessKnob
            height: a.brightnessKnob
            radius: a.radiusFull
            color: a.accent
        }

        MouseArea {
            anchors.fill: parent
            // The knob is 16 wide and the track is thin: the whole strip is the
            // target, not the 3 px line.
            anchors.margins: -a.spaceSm
            cursorShape: Qt.PointingHandCursor

            // mx is MouseArea-local; the margin the target extends by maps one to
            // the other, and the panel answers the level (with its floor).
            // A click is a drag of zero length: both send, so a pointed click sets
            // the level instead of previewing it and falling back.
            onPressed: (mouse) => {
                panel.dragLevel = panel.levelAt(mouse.x + a.spaceSm)
                panel.levelRequested(panel.dragLevel)
            }
            onPositionChanged: (mouse) => {
                if (!pressed) return
                panel.dragLevel = panel.levelAt(mouse.x + a.spaceSm)
                panel.levelRequested(panel.dragLevel)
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

    // ── the displays ────────────────────────────────────────────────────────
    Column {
        x: panel.pad
        y: panel.rowsTop
        width: panel.contentWidth
        spacing: a.brightnessRowGap

        Repeater {
            model: panel.displays

            Item {
                required property var modelData
                readonly property bool driven: modelData.name === panel.target.name

                width: parent.width
                height: a.brightnessRowHeight

                Rectangle {
                    anchors.fill: parent
                    radius: a.radiusLg
                    color: parent.driven ? a.accent : "transparent"
                }

                Text {
                    x: a.brightnessRowPad
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - 2 * a.brightnessRowPad - a.brightnessGlyph - a.spaceMd
                    elide: Text.ElideRight
                    text: modelData.label
                    color: parent.driven ? a.inkOnAccent : a.textInk
                    font.family: a.fontSans
                    font.pixelSize: a.sizeCaption
                }

                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: a.brightnessRowPad
                    anchors.verticalCenter: parent.verticalCenter
                    visible: parent.driven
                    text: "check"
                    color: a.inkOnAccent
                    font.family: a.fontIcons
                    font.pixelSize: a.brightnessGlyph
                    font.weight: Font.DemiBold
                }

                MouseArea {
                    anchors.fill: parent
                    cursorShape: parent.driven ? Qt.ArrowCursor : Qt.PointingHandCursor
                    enabled: !parent.driven
                    onClicked: panel.displayRequested(modelData.name)
                }
            }
        }
    }
}
