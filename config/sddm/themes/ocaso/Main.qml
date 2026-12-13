import QtQuick

// SDDM greeter — "B · editorial" from 01 · SDDM.
//
// Two columns on a bare field, no card: the machine on the left (wordmark, the
// clock at full size, the date, one mono line of boot facts), the account on the
// right (label, avatar, name, address, password, action, session and power row).
// A 1 px rule at x = 779 separates them and stops short of both edges.
//
// Every number below is the sheet's own, in the sheet's 1440 × 810 frame, and
// the frame is scaled to whatever the greeter view is. SDDM starts at
// 1920 × 1080 here, so the factor is exactly 4/3. Colours, radii, spacing and
// type come from GreeterAppearance.qml, which scripts/theme/apply.py writes into
// this directory.
Rectangle {
  id: root

  width: screenModel.geometry(screenModel.primary).width
  height: screenModel.geometry(screenModel.primary).height
  color: appearance.surface

  GreeterAppearance { id: appearance }

  readonly property real scale: Math.min(width / appearance.lockFrameWidth,
                                         height / appearance.lockFrameHeight)

  // --- account -------------------------------------------------------------
  property string currentUser: userModel.lastUser
  readonly property string displayName: (config.DisplayName || root.currentUser)
  readonly property string address: config.Email || ""

  readonly property string initials: {
    var parts = root.displayName.trim().split(/\s+/)
    var first = parts.length > 0 && parts[0] ? parts[0][0] : ""
    var last = parts.length > 1 ? parts[parts.length - 1][0] : ""
    return (first + last).toUpperCase()
  }

  // --- state ---------------------------------------------------------------
  property bool failed: false
  property bool verifying: false
  property bool revealed: false
  property date now: new Date()

  // Nothing while the button already says "signing in…": two lines saying the
  // same thing is one line too many on a screen this empty.
  readonly property string hintText: root.verifying
    ? ""
    : (root.failed ? "incorrect password" : "Press Enter to sign in")

  // The sheet carries a mono line here ("session 04:12 · kernel 7.3.7"). It is
  // not drawn: the greeter has no process to run and Qt blocks file reads from
  // QML (QML_XHR_ALLOW_FILE_READ), so the only way to know the uptime or the
  // kernel is to bake a value that is wrong the moment the machine reboots.
  // A missing line beats a line that lies.

  function attempt() {
    if (root.verifying || passwordInput.text === "")
      return
    root.failed = false
    root.verifying = true
    guard.restart()
    sddm.login(root.currentUser, passwordInput.text, sessionIndex)
  }

  // The session the greeter will start. Plain Hyprland wins over the
  // uwsm-managed entry: an entry that cannot start is not a match worth taking.
  property int sessionIndex: {
    var best = -1, bestRank = 0
    for (var i = 0; i < sessionModel.rowCount(); i++) {
      var name = root.sessionLabel(i)
      var rank = root.sessionRank(name)
      if (rank > bestRank) { bestRank = rank; best = i }
    }
    return best >= 0 ? best : sessionModel.lastIndex
  }

  function sessionRank(name) {
    var lowered = name.toLowerCase()
    if (lowered === "hyprland")
      return 3
    if (lowered.indexOf("hyprland") === -1)
      return 0
    return lowered.indexOf("uwsm") === -1 ? 2 : 1
  }

  // Session names, harvested from the model's own roles. The session model does
  // not implement DisplayRole, so `data(index, Qt.DisplayRole)` answers an empty
  // string for every row; SddmComponents' ComboBox reads the `name` role through
  // its delegate instead, which is what the hidden Repeater below does.
  property var sessionTitles: []

  function sessionName(index) {
    var title = root.sessionTitles[index]
    return title === undefined ? "" : title
  }

  // A session's label. The `name` role carries what the .desktop calls itself
  // ("Hyprland"); the test backend fills it with its sessions directory instead,
  // which is not a name, so a path is rejected and the entry file is prettified
  // in its place. No path ever reaches the chip.
  function prettySession(value) {
    var text = String(value || "")
    if (text === "" || text.indexOf("/") !== -1)
      return ""
    text = text.replace(/\.desktop$/, "")
    if (text.slice(-9) === "-sessions")
      return ""
    return text.charAt(0).toUpperCase() + text.slice(1)
  }

  function sessionLabel(index) {
    if (index < 0 || index >= sessionModel.rowCount())
      return ""
    var row = sessionModel.index(index, 0)
    var name = prettySession(sessionModel.data(row, Qt.UserRole + 1))
    if (name === "")
      name = prettySession(String(sessionModel.data(row, Qt.UserRole + 2) || "").split("/").pop())
    return name === "" ? "session" : name
  }

  Connections {
    target: sddm
    function onLoginFailed() {
      guard.stop()
      root.verifying = false
      root.failed = true
      passwordInput.text = ""
      passwordInput.forceActiveFocus()
      failure.restart()
    }
    function onLoginSucceeded() {
      root.verifying = false
      root.failed = false
    }
  }

  Timer {
    id: failure
    interval: 4000
    onTriggered: root.failed = false
  }

  // An attempt nobody answers must hand the field back instead of leaving the
  // button disabled in "signing in…" forever.
  Timer {
    id: guard
    interval: 12000
    onTriggered: root.verifying = false
  }

  Timer {
    interval: 1000
    running: true
    repeat: true
    onTriggered: root.now = new Date()
  }

  // --- the sheet's frame, scaled -------------------------------------------
  Item {
    id: design
    width: appearance.lockFrameWidth
    height: appearance.lockFrameHeight
    anchors.centerIn: parent
    scale: root.scale

    readonly property int colX: 879
    readonly property int colW: 464

    // ══ left: the machine ══════════════════════════════════════════════════
    Text {
      x: 88; y: 48
      text: appearance.name.toUpperCase()
      color: appearance.textSoft
      font.family: appearance.fontSans
      font.pixelSize: appearance.sizeMicro
      font.weight: Font.Medium
      font.letterSpacing: appearance.trackingWidest
    }

    Text {
      x: 1352 - width; y: 47
      text: "ARCH \u00B7 " + appearance.name.toUpperCase()
      color: appearance.textMuted
      font.family: appearance.fontMono
      font.pixelSize: appearance.sizeSmall
      font.letterSpacing: appearance.trackingTag
    }

    Text {
      x: 84; y: 203
      text: Qt.formatTime(root.now, "HH:mm")
      color: appearance.textInk
      font.family: appearance.fontSans
      font.pixelSize: appearance.sizeMasthead
      font.weight: Font.Normal
      font.letterSpacing: appearance.trackingMasthead
    }

    Text {
      x: 88; y: 471
      text: Qt.formatDate(root.now, "dddd, d MMMM")
      color: appearance.textMuted
      font.family: appearance.fontSans
      font.pixelSize: appearance.sizeBody
      font.letterSpacing: 0.3
    }

    // ══ the rule between the columns ════════════════════════════════════════
    Rectangle {
      x: 779; y: 175
      width: 1
      height: 470
      color: appearance.surfaceRaisedHigh
    }

    // ══ right: the account ══════════════════════════════════════════════════
    Text {
      x: design.colX; y: 231
      text: "SIGN IN"
      color: appearance.textMuted
      font.family: appearance.fontSans
      font.pixelSize: appearance.sizeMicro
      font.weight: Font.Medium
      font.letterSpacing: appearance.trackingWide
    }

    Rectangle {
      x: design.colX; y: 267
      width: 72; height: 72
      radius: width / 2
      color: "transparent"
      border.width: appearance.hairline
      border.color: appearance.textMuted

      Text {
        anchors.centerIn: parent
        text: root.initials
        color: appearance.textInk
        font.family: appearance.fontSans
        font.pixelSize: appearance.sizeDisplay
        font.weight: Font.Medium
        font.letterSpacing: 1
      }
    }

    Text {
      x: design.colX; y: 367
      text: root.displayName
      color: appearance.textInk
      font.family: appearance.fontSans
      font.pixelSize: appearance.sizeHero
      font.weight: Font.Medium
    }

    Text {
      x: design.colX; y: 415
      text: root.address
      visible: root.address !== ""
      color: appearance.textMuted
      font.family: appearance.fontSans
      font.pixelSize: appearance.sizeCaption
    }

    // --- password: a pill with no label, the dots say what it wants ----------
    Rectangle {
      id: field
      x: design.colX; y: 461
      width: design.colW; height: 56
      radius: width / 2
      color: "transparent"
      border.width: appearance.hairline
      border.color: root.failed ? appearance.danger : appearance.textInk

      TextInput {
        id: passwordInput
        objectName: "passwordInput"

        x: 25
        height: parent.height
        width: parent.width - 25 - 44
        verticalAlignment: TextInput.AlignVCenter
        enabled: !root.verifying
        echoMode: root.revealed ? TextInput.Normal : TextInput.Password
        passwordCharacter: "\u2022"
        inputMethodHints: Qt.ImhSensitiveData
        color: appearance.textInk
        selectionColor: appearance.textInk
        selectedTextColor: appearance.inkOnAccent
        font.family: appearance.fontSans
        font.pixelSize: appearance.sizeTitle
        font.letterSpacing: appearance.trackingTag

        cursorDelegate: Component {
          Rectangle {
            width: appearance.hairline
            height: 20
            color: appearance.textInk
            visible: passwordInput.activeFocus
          }
        }

        onTextChanged: {
          if (text.length > 0) {
            root.failed = false
            failure.stop()
          }
        }

        Keys.onPressed: (event) => {
          if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
            root.attempt()
            event.accepted = true
          } else if (event.key === Qt.Key_Escape
                     || (event.modifiers & Qt.ControlModifier && event.key === Qt.Key_U)) {
            text = ""
            event.accepted = true
          }
        }
      }

      Text {
        anchors.right: parent.right
        anchors.rightMargin: 17
        anchors.verticalCenter: parent.verticalCenter
        text: root.revealed ? "visibility_off" : "visibility"
        color: appearance.textMuted
        font.family: appearance.fontIcons
        font.pixelSize: appearance.sizeHeadline
        font.weight: Font.DemiBold
      }

      MouseArea {
        anchors.right: parent.right
        anchors.rightMargin: 8
        width: 38
        height: parent.height
        cursorShape: Qt.PointingHandCursor
        onClicked: {
          root.revealed = !root.revealed
          passwordInput.forceActiveFocus()
        }
      }
    }

    // --- the one filled control on the screen -------------------------------
    Rectangle {
      id: submit
      x: design.colX; y: 537
      width: design.colW; height: 52
      radius: width / 2
      color: root.verifying ? appearance.textMuted : appearance.accent

      Text {
        anchors.centerIn: parent
        text: root.verifying ? "SIGNING IN\u2026" : "SIGN IN"
        color: appearance.inkOnAccent
        font.family: appearance.fontSans
        font.pixelSize: appearance.sizeSmall
        font.weight: Font.Medium
        font.letterSpacing: appearance.trackingWide
      }

      MouseArea {
        anchors.fill: parent
        enabled: !root.verifying
        cursorShape: Qt.PointingHandCursor
        onClicked: root.attempt()
      }
    }

    // --- session and power ---------------------------------------------------
    Rectangle {
      id: sessionChip
      x: design.colX; y: 625
      width: 272; height: 44
      radius: width / 2
      color: "transparent"
      border.width: appearance.hairline
      border.color: appearance.textMuted

      Text {
        x: 17
        anchors.verticalCenter: parent.verticalCenter
        text: "grid_view"
        color: appearance.textSoft
        font.family: appearance.fontIcons
        font.pixelSize: appearance.sizeTitle
        font.weight: Font.DemiBold
      }

      Text {
        x: 45
        width: 180
        anchors.verticalCenter: parent.verticalCenter
        text: root.sessionName(root.sessionIndex)
        elide: Text.ElideRight
        color: appearance.textSoft
        font.family: appearance.fontSans
        font.pixelSize: appearance.sizeCaption
      }

      Text {
        x: 237
        anchors.verticalCenter: parent.verticalCenter
        text: "expand_more"
        color: appearance.textMuted
        font.family: appearance.fontIcons
        font.pixelSize: appearance.sizeTitle
        font.weight: Font.DemiBold
      }

      MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: sessionMenu.visible = !sessionMenu.visible
      }
    }

    // The list opens upward: downward it would cover the power row.
    Rectangle {
      id: sessionMenu
      visible: false
      x: design.colX
      y: 625 - height - 8
      width: 272
      height: Math.min(sessionModel.rowCount(), 6) * 32 + 16
      radius: appearance.radiusLg
      color: appearance.surfaceRaised
      border.width: appearance.hairline
      border.color: appearance.surfaceRaisedHigh

      Column {
        anchors.fill: parent
        anchors.margins: 8

        Repeater {
          model: sessionModel

          delegate: Rectangle {
            id: sessionRow
            required property int index

            width: sessionMenu.width - 16
            height: 32
            radius: appearance.radiusSm
            color: sessionRow.index === root.sessionIndex ? appearance.textInk : "transparent"

            Text {
              x: 10
              anchors.verticalCenter: parent.verticalCenter
              text: root.sessionName(sessionRow.index)
              color: sessionRow.index === root.sessionIndex ? appearance.inkOnAccent : appearance.textInk
              font.family: appearance.fontSans
              font.pixelSize: appearance.sizeCaption
            }

            MouseArea {
              anchors.fill: parent
              onClicked: {
                root.sessionIndex = sessionRow.index
                sessionMenu.visible = false
              }
            }
          }
        }
      }
    }

    // Session labels, harvested from the model's roles. Roles reach a delegate as
    // properties of `model` (`name`, `file`), which is how SddmComponents' own
    // ComboBox reads them; `data(index, Qt.DisplayRole)` answers an empty string
    // for every row.
    Repeater {
      model: sessionModel

      delegate: Item {
        required property int index

        Component.onCompleted: {
          var titles = root.sessionTitles.slice()
          titles[index] = root.sessionLabel(index)
          root.sessionTitles = titles
        }
      }
    }

    PowerButton {
      x: 1187; y: 625
      glyph: "bedtime"
      onActivated: sddm.suspend()
    }

    PowerButton {
      x: 1243; y: 625
      glyph: "restart_alt"
      onActivated: sddm.reboot()
    }

    PowerButton {
      x: 1299; y: 625
      glyph: "power_settings_new"
      onActivated: sddm.powerOff()
    }

    Text {
      x: design.colX; y: 705
      text: root.hintText
      color: root.failed ? appearance.danger : appearance.textFaint
      font.family: appearance.fontMono
      font.pixelSize: appearance.sizeMicro
      font.letterSpacing: 1
    }
  }

  Component.onCompleted: passwordInput.forceActiveFocus()
}
