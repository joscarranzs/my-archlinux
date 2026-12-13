import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The todo panel: the `hermes kanban` board as a list, with the same card drawn twice —
// list and new task.
//
// `scripts/session/kanban-feed.py` is the whole data layer: it lists the board as
// {tasks, error} and takes every mutation through `hermes kanban`, so the panel never
// reimplements a board rule. It is polled while the panel is open and re-read after each
// action; a mutation that fails leaves the list as it was, which is what makes the
// failure visible without inventing an error state the sheet does not draw.
ShellRoot {
    id: shell

    property bool opened: false
    // "list" or "new".
    property string mode: "list"
    // "open" or "done" — which tab the list is showing.
    property string view: "open"
    property int cursor: 0
    property var tasks: []
    property string draftTitle: ""
    property int draftCategory: 0
    // A refresh asked for while the listing process is still in flight: the flag is what
    // stops a tick that landed mid-run from being dropped and leaving the card stale
    // until the next ten-second poll.
    property bool pendingRefresh: false
    // A mutation is in flight: the CLI takes four seconds to answer (its Python startup,
    // measured), so the card has to say "working" instead of looking dead, and a second
    // click must not become a second card.
    property bool busy: false
    // The card the action is about, so the row it belongs to can show it is the one in
    // flight instead of the whole list dimming.
    property string pendingId: ""
    // The action in flight is a CLEAR: only the label can show that one.
    property bool clearing: false
    // The mutation succeeded but the list on screen is still the old one: the form closes
    // on the data, not on the exit code, so nothing appears "two seconds later".
    property bool awaitingList: false

    readonly property var helperCommand: ["python3",
        Quickshell.env("HOME") + "/.scripts/session/kanban-feed.py"]
    readonly property var openTasks: tasks.filter(t => t.status !== "done")
    readonly property var doneTasks: tasks.filter(t => t.status === "done")
    readonly property var visibleTasks: view === "open" ? openTasks : doneTasks

    function ingest(line) {
        try {
            const blob = JSON.parse(line)
            tasks = Array.isArray(blob.tasks) ? blob.tasks : []
            if (blob.error)
                console.log("todo: " + blob.error)
        } catch (e) {
            console.log("todo: the helper printed something that is not JSON")
        }
        clampCursor()
        if (awaitingList) {
            awaitingList = false
            busy = false
            pendingId = ""
            clearing = false
            if (mode === "new")
                backToList()
        }
    }

    function clampCursor() {
        const last = Math.max(0, visibleTasks.length - 1)
        cursor = Math.max(0, Math.min(cursor, last))
    }

    function refresh() {
        if (feed.running) {
            pendingRefresh = true
            return
        }
        feed.running = true
    }

    function act(args) {
        // Built from the constant, not read back off the listing process: `command` is a
        // binding target, and a mutation that depends on reading it is one restart away
        // from running with an empty argv.
        busy = true
        action.command = helperCommand.concat(["act"], args)
        action.running = true
    }

    function show() {
        opened = true
        mode = "list"
        refresh()
        keys.tries = 0
        focusRetry.running = true
    }

    function close() {
        if (opened)
            opened = false
    }

    function move(delta) {
        cursor = Math.max(0, Math.min(visibleTasks.length - 1, cursor + delta))
    }

    function toggleCurrent() {
        if (cursor >= 0 && cursor < visibleTasks.length)
            toggle(visibleTasks[cursor].id)
    }

    // The rows are ordered by the card, not by the helper, so `id` comes from what is
    // on screen rather than from the helper's array.
    //
    // `--result` is not decoration: `hermes kanban complete` refuses a card that carries
    // no result ("completion blocked"), so the checkbox has to say who closed it.
    function toggle(id) {
        if (!id || busy)
            return
        pendingId = id
        act(["complete", id, "--result", "Ticked done in the todo panel"])
    }

    function clearDone() {
        if (busy)
            return
        const ids = doneTasks.map(t => t.id)
        if (ids.length === 0)
            return
        clearing = true
        // Archive, not delete: the card leaves the board and `list --archived` still
        // has it. The CLI treats an id list as its default mode.
        act(["archive"].concat(ids))
    }

    function startNew() {
        draftTitle = ""
        draftCategory = 0
        mode = "new"
        newFocus.running = true
    }

    function backToList() {
        mode = "list"
        keys.tries = 0
        focusRetry.running = true
    }

    function save() {
        const title = draftTitle.trim()
        // One card per press: a create costs four seconds, and a second click during
        // those four is the user asking again, not asking for two.
        if (busy || title === "")
            return
        act(["create", title, "--json", "--category", "C" + draftCategory])
    }

    Process {
        id: feed
        command: shell.helperCommand
        // At load, not on open: a probe that reaches the panel before anyone clicks it
        // must not read an empty board.
        running: true
        stdout: SplitParser {
            onRead: (line) => shell.ingest(line)
        }

        onExited: {
            if (shell.pendingRefresh) {
                shell.pendingRefresh = false
                shell.refresh()
            }
        }
    }

    Process {
        id: action
        command: []

        stderr: StdioCollector {
            id: actionError
        }

        // The exit code is the outcome: `kanban-feed.py` returns 1 when the board refused
        // an action, so nothing here parses its stdout (a `SplitParser` on a Process whose
        // `command` is assigned after load never delivered — measured twice).
        onExited: (code) => {
            if (code !== 0) {
                console.log("todo: " + actionError.text.trim())
                shell.busy = false
                shell.pendingId = ""
                shell.clearing = false
                shell.awaitingList = false
                shell.refresh()
                return
            }
            // The board is the truth: the card keeps its "saving" face until the list
            // that includes the change has arrived, and only then steps back.
            shell.awaitingList = true
            shell.refresh()
        }
    }

    Timer {
        // A mutation that never answers must not leave the card frozen: the CLI has been
        // seen to take 6.5 s, so fifteen is the point where waiting is not the story.
        interval: 15000
        running: shell.busy
        onTriggered: {
            console.log("todo: the action never answered; clearing the pending state")
            shell.busy = false
            shell.pendingId = ""
            shell.clearing = false
            shell.awaitingList = false
            shell.refresh()
        }
    }

    Timer {
        // Only while the panel is up: the board is not a live feed and a poll per
        // panel per ten seconds is already more than it changes.
        interval: 10000
        repeat: true
        running: shell.opened
        onTriggered: shell.refresh()
    }

    IpcHandler {
        target: "todo"

        function toggle(): void {
            if (shell.opened) shell.close()
            else shell.show()
        }

        function open(): void {
            shell.show()
        }

        function close(): void {
            shell.close()
        }

        function status(): string {
            return shell.opened ? "open" : "closed"
        }

        // The same call the ten-second timer makes, for a probe that just wrote to the
        // board and does not want to wait for the tick.
        function refresh(): void {
            shell.refresh()
        }

        // Everything the card drew, so a probe can assert on it without pixels.
        function state(): string {
            return JSON.stringify({
                mode: shell.mode,
                view: shell.view,
                cursor: shell.cursor,
                open: shell.openTasks.length,
                done: shell.doneTasks.length,
                titles: shell.visibleTasks.map(t => t.title),
                draftTitle: shell.draftTitle,
                draftCategory: shell.draftCategory,
                busy: shell.busy,
                pendingId: shell.pendingId
            })
        }

        function board(): string {
            return JSON.stringify(shell.tasks)
        }

        function cursorIndex(): int {
            return shell.cursor
        }

        function next(): void {
            shell.move(1)
        }

        function prev(): void {
            shell.move(-1)
        }

        function setView(name: string): void {
            if (name === "open" || name === "done") {
                shell.view = name
                shell.cursor = 0
            }
        }

        function toggleCurrent(): void {
            shell.toggleCurrent()
        }

        function clearDone(): void {
            shell.clearDone()
        }

        function newTask(): void {
            shell.startNew()
        }

        function cancel(): void {
            shell.backToList()
        }

        function setTitle(text: string): void {
            shell.draftTitle = text
        }

        function setCategory(value: int): void {
            if (value >= 0 && value <= 4)
                shell.draftCategory = value
        }

        // The same path `↵` and SAVE take.
        function save(): void {
            shell.save()
        }

        // What a click at (x, y) inside the card actually lands on: same hit-test the
        // input dispatch uses, so a control that "does nothing" can be told apart from
        // one the pointer never reached.
        function hitTest(x: int, y: int): string {
            const root = card.item
            if (!root)
                return "no card"
            const hit = root.childAt(x, y)
            if (!hit)
                return "nothing"
            return "hit " + (hit.id || String(hit)) + " @ " + Math.round(hit.x) + ","
                + Math.round(hit.y) + " " + Math.round(hit.width) + "x" + Math.round(hit.height)
                + " enabled=" + hit.enabled
        }

        function size(): string {
            return card.item ? card.item.implicitWidth + "x" + card.item.implicitHeight : "0x0"
        }
    }

    ClickAway {
        active: shell.opened
        onDismissed: shell.close()
    }

    PanelWindow {
        id: win

        visible: shell.opened

        readonly property int slack: Appearance.panelSlack

        implicitWidth: Appearance.todoWidth + 2 * slack
        implicitHeight: Appearance.launcherHeight + 2 * Appearance.panelSlack
        color: "transparent"

        anchors {
            top: true
            left: true
        }
        margins {
            top: Math.round((win.screen.height - win.implicitHeight) / 2)
            left: Math.round((win.screen.width - Appearance.todoWidth) / 2) - win.slack
        }

        // Input only over the card: the bands above and below are padding for the
        // slide and would otherwise swallow the click that dismisses.
        mask: Region { item: card }

        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:todo"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        Loader {
            id: card
            x: win.slack
            y: Math.round((win.implicitHeight - height) / 2)
            sourceComponent: shell.mode === "new" ? newState : listState
            onLoaded: {
                if (shell.mode === "new")
                    item.focusTitle()
            }
        }

        Component {
            id: listState
            TodoList {
                width: Appearance.todoWidth
                height: implicitHeight
                tasks: shell.tasks
                view: shell.view
                cursor: shell.cursor
                busy: shell.busy
                pendingId: shell.pendingId
                clearing: shell.clearing
                onToggled: (id) => shell.toggle(id)
                onTabRequested: (name) => {
                    shell.view = name
                    shell.cursor = 0
                }
                onClearRequested: shell.clearDone()
                onWheeled: (delta) => shell.move(delta)
            }
        }

        Component {
            id: newState
            TodoNew {
                width: Appearance.todoWidth
                height: implicitHeight
                title: shell.draftTitle
                category: shell.draftCategory
                busy: shell.busy
                onTitleEdited: (text) => shell.draftTitle = text
                onCategoryPicked: (value) => shell.draftCategory = value
                onSaved: shell.save()
                onCancelled: shell.backToList()
            }
        }

        Item {
            id: keys
            anchors.fill: parent
            focus: shell.opened
            property int tries: 0

            Keys.onPressed: (event) => {
                if (event.key === Qt.Key_Escape) {
                    // From the form, Esc steps back to the list; from the list it closes.
                    if (shell.mode === "new")
                        shell.backToList()
                    else
                        shell.close()
                    event.accepted = true
                    return
                }

                if (shell.mode === "new") {
                    // ↑↓ pick a category: the arrows that would have said "next pill"
                    // are the caret's inside a text field, and ↑↓ are free.
                    if (event.key === Qt.Key_Down) {
                        shell.draftCategory = Math.min(4, shell.draftCategory + 1)
                        event.accepted = true
                    } else if (event.key === Qt.Key_Up) {
                        shell.draftCategory = Math.max(0, shell.draftCategory - 1)
                        event.accepted = true
                    } else if (event.key === Qt.Key_N) {
                        // nothing: `n` is a letter here, it belongs to the title
                    }
                    return
                }

                if (event.key === Qt.Key_Down) {
                    shell.move(1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Up) {
                    shell.move(-1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter
                           || event.key === Qt.Key_Space) {
                    shell.toggleCurrent()
                    event.accepted = true
                } else if (event.key === Qt.Key_Tab) {
                    shell.view = shell.view === "open" ? "done" : "open"
                    shell.cursor = 0
                    event.accepted = true
                } else if (event.key === Qt.Key_N) {
                    shell.startNew()
                    event.accepted = true
                } else if (event.key === Qt.Key_C) {
                    shell.clearDone()
                    event.accepted = true
                }
            }
        }

        Timer {
            id: focusRetry
            interval: Appearance.panelFocusRetryMs
            repeat: true
            running: false

            onTriggered: {
                keys.forceActiveFocus()
                if (keys.activeFocus || ++keys.tries > Appearance.panelFocusTries)
                    running = false
            }
        }

        // One frame after the swap, so the field exists before it is focused.
        Timer {
            id: newFocus
            interval: Appearance.panelFocusRetryMs
            onTriggered: {
                if (card.item && card.item.focusTitle)
                    card.item.focusTitle()
            }
        }
    }
}
