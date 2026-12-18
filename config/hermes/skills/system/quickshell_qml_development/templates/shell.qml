// Minimal Quickshell 0.3.2 panel probe.
// Copy to a directory as shell.qml and run: timeout 15 qs -p <dir>
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import QtQuick

ShellRoot {
  Variants {
    model: Quickshell.screens

    PanelWindow {
      property var modelData
      screen: modelData
      anchors { top: true; left: true; right: true }
      implicitHeight: 32
      color: "transparent"

      Rectangle {
        anchors.fill: parent
        color: "#1d1f1e"

        Text {
          anchors.centerIn: parent
          color: "#ebf1e5"
          text: Hyprland.focusedWorkspace ? Hyprland.focusedWorkspace.name : "-"
        }
      }
    }
  }

  IpcHandler {
    target: "testpanel"
    property bool open: false
    function toggle(): void { open = !open; }
  }
}
