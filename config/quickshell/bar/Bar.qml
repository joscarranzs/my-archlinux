import Quickshell
import Quickshell.Io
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
    property var audio: ({})
    property var wifi: ({})

    // Which screen edge the strip is anchored to: the rule that separates the bar
    // from the desktop belongs on the side facing the windows.
    property bool attachedTop: true

    readonly property var a: Appearance

    // The strip shows the session's five fixed workspaces, so the model is built
    // from the token rather than from the state stream.
    readonly property var workspaces: {
        var list = []
        for (var i = 1; i <= a.barWorkspaces; i++)
            list.push({ id: i })
        return list
    }
    readonly property int activeWorkspace: state.active || 0
    readonly property int battery: state.bat === undefined ? -1 : state.bat
    // The bar's glyph and the panel's mark come from one table
    // (scripts/session/battery_glyphs.py), so the two surfaces cannot disagree.
    readonly property string batteryGlyph: state.batGlyph === undefined
        ? "battery_unknown" : state.batGlyph
    readonly property date now: clock.date

    // The audio feed drives the speaker glyph, not just the panel: the variant is
    // the level. Off and muted are the same glyph on purpose — the panel says
    // "MUTED" in words, the bar has 16 px.
    readonly property int volume: audio.level === undefined ? -1 : audio.level
    readonly property bool volumeMuted: audio.muted === true
    // The level, not just the state. This was one glyph for every value: `volume_off`
    // carries 17 % more ink than `volume_up` and `volume_down` a third less, so swapping on
    // the level made the icon jump in size, and the answer then was to keep one glyph and
    // tell muted from loud by colour. That left 1 %..100 % looking identical — the bar said
    // "loud" at 2 % — and `iconOptics` is what makes the swap safe now: the delegate draws
    // each glyph at its measured factor, so the run keeps one weight.
    // Two states, not three: `volume_down` carries a third less ink than `volume_up` and at
    // 18 px it reads as a smaller speaker rather than a quieter one — measured, 63 against
    // 107 of inked area after the optical factor, well outside the ±15 % the icon run
    // tolerates. So the bar says "sound is on" or "sound is off", and the level itself is
    // the OSD and the panel's job.
    // The `-1` sentinel means "the feed has not spoken yet", so it has to read as
    // off in the glyph *and* in `dim` (which tests `<= 0`): while the two used
    // different thresholds, the first ~100 ms after the bar started drew the loud
    // speaker in the muted colour.
    readonly property string volumeGlyph: volumeMuted || volume <= 0 ? "volume_off" : "volume_up"

    // The wifi glyph is three states, not one. An access point that is associated
    // but has no route looks exactly like a working one otherwise — the case when
    // the internet goes down and the radio stays up.
    readonly property string wifiGlyph: wifiGlyphFor(wifi.radio === true,
                                                     wifi.state || "",
                                                     wifi.connectivity || "",
                                                     wifi.signal === undefined ? -1 : wifi.signal)

    // Four ways to be off the internet, and they are not the same problem:
    //   wifi_off            the radio is off — nothing will connect
    //   signal_wifi_0_bar   radio on, not associated: no network in reach
    //   signal_wifi_bad     associated, no route: the access point is up, the
    //                       internet behind it is not
    //   signal_wifi_1_bar   associated with a weak link
    function wifiGlyphFor(radio, state, connectivity, signal) {
        if (!radio)
            return "wifi_off"
        if (state !== "connected")
            return "signal_wifi_0_bar"
        // "limited" is left out on purpose: NetworkManager reports it while the
        // connectivity check is still running, and it would flash a failure icon on
        // a working link right after a reconnect.
        if (connectivity === "none")
            return "signal_wifi_bad"
        if (connectivity === "portal")
            return "wifi_find"
        if (signal >= 0 && signal < a.barWifiWeakSignal)
            return "signal_wifi_1_bar"
        return "wifi"
    }

    // Read-back for a script: what the bar believes, not what the machine says.
    // The glyph mapping takes its inputs as arguments so it can be asked about a
    // state the machine is not in.
    IpcHandler {
        target: "bar"

        function glyphs(): string {
            return "volume=" + volumeGlyph + " wifi=" + wifiGlyph + " battery=" + batteryGlyph
        }

        function wifiState(): string {
            return JSON.stringify(wifi)
        }

        function audioState(): string {
            return JSON.stringify(audio)
        }

        function glyphFor(radio: bool, state: string, connectivity: string, signal: int): string {
            return wifiGlyphFor(radio, state, connectivity, signal)
        }

        // Which item answers a point, in the bar's own coordinates. The mark is the
        // one control on this strip that draws no text, so a probe has no other way
        // to prove the pointer reaches it.
        function hitTest(x: int, y: int): string {
            const item = bar.childAt(x, y)
            return item ? (item.objectName || item.toString()) : "none"
        }
    }


    color: a.surface

    // ── rules ───────────────────────────────────────────────────────────────
    Rectangle {
        y: bar.attachedTop ? bar.height - a.hairline : 0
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
    //
    // It is also the way in: the mark opens the session menu, the same script the
    // keybind and the panel's own IPC take.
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

    // The mark is also the way in: this slot is the session menu's target, the same
    // script the keybind and the panel's own IPC take. It is the MouseArea itself so
    // a probe reading back `barMark` is reading the item that takes the click.
    MouseArea {
        id: markSlot
        objectName: "barMark"
        width: a.barLogoSection
        height: parent.height
        cursorShape: Qt.PointingHandCursor
        onClicked: Quickshell.execDetached([
            Quickshell.env("HOME") + "/.scripts/session/power.sh", "toggle"
        ])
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

                // The inverted block is always there and fades in and out: a
                // `visible` toggle pops, and the block is the one thing on this
                // strip that should travel.
                Rectangle {
                    anchors.centerIn: parent
                    width: a.barWorkspaceBlock
                    height: a.barWorkspaceBlock
                    color: a.textInk
                    opacity: wsCell.active ? 1 : 0
                    scale: wsCell.active ? 1 : 0.82

                    Behavior on opacity {
                        NumberAnimation {
                            duration: a.motionFast
                            easing.type: Easing.BezierSpline
                            easing.bezierCurve: a.curveStandard
                        }
                    }

                    Behavior on scale {
                        NumberAnimation {
                            duration: a.motionFast
                            easing.type: Easing.BezierSpline
                            easing.bezierCurve: a.curveStandard
                        }
                    }
                }

                Text {
                    anchors.centerIn: parent
                    text: (wsCell.modelData.id < 10 ? "0" : "") + wsCell.modelData.id
                    color: wsCell.active ? a.inkOnAccent : a.textMuted
                    Behavior on color {
                        ColorAnimation {
                            duration: a.motionFast
                            easing.type: Easing.BezierSpline
                            easing.bezierCurve: a.curveStandard
                        }
                    }
                    font.family: a.fontMono
                    font.pixelSize: a.barWorkspaceSize
                    font.weight: Font.Medium
                    font.letterSpacing: a.trackingValue
                }

                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    // Hyprland 0.57 parses the dispatcher argument as Lua, so the
                    // old `dispatch workspace 3` form errors out and the click did
                    // nothing. The selfsame call the keybind uses is this one.
                    onClicked: Quickshell.execDetached([
                        "hyprctl", "dispatch",
                        "hl.dsp.focus({workspace = " + wsCell.modelData.id + "})"
                    ])
                }
            }
        }
    }

    // ── the calendar, centred on the strip ──────────────────────────────────
    // Centred on the bar, not on the section between the workspaces and the
    // tray: those two sections are not the same width, and centring inside the
    // gap left the clock ten pixels off the screen's axis.
    //
    // The click target is this Item, not a child of the Row: a positioner sets
    // its children's x and ignores their anchors, so a MouseArea filled to the
    // Row ended up somewhere other than over the clock.
    Item {
        id: clockBlock

        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        width: clockRow.width
        height: parent.height

        readonly property string clock: Qt.formatTime(bar.now, "HH:mm")

        Row {
            id: clockRow
            anchors.verticalCenter: parent.verticalCenter
            spacing: a.spaceLg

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
                text: clockBlock.clock
                color: a.textInk
                font.family: a.fontSans
                font.pixelSize: a.barClockSize
                font.weight: Font.Medium
                font.letterSpacing: -0.2
            }
        }

        // The clock is the calendar's trigger: the panel is a separate surface,
        // so the click goes through the script that starts and raises it.
        MouseArea {
            id: clockArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: Quickshell.execDetached([
                Quickshell.env("HOME") + "/.scripts/session/calendar.sh", "toggle"
            ])
        }
    }

    // ── tray ────────────────────────────────────────────────────────────────
    // Seven glyphs, one even run: no dividers, a single gap from the tokens, and
    // every glyph centred in a slot of the same width so the spacing reads the
    // same between any two of them.
    Item {
        id: tray
        x: bar.width - a.barTraySection
        width: a.barTraySection
        height: parent.height

        Row {
            anchors.centerIn: parent
            spacing: a.barTrayGap

            Repeater {
                // `panel` names the surface a glyph opens; the click runs
                // scripts/session/<panel>.sh toggle, so a new panel is one word
                // here and nothing else.
                model: [
                    { glyph: bar.volumeGlyph, panel: "volume", dim: bar.volumeMuted || bar.volume <= 0 },
                    { glyph: "brightness_6", panel: "brightness" },
                    { glyph: bar.wifiGlyph, panel: "wifi" },
                    { glyph: "monitor", panel: "monitor" },
                    { glyph: bar.batteryGlyph, panel: "battery", dim: bar.battery < 0 },
                    { glyph: "neurology", panel: "ai" }
                ]

                delegate: Item {
                    required property var modelData

                    readonly property bool opens: modelData.panel !== ""

                    // The glyph, not its box, is what the eye compares: Material
                    // Symbols fills the em unevenly (a speaker covers 0.71 of the
                    // height, the sun 0.90), so each one carries its measured factor
                    // and the ink lands at the same weight as its neighbours.
                    readonly property real optics: (a.iconOptics || {})[modelData.glyph] || 1

                    width: a.barIconBattery
                    height: a.barIconBattery

                    Text {
                        anchors.centerIn: parent
                        text: modelData.glyph
                        color: modelData.dim ? a.textMuted : a.textInk
                        font.family: a.fontIcons
                        font.pixelSize: Math.round(a.barIcon * optics)
                        font.weight: Font.DemiBold
                    }

                    MouseArea {
                        anchors.fill: parent
                        enabled: opens
                        cursorShape: opens ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: Quickshell.execDetached([
                            Quickshell.env("HOME") + "/.scripts/session/" + modelData.panel + ".sh",
                            "toggle"
                        ])
                    }
                }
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

}
