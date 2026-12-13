import Quickshell
import Quickshell.Wayland
import QtQuick

// Probe: the states this board cannot be put into on demand.
//
//   quickshell -p config/quickshell/todo/test.qml
//
// Five copies of the card, driven by fixtures instead of by `hermes kanban`: the
// sheet's own four tasks, a done tab, an empty board, and the new-task form with and
// without a title. The cards draw what they are handed, so this is the code the panel
// runs — only the data is borrowed.
ShellRoot {
    id: probe

    readonly property var board: [
        { id: "a", title: "Ship panel set", status: "ready", category: 1, priority: 0 },
        { id: "b", title: "Review theme", status: "ready", category: 2, priority: 0 },
        { id: "c", title: "Write changelog", status: "ready", category: 3, priority: 0 },
        { id: "d", title: "Tidy screenshots", status: "ready", category: 4, priority: 0 },
        { id: "e", title: "Renew the domain before it lapses", status: "ready", category: 0, priority: 0 },
        { id: "f", title: "Ask about the invoice", status: "done", category: 2, priority: 0 },
        { id: "g", title: "Read the spec", status: "done", category: 0, priority: 0 }
    ]

    PanelWindow {
        anchors {
            top: true
            left: true
        }
        margins {
            top: 80
            left: 80
        }

        implicitWidth: 1200
        implicitHeight: 800
        color: Appearance.surface
        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:todo-probe"

        Column {
            x: 20
            y: 20
            spacing: 20

            Row {
                spacing: 24

                TodoList {
                    width: Appearance.todoWidth
                    height: implicitHeight
                    tasks: probe.board
                    view: "open"
                }

                TodoList {
                    width: Appearance.todoWidth
                    height: implicitHeight
                    tasks: probe.board
                    view: "done"
                }

                TodoList {
                    width: Appearance.todoWidth
                    height: implicitHeight
                    tasks: []
                    view: "open"
                }
            }

            Row {
                spacing: 24

                TodoNew {
                    width: Appearance.todoWidth
                    height: implicitHeight
                    title: "Ship panel set"
                    category: 2
                }

                TodoNew {
                    width: Appearance.todoWidth
                    height: implicitHeight
                    title: ""
                    category: 0
                }

                TodoList {
                    width: Appearance.todoWidth
                    height: implicitHeight
                    // Six open, four drawn: the fifth row is the one the cursor scrolls to.
                    tasks: probe.board
                    view: "open"
                    cursor: 4
                }
            }
        }
    }
}
