import QtQuick

// The volume capsule as 68 · Volume OSD draws it, in the desktop's own mode: the
// sheet inverts it (ink capsule on dark paper) but an inverted capsule here is a
// cream block on a dark desktop — it reads as a light-mode artefact. So the
// capsule is the same card every other surface is: surface/raised, 1 px ink edge,
// ink content.
//
//   340 × 64, radius 16, pad 20: the glyph at 20, the track from 56 (20 + 22 + 14)
//   at 216 wide, the value right-aligned in the same 20 pad. The 33 px between
//   the track's end and the value is the sheet's own, not an accident.
Item {
    id: osd

    property var state: ({})

    readonly property var a: Appearance

    readonly property int level: state.level === undefined ? 0 : state.level
    readonly property bool muted: state.muted === true

    // The glyph carries the mute, so the number stays a number: this capsule is
    // 64 px tall and the words live in the panel.
    readonly property string glyph:
        muted || level <= 0 ? "volume_off"
        : level < a.volumeLowLevel ? "volume_down"
        : "volume_up"

    // The three variants do not carry the same ink at one pixel size: `volume_off`
    // fills 17 % more than `volume_up` and `volume_down` about a third less, so a
    // fixed size made the icon jump at mute and again at the low threshold. The
    // measured factor per glyph is the same table the bar's tray draws with.
    readonly property real glyphOptics: (a.iconOptics || {})[glyph] || 1

    implicitWidth: a.osdWidth
    implicitHeight: a.osdHeight

    Rectangle {
        anchors.fill: parent
        radius: a.radiusXxl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.textInk
    }

    Text {
        x: a.osdPad
        anchors.verticalCenter: parent.verticalCenter
        width: a.osdGlyph
        height: a.osdGlyph
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: osd.glyph
        color: a.textInk
        font.family: a.fontIcons
        font.pixelSize: Math.round(a.osdGlyph * osd.glyphOptics)
        font.weight: Font.DemiBold
    }

    Item {
        x: a.osdPad + a.osdGlyph + a.osdGlyphGap
        anchors.verticalCenter: parent.verticalCenter
        width: a.osdTrackWidth
        height: a.osdTrackHeight

        // Same substitution the panel's track uses: surface/line would be 1.04:1 on
        // this fill, surface/raisedHigh is 1.21:1 and still reads as empty.
        Rectangle {
            anchors.fill: parent
            radius: a.radiusFull
            color: a.surfaceRaisedHigh
        }

        Rectangle {
            width: parent.width * osd.level / 100
            height: parent.height
            radius: a.radiusFull
            // Muted dims the level, it does not remove it: the number below says
            // the same thing, and the glyph above says why.
            color: osd.muted ? a.textMuted : a.textInk
        }
    }

    Text {
        anchors.right: parent.right
        anchors.rightMargin: a.osdPad
        anchors.verticalCenter: parent.verticalCenter
        text: osd.level
        color: osd.muted ? a.textMuted : a.textInk
        font.family: a.fontMono
        font.pixelSize: a.sizeCaption
    }
}
