import QtQuick

// One circular action in the greeter's power row: suspend, reboot, power off.
// Its own file because an inline `component` inside the scaled frame cannot see
// the greeter's appearance object; it instantiates the same generated tokens.
Rectangle {
  id: button

  GreeterAppearance { id: appearance }

  property string glyph: ""
  signal activated()

  width: 44
  height: 44
  radius: width / 2
  color: "transparent"
  border.width: appearance.hairline
  border.color: appearance.textMuted

  Text {
    anchors.centerIn: parent
    text: button.glyph
    color: appearance.textSoft
    font.family: appearance.fontIcons
    font.pixelSize: appearance.sizeHeadline
    font.weight: Font.DemiBold
  }

  MouseArea {
    anchors.fill: parent
    cursorShape: Qt.PointingHandCursor
    onClicked: button.activated()
  }
}
