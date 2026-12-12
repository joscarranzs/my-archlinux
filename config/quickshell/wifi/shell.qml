import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick

// The wifi panel: opened by the wifi glyph in 03 · Top Bar (or SUPER + N), closed by
// Escape, by a click outside, or by the same glyph.
//
// It reads `nmcli` rather than Quickshell.Networking: on 0.3.2 that module's
// `WifiDevice.networks` holds only the network that is up, and writing
// `scannerEnabled` changes nothing, so it cannot fill a picker. `nmcli` is the
// source the session already trusts, and `scripts/session/wifi-state.py` turns it
// into one JSON line.
//
// The panel polls while it is open and not at all when it is closed; a scan runs on
// open and on demand, never in the background.
//
// It never disconnects and never forgets: on a machine whose only uplink is wifi,
// both are one click from a locked door.
ShellRoot {
    id: shell

    property bool opened: false
    // The window stays mapped while the exit plays, so closing eases out instead of
    // popping: visible = opened || closing, and the panel offset animates home.
    property bool closing: false

    // `entered` is what the panel animates toward. It flips a frame after the
    // surface maps: an animation that starts while the layer is still unmapped
    // plays out where nobody sees it, and the panel looks like it popped.
    property bool entered: false

    onOpenedChanged: {
        if (opened) {
            closing = false
            // Reopened while the exit was still playing: the surface never left, so
            // no visible change fires and `entered` has to be raised here.
            Qt.callLater(() => {
                if (opened)
                    entered = true
            })
        } else {
            closing = true
            entered = false
            exitTimer.restart()
        }
    }

    // Holds the surface for the length of the exit, then lets it go.
    Timer {
        id: exitTimer
        interval: Appearance.panelExitMs + 20
        onTriggered: shell.closing = false
    }
    property var state: ({})
    property bool scanning: false

    // ── the state machine ───────────────────────────────────────────────────
    property string view: "list"      // list · password · connecting · error
    property int cursor: 0
    property string target: ""
    property string password: ""
    property string failure: ""
    property bool withField: true

    // The attempt's own bookkeeping: what it sent, what it created, what nmcli said.
    property string attemptPsk: ""
    property bool wasNew: false
    property string lastError: ""

    readonly property var networks: state.networks || []
    readonly property string helper: Quickshell.env("HOME") + "/.scripts/session/wifi-state.py"

    function show() {
        opened = true
        keys.tries = 0
        focusRetry.running = true
        read()
        rescan()
    }

    function close() {
        if (!opened)
            return
        opened = false
        back()
    }

    function back() {
        view = "list"
        target = ""
        password = ""
        failure = ""
        withField = true
    }

    function clampCursor() {
        cursor = Math.max(0, Math.min(networks.length - 1, cursor))
    }

    function move(delta) {
        if (view !== "list" || networks.length === 0)
            return
        cursor = Math.max(0, Math.min(networks.length - 1, cursor + delta))
    }

    function networkAt(ssid) {
        for (let i = 0; i < networks.length; i++)
            if (networks[i].ssid === ssid)
                return networks[i]
        return null
    }

    // A row click, or Enter on the keyboard: both land here.
    function choose(ssid) {
        const network = networkAt(ssid)
        if (!network)
            return
        if (network.active)
            return
        target = ssid
        failure = ""
        password = ""
        if (network.secure && !network.known) {
            // A network the machine has no profile for: the passphrase is the only
            // way in, so the field comes first.
            withField = true
            view = "password"
            return
        }
        withField = false
        connect()
    }

    function submit() {
        if (!target)
            return
        // The empty field is not sent as an argument: `nmcli` answers "Secrets were
        // required" and the panel turns that into a sentence.
        connect()
    }

    function connect() {
        view = "connecting"
        const network = networkAt(target)
        // A profile the attempt itself creates has to be removed if the attempt
        // fails: it would hold a secret that does not work and autoconnect forever.
        wasNew = network === null || network.known !== true
        attemptPsk = password
        let command = ["nmcli", "--wait", String(Appearance.wifiConnectWait),
                       "device", "wifi", "connect", target]
        if (password !== "")
            command = command.concat(["password", password])
        link.command = command
        link.running = true
    }

    // `nmcli --wait` is a deadline, not the result: a slow activation keeps going
    // after nmcli exits non-zero and can end up connected. The machine's state is
    // the verdict, so the panel asks again before calling the attempt failed.
    function finishAttempt() {
        if (view !== "connecting")
            return
        const network = networkAt(target)
        if (network !== null && network.active === true) {
            close()
            return
        }
        if (wasNew)
            cleanup.command = ["nmcli", "connection", "delete", target]
        if (wasNew)
            cleanup.running = true
        failure = classify(lastError, attemptPsk !== "")
        // A profile can exist without a usable secret: the attempt then fails asking
        // for one, and the field has to appear so the answer is possible.
        if (failure === "Enter a password")
            withField = true
        view = "error"
        read()
    }

    // One line for the error state, from what nmcli said and whether a secret was
    // sent with it. Kept as a pure function so the mapping can be pinned.
    function classify(text, withSecret) {
        const line = (String(text || "")).toLowerCase()
        if (line.indexOf("ssid not found") >= 0 || line.indexOf("no network with ssid") >= 0)
            return "Network not in range"
        if (!withSecret)
            return line.indexOf("secret") >= 0 ? "Enter a password" : "Could not connect"
        // With a password sent, "secrets were required" is nmcli rolling back a
        // rejected secret, not a missing one: `device wifi connect` creates the
        // profile first and reports this when the attempt does not stick.
        return "Incorrect password"
    }

    function read() {
        if (reader.running)
            return
        reader.running = true
    }

    function rescan() {
        scanning = true
        scanner.running = true
    }

    // The field types and everything else answers to the window's key handler, so
    // the focus moves with the state.
    onViewChanged: {
        keys.tries = 0
        focusRetry.running = true
    }

    Component.onCompleted: read()

    // ── the machine ─────────────────────────────────────────────────────────
    Process {
        id: reader
        command: ["python3", shell.helper]

        stdout: StdioCollector {
            onStreamFinished: {
                if (!text || text[0] !== "{")
                    return
                try {
                    shell.state = JSON.parse(text)
                    shell.clampCursor()
                } catch (e) {
                    console.log("wifi: unreadable state: " + e)
                }
            }
        }

        onExited: (code) => {
            if (code !== 0)
                console.log("wifi: state helper exited " + code)
        }
    }

    // Nothing polls while the panel is shut.
    Timer {
        id: poll
        interval: Appearance.wifiPollMs
        repeat: true
        running: shell.opened
        onTriggered: shell.read()
    }

    Process {
        id: scanner
        command: ["nmcli", "device", "wifi", "rescan"]

        // A scan answers in a second or two; the read after it is what the list
        // shows. The exit code is ignored: an empty scan is not an error.
        onExited: {
            settle.restart()
        }
    }

    Timer {
        id: settle
        interval: 1200
        onTriggered: {
            shell.scanning = false
            shell.read()
        }
    }

    Process {
        id: link
        command: []

        stderr: StdioCollector {
            id: linkError
        }

        // The passphrase is an argument on a single-user machine; `nmcli` needs a
        // TTY for its own prompt, and a TTY is not something a panel has.
        onExited: (code) => {
            if (code === 0) {
                shell.read()
                shell.close()
                return
            }
            shell.lastError = linkError.text
            shell.read()
            // nmcli's deadline is not NM's: give the activation a moment to land
            // before the panel calls it a failure.
            verdict.restart()
        }
    }

    Timer {
        id: verdict
        interval: 1500
        onTriggered: shell.finishAttempt()
    }

    // The profile a failed attempt created holds a secret that does not work, and
    // NetworkManager would autoconnect to it forever. It is the attempt's own
    // residue, not one of the machine's profiles.
    Process {
        id: cleanup
        command: []
    }

    // ── the IPC the bar and a test share ────────────────────────────────────
    IpcHandler {
        target: "wifi"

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

        function view(): string {
            return shell.view
        }

        function failureText(): string {
            return shell.failure
        }

        function size(): string {
            return panel.implicitWidth + "x" + panel.implicitHeight
        }

        // "ssid:signal:sec:known:active" per network, so a test can read the list
        // without a screenshot.
        function list(): string {
            return shell.networks.map(n => n.ssid + ":" + n.signal + ":" + (n.security || "open")
                + ":" + (n.known ? "known" : "new") + ":" + (n.active ? "active" : "-")).join(", ")
        }

        function scan(): void {
            shell.rescan()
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

        // The same path a row click takes.
        function select(ssid: string): void {
            shell.choose(ssid)
        }

        // Test hook: type into the field without a pointer.
        function type(text: string): void {
            shell.password = text
        }

        // The same path the CONNECT button takes.
        function submit(): void {
            shell.submit()
        }

        function back(): void {
            shell.back()
        }

        // The same path a row click takes, for an SSID the scan list may not show
        // (a hidden network, or an attempt a test needs to watch).
        function attempt(ssid: string, psk: string): void {
            shell.target = ssid
            shell.password = psk
            shell.withField = true
            shell.failure = ""
            shell.connect()
        }

        // The mapping the error line uses, exposed so the strings can be pinned
        // without driving the radio.
        function classify(text: string, withSecret: bool): string {
            return shell.classify(text, withSecret)
        }

        function radio(): string {
            return (shell.state.radio ? "on" : "off") + " " + (shell.state.active || "-")
                + " " + (shell.state.connectivity || "?")
        }
    }

    // ── the click outside ───────────────────────────────────────────────────
    ClickAway {
        active: shell.opened
        onDismissed: shell.close()
    }

    // ── the panel ───────────────────────────────────────────────────────────
    PanelWindow {
        id: win

        visible: shell.opened || shell.closing
        onVisibleChanged: Qt.callLater(() => {
            if (win.visible && shell.opened)
                shell.entered = true
        })

        readonly property int slack: Appearance.panelSlack
        readonly property int panelWidth: Appearance.wifiWidth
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
        WlrLayershell.namespace: "quickshell:wifi"
        WlrLayershell.keyboardFocus: shell.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

        WifiPanel {
            id: panel
            x: win.slack
            // The panel drops in from above. A layer surface's slide direction is
            // chosen by the compositor from where the surface sits, so the offset is
            // drawn here, where it is the same for every panel.
            y: win.slack + (shell.entered ? 0 : -Appearance.panelEnterOffset)
            opacity: shell.entered ? 1 : 0
            Behavior on y {
                NumberAnimation {
                    duration: shell.opened ? Appearance.panelEnterMs : Appearance.panelExitMs
                    // Named easings, not the token bezier: Qt falls back to linear
                    // when the curve arrives as a bound value, and a linear drop reads
                    // as a slide. This pair is the nearest name to decel and accel.
                    easing.type: shell.opened ? Easing.OutQuint : Easing.InCubic
                }
            }
            Behavior on opacity {
                NumberAnimation {
                    duration: shell.opened ? Appearance.panelEnterMs : Appearance.panelExitMs
                    // Named easings, not the token bezier: Qt falls back to linear
                    // when the curve arrives as a bound value, and a linear drop reads
                    // as a slide. This pair is the nearest name to decel and accel.
                    easing.type: shell.opened ? Easing.OutQuint : Easing.InCubic
                }
            }
            width: win.panelWidth
            height: panel.implicitHeight
            view: shell.view
            state: shell.state
            cursor: shell.cursor
            target: shell.target
            password: shell.password
            failure: shell.failure
            withField: shell.withField
            scanning: shell.scanning
            onConnectRequested: (ssid) => shell.choose(ssid)
            onSubmitRequested: (ssid, psk) => {
                shell.password = psk
                shell.submit()
            }
            onRescanRequested: shell.rescan()
            onBackRequested: shell.back()
            onPasswordEdited: (text) => shell.password = text
        }

        Item {
            id: keys
            anchors.fill: parent
            focus: shell.opened
            property int tries: 0

            Keys.onPressed: (event) => {
                if (event.key === Qt.Key_Escape) {
                    if (shell.view !== "list") shell.back()
                    else shell.close()
                    event.accepted = true
                } else if (event.key === Qt.Key_Down) {
                    shell.move(1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Up) {
                    shell.move(-1)
                    event.accepted = true
                } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                    if (shell.view === "list") {
                        const network = shell.networks[shell.cursor]
                        if (network) shell.choose(network.ssid)
                    } else if (shell.view === "password" || shell.view === "error") {
                        shell.submit()
                    }
                    event.accepted = true
                } else if (event.key === Qt.Key_R) {
                    shell.rescan()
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
                // The field is the thing that types; everything else answers to the
                // shell's key handler. Whoever the state needs gets the focus.
                if (shell.view === "password")
                    panel.focusField()
                else
                    keys.forceActiveFocus()
                if (keys.activeFocus || panel.fieldActive || ++keys.tries > Appearance.panelFocusTries)
                    running = false
            }
        }
    }
}
