import QtQuick

// The bluetooth panel as 04 · Panels draws it (frame 86:2): DEVICES with the
// adapter glyph on the right, a hairline, then one row per device — the glyph, the
// name, and a check in the fixed right slot when the device is up.
//
//   width   312 = 264 of content + 2 × 24
//   height  263 = 2 × 24 + 16 + 15 + 1 + 8 + 4 × 42 + 3 × 2 + 1
//
// The frame's own sum is one pixel short of its card, the same 1 px the outer border
// takes in the drawing; the grid is what the panel follows, so a row added later
// still lands on the same rhythm.
//
// The rows come straight from the adapter (Quickshell.Bluetooth), or from a plain
// array of the same shape when a test renders the panel without a radio, so the
// drawing is a function of the model and nothing else.
Item {
    id: panel

    // The adapter's device model, or an array of {name, connected, paired, state}.
    property var devices: []
    property int cursor: 0
    property bool discovering: false
    property bool radio: true

    signal connectRequested(string address)
    signal discoverRequested()

    readonly property var a: Appearance
    readonly property int pad: a.bluetoothPad
    readonly property int contentWidth: width - 2 * pad
    readonly property int ruleY: pad + a.bluetoothHeaderHeight + a.bluetoothRuleGap
    readonly property int rowsTop: ruleY + a.hairline + a.bluetoothRowsGap

    readonly property int visibleRows: Math.max(1, Math.min(a.bluetoothMaxRows, listView.count))
    readonly property int listHeight: visibleRows * a.bluetoothRowHeight + (visibleRows - 1) * a.bluetoothRowGap

    implicitWidth: a.bluetoothWidth
    implicitHeight: rowsTop + listHeight + pad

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
        height: a.bluetoothHeaderHeight

        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: "DEVICES"
            color: a.textMuted
            font.family: a.fontSans
            font.pixelSize: a.sizeMicro
            font.weight: Font.Medium
            font.letterSpacing: a.trackingLabel
        }

        // The glyph is the discovery switch: ink while the adapter is looking, muted
        // while it is not, the same cue the wifi header uses.
        Item {
            id: discoverButton
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            width: a.bluetoothGlyph
            height: a.bluetoothGlyph

            Text {
                anchors.centerIn: parent
                text: "bluetooth"
                color: panel.discovering ? a.textInk : a.textMuted
                font.family: a.fontIcons
                font.pixelSize: a.bluetoothGlyph
                font.weight: Font.DemiBold
            }

            MouseArea {
                anchors.fill: parent
                anchors.margins: -a.spaceXs
                cursorShape: Qt.PointingHandCursor
                onClicked: panel.discoverRequested()
            }
        }
    }

    Rectangle {
        x: panel.pad
        y: panel.ruleY
        width: panel.contentWidth
        height: a.hairline
        color: a.surfaceRaisedHigh
    }

    // ── the devices ─────────────────────────────────────────────────────────
    ListView {
        id: listView
        x: panel.pad
        y: panel.rowsTop
        width: panel.contentWidth
        height: panel.listHeight
        clip: true
        spacing: a.bluetoothRowGap
        model: panel.devices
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
            height: a.bluetoothRowHeight

            readonly property bool selected: index === panel.cursor
            readonly property bool active: modelData.connected === true

            Rectangle {
                anchors.fill: parent
                radius: a.radiusLg
                color: row.selected ? a.accent : "transparent"
            }

            Text {
                x: a.bluetoothRowPad
                anchors.verticalCenter: parent.verticalCenter
                width: a.bluetoothGlyph
                horizontalAlignment: Text.AlignHCenter
                text: "bluetooth"
                color: row.selected ? a.inkOnAccent : a.textInk
                font.family: a.fontIcons
                font.pixelSize: a.bluetoothGlyph
                font.weight: Font.DemiBold
            }

            Text {
                x: a.bluetoothTextX
                anchors.verticalCenter: parent.verticalCenter
                width: row.width - a.bluetoothTextX - a.bluetoothCheckInset - a.bluetoothGlyph
                elide: Text.ElideRight
                text: modelData.name === "" ? modelData.address : modelData.name
                color: row.selected ? a.inkOnAccent : a.textInk
                font.family: a.fontSans
                font.pixelSize: a.sizeCaption
            }

            Text {
                x: row.width - a.bluetoothCheckInset - a.bluetoothGlyph / 2
                anchors.verticalCenter: parent.verticalCenter
                visible: row.active
                text: "check"
                color: row.selected ? a.inkOnAccent : a.textInk
                font.family: a.fontIcons
                font.pixelSize: a.bluetoothGlyph
                font.weight: Font.DemiBold
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: row.active ? Qt.ArrowCursor : Qt.PointingHandCursor
                onClicked: if (!row.active) panel.connectRequested(modelData.address)
            }
        }

        // One row of state when there is nothing to pick.
        Item {
            visible: listView.count === 0
            width: listView.width
            height: a.bluetoothRowHeight

            Text {
                x: a.bluetoothRowPad
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width - 2 * a.bluetoothRowPad
                elide: Text.ElideRight
                text: !panel.radio ? "Bluetooth is off"
                    : panel.discovering ? "Searching…"
                    : "No devices"
                color: a.textMuted
                font.family: a.fontSans
                font.pixelSize: a.sizeCaption
            }
        }
    }
}
