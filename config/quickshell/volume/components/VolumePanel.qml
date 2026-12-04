import QtQuick
import QtQuick.Layouts
import ".."
import "../services"

// The volume plaque: header, level glyph and percentage, slider, device name and
// key hints.
//
// Holds no window policy (no scrim, no layer-shell), so the overlay and the
// preview draw exactly the same pixels. The glyph doubles as the mute button:
// it is the thing the user already associates with "sound", and a separate
// MUTE control on a 300 px plaque is one element too many.
Rectangle {
    id: panel

    property Appearance appearance: Appearance {}
    property string deviceName: ""
    property string glyph: ""
    property int percent: 0
    property real value: 0
    property bool muted: false

    // False when PipeWire has no default sink. The plaque still draws its frame
    // and its header, because a panel that refuses to open is indistinguishable
    // from a binding that broke: what changes is that the level reads as absent
    // (an em dash, not 0 %), the strip is inert, and the only keys announced are
    // the ones that still do something.
    property bool available: true

    // The number rides the strip's visual value, not the mixer's: during a drag
    // the two diverge for a few milliseconds and the number would trail the fill.
    // It animates only when the change comes from outside the drag.
    property real shownPercent: levelSlider.visualValue * 100

    Behavior on shownPercent {
        enabled: !levelSlider.dragging
        NumberAnimation {
            duration: panel.appearance.motionControlDuration
            easing: panel.appearance.motionControlEasing
        }
    }

    // Review hook: no pointer automation on this host, so a preview forces the
    // hover state to check the tint. Same recipe as the bar clock.
    property bool forceHover: false

    signal volumeRequested(real value)
    signal muteToggled()
    signal dismissed()

    function requestFocus() {
        keyCatcher.forceActiveFocus();
    }

    // The plaque is never narrower than its own footer: the legend is the
    // widest fixed row on the surface, and the text scale grows it while the
    // width token does not. At rest the token still wins, so nothing moves.
    // Room the plaque has: the layer surface's own size, injected by the shell.
    // A compositor scale shrinks the logical screen (1920x1080 at 1.75x is
    // 1097x617); a plaque sized by its tokens alone runs off the edge there.
    // 0 means unmeasured -- a preview or a harness -- and the token sizes stand.
    property real availableWidth: 0
    property real availableHeight: 0
    readonly property real viewportMargin: appearance.spacingXl
    readonly property real frameWidth: availableWidth > 0
        ? Math.max(appearance.contentPad * 4, availableWidth - viewportMargin * 2)
        : Math.max(appearance.panelWidth, legendRow.implicitWidth + appearance.contentPad * 2)
    readonly property real frameHeight: availableHeight > 0
        ? Math.max(appearance.contentPad * 4, availableHeight - viewportMargin * 2)
        : Math.max(appearance.panelHeight, column.implicitHeight + appearance.contentPad * 2)

    width: Math.min(Math.max(appearance.panelWidth, legendRow.implicitWidth + appearance.contentPad * 2), frameWidth)
    // The token is a floor, not a cage: the plaque now carries a card, and a card
    // whose content grows (a chip, a long device name) must not push the footer
    // legend out of the frame. The column reports what it needs; the token keeps
    // the smallest plaque that still looks like this panel.
    height: Math.min(Math.max(appearance.panelHeight, column.implicitHeight + appearance.contentPad * 2), frameHeight)
    // Nothing the frame cuts away is painted outside the plaque.
    clip: true
    color: appearance.surfaceContainer
    radius: appearance.shapeExtraLarge
    // Edge: gilt (accent.tertiary) at look.borders.width — the plaque's frame.
    border.color: appearance.gilt
    border.width: appearance.borderWidth

    // Entrance: the plaque fades in and lifts its last few pixels rather than
    // popping. The lift rides a transform, not `y`: the plaque is anchored
    // (centerIn) by its shell, and a translate moves the paint without fighting
    // the anchor. Reduced motion zeroes the offset in apply-theme.py, so no
    // branch on the flag belongs here.
    opacity: 0
    Behavior on opacity {
        NumberAnimation {
            duration: appearance.motionEntranceDuration
            easing: appearance.motionEntranceEasing
        }
    }
    property real entranceLift: appearance.motionEntranceOffset
    Behavior on entranceLift {
        NumberAnimation {
            duration: appearance.motionEntranceDuration
            easing: appearance.motionEntranceEasing
        }
    }
    transform: Translate {
        y: panel.entranceLift
    }
    Component.onCompleted: {
        entranceLift = 0;
        opacity = 1;
    }


    MouseArea {
        anchors.fill: parent
    }

    ColumnLayout {
        id: column

        anchors.fill: parent
        anchors.margins: appearance.contentPad
        spacing: appearance.spacingSmall

        // The card: identity in the header, everything the output reports in the
        // body. The plaque's own header is gone -- a title over a card that
        // already carries one is the same word twice.
        PanelCard {
            id: outputCard

            Layout.fillWidth: true
            appearance: panel.appearance
            title: "Output"
            // An actionable state, so it earns the place: the level keeps reading
            // while the output is silent, which looks like a broken panel. No sink
            // outranks muted, and both live in the one chip rather than a second
            // status column.
            chipText: !panel.available ? "NO OUTPUT" : (panel.muted ? "MUTED" : "")
            chipColor: panel.appearance.danger
            chipDot: true

            // ---------------------------------------------------------- level
            RowLayout {
                Layout.fillWidth: true
                Layout.preferredHeight: appearance.levelHeight
                spacing: appearance.spacingMedium

                Rectangle {
                    id: muteButton

                    property bool forcePressed: false
                    readonly property bool hovered: panel.forceHover || muteArea.containsMouse
                    readonly property bool held: forcePressed || muteArea.pressed

                    Layout.alignment: Qt.AlignVCenter
                    width: panel.appearance.iconSizeLg + panel.appearance.spacingSmall
                    height: width
                    radius: panel.appearance.shapeMedium
                    // Hover lights the button — one rung up the tonal ladder plus a
                    // gilt hairline — so the glyph keeps full opacity over it. Press
                    // steps the fill back down.
                    color: held
                        ? panel.appearance.pressFill
                        : (hovered ? panel.appearance.hoverFill : "transparent")
                    border.width: panel.appearance.borderWidth
                    border.color: hovered || held ? panel.appearance.gilt : "transparent"

                    Behavior on color {
                        ColorAnimation {
                            duration: held ? panel.appearance.motionPressDuration : panel.appearance.motionControlDuration
                            easing: panel.appearance.motionControlEasing
                        }
                    }

                    Behavior on border.color {
                        ColorAnimation {
                            duration: panel.appearance.motionControlDuration
                            easing: panel.appearance.motionControlEasing
                        }
                    }

                    MaterialIcon {
                        anchors.centerIn: parent
                        icon: panel.glyph
                        // Nothing to mute is not an alarm: the chip already says
                        // NO OUTPUT, so the glyph steps back to muted ink instead
                        // of borrowing the danger colour the mute state earns.
                        iconColor: !panel.available
                            ? panel.appearance.textMuted
                            : (panel.muted ? panel.appearance.danger : panel.appearance.text)
                        iconSize: panel.appearance.iconSizeLg
                    }

                    MouseArea {
                        id: muteArea
                        anchors.fill: parent
                        // Without a sink the toggle has nothing to write to. Leaving
                        // it armed gives a button that presses and does nothing.
                        enabled: panel.available
                        hoverEnabled: panel.available
                        cursorShape: panel.available ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: panel.muteToggled()
                    }
                }

                Text {
                    objectName: "percentText"

                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignVCenter
                    // No sink is not 0 %: a zero would be a reading of a device that
                    // is not there. An em dash for "no value" is what the battery
                    // plaque already does when its battery reports nothing.
                    text: panel.available ? Math.round(panel.shownPercent) + "%" : "—"
                    color: panel.appearance.text
                    font.family: panel.appearance.displayFont
                    font.weight: panel.appearance.fontWeightDisplay
                    font.variableAxes: panel.appearance.fontVariableAxesDisplay
                    font.pixelSize: panel.appearance.fontSizeDisplay
                    font.letterSpacing: panel.appearance.letterSpacingDisplay
                }
            }

            // --------------------------------------------------------- slider
            VolumeSlider {
                id: levelSlider
                objectName: "levelSlider"
                Layout.fillWidth: true
                Layout.preferredHeight: appearance.knobSize
                appearance: panel.appearance
                available: panel.available
                value: panel.value
                onMoved: (value) => panel.volumeRequested(value)
            }

            // --------------------------------------------------------- device
            Text {
                Layout.fillWidth: true
                Layout.preferredHeight: appearance.deviceHeight
                verticalAlignment: Text.AlignVCenter
                text: panel.deviceName
                color: panel.appearance.textMuted
                elide: Text.ElideRight
                font.family: panel.appearance.uiFont
                font.weight: panel.appearance.fontWeightUi
                font.variableAxes: panel.appearance.fontVariableAxesUi
                font.pixelSize: panel.appearance.fontSizeSmall
                font.letterSpacing: panel.appearance.letterSpacingCaption
            }

        }

        // --------------------------------------------------------- footer
        Item {
            Layout.fillWidth: true
            // The band runs from its rule to the plaque's inner bottom edge, and
            // the legend centres inside it. Pinned to the content margin the
            // legend sat glued to the rule with a pocket of dead space under it.
            Layout.preferredHeight: appearance.footerHeight + appearance.contentPad
                - appearance.borderWidth
            Layout.bottomMargin: -(appearance.contentPad - appearance.borderWidth)

            Rectangle {
                anchors.top: parent.top
                width: parent.width
                height: panel.appearance.borderWidth
                color: panel.appearance.outline
            }

            // The keys, as keys: one cap each, the tracked label beside it. The cap
            // recipe is generated (components/LegendRow.qml), so this footer and the
            // kanban's legend cannot drift into two different objects.
            RowLayout {
                id: legendRow

                anchors.horizontalCenter: parent.horizontalCenter
                anchors.verticalCenter: parent.verticalCenter
                spacing: panel.appearance.spacingMedium

                LegendRow {
                    appearance: panel.appearance
                    key: "↑↓"
                    label: "adjust"
                    tracked: true
                    visible: panel.available
                }

                LegendRow {
                    appearance: panel.appearance
                    key: "M"
                    label: "mute"
                    tracked: true
                    visible: panel.available
                }

                LegendRow {
                    appearance: panel.appearance
                    key: "Esc"
                    label: "close"
                    tracked: true
                }
            }
        }
    }

    // The plaque owns the keyboard: there is no text input to take focus.
    Item {
        id: keyCatcher

        anchors.fill: parent
        focus: true

        Keys.onPressed: (event) => {
            const steers = event.key === Qt.Key_Up || event.key === Qt.Key_Down
                || event.key === Qt.Key_M;
            // Level and mute keys only exist when there is a sink to move; the
            // footer already hides them, so they must not answer either.
            if (steers && !panel.available) return;

            if (event.key === Qt.Key_Escape) {
                panel.dismissed();
            } else if (event.key === Qt.Key_Up) {
                panel.volumeRequested(Math.min(1, panel.value + panel.appearance.volumeStep));
            } else if (event.key === Qt.Key_Down) {
                panel.volumeRequested(Math.max(0, panel.value - panel.appearance.volumeStep));
            } else if (event.key === Qt.Key_M) {
                panel.muteToggled();
            } else {
                return;
            }
            event.accepted = true;
        }
    }
}
