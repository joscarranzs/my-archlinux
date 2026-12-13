import Quickshell
import Quickshell.Io
import Quickshell.Services.Pam
import QtQuick
import QtQuick.Effects

// Lock / A from 02 · Lock Screen: one centred column over the session's own
// wallpaper, blurred — clock at full size, date, the account, the password pill,
// and a ruled footer with the session time and the three status glyphs.
//
// The surface is authored in the sheet's 1440 × 810 frame and scaled to whatever
// the lock surface is, exactly like the greeter. Colours, sizes and the pill's
// geometry come from Appearance; positions are the sheet's grid.
Rectangle {
    id: lock

    signal unlocked()

    readonly property var a: Appearance
    readonly property string userName: Quickshell.env("USER")
    readonly property string displayName: {
        // GECOS is empty on this box, so the account shows its short name rather
        // than an invented "First Last".
        return userName
    }

    property bool failed: false
    property bool verifying: false
    property bool answered: false
    property bool revealed: false
    property date now: new Date()
    property string sessionTime: ""

    readonly property string hintText: lock.verifying
        ? "unlocking\u2026"
        : (lock.failed ? "Incorrect password" : "Enter or click to unlock")

    color: "#000"

    // ── background: the session's wallpaper, blurred ────────────────────────
    Image {
        id: wallpaper
        anchors.fill: parent
        source: "file://" + Quickshell.env("HOME") + "/.wallpapers/active.png"
        fillMode: Image.PreserveAspectCrop
        visible: false
    }

    MultiEffect {
        anchors.fill: parent
        source: wallpaper
        blurEnabled: true
        blur: 28
        blurMax: 48
    }

    // A wash of the base colour keeps the ink readable over a bright wallpaper.
    Rectangle {
        anchors.fill: parent
        color: lock.a.surface
        opacity: 0.55
    }

    Item {
        id: frame
        width: lock.a.lockFrameWidth
        height: lock.a.lockFrameHeight
        anchors.centerIn: parent
        scale: Math.min(lock.width / width, lock.height / height)

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 125
            text: Qt.formatTime(lock.now, "HH:mm")
            color: lock.a.textInk
            font.family: lock.a.fontSans
            font.pixelSize: lock.a.lockClockSize
            font.weight: Font.Normal
            font.letterSpacing: -9
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 385
            text: Qt.formatDate(lock.now, "dddd, d MMMM")
            color: lock.a.textMuted
            font.family: lock.a.fontSans
            font.pixelSize: lock.a.sizeBody
            font.letterSpacing: 0.4
        }

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 423
            width: lock.a.lockAvatar
            height: lock.a.lockAvatar
            radius: width / 2
            color: "transparent"
            border.width: lock.a.hairline
            border.color: lock.a.textMuted

            Text {
                anchors.centerIn: parent
                text: lock.initials(lock.displayName)
                color: lock.a.textInk
                font.family: lock.a.fontSans
                font.pixelSize: lock.a.lockInitialsSize
                font.weight: Font.Medium
                font.letterSpacing: 1
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 527
            text: lock.displayName
            color: lock.a.textInk
            font.family: lock.a.fontSans
            font.pixelSize: lock.a.lockNameSize
            font.weight: Font.Medium
        }

        // ── the password pill ───────────────────────────────────────────────
        Rectangle {
            id: field
            anchors.horizontalCenter: parent.horizontalCenter
            y: 577
            width: lock.a.lockFieldWidth
            height: lock.a.lockFieldHeight
            radius: width / 2
            color: Qt.rgba(lock.a.textInk.r, lock.a.textInk.g, lock.a.textInk.b, 0.06)
            border.width: lock.a.hairline
            border.color: lock.failed
                ? lock.a.danger
                : Qt.rgba(lock.a.textInk.r, lock.a.textInk.g, lock.a.textInk.b, 0.35)

            TextInput {
                id: passwordInput
                objectName: "passwordInput"

                x: 23
                height: parent.height
                width: parent.width - 23 - 45
                verticalAlignment: TextInput.AlignVCenter
                focus: true
                enabled: !lock.verifying
                echoMode: lock.revealed ? TextInput.Normal : TextInput.Password
                passwordCharacter: "\u2022"
                inputMethodHints: Qt.ImhSensitiveData
                color: lock.a.textInk
                selectionColor: lock.a.textInk
                selectedTextColor: lock.a.inkOnAccent
                font.family: lock.a.fontSans
                font.pixelSize: lock.a.lockNameSize
                font.letterSpacing: 2

                cursorDelegate: Component {
                    Rectangle {
                        width: lock.a.hairline
                        height: lock.a.lockCursorHeight
                        color: lock.a.textInk
                        visible: passwordInput.activeFocus
                    }
                }

                onTextChanged: if (text.length > 0) lock.failed = false

                Keys.onPressed: (event) => {
                    if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                        console.log("lock: enter pressed with " + passwordInput.text.length + " chars")
                        lock.attempt()
                        event.accepted = true
                    } else if (event.key === Qt.Key_Escape) {
                        text = ""
                        event.accepted = true
                    }
                }
            }

            Text {
                anchors.right: parent.right
                anchors.rightMargin: lock.a.lockEyeInset
                anchors.verticalCenter: parent.verticalCenter
                text: lock.revealed ? "visibility_off" : "visibility"
                color: Qt.rgba(lock.a.textInk.r, lock.a.textInk.g, lock.a.textInk.b, 0.4)
                font.family: lock.a.fontIcons
                font.pixelSize: lock.a.lockGlyph
                font.weight: Font.DemiBold
            }

            MouseArea {
                anchors.right: parent.right
                anchors.rightMargin: lock.a.lockTargetInset
                width: lock.a.lockTargetWidth
                height: parent.height
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    lock.revealed = !lock.revealed
                    passwordInput.forceActiveFocus()
                }
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 653
            text: lock.hintText
            color: lock.failed
                ? lock.a.danger
                : Qt.rgba(lock.a.textMuted.r, lock.a.textMuted.g, lock.a.textMuted.b, 0.9)
            font.family: lock.a.fontMono
            font.pixelSize: lock.a.sizeMicro
            font.letterSpacing: 1
        }

        // ── footer ──────────────────────────────────────────────────────────
        Rectangle {
            x: lock.a.lockInset
            y: 719
            width: frame.width - 2 * lock.a.lockInset
            height: lock.a.hairline
            color: Qt.rgba(lock.a.textInk.r, lock.a.textInk.g, lock.a.textInk.b, 0.12)
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 747
            text: "lock \u00B7 session " + lock.sessionTime
            color: Qt.rgba(lock.a.textMuted.r, lock.a.textMuted.g, lock.a.textMuted.b, 0.8)
            font.family: lock.a.fontMono
            font.pixelSize: lock.a.sizeMicro
            font.letterSpacing: 0.8
        }

    }

    // ── authentication ──────────────────────────────────────────────────────
    PamContext {
        id: pam
        user: lock.userName
        config: "login"

        // The signal carries no arguments: the prompt state lives on the context
        // (responseRequired, message). Reading handler parameters here is what
        // made the first version sit in "unlocking…" forever — `responseRequired`
        // was undefined, so nothing was ever answered.
        onPamMessage: {
            console.log("lock: pam prompt req=" + pam.responseRequired + " err=" + pam.messageIsError
                        + " text=" + JSON.stringify(pam.message))
            if (!pam.responseRequired)
                return
            if (!lock.answered) {
                lock.answered = true
                pam.respond(passwordInput.text)
                return
            }
            // A second prompt inside one attempt means the password was wrong:
            // answering it again would just burn PAM's retries with the same text.
            pam.abort()
        }

        onCompleted: (result) => {
            console.log("lock: pam completed result=" + result)
            guard.stop()
            lock.verifying = false
            lock.answered = false
            if (result === PamResult.Success) {
                passwordInput.text = ""
                lock.unlocked()
            } else {
                lock.failed = true
                passwordInput.text = ""
                passwordInput.forceActiveFocus()
            }
        }

        onError: (error) => {
            console.log("lock: pam error " + error)
            guard.stop()
            lock.verifying = false
            lock.failed = true
            console.log("lock: pam error " + error)
        }
    }

    // An attempt nobody answers must hand the field back instead of leaving the
    // pill disabled in "unlocking…" forever.
    Timer {
        id: guard
        interval: 15000
        onTriggered: lock.verifying = false
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: lock.now = new Date()
    }

    function attempt() {
        if (lock.verifying || passwordInput.text === "")
            return
        lock.failed = false
        lock.verifying = true
        lock.answered = false
        guard.restart()
        if (!pam.start()) {
            guard.stop()
            lock.verifying = false
            lock.failed = true
        }
    }

    function initials(name) {
        var parts = (name || "").trim().split(/\s+/)
        var first = parts.length > 0 && parts[0] ? parts[0][0] : ""
        var last = parts.length > 1 ? parts[parts.length - 1][0] : ""
        return (first + last).toUpperCase()
    }

    // The session's own length, from /proc: one read at load, then a minute at a
    // time so the footer does not spawn a process every second.
    Process {
        id: uptime
        command: ["sh", "-c", "cut -d. -f1 /proc/uptime"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: {
                var seconds = parseInt(text.trim(), 10)
                if (isNaN(seconds))
                    return
                lock.sessionTime = ("0" + Math.floor(seconds / 3600)).slice(-2) + ":"
                                 + ("0" + Math.floor((seconds % 3600) / 60)).slice(-2)
            }
        }
    }

    Timer {
        interval: 60000
        running: true
        repeat: true
        onTriggered: {
            var parts = lock.sessionTime.split(":")
            if (parts.length !== 2)
                return
            var minutes = parseInt(parts[0], 10) * 60 + parseInt(parts[1], 10) + 1
            lock.sessionTime = ("0" + Math.floor(minutes / 60)).slice(-2) + ":"
                             + ("0" + (minutes % 60)).slice(-2)
        }
    }

    // Evidence for the next failure: the log is written to disk by lock.sh, so a
    // lock that goes wrong leaves a trace instead of a black screen and a guess.
    Component.onCompleted: console.log("lock: surface ready, user=" + lock.userName)

    // The surface is mapped after the component completes, so the one
    // forceActiveFocus() at load landed on nothing (focus=false) and every
    // keystroke went to the compositor instead of the field. Keep asking until
    // the compositor hands the keyboard over.
    Timer {
        interval: 200
        repeat: true
        running: true
        onTriggered: {
            if (passwordInput.activeFocus) {
                console.log("lock: field has focus")
                running = false
            } else {
                passwordInput.forceActiveFocus()
            }
        }
    }
}
