import Quickshell
import Quickshell.Bluetooth
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The bluetooth surface: the device panel the bar's glyph opens (04 · Panels) and
// the toast that says a device came up or failed (06 · OSD), in one process.
//
// Reads `Quickshell.Bluetooth`, which is a BlueZ client: the adapter, its devices
// and their state are bindings, so nothing here polls a process. Two things it does
// need are timers: the attempt watch (connect/pair results) and the toast's own
// life.
//
// No disconnect in the panel — a mouse or a keyboard is input, and a click that
// takes it away is a locked door. The toast's action is the one place that offers
// it, right after a connection, which is the frame's own call.
ShellRoot {
    id: shell

    property bool opened: false
    property int cursor: 0

    // The attempt in flight: what to connect, whether it still has to pair first.
    property string pendingAddress: ""
    property bool pendingPair: false
    property double pendingSince: 0
    // BlueZ can report a device as connected for a moment and drop it right after
    // (a pairing that does not hold, a profile that fails): the attempt is only
    // announced once the link survives a second look.
    property int upTicks: 0

    // The toast: kind is "connected" or "error", "" when there is none.
    property string toastKind: ""
    property string toastTitle: ""
    property string toastSubtitle: ""
    property string toastAction: ""
    property string toastAddress: ""

    readonly property var adapter: Bluetooth.defaultAdapter
    // One row per name. Two addresses can be one device — a TV that answers on
    // BR/EDR and on LE, which is what this machine sees — and two identical rows
    // that both say "My TV" are a puzzle, not information. The twin with state wins
    // (connected, then paired), so the row that can act is the one shown.
    readonly property var devices: shell.dedupe(adapter ? (adapter.devices.values || []) : [])
    // Before the adapter lands (a second or two after start) the panel must not
    // claim the radio is off: unknown reads as on, and the row says "Searching…".
    readonly property bool radio: adapter === null ? true : adapter.enabled
    readonly property bool discovering: adapter ? adapter.discovering : false

    function score(device) {
        return (device.connected ? 2 : 0) + (device.paired ? 1 : 0)
    }

    function dedupe(list) {
        const order = []
        const slots = {}
        for (let i = 0; i < list.length; i++) {
            const device = list[i]
            const key = device.name !== "" ? "n:" + device.name : "a:" + device.address
            const slot = slots[key]
            if (slot === undefined) {
                slots[key] = order.length
                order.push(device)
            } else if (shell.score(device) > shell.score(order[slot])) {
                order[slot] = device
            }
        }
        return order
    }

    // ── the list ────────────────────────────────────────────────────────────
    function deviceList() {
        return shell.devices
    }

    function find(address) {
        const list = shell.deviceList()
        for (let i = 0; i < list.length; i++)
            if (list[i].address === address)
                return list[i]
        return null
    }

    function clampCursor() {
        cursor = Math.max(0, Math.min(deviceList().length - 1, cursor))
    }

    function move(delta) {
        if (deviceList().length === 0)
            return
        cursor = Math.max(0, Math.min(deviceList().length - 1, cursor + delta))
    }

    // BlueZ publishes an icon name per class of device; it is the only class hint the
    // module exposes, so the toast's second line names the class rather than a
    // profile — the sheet says "Audio profile · A2DP", which the module cannot know.
    function classOf(icon) {
        const name = String(icon || "")
        if (name.indexOf("audio") === 0)
            return "Audio device"
        if (name.indexOf("input") === 0)
            return "Input device"
        if (name === "phone")
            return "Phone"
        if (name === "computer")
            return "Computer"
        if (name.indexOf("video") === 0 || name === "camera-video")
            return "Video device"
        if (name === "printer")
            return "Printer"
        return name === "" ? "Device" : name
    }

    // ── the attempt ─────────────────────────────────────────────────────────
    function choose(address) {
        const device = find(address)
        if (!device || device.connected)
            return
        // One attempt at a time: a second click while the first is in flight would
        // stack two BlueZ requests and two toasts.
        if (pendingAddress !== "")
            return
        pendingAddress = address
        pendingSince = Date.now()
        // An unpaired device is paired first; the watch connects it once it is bonded.
        pendingPair = !device.paired
        if (pendingPair)
            device.pair()
        else
            device.connect()
        attemptWatch.restart()
    }

    function fail(message) {
        attemptWatch.stop()
        const address = pendingAddress
        pendingAddress = ""
        upTicks = 0
        showToast("error", message, "Check range and pairing mode", "Retry", address)
    }

    function complete(device) {
        attemptWatch.stop()
        pendingAddress = ""
        upTicks = 0
        showToast("connected", device.name + " connected", classOf(device.icon),
                  "Disconnect", device.address)
    }

    function showToast(kind, title, subtitle, action, address) {
        toastKind = kind
        toastTitle = title
        toastSubtitle = subtitle
        toastAction = action
        toastAddress = address
        toastHide.restart()
    }

    function hideToast() {
        toastKind = ""
        toastTitle = ""
        toastSubtitle = ""
        toastAction = ""
        toastHide.stop()
    }

    // The toast's one action: retry the same device, or drop the connection it just
    // announced.
    function runAction() {
        const device = find(toastAddress)
        const wasError = toastKind === "error"
        hideToast()
        if (!device)
            return
        if (wasError)
            choose(device.address)
        else
            device.disconnect()
    }

    function toggleDiscovery() {
        if (!adapter)
            return
        adapter.discovering = !adapter.discovering
    }

    function show() {
        opened = true
        keys.tries = 0
        focusRetry.running = true
        clampCursor()
        if (adapter && !adapter.discovering)
            adapter.discovering = true
    }

    function close() {
        if (!opened)
            return
        opened = false
        if (adapter)
            adapter.discovering = false
    }

    Timer {
        id: attemptWatch
        interval: Appearance.bluetoothAttemptPollMs
        repeat: true

        onTriggered: {
            const device = shell.find(shell.pendingAddress)
            if (!device) {
                shell.fail("Could not connect")
                return
            }
            // A pairing that landed still needs the connection opened.
            if (shell.pendingPair && device.paired) {
                shell.pendingPair = false
                device.connect()
            }
            if (device.connected) {
                shell.upTicks += 1
                if (shell.upTicks >= 2)
                    shell.complete(device)
                return
            }
            shell.upTicks = 0
            if (Date.now() - shell.pendingSince > Appearance.bluetoothAttemptMs)
                shell.fail("Could not connect")
        }
    }

    Timer {
        id: toastHide
        interval: Appearance.bluetoothToastMs
        onTriggered: shell.hideToast()
    }

    // ── the IPC the bar and a test share ────────────────────────────────────
    IpcHandler {
        target: "bluetooth"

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

        function adapterState(): string {
            return (shell.adapter ? shell.adapter.name : "none")
                + " enabled=" + shell.radio + " discovering=" + shell.discovering
                + " devices=" + shell.deviceList().length
        }

        // "name@address:connected:paired:icon" per device.
        function list(): string {
            return shell.deviceList().map(d => d.name + "@" + d.address + ":" + (d.connected ? "up" : "-")
                + ":" + (d.paired ? "paired" : "new") + ":" + d.icon).join(", ")
        }

        function cursorIndex(): int {
            return shell.cursor
        }

        function down(): void {
            shell.move(1)
        }

        function up(): void {
            shell.move(-1)
        }

        function select(address: string): void {
            shell.choose(address)
        }

        function discover(): void {
            shell.toggleDiscovery()
        }

        function size(): string {
            return panel.implicitWidth + "x" + panel.implicitHeight
        }

        // The toast, as a test reads it: "kind|title|subtitle|action".
        function toast(): string {
            return shell.toastKind + "|" + shell.toastTitle + "|" + shell.toastSubtitle
                + "|" + shell.toastAction
        }

        function toastAction(): void {
            shell.runAction()
        }
    }

    ClickAway {
        active: shell.opened
        onDismissed: shell.close()
    }

    // ── the panel ───────────────────────────────────────────────────────────
    PanelWindow {
        id: win

        visible: shell.opened

        readonly property int slack: Appearance.panelSlack
        readonly property int panelWidth: Appearance.bluetoothWidth
        readonly property int panelHeight: panel.implicitHeight

        implicitWidth: panelWidth + 2 * slack
        implicitHeight: panelHeight + 2 * slack
        color: "transparent"

        anchors {
            top: true
            left: true
        }
        margins {
            top: Math.round((win.screen.height - win.panelHeight) / 2) - win.slack
            left: Math.round((win.screen.width - win.panelWidth) / 2) - win.slack
        }

        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:bluetooth"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        BluetoothPanel {
            id: panel
            x: win.slack
            y: win.slack
            width: win.panelWidth
            height: panel.implicitHeight
            devices: shell.devices
            cursor: shell.cursor
            discovering: shell.discovering
            radio: shell.radio
            onConnectRequested: (address) => shell.choose(address)
            onDiscoverRequested: shell.toggleDiscovery()
        }

        Item {
            id: keys
            anchors.fill: parent
            focus: shell.opened
            property int tries: 0

            Keys.onPressed: (event) => {
                if (event.key === Qt.Key_Escape) {
                    shell.close()
                    event.accepted = true
                } else if (event.key === Qt.Key_Down) {
                    shell.move(1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Up) {
                    shell.move(-1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                    const device = shell.deviceList()[shell.cursor]
                    if (device) shell.choose(device.address)
                    event.accepted = true
                } else if (event.key === Qt.Key_R) {
                    shell.toggleDiscovery()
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
    }

    // ── the toast ───────────────────────────────────────────────────────────
    PanelWindow {
        id: toastWin

        visible: shell.toastKind !== ""

        readonly property int slack: Appearance.panelSlack
        readonly property int width_: Appearance.bluetoothToastWidth
        readonly property int height_: Appearance.bluetoothToastHeight

        implicitWidth: width_ + 2 * slack
        implicitHeight: height_ + 2 * slack
        color: "transparent"

        // Same axis as the OSD: centred, just above the bar, out of the way.
        anchors {
            bottom: true
            left: true
        }
        margins {
            bottom: Appearance.barHeight + Appearance.spaceLg
            left: Math.round((toastWin.screen.width - toastWin.width_) / 2) - toastWin.slack
        }

        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "quickshell:bluetooth-toast"
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

        BluetoothToast {
            x: toastWin.slack
            y: toastWin.slack
            width: toastWin.width_
            height: toastWin.height_
            kind: shell.toastKind
            title: shell.toastTitle
            subtitle: shell.toastSubtitle
            action: shell.toastAction
            onActionRequested: shell.runAction()
        }
    }
}
