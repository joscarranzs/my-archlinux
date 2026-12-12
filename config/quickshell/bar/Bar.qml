import Quickshell
import QtQuick
import QtQuick.Shapes

// The bar as 03 · Top Bar draws it, at the size this output can carry: four
// sections divided by full-height rules, nothing floating.
//
// Sizes are not in this file. The strip's height, the section widths, the icon
// and gauge sizes and every type size come from Appearance (theme/scale.json and
// theme/typography.json); what stays here is the sheet's grid — where each thing
// sits — and the data it shows.
Rectangle {
    id: bar

    property var state: ({})

    readonly property var a: Appearance

    readonly property var workspaces: state.ws || [
        { id: 1 }, { id: 2 }, { id: 3 }, { id: 4 }, { id: 5 }
    ]
    readonly property int activeWorkspace: state.active || 0
    readonly property var current: state
    readonly property int cpu: state.cpu || 0
    readonly property int ram: state.ram || 0
    readonly property int battery: state.bat === undefined ? -1 : state.bat
    readonly property date now: clock.date

    color: a.surface

    // ── rules ───────────────────────────────────────────────────────────────
    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: a.hairline
        color: a.surfaceRaised
    }

    Rectangle {
        x: a.barLogoSection
        width: a.hairline
        height: parent.height
        color: a.surfaceRaisedHigh
    }

    Rectangle {
        x: a.barLogoSection + a.barWorkspaceSection
        width: a.hairline
        height: parent.height
        color: a.surfaceRaisedHigh
    }

    Rectangle {
        x: parent.width - a.barTraySection
        width: a.hairline
        height: parent.height
        color: a.surfaceRaisedHigh
    }

    // ── the mark ────────────────────────────────────────────────────────────
    // Generated from theme/templates/arch.svg with the palette's ink in its fill:
    // an Image cannot be recoloured, and an effect over the blue system logo
    // antialiases every diagonal into a staircase.
    Image {
        anchors.centerIn: markSlot
        width: a.barLogo
        height: a.barLogo
        source: "file://" + Quickshell.env("HOME") + "/.config/quickshell/assets/arch.svg"
        // Exactly the device pixels it will occupy, so the raster is not rescaled.
        sourceSize: Qt.size(Math.round(a.barLogo * 4 / 3), Math.round(a.barLogo * 4 / 3))
        fillMode: Image.PreserveAspectFit
        smooth: true
    }

    Item {
        id: markSlot
        width: a.barLogoSection
        height: parent.height
    }

    // ── workspaces ──────────────────────────────────────────────────────────
    Item {
        id: wsSection
        x: a.barLogoSection
        width: a.barWorkspaceSection
        height: parent.height

        readonly property real first: (width - bar.workspaces.length * a.barWorkspaceCell) / 2

        Repeater {
            model: bar.workspaces

            delegate: Item {
                id: wsCell
                required property var modelData
                required property int index

                x: wsSection.first + wsCell.index * a.barWorkspaceCell
                width: a.barWorkspaceCell
                height: bar.height

                readonly property bool active: modelData.id === bar.activeWorkspace

                Rectangle {
                    anchors.centerIn: parent
                    width: a.barWorkspaceBlock
                    height: a.barWorkspaceBlock
                    visible: wsCell.active
                    color: a.textInk
                }

                Text {
                    anchors.centerIn: parent
                    text: (wsCell.modelData.id < 10 ? "0" : "") + wsCell.modelData.id
                    color: wsCell.active ? a.inkOnAccent : a.textMuted
                    font.family: a.fontMono
                    font.pixelSize: a.barWorkspaceSize
                    font.weight: Font.Medium
                    font.letterSpacing: a.trackingValue
                }

                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: Quickshell.execDetached(["hyprctl", "dispatch", "workspace", String(wsCell.modelData.id)])
                }
            }
        }
    }

    // ── the middle: machine and focus ───────────────────────────────────────
    Item {
        id: middle
        x: a.barLogoSection + a.barWorkspaceSection
        width: bar.width - a.barLogoSection - a.barWorkspaceSection - a.barTraySection
        height: parent.height

        Row {
            x: 24
            anchors.verticalCenter: parent.verticalCenter
            spacing: 16

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: Qt.formatDate(bar.now, "ddd d MMM").toUpperCase()
                color: a.textMuted
                font.family: a.fontSans
                font.pixelSize: a.barLabelSize
                font.weight: Font.Medium
                font.letterSpacing: a.trackingLabel
            }

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: Qt.formatTime(bar.now, "HH:mm")
                color: a.textInk
                font.family: a.fontSans
                font.pixelSize: a.barClockSize
                font.weight: Font.Medium
                font.letterSpacing: -0.2
            }
        }

        // The focused window: its glyph, the class as the name, the title after.
        Text {
            id: appIcon
            x: 200
            anchors.verticalCenter: parent.verticalCenter
            text: bar.glyphFor(bar.current.class)
            color: a.textInk
            font.family: a.fontIcons
            font.pixelSize: a.barIcon
            font.weight: Font.DemiBold
        }

        Text {
            id: appName
            x: appIcon.x + appIcon.width + 6
            anchors.verticalCenter: parent.verticalCenter
            width: Math.min(implicitWidth, 84)
            text: bar.current.class || ""
            elide: Text.ElideRight
            color: a.textInk
            font.family: a.fontSans
            font.pixelSize: a.barAppSize
            font.weight: Font.Medium
            font.letterSpacing: -0.1
        }

        Text {
            x: appName.x + appName.width + 8
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(0, middle.width - x - 196)
            text: bar.current.title || ""
            elide: Text.ElideRight
            color: a.textMuted
            font.family: a.fontSans
            font.pixelSize: a.barAppSize
        }

        Row {
            anchors.right: parent.right
            anchors.rightMargin: 24
            anchors.verticalCenter: parent.verticalCenter
            spacing: 20

            Row {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 6

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: "CPU"
                    color: a.textMuted
                    font.family: a.fontSans
                    font.pixelSize: a.barLabelSize
                    font.weight: Font.Medium
                    font.letterSpacing: a.trackingLabel
                }

                Gauge {
                    anchors.verticalCenter: parent.verticalCenter
                    percent: bar.cpu
                }
            }

            Row {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 6

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: "RAM"
                    color: a.textMuted
                    font.family: a.fontSans
                    font.pixelSize: a.barLabelSize
                    font.weight: Font.Medium
                    font.letterSpacing: a.trackingLabel
                }

                Gauge {
                    anchors.verticalCenter: parent.verticalCenter
                    percent: bar.ram
                }
            }
        }
    }

    // ── tray ────────────────────────────────────────────────────────────────
    Item {
        id: tray
        x: bar.width - a.barTraySection
        width: a.barTraySection
        height: parent.height

        readonly property real first: (width - 7 * a.barTrayPitch - a.barIcon) / 2

        Repeater {
            model: [
                { glyph: "volume_up", large: false },
                { glyph: "brightness_6", large: false },
                { glyph: "wifi", large: false },
                { glyph: "bluetooth", large: false },
                { glyph: "monitor", large: false },
                { glyph: bar.battery >= 0 && bar.battery < 15 ? "battery_alert" : "battery_android_6", large: true },
                { glyph: "neurology", large: false },
                { glyph: "task_alt", large: false }
            ]

            delegate: Text {
                required property var modelData
                required property int index

                x: tray.first + index * a.barTrayPitch
                width: a.barIcon
                horizontalAlignment: Text.AlignHCenter
                anchors.verticalCenter: parent.verticalCenter
                text: modelData.glyph
                color: a.textInk
                font.family: a.fontIcons
                font.pixelSize: modelData.large ? a.barIconBattery : a.barIcon
                font.weight: Font.DemiBold
            }
        }
    }

    // The clock ticks on its own timer so the time does not depend on the helper
    // still being alive.
    QtObject {
        id: clock
        property date date: new Date()
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        onTriggered: clock.date = new Date()
    }

    // One glyph per application family; the default is the generic window mark.
    function glyphFor(className) {
        const name = (className || "").toLowerCase()
        if (name.indexOf("kitty") !== -1 || name.indexOf("term") !== -1 || name.indexOf("foot") !== -1
            || name.indexOf("herdr") !== -1)
            return "terminal"
        if (name.indexOf("chrom") !== -1 || name.indexOf("browser") !== -1 || name.indexOf("webapp") !== -1)
            return "public"
        if (name.indexOf("nautilus") !== -1 || name.indexOf("files") !== -1)
            return "folder"
        if (name.indexOf("mpv") !== -1 || name.indexOf("vlc") !== -1)
            return "movie"
        if (name.indexOf("obs") !== -1)
            return "videocam"
        if (name.indexOf("code") !== -1)
            return "code"
        // `window` is not in the family: an unknown ligature draws a box.
        return "web_asset"
    }
}
