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
    // Mutations are optimistic: the card paints the change on the frame the press happens
    // and `hermes kanban` answers four seconds later, in its own process. Nothing on screen
    // waits for it — `inflight` only feeds the places where honesty needs it (CLEAR cannot
    // archive a card whose tick has not landed, and a row with no id yet says so).
    property int inflight: 0
    readonly property bool busy: inflight > 0
    // The action in flight is a CLEAR: only the label can show that one.
    property bool clearing: false
    // A card that exists on screen only until the board answers with its real id.
    readonly property string pendingPrefix: "pending-"
    // The ids with a write in flight. A read that lands while one is in the air is older
    // than the press, so those cards keep their optimistic face until the write answers.
    property var writing: []
    // Two failures with two lifetimes: a read that failed is cleared by the next read that
    // works, an action the board refused has no such luck — its own successful re-read
    // would wipe it the same second, which is exactly how the message disappeared.
    property string readError: ""
    property string actionError: ""
    readonly property string error: actionError !== "" ? actionError : readError
    // When the oldest write in the air started: a shim that hangs must not leave a row
    // saying "saving" for ever.
    property real actionStarted: 0

    readonly property var helperCommand: ["python3",
        Quickshell.env("HOME") + "/.scripts/session/kanban-feed.py"]
    readonly property var openTasks: tasks.filter(t => t.status !== "done")
    readonly property var doneTasks: tasks.filter(t => t.status === "done")
    readonly property var visibleTasks: view === "open" ? openTasks : doneTasks

    function ingest(line) {
        let blob
        try {
            blob = JSON.parse(line)
        } catch (e) {
            console.log("todo: the helper printed something that is not JSON")
            return
        }
        // A read that failed is not an empty board: keep the list and say so.
        if (blob.error) {
            readError = String(blob.error)
            console.log("todo: " + blob.error)
            return
        }
        const incoming = Array.isArray(blob.tasks) ? blob.tasks : []
        // Cards still being written keep the local version: the board's copy is older than
        // the press. A card that exists only on screen (no id yet) is not in `incoming` at
        // all, so it is appended — dropping it is the vanish-and-reappear flicker this
        // merge exists to prevent.
        const local = {}
        tasks.forEach(t => local[t.id] = t)
        const merged = incoming.map(t => (writing.indexOf(t.id) >= 0 && local[t.id]) ? local[t.id] : t)
        const extra = tasks.filter(t => writing.indexOf(t.id) >= 0
            && !incoming.some(i => i.id === t.id))
        const next = merged.concat(extra)
        // A board that has not changed must not produce a new array: the identity
        // change cascaded through four derived arrays into a full Repeater reset and
        // a localeCompare sort, once per poll and once per action. Same content, same
        // array, nothing rebuilt.
        if (tasks.length === next.length && JSON.stringify(next) === JSON.stringify(tasks)) {
            readError = ""
            return
        }
        tasks = next
        readError = ""
        clampCursor()
    }

    // One line, ten seconds: long enough to be read, short enough not to become furniture.
    function fail(message) {
        actionError = String(message || "the board did not answer")
        errorTimer.restart()
        console.log("todo: " + message)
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

    // One process per action, so three quick ticks are three writes instead of one and
    // two dropped presses. Built from the constant, never read back off the listing
    // process: that half is a binding target.
    function run(args, ids) {
        if (inflight === 0)
            actionStarted = Date.now()
        const owned = ids || []
        writing = writing.concat(owned.filter(id => writing.indexOf(id) < 0))
        const proc = actionTemplate.createObject(shell, {
            command: helperCommand.concat(["act"], args),
            writingIds: owned
        })
        if (!proc) {
            writing = writing.filter(id => owned.indexOf(id) < 0)
            fail("could not start the change")
            return
        }
        inflight++
        proc.running = true
    }

    // The last one out refreshes: an early read would not see a write still in the air.
    function finish(proc) {
        const ids = proc ? (proc.writingIds || []) : []
        const live = ids.filter(id => writing.indexOf(id) >= 0)
        if (ids.length > 0 && live.length === 0) {
            // The watchdog released this one already: do not count it twice.
            if (proc)
                proc.destroy()
            return
        }
        writing = writing.filter(id => ids.indexOf(id) < 0)
        if (proc)
            proc.destroy()
        inflight = Math.max(0, inflight - 1)
        clearing = false
        if (inflight === 0)
            refresh()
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
        if (!id || String(id).indexOf(pendingPrefix) === 0)
            return
        const card = tasks.find(t => t.id === id)
        if (!card || card.status === "done")
            return
        // The row moves on this frame; the read replaces the guess when the write lands.
        tasks = tasks.map(t => t.id === id ? Object.assign({}, t, { status: "done" }) : t)
        clampCursor()
        // `--result` is not decoration: `complete` refuses a card that carries none.
        run(["complete", id, "--result", "Ticked done in the todo panel"], [id])
    }

    function clearDone() {
        // Refused while a write is in the air: archiving a card whose tick has not landed
        // is the one race here that the board would reject.
        if (inflight > 0)
            return
        const ids = doneTasks.filter(t => String(t.id).indexOf(pendingPrefix) !== 0)
            .map(t => t.id)
        if (ids.length === 0)
            return
        clearing = true
        tasks = tasks.filter(t => t.status !== "done")
        clampCursor()
        // Archive, not delete: the card leaves the board and `list --archived` still has it.
        run(["archive"].concat(ids), ids)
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
        if (title === "")
            return
        const category = draftCategory
        const placeholder = pendingPrefix + Date.now()
        // The card is on screen before the CLI is asked, and says it has no id yet. The form
        // closes on this frame, so a second press cannot happen — nor make a second card.
        tasks = tasks.concat([{
            id: placeholder,
            title: title,
            body: null,
            status: "ready",
            priority: 0,
            category: category
        }])
        draftTitle = ""
        draftCategory = 0
        backToList()
        run(["create", title, "--json", "--category", "C" + category], [placeholder])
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

    Component {
        id: actionTemplate

        Process {
            id: one
            command: []
            // The cards this write owns, so `finish()` can release exactly those.
            property var writingIds: []

            stderr: StdioCollector {
                id: err
            }

            // The exit code is the outcome: `kanban-feed.py` returns 1 when the board
            // refused an action, so nothing here parses its stdout (a `SplitParser` on a
            // process whose `command` is assigned after load never delivered — measured
            // twice). A refusal is logged, and the refresh that follows puts the true list
            // back, which is what undoes the optimistic guess.
            onExited: (code) => {
                // The helper puts the reason on stderr, the exit code on the outcome: a
                // refused change has to be visible, not just written to a log nobody reads.
                if (code !== 0)
                    shell.fail(err.text.trim() || "the board refused the change")
                shell.finish(one)
            }

        }
    }

    Timer {
        interval: 10000
        repeat: true
        running: shell.inflight > 0
        onTriggered: {
            if (Date.now() - shell.actionStarted < 30000)
                return
            // Release the optimistic state; the process keeps running and its own exit
            // will find nothing left to release.
            shell.fail("the board did not answer")
            shell.writing = []
            shell.inflight = 0
            shell.clearing = false
            shell.refresh()
        }
    }

    Timer {
        id: errorTimer
        interval: 10000
        onTriggered: shell.actionError = ""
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
                inflight: shell.inflight,
                error: shell.error,
                readError: shell.readError,
                actionError: shell.actionError,
                writing: shell.writing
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
                clearing: shell.clearing
                error: shell.error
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
