import Quickshell
import Quickshell.Wayland
import QtQuick

// The desktop itself. One background layer per output, filled with the palette's
// wallpaper; it is the only surface that paints before anything else, so it owns
// the base colour as well (misc:background_color in theme.lua is the fallback for
// the first frames, before this maps). Every value comes from Appearance.qml.
ShellRoot {
    WlrLayershell {
        layer: WlrLayer.Background
        anchors.top: true
        anchors.bottom: true
        anchors.left: true
        anchors.right: true
        // -1 ignores every other surface's exclusive zone: without it a bar
        // reserving height shrinks this layer and the painting stops short.
        exclusiveZone: -1
        // The paper, repeated here so a missing image still paints the palette.
        color: Appearance.surface

        Image {
            anchors.fill: parent
            // active.png is whichever mode the palette renders as default.
            source: "file://" + Quickshell.env("HOME") + "/.wallpapers/active.png"
            fillMode: Image.PreserveAspectCrop
            asynchronous: false
        }
    }
}
