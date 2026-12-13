import QtQuick
import Quickshell
import Quickshell.Widgets

// The launcher as the sheet draws it: a ruled index of the installed apps on the
// left, the selected app's file on the right, the query inverted at the top and
// the key legend at the bottom. Every value is a token; the geometry is the
// sheet's own (728 × 400, 24 px pads, 36 px rows) so the surface can be diffed
// against the design without re-deriving a single number.
//
// The panel owns search, selection and the keyboard. It reports the app it wants
// launched and nothing else: running the command is the shell's job.
Item {
    id: panel

    property var apps: []
    property var results: []
    property int cursor: 0
    property string query: ""
    property bool shown: false

    signal launchRequested(var app)
    signal closeRequested()

    readonly property int pad: 24
    readonly property int headerY: 24
    readonly property int queryY: 52
    readonly property int queryH: 44
    readonly property int ruleY: 108
    readonly property int listX: 24
    readonly property int listW: 424
    readonly property int listTop: 116
    readonly property int rowH: 36
    readonly property int rows: 6
    readonly property int dividerX: 456
    readonly property int detailX: 464
    readonly property int detailW: 240
    readonly property int footRuleY: 348
    readonly property int keyY: 364
    readonly property int keyH: 22

    readonly property var current: results.length > 0 && cursor >= 0 && cursor < results.length
        ? results[cursor] : null

    onAppsChanged: if (shown) refilter()
    onShownChanged: if (shown) reset()

    function reset() {
        cursor = 0
        query = ""
        field.text = ""
        refilter()
        field.forceActiveFocus()
    }

    // The launcher was the one keyboard surface without the retry the others carry:
    // a layer surface is mapped a frame after `opened` flips, so a single
    // `forceActiveFocus()` in the same frame could miss and leave the panel deaf.
    readonly property bool fieldActive: field.activeFocus

    function focusField() {
        field.forceActiveFocus()
    }

    function refilter() {
        const q = query.trim().toLowerCase()
        const matched = (q === "" ? apps : apps.filter(a =>
            a.name.toLowerCase().indexOf(q) !== -1 || a.tag.toLowerCase().indexOf(q) === 0))
        if (q !== "") {
            matched.sort((a, b) => {
                const pa = a.name.toLowerCase().indexOf(q) === 0 ? 0 : 1
                const pb = b.name.toLowerCase().indexOf(q) === 0 ? 0 : 1
                return pa !== pb ? pa - pb : a.name.localeCompare(b.name)
            })
        }
        results = matched
        if (cursor >= results.length) cursor = Math.max(0, results.length - 1)
        list.positionViewAtIndex(cursor, ListView.Contain)
    }

    function move(delta) {
        if (results.length === 0) return
        cursor = (cursor + delta + results.length) % results.length
        list.positionViewAtIndex(cursor, ListView.Contain)
    }

    function ago(epoch) {
        if (!epoch) return "never"
        const mins = Math.floor((Date.now() / 1000 - epoch) / 60)
        if (mins < 1) return "just now"
        if (mins < 60) return mins + " min ago"
        const hours = Math.floor(mins / 60)
        if (hours < 24) return hours + " h ago"
        const days = Math.floor(hours / 24)
        return days + " d ago"
    }

    Rectangle {
        anchors.fill: parent
        color: Appearance.surfaceRaised
        radius: Appearance.radiusXl
        border.width: Appearance.hairline
        border.color: Appearance.textInk
    }

    // ── Index header ────────────────────────────────────────────────────────
    Text {
        x: panel.pad; y: panel.headerY
        text: "LAUNCHER"
        color: Appearance.textMuted
        font.family: Appearance.fontSans
        font.pixelSize: Appearance.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: Appearance.trackingLabel
        renderType: Text.NativeRendering
    }

    Text {
        x: panel.width - panel.pad - width; y: panel.headerY
        text: panel.apps.length + " APPS"
        color: Appearance.textMuted
        font.family: Appearance.fontMono
        font.pixelSize: Appearance.sizeMicro
        font.letterSpacing: Appearance.trackingValue
    }

    // ── Query ───────────────────────────────────────────────────────────────
    Rectangle {
        id: queryBox
        x: panel.pad; y: panel.queryY
        width: panel.width - 2 * panel.pad
        height: panel.queryH
        radius: Appearance.radiusLg
        color: Appearance.textInk

        TextInput {
            id: field
            objectName: "query"
            x: Appearance.spaceLg; y: Math.round((parent.height - height) / 2)
            width: parent.width - Appearance.spaceLg - Appearance.launcherFieldReserve
            height: Appearance.launcherFieldHeight
            clip: true
            focus: true
            font.family: Appearance.fontSans
            font.pixelSize: Appearance.sizeBody
            font.weight: Font.Medium
            color: Appearance.inkOnAccent
            selectionColor: Appearance.inkOnAccent
            selectedTextColor: Appearance.textInk
            onTextChanged: { panel.query = text; panel.refilter() }
            cursorDelegate: Rectangle {
                width: Appearance.hairline
                color: Appearance.inkOnAccent
            }
            Keys.onPressed: (event) => {
                if (event.key === Qt.Key_Down) { panel.move(1); event.accepted = true }
                else if (event.key === Qt.Key_Up) { panel.move(-1); event.accepted = true }
                else if (event.key === Qt.Key_Escape) { panel.closeRequested(); event.accepted = true }
                else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                    if (panel.current) panel.launchRequested(panel.current)
                    event.accepted = true
                }
            }
        }

        Text {
            x: parent.width - Appearance.spaceLg - width
            y: Math.round((parent.height - height) / 2)
            text: "\u23CE"
            color: Appearance.inkOnAccent
            opacity: 0.7
            font.family: Appearance.fontMono
            font.pixelSize: Appearance.sizeMicro
        }

        MouseArea {
            anchors.fill: parent
            onPressed: field.forceActiveFocus()
        }
    }

    // Rules: one under the query, one under each row, one above the legend.
    Rectangle {
        x: panel.pad; y: panel.ruleY
        width: panel.width - 2 * panel.pad
        height: Appearance.hairline
        color: Appearance.surfaceRaisedHigh
    }

    // ── Index ───────────────────────────────────────────────────────────────
    ListView {
        id: list
        x: panel.listX; y: panel.listTop
        width: panel.listW
        height: panel.rows * panel.rowH
        clip: true
        model: panel.results
        interactive: false
        boundsBehavior: Flickable.StopAtBounds

        delegate: Item {
            id: row
            required property var modelData
            required property int index
            readonly property bool active: row.index === panel.cursor

            width: list.width
            height: panel.rowH

            Rectangle {
                anchors.fill: parent
                anchors.margins: 0
                visible: row.active
                radius: Appearance.radiusMd
                color: Appearance.textInk
            }

            Text {
                x: 10; y: 11
                text: (row.index + 1 < 10 ? "0" : "") + (row.index + 1)
                color: row.active ? Appearance.inkOnAccent : Appearance.textMuted
                font.family: Appearance.fontMono
                font.pixelSize: Appearance.sizeMicro
            }

            Text {
                x: 40; y: 10
                text: row.modelData.name
                color: row.active ? Appearance.inkOnAccent : Appearance.textInk
                font.family: Appearance.fontSans
                font.pixelSize: Appearance.sizeCaption
                font.weight: row.active ? Font.Medium : Font.Normal
                elide: Text.ElideRight
                width: parent.width - 40 - 96
            }

            Text {
                x: parent.width - 10 - width; y: 12
                text: row.modelData.tag
                color: row.active ? Appearance.inkOnAccent : Appearance.textMuted
                opacity: row.active ? 0.7 : 1
                font.family: Appearance.fontSans
                font.pixelSize: Appearance.sizeMicro
                font.weight: Font.Medium
                font.letterSpacing: Appearance.trackingTag
            }

            // The viewport's own rule closes the list; a delegate that also drew
            // one would double the line on the sixth row.
            Rectangle {
                y: parent.height
                width: parent.width
                height: Appearance.hairline
                color: Appearance.surfaceRaisedHigh
                visible: row.index !== panel.results.length - 1
            }

            MouseArea {
                anchors.fill: parent
                onClicked: {
                    panel.cursor = row.index
                    panel.launchRequested(row.modelData)
                }
            }
        }
    }

    Rectangle {
        x: panel.listX; y: panel.listTop + panel.rows * panel.rowH
        width: panel.listW
        height: Appearance.hairline
        color: Appearance.surfaceRaisedHigh
    }

    Text {
        visible: panel.results.length === 0
        x: panel.listX; y: panel.listTop + 10
        text: "NO MATCHES"
        color: Appearance.textMuted
        font.family: Appearance.fontSans
        font.pixelSize: Appearance.sizeOverline
        font.weight: Font.Medium
        font.letterSpacing: Appearance.trackingTag
    }

    // ── Detail column ───────────────────────────────────────────────────────
    Rectangle {
        x: panel.dividerX; y: panel.ruleY
        width: Appearance.hairline
        height: panel.footRuleY - panel.ruleY
        color: Appearance.surfaceRaisedHigh
    }

    Text {
        x: panel.detailX; y: 116
        text: "SELECTED"
        color: Appearance.textMuted
        font.family: Appearance.fontSans
        font.pixelSize: Appearance.sizeMicro
        font.weight: Font.Medium
        font.letterSpacing: Appearance.trackingLabel
    }

    // The app's own icon when the theme has it, the sheet's glyph otherwise, so
    // the slot never collapses to an empty square. The file path wins: the index
    // resolves it on every open, while Quickshell.iconPath goes through a theme
    // index Qt caches per process and would miss an app installed mid-session.
    Item {
        id: iconSlot
        x: panel.detailX + (panel.detailW - Appearance.launcherIcon) / 2
        y: 144
        width: Appearance.launcherIcon
        height: Appearance.launcherIcon

        readonly property string iconSource: {
            if (!panel.current)
                return ""
            if (panel.current.iconFile)
                return "file://" + panel.current.iconFile
            return panel.current.icon ? Quickshell.iconPath(panel.current.icon, true) : ""
        }

        // Image, not IconImage: the source is a resolved file path (or the
        // image:// provider), and Quickshell's IconImage reports Ready for a
        // file:// URL while drawing nothing, which read as a missing icon.
        Image {
            id: appIcon
            anchors.fill: parent
            source: iconSlot.iconSource
            sourceSize.width: Appearance.launcherIcon
            sourceSize.height: Appearance.launcherIcon
            fillMode: Image.PreserveAspectFit
            visible: status === Image.Ready
        }

        Text {
            anchors.centerIn: parent
            visible: !appIcon.visible
            text: "public"
            color: Appearance.textInk
            font.family: Appearance.fontIcons
            font.pixelSize: Appearance.launcherIcon
            font.weight: Font.DemiBold
        }
    }

    Text {
        x: panel.detailX + (panel.detailW - width) / 2
        y: 204
        text: panel.current ? panel.current.name : ""
        color: Appearance.textInk
        font.family: Appearance.fontSans
        font.pixelSize: Appearance.sizeHeadline
        font.weight: Font.Medium
    }

    Text {
        x: panel.detailX + (panel.detailW - width) / 2
        y: 232
        text: panel.current
              ? panel.current.tag + (panel.current.launches >= 5 ? " \u00B7 FREQUENT" : "")
              : ""
        color: Appearance.textMuted
        font.family: Appearance.fontSans
        font.pixelSize: Appearance.sizeOverline
        font.weight: Font.Medium
        font.letterSpacing: Appearance.trackingTag
    }

    Rectangle {
        x: panel.detailX; y: 256
        width: panel.detailW; height: Appearance.hairline
        color: Appearance.surfaceRaisedHigh
    }

    Text {
        x: panel.detailX; y: 267
        text: "Launches"
        color: Appearance.textMuted
        font.family: Appearance.fontSans
        font.pixelSize: Appearance.sizeMicro
    }

    Text {
        x: panel.detailX + panel.detailW - width; y: 267
        text: panel.current ? panel.current.launches : ""
        color: Appearance.textInk
        font.family: Appearance.fontMono
        font.pixelSize: Appearance.sizeCaption
    }

    Rectangle {
        x: panel.detailX; y: 292
        width: panel.detailW; height: Appearance.hairline
        color: Appearance.surfaceRaisedHigh
    }

    Text {
        x: panel.detailX; y: 302
        text: "Last used"
        color: Appearance.textMuted
        font.family: Appearance.fontSans
        font.pixelSize: Appearance.sizeMicro
    }

    Text {
        x: panel.detailX + panel.detailW - width; y: 302
        text: panel.current ? panel.ago(panel.current.last) : ""
        color: Appearance.textInk
        font.family: Appearance.fontMono
        font.pixelSize: Appearance.sizeCaption
    }

    Rectangle {
        x: panel.detailX; y: 327
        width: panel.detailW; height: Appearance.hairline
        color: Appearance.surfaceRaisedHigh
    }

    // ── Key legend ──────────────────────────────────────────────────────────
    Rectangle {
        x: panel.pad; y: panel.footRuleY
        width: panel.width - 2 * panel.pad
        height: Appearance.hairline
        color: Appearance.surfaceRaisedHigh
    }

    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        y: panel.keyY
        spacing: Appearance.launcherKeyGap

        Row {
            spacing: Appearance.spaceSm
            Rectangle {
                width: keyEnter.width + Appearance.launcherKeyPadX
                height: panel.keyH
                radius: Appearance.radiusSm
                color: "transparent"
                border.width: Appearance.hairline
                border.color: Appearance.surfaceRaisedHigh
                Text {
                    id: keyEnter
                    anchors.centerIn: parent
                    text: "\u21B5"
                    color: Appearance.textInk
                    font.family: Appearance.fontMono
                    font.pixelSize: Appearance.sizeMicro
                }
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: "open"
                color: Appearance.textMuted
                font.family: Appearance.fontSans
                font.pixelSize: Appearance.sizeHint
                font.weight: Font.Medium
                font.letterSpacing: Appearance.trackingHint
            }
        }

        Row {
            spacing: Appearance.spaceSm
            Rectangle {
                width: keyMove.width + Appearance.launcherKeyPadX
                height: panel.keyH
                radius: Appearance.radiusSm
                color: "transparent"
                border.width: Appearance.hairline
                border.color: Appearance.surfaceRaisedHigh
                Text {
                    id: keyMove
                    anchors.centerIn: parent
                    text: "\u2191\u2193"
                    color: Appearance.textInk
                    font.family: Appearance.fontMono
                    font.pixelSize: Appearance.sizeMicro
                }
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: "move"
                color: Appearance.textMuted
                font.family: Appearance.fontSans
                font.pixelSize: Appearance.sizeHint
                font.weight: Font.Medium
                font.letterSpacing: Appearance.trackingHint
            }
        }

        Row {
            spacing: Appearance.spaceSm
            Rectangle {
                width: keyEsc.width + Appearance.launcherKeyPadX
                height: panel.keyH
                radius: Appearance.radiusSm
                color: "transparent"
                border.width: Appearance.hairline
                border.color: Appearance.surfaceRaisedHigh
                Text {
                    id: keyEsc
                    anchors.centerIn: parent
                    text: "Esc"
                    color: Appearance.textInk
                    font.family: Appearance.fontMono
                    font.pixelSize: Appearance.sizeMicro
                }
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: "close"
                color: Appearance.textMuted
                font.family: Appearance.fontSans
                font.pixelSize: Appearance.sizeHint
                font.weight: Font.Medium
                font.letterSpacing: Appearance.trackingHint
            }
        }
    }
}
