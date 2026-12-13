import QtQuick
import QtQuick.Shapes

// The wifi panel as 04 · Panels draws it: one card, four states.
//
//   list        312 × 263 with four rows: NETWORKS, the rescan glyph, a hairline,
//               then one row per network — the selected one inverted, a drawn
//               four-bar signal, the SSID, and check / lock in fixed right slots.
//   password    312 × 209: back chevron + SSID, hairline, PASSWORD, the pill field,
//               CONNECT.
//   connecting  312 × 222: the same stack, the field read-only, then the spinner,
//               "Connecting to …" and the indeterminate bar.
//   error       312 × 228: the same stack with the field in signal/red, the message
//               and CONNECT again.
//
// Sizes come from theme/scale.json (wifi block). The frame's own sums:
//
//   list        24 + 16 + 15 + 1 + 8 + 4×42 + 3×2 + 24 = 262 (the frame says 263)
//   password    149 + 35 + 24 = 208 (209)
//   connecting  193 + 4 + 24   = 221 (222)
//   error       168 + 35 + 24  = 227 (228)
//
// Every one is a pixel short of its frame, the same 1 px the outer border takes in
// the drawing; the grid is what the panel follows, so a row or a state added later
// still lands on the same rhythm.
//
// A network the machine has no profile for gets the field; one it knows connects
// straight away, so the field is not drawn there (withField) and the status stack
// moves up to the label's line instead of leaving a 94 px hole.
//
// There is no disconnect and no forget anywhere in here: on a machine whose only
// uplink is wifi, those are one click from a locked door.
Item {
    id: panel

    // ── what the shell drives ───────────────────────────────────────────────
    property string view: "list"      // list · password · connecting · error
    property var state: ({})
    property int cursor: 0
    property string target: ""        // the SSID the field and the spinner belong to
    property string password: ""
    property string failure: ""       // the error line under the field
    property bool withField: true     // the stack carried a password field
    property bool scanning: false

    signal connectRequested(string ssid)
    signal submitRequested(string ssid, string psk)
    signal rescanRequested()
    signal backRequested()
    signal passwordEdited(string text)

    readonly property var a: Appearance
    readonly property var networks: state.networks || []
    readonly property bool radio: state.radio !== false
    readonly property bool hasRows: networks.length > 0

    // The shell moves the keyboard with the state; the field is the only thing in
    // here that types.
    readonly property bool fieldActive: input.activeFocus
    function focusField() {
        input.forceActiveFocus()
    }

    // ── the shared grid ─────────────────────────────────────────────────────
    readonly property int pad: a.wifiPad
    readonly property int contentWidth: width - 2 * pad
    readonly property int ruleY: pad + a.wifiHeaderHeight + a.wifiRuleGap
    readonly property int rowsTop: ruleY + a.hairline + a.wifiRowsGap
    readonly property int visibleRows: Math.max(1, Math.min(a.wifiMaxRows, networks.length))
    readonly property int listHeight: visibleRows * a.wifiRowHeight + (visibleRows - 1) * a.wifiRowGap

    // The status block sits under the field when there is one, and takes the
    // label's line when there is not. With the field the frame's own y stands
    // (the bar at 193); without it the block follows the gap tokens.
    readonly property int statusY: withField ? a.wifiButtonY : a.wifiLabelY
    readonly property int progressY: withField ? a.wifiProgressY
        : statusY + a.wifiSpinner + a.spaceLg

    implicitWidth: a.wifiWidth

    implicitHeight: {
        if (view === "list")
            return rowsTop + listHeight + pad
        if (view === "connecting")
            return progressY + a.wifiProgressHeight + pad
        if (view === "error")
            return (withField ? a.wifiErrorButtonY : a.wifiLabelY + a.sizeCaption + a.spaceLg)
                + a.wifiButtonHeight + pad
        return a.wifiButtonY + a.wifiButtonHeight + pad
    }

    // ── the card ────────────────────────────────────────────────────────────
    Rectangle {
        anchors.fill: parent
        radius: a.radiusXl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.textInk
    }

    // ── the header, shared by every state ───────────────────────────────────
    Item {
        id: header
        x: panel.pad
        y: panel.pad
        width: panel.contentWidth
        height: a.wifiHeaderHeight

        // list: a micro label on the left, the rescan glyph on the right.
        Text {
            anchors.verticalCenter: parent.verticalCenter
            visible: panel.view === "list"
            text: "NETWORKS"
            color: a.textMuted
            font.family: a.fontSans
            font.pixelSize: a.sizeMicro
            font.weight: Font.Medium
            font.letterSpacing: a.trackingLabel
        }

        Item {
            id: rescanButton
            visible: panel.view === "list"
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            width: a.wifiGlyph
            height: a.wifiGlyph

            Text {
                anchors.centerIn: parent
                text: "wifi"
                color: panel.scanning ? a.textMuted : a.textInk
                font.family: a.fontIcons
                font.pixelSize: a.wifiGlyph
                font.weight: Font.DemiBold
            }

            MouseArea {
                anchors.fill: parent
                anchors.margins: -a.spaceXs
                cursorShape: Qt.PointingHandCursor
                onClicked: panel.rescanRequested()
            }
        }

        // password / connecting / error: back chevron, then the network's name.
        Item {
            id: backButton
            visible: panel.view !== "list"
            x: 0
            anchors.verticalCenter: parent.verticalCenter
            width: a.wifiGlyph
            height: a.wifiGlyph

            Text {
                anchors.centerIn: parent
                text: "chevron_left"
                color: a.textInk
                font.family: a.fontIcons
                font.pixelSize: a.wifiGlyph
                font.weight: Font.DemiBold
            }

            MouseArea {
                anchors.fill: parent
                anchors.margins: -a.spaceXs
                cursorShape: Qt.PointingHandCursor
                onClicked: panel.backRequested()
            }
        }

        Text {
            visible: panel.view !== "list"
            x: a.wifiTitleX - panel.pad
            width: parent.width - x
            elide: Text.ElideRight
            anchors.verticalCenter: parent.verticalCenter
            text: panel.target
            color: a.textInk
            font.family: a.fontSans
            font.pixelSize: a.sizeCaption
            font.weight: Font.Medium
        }
    }

    // The hairline is part of every state; the title row sits on it, so it is
    // drawn from the same y.
    Rectangle {
        x: panel.pad
        y: panel.ruleY
        width: panel.contentWidth
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── list ────────────────────────────────────────────────────────────────
    ListView {
        id: listView
        x: panel.pad
        y: panel.rowsTop
        width: panel.contentWidth
        height: panel.listHeight
        visible: panel.view === "list"
        clip: true
        spacing: a.wifiRowGap
        model: panel.networks
        boundsBehavior: Flickable.StopAtBounds
        interactive: false

        // The cursor is the keyboard's and the wheel's; the view follows it.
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
            height: a.wifiRowHeight

            readonly property bool selected: index === panel.cursor
            readonly property bool active: modelData.active === true
            readonly property bool secure: modelData.secure === true
            readonly property int signal: modelData.signal === undefined ? 0 : modelData.signal

            Rectangle {
                anchors.fill: parent
                radius: a.radiusLg
                color: row.selected ? a.accent : "transparent"
            }

            // ── signal, four drawn bars ─────────────────────────────────────
            // The icon font publishes three wifi steps, so a 42 % and a 64 % link
            // would draw the same glyph; four bars carry the level instead.
            Item {
                id: bars
                x: a.wifiRowPad
                anchors.verticalCenter: parent.verticalCenter
                width: a.wifiGlyph
                height: a.wifiGlyph

                readonly property int filled: Math.max(1, Math.min(a.wifiBarHeights.length,
                                                                   Math.ceil(row.signal / (100 / a.wifiBarHeights.length))))

                Repeater {
                    model: a.wifiBarHeights

                    Rectangle {
                        required property int index
                        required property var modelData

                        x: index * (a.wifiBarWidth + a.wifiBarGap)
                        width: a.wifiBarWidth
                        height: modelData
                        anchors.bottom: parent.bottom
                        // Filled bars are the row's ink; empty ones take the palette's
                        // "empty slot" tone — surface/raisedHigh on the card, the muted
                        // ink on the inverted row, where a 14 % wash of ink vanished
                        // and every network read as full strength.
                        color: index < bars.filled
                            ? (row.selected ? a.inkOnAccent : a.textInk)
                            : (row.selected ? a.textMuted : a.surfaceRaisedHigh)
                    }
                }
            }

            Text {
                x: a.wifiTextX
                anchors.verticalCenter: parent.verticalCenter
                width: row.width - a.wifiTextX - a.wifiLockInset - a.wifiGlyph
                elide: Text.ElideRight
                text: modelData.ssid
                color: row.selected ? a.inkOnAccent : a.textInk
                font.family: a.fontSans
                font.pixelSize: a.sizeCaption
            }

            // check: this is the network that is up. lock / lock_open: its security.
            Text {
                x: row.width - a.wifiCheckInset - a.wifiGlyph / 2
                anchors.verticalCenter: parent.verticalCenter
                visible: row.active
                text: "check"
                color: row.selected ? a.inkOnAccent : a.textInk
                font.family: a.fontIcons
                font.pixelSize: a.wifiGlyph
                font.weight: Font.DemiBold
            }

            Text {
                x: row.width - a.wifiLockInset - a.wifiGlyph / 2
                anchors.verticalCenter: parent.verticalCenter
                text: row.secure ? "lock" : "lock_open"
                color: row.selected ? a.inkOnAccent : a.textMuted
                font.family: a.fontIcons
                font.pixelSize: a.wifiGlyph
                font.weight: Font.DemiBold
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: row.active ? Qt.ArrowCursor : Qt.PointingHandCursor
                onClicked: if (!row.active) panel.connectRequested(modelData.ssid)
            }
        }

        // One row of state when there is nothing to pick: the radio is off, or the
        // machine has not seen an AP yet.
        Item {
            visible: !panel.hasRows
            width: listView.width
            height: a.wifiRowHeight

            Text {
                x: a.wifiRowPad
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width - 2 * a.wifiRowPad
                elide: Text.ElideRight
                text: !panel.radio ? "Wi-Fi is off"
                    : panel.scanning ? "Scanning…"
                    : "No networks in range"
                color: a.textMuted
                font.family: a.fontSans
                font.pixelSize: a.sizeCaption
            }
        }
    }

    // ── password / connecting / error ───────────────────────────────────────
    Text {
        visible: panel.view !== "list" && panel.withField
        x: panel.pad
        y: a.wifiLabelY
        height: a.sizeMicro + a.spaceXs
        verticalAlignment: Text.AlignVCenter
        text: "PASSWORD"
        color: a.textMuted
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: a.trackingLabel
    }

    Rectangle {
        id: field
        visible: panel.view !== "list" && panel.withField
        x: panel.pad
        y: a.wifiInputY
        width: panel.contentWidth
        height: a.wifiInputHeight
        radius: a.radiusFull
        color: "transparent"
        border.width: panel.view === "password" && input.activeFocus ? a.border : a.hairline
        border.color: panel.view === "error" ? a.danger : a.textInk

        // Editing: a real field, with the theme's caret. It stays editable in the
        // error view too — a rejected password on a *known* network has no other way
        // in, since choosing the network again takes the same path.
        TextInput {
            id: input
            visible: panel.view === "password" || panel.view === "error"
            x: a.wifiFieldPad
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width - 2 * a.wifiFieldPad
            text: panel.password
            echoMode: TextInput.Password
            passwordCharacter: "•"
            focus: panel.view === "password" || panel.view === "error"
            color: a.textInk
            selectionColor: a.accent
            selectedTextColor: a.inkOnAccent
            font.family: a.fontSans
            font.pixelSize: a.sizeCaption
            selectByMouse: true
            onTextEdited: panel.passwordEdited(text)
            onAccepted: panel.submitRequested(panel.target, text)

            // The field owns the keyboard while it is up, so Escape has to be
            // handled here and not only in the window's key handler.
            Keys.onEscapePressed: panel.backRequested()

            cursorDelegate: Rectangle {
                width: a.hairline
                height: a.sizeCaption + a.spaceXs
                color: a.textInk
            }
        }

        // Connecting keeps the field's drawing but not its input: the attempt is
        // running, and retyping into it would be a second one.
        Text {
            visible: panel.view === "connecting"
            x: a.wifiFieldPad
            anchors.verticalCenter: parent.verticalCenter
            text: "•".repeat(panel.password.length)
            color: a.textInk
            font.family: a.fontSans
            font.pixelSize: a.sizeCaption
        }
    }

    // ── connecting: the ring, the line, the indeterminate bar ───────────────
    Item {
        id: status
        visible: panel.view === "connecting"
        x: panel.pad
        y: panel.statusY
        width: panel.contentWidth
        height: a.wifiSpinner

        // Ring / track + arc, from the sheet's own primitive: the track at 14 % ink,
        // the arc from 12 o'clock clockwise.
        Shape {
            id: ring
            width: a.wifiSpinner
            height: a.wifiSpinner
            antialiasing: true

            ShapePath {
                strokeColor: Qt.rgba(a.textInk.r, a.textInk.g, a.textInk.b, 0.14)
                strokeWidth: 2.5
                fillColor: "transparent"
                PathAngleArc {
                    centerX: a.wifiSpinner / 2
                    centerY: a.wifiSpinner / 2
                    radiusX: a.wifiSpinner / 2 - 1.25
                    radiusY: a.wifiSpinner / 2 - 1.25
                    startAngle: 0
                    sweepAngle: 360
                }
            }

            ShapePath {
                strokeColor: a.textInk
                strokeWidth: 2.5
                fillColor: "transparent"
                capStyle: ShapePath.RoundCap
                PathAngleArc {
                    centerX: a.wifiSpinner / 2
                    centerY: a.wifiSpinner / 2
                    radiusX: a.wifiSpinner / 2 - 1.25
                    radiusY: a.wifiSpinner / 2 - 1.25
                    startAngle: -90
                    sweepAngle: 90
                }
            }

            RotationAnimator on rotation {
                from: 0
                to: 360
                duration: a.wifiSpinMs
                loops: Animation.Infinite
                running: panel.view === "connecting"
            }
        }

        Text {
            x: a.wifiStatusX - panel.pad
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width - (a.wifiStatusX - panel.pad)
            elide: Text.ElideRight
            text: "Connecting to " + panel.target
            color: a.textMuted
            font.family: a.fontSans
            font.pixelSize: a.sizeMicro
            font.weight: Font.Medium
            font.letterSpacing: a.trackingValue
        }
    }

    Item {
        id: progress
        visible: panel.view === "connecting"
        x: panel.pad
        y: panel.progressY
        width: panel.contentWidth
        height: a.wifiProgressHeight
        clip: true

        Rectangle {
            anchors.fill: parent
            radius: a.radiusXs
            color: a.surfaceRaisedHigh
        }

        Rectangle {
            id: segment
            width: a.wifiSegment
            height: parent.height
            radius: a.radiusXs
            color: a.textInk

            property real phase: 0
            x: -width + (progress.width + width) * phase

            NumberAnimation on phase {
                from: 0
                to: 1
                duration: Appearance.wifiSweepMs
                loops: Animation.Infinite
                running: panel.view === "connecting"
            }
        }
    }

    // ── error: one line, and the same action again ──────────────────────────
    Text {
        visible: panel.view === "error"
        x: panel.pad
        y: panel.withField ? a.wifiMessageY : a.wifiLabelY
        width: panel.contentWidth
        elide: Text.ElideRight
        text: panel.failure
        color: a.danger
        font.family: a.fontSans
        font.pixelSize: a.sizeMicro
    }

    // ── the action ──────────────────────────────────────────────────────────
    Item {
        id: action
        visible: panel.view === "password" || panel.view === "error"
        x: panel.pad + panel.contentWidth - a.wifiButtonWidth
        y: panel.view === "error"
            ? (panel.withField ? a.wifiErrorButtonY : a.wifiLabelY + a.sizeCaption + a.spaceLg)
            : a.wifiButtonY
        width: a.wifiButtonWidth
        height: a.wifiButtonHeight

        Rectangle {
            anchors.fill: parent
            radius: a.radiusFull
            color: a.accent
        }

        Text {
            x: a.wifiButtonTextPad
            anchors.verticalCenter: parent.verticalCenter
            text: "CONNECT"
            color: a.inkOnAccent
            font.family: a.fontSans
            font.pixelSize: a.sizeLabel
            font.weight: Font.Medium
            font.letterSpacing: a.trackingLabel
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: panel.submitRequested(panel.target, panel.password)
        }
    }
}
