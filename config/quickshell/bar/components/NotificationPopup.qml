import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.Notifications
import ".."
import "."

// One toast, built on the shared card: the app name as the title, the arrival
// time as the chip, and the message under it. No icon, no logo, no tile.
//
// The identity mark is gone on purpose. The sender hands over an icon string and
// the desktop has no reliable way to turn it into a file: Qt6 loads no platform
// theme here, `Quickshell.iconPath()` answers for any string at all, and the
// helper that searched the themes still came back empty often enough that the
// toasts read as a plate of broken images. A card whose identity is a word does
// not need a face: the app name is the identity and it is always there.
//
// The card is read the way a panel card is read -- identity first, then the
// message -- so the two rungs of the message are two rungs apart. The headline
// takes the title voice (17) because the message is what the toast exists to say,
// and the body drops to the caption voice (12) under it: at 14 and 11 the two
// lines read as one paragraph with the app name shouting over both.
//
// The type is carried by the card's edge: danger for critical, the plaque's gilt
// for normal, the system hairline for low. Critical and error/warning messages
// also carry a copy button: the text is gone in five seconds, so the error has to
// be capturable while it is on screen.
//
// The edge is the plaque's recipe -- look.borders.width, one pixel -- with the role
// swapped by type: one material, three values, never a second frame.
// Entry and exit slide horizontally, both out of theme tokens.
Item {
    id: root

    property Appearance appearance: Appearance {}
    property var notification: null

    // Arrival time, for the card's chip: the notification API carries no timestamp,
    // and a toast that says when it arrived is the one thing this panel can add.
    property string clockLabel: ""

    // The sender's expire_timeout is ignored on purpose: every toast gets the same
    // five seconds, normal and critical alike, then it slides out and dies.
    readonly property int lifetimeMs: root.appearance.notificationsTimeoutMs

    readonly property int urgency: root.notification ? root.notification.urgency : NotificationUrgency.Normal
    readonly property color urgencyColor: root.urgency === NotificationUrgency.Critical ? root.appearance.danger
        : (root.urgency === NotificationUrgency.Normal ? root.appearance.accentInk : root.appearance.textMuted)

    // An application can send a warning at Normal urgency. Match the text as well
    // so "something broke" is copyable even when the sender forgot to shout.
    readonly property bool errorText: {
        if (!root.notification)
            return false;
        var text = String(root.notification.summary) + " " + String(root.notification.body);
        return /\b(error|failed|failure|exception|panic|traceback|fatal|warn|warning|deprecated|fallo|falló|aviso|atención)\b/i.test(text);
    }
    readonly property bool showCopy: root.urgency === NotificationUrgency.Critical || root.errorText

    // The type of the notification, carried by the card's edge: a critical toast is
    // framed in danger, a normal one keeps the plaque's gilt, and a low one is a
    // hairline -- quiet by design, still a card. One edge, three values.
    readonly property color edgeColor: root.urgency === NotificationUrgency.Critical
        ? root.appearance.danger
        : (root.urgency === NotificationUrgency.Normal ? root.appearance.gilt : root.appearance.outline)

    // The type in words, for the one case where a word earns its place.
    readonly property string typeLabel: root.urgency === NotificationUrgency.Critical ? "CRITICAL"
        : (root.urgency === NotificationUrgency.Low ? "LOW" : "")

    property bool leaving: false
    property bool entered: false
    property bool copied: false

    // Review hooks: this host has no pointer automation (no ydotool), so a preview
    // forces the state it wants to judge instead of asking the user to keep the
    // pointer on a five-second toast while a capture runs. Same hooks as the bar's
    // clock and status items.
    property bool forceHover: false
    property bool forcePressed: false
    readonly property bool copyHovered: root.forceHover || copyArea.containsMouse
    readonly property bool copyHeld: root.forcePressed || copyArea.pressed

    // A notification the server destroyed behind our back reads as null here, and an
    // index past the end of the stack's array reads as undefined -- `!== null` lets
    // undefined through and leaves an empty plaque in the corner.
    visible: !!root.notification

    width: root.appearance.notificationsWidth
    height: card.implicitHeight

    // The toast is a card, with the two things a toast keeps of its own: the
    // plaque's gilt edge (it arrives over the desktop, it is not a block sitting on
    // a well) and the urgency colour on its chip. No glyph and no image are set on
    // the card, so its header is the identity that always exists -- the app name --
    // and no empty plate is reserved for a mark that is not drawn.
    PanelCard {
        id: card

        // Findable by name: the urgency a toast carries lives on this card's edge,
        // and a harness has to read the edge it is framed with, not a property that
        // merely claims it.
        objectName: "toast-card"

        anchors.fill: parent
        appearance: root.appearance
        // The identity: the app that sent it, in words. A sender with no name gets
        // no title row at all rather than an empty plate.
        title: root.notification ? root.notification.appName : ""
        titleSize: root.appearance.fontSizeSmall
        chipText: root.typeLabel !== "" ? root.typeLabel + " · " + root.clockLabel : root.clockLabel
        chipColor: root.urgencyColor
        chipDot: root.urgency === NotificationUrgency.Critical
        edgeColor: root.edgeColor
        edgeWidth: root.appearance.borderWidth

        // Clicking the toast means "seen": same slide-out as the timer.
        onClicked: root.close()

        // What the sender said, in the title voice: the message is the card's
        // subject, and one rung above the body is what says so without a second ink.
        Text {
            Layout.fillWidth: true
            visible: text.length > 0
            text: root.notification ? root.notification.summary : ""
            color: root.appearance.textBright
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
            font.family: root.appearance.uiFont
            font.weight: root.appearance.fontWeightUi
            font.variableAxes: root.appearance.fontVariableAxesUi
            font.pixelSize: root.appearance.fontSizeTitle
            font.bold: true
        }

        // The detail under it: paths, versions, the actual error line. The caption
        // rung is the one this desktop gives metadata that sits under a headline.
        Text {
            Layout.fillWidth: true
            visible: text.length > 0
            text: root.notification ? root.notification.body : ""
            color: root.appearance.textMuted
            wrapMode: Text.WordWrap
            maximumLineCount: 3
            elide: Text.ElideRight
            font.family: root.appearance.uiFont
            font.weight: root.appearance.fontWeightUi
            font.variableAxes: root.appearance.fontVariableAxesUi
            font.pixelSize: root.appearance.fontSizeCaption
        }

        // Copy target for critical and warning messages. It is a row of its own, so a
        // click here copies instead of dismissing the toast, and the message is gone
        // in five seconds either way.
        //
        // The target is a button and not a bare glyph: at `iconSizeSm` the hit area
        // was 18 px, under the rung where a target stops lying about its size. It
        // wears the desktop's one hover recipe -- the fill steps up to `hoverFill`
        // and the edge ignites `gilt`, then the fill steps back down to `pressFill`
        // while held -- so the only control in a toast behaves like every other
        // target on this desktop.
        RowLayout {
            objectName: "copy-row"

            Layout.fillWidth: true
            visible: root.showCopy

            Item { Layout.fillWidth: true }

            Rectangle {
                objectName: "copy-button"

                Layout.preferredWidth: root.appearance.iconButtonSize
                Layout.preferredHeight: root.appearance.iconButtonSize
                radius: root.appearance.radius
                color: root.copyHeld
                    ? root.appearance.pressFill
                    : (root.copyHovered ? root.appearance.hoverFill : "transparent")
                border.width: root.appearance.borderWidth
                border.color: root.copyHovered || root.copyHeld ? root.appearance.gilt : "transparent"

                Behavior on color {
                    ColorAnimation {
                        duration: root.copyHeld ? root.appearance.motionPressDuration : root.appearance.motionControlDuration
                        easing: root.appearance.motionControlEasing
                    }
                }
                Behavior on border.color {
                    ColorAnimation {
                        duration: root.appearance.motionControlDuration
                        easing: root.appearance.motionControlEasing
                    }
                }

                MaterialIcon {
                    anchors.centerIn: parent
                    icon: root.copied ? "check" : "content_copy"
                    iconSize: root.appearance.iconSizeSm
                    iconColor: root.copied ? root.appearance.accentInk : root.appearance.textMuted
                }

                Accessible.name: "Copy message"
                Accessible.role: Accessible.Button

                MouseArea {
                    id: copyArea

                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.copyMessage()
                }
            }
        }
    }

    // One handler, not two: a second `onNotificationChanged` in the same object
    // replaces the first, which is how the chip's clock went missing.
    onNotificationChanged: {
        if (root.notification)
            root.clockLabel = Qt.formatTime(new Date(), "HH:mm");
        if (!root.notification || root.entered)
            return;
        root.entered = true;
        root.x = root.width;
        root.opacity = 0;
        enter.start();
    }

    function close() {
        if (!root.notification || root.leaving)
            return;
        root.leaving = true;
        leave.start();
    }

    function copyMessage() {
        if (!root.notification)
            return;
        var summary = String(root.notification.summary);
        var body = String(root.notification.body);
        Quickshell.clipboardText = [summary, body].filter(part => part.length > 0).join("\n");
        root.copied = true;
        copyFeedback.restart();
    }

    // One shot, no hover pause: the toast dies at five seconds no matter where the
    // pointer sits, and the exit is the animation below, never a hard removal.
    Timer {
        interval: root.lifetimeMs
        running: !!root.notification && !root.leaving
        onTriggered: root.close()
    }

    Timer {
        id: copyFeedback

        interval: 900 // how long the check glyph stays after a copy
        onTriggered: root.copied = false
    }

    ParallelAnimation {
        id: enter

        NumberAnimation {
            target: root
            property: "x"
            to: 0
            duration: root.appearance.motionControlDuration
            easing: root.appearance.motionControlEasing
        }
        NumberAnimation {
            target: root
            property: "opacity"
            to: 1
            duration: root.appearance.motionControlDuration
            easing: root.appearance.motionControlEasing
        }
    }

    ParallelAnimation {
        id: leave

        NumberAnimation {
            target: root
            property: "x"
            to: root.width
            duration: root.appearance.notificationsSlideMs
            easing: root.appearance.motionControlEasing
        }
        NumberAnimation {
            target: root
            property: "opacity"
            to: 0
            duration: root.appearance.notificationsSlideMs
            easing: root.appearance.motionControlEasing
        }
        onFinished: {
            if (root.notification)
                root.notification.dismiss();
        }
    }
}
