import QtQuick

// The brightness capsule as 73 · Brightness OSD draws it, in the desktop's own
// mode: the sheet inverts it (ink capsule, cream content) but an inverted capsule
// here is a cream block on a dark desktop, so this is the same card every other
// surface is — surface/raised, 1 px ink edge, ink content. The volume capsule
// takes the same decision, so the two read as one family.
//
//   340 × 64, radius 16, pad 20: the glyph at 20 (22 px), the track from 56
//   (20 + 22 + 14) at 216 wide and 6 tall, the value right-aligned in the same 20
//   pad. The 33 px between the track's end (272) and the value's box (305) is the
//   sheet's own, not an accident.
//
// Sizes come from the osd block in theme/scale.json — the capsule is one
// component family, and the brightness keys and the media keys raise the same
// measurement.
Item {
    id: osd

    // The level to draw; the shell passes its own, which carries the last key
    // press while the machine catches up.
    property int level: 0

    readonly property var a: Appearance

    implicitWidth: a.osdWidth
    implicitHeight: a.osdHeight

    Rectangle {
        anchors.fill: parent
        radius: a.radiusXxl
        color: a.surfaceRaised
        border.width: a.hairline
        border.color: a.textInk
    }

    // The glyph is fixed: the sheet draws one icon for every level, and a second
    // one would be a state the family does not have.
    Text {
        x: a.osdPad
        anchors.verticalCenter: parent.verticalCenter
        width: a.osdGlyph
        height: a.osdGlyph
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: "brightness_6"
        color: a.textInk
        font.family: a.fontIcons
        font.pixelSize: a.osdGlyph
        font.weight: Font.DemiBold
    }

    Item {
        x: a.osdPad + a.osdGlyph + a.osdGlyphGap
        anchors.verticalCenter: parent.verticalCenter
        width: a.osdTrackWidth
        height: a.osdTrackHeight

        // Same substitution the volume capsule and both panels' sliders use:
        // surface/line would be 1.04:1 on this fill, surface/raisedHigh is 1.21:1
        // and still reads as empty.
        Rectangle {
            anchors.fill: parent
            radius: a.radiusFull
            color: a.surfaceRaisedHigh
        }

        Rectangle {
            width: parent.width * osd.level / 100
            height: parent.height
            radius: a.radiusFull
            color: a.textInk
        }
    }

    Text {
        anchors.right: parent.right
        anchors.rightMargin: a.osdPad
        anchors.verticalCenter: parent.verticalCenter
        text: osd.level
        color: a.textInk
        font.family: a.fontMono
        font.pixelSize: a.sizeCaption
    }
}
