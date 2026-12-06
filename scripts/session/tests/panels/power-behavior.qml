import QtQuick
import Quickshell
import "@URL@"
import "@URL@/components"

// Behaviour harness for the power menu: what the plaque means, not what it looks
// like. The entrance and the fit are covered by the shared harnesses; this one
// asserts the list of ends, the cursor, the key map and the signals, because a
// menu of irreversible actions is the last place to guess.
//
// Nothing here executes anything: the plaque only raises signals, so pressing
// every row in this run ends nothing.
ShellRoot {
    id: root

    property int pass: 0
    property int fail: 0
    property var log: []

    readonly property var panel: probe

    Window {
        width: 600
        height: 700
        visible: true
        color: "transparent"

        Item {
            anchors.fill: parent

            PowerPanel {
                id: probe

                y: 40
                appearance: Appearance {}

                function record(name) {
                    root.log.push(name);
                }

                onSuspendRequested: record("suspend")
                onRebootRequested: record("restart")
                onPowerOffRequested: record("poweroff")
                onDismissRequested: record("dismiss")
            }
        }
    }

    function check(name, condition, detail) {
        if (condition) {
            root.pass += 1;
            console.log("PASS " + name);
        } else {
            root.fail += 1;
            console.log("FAIL " + name + " :: " + (detail === undefined ? "" : detail));
        }
    }

    function reset() {
        root.log = [];
        probe.selected = 0;
    }

    Component.onCompleted: {
        const actions = probe.actions;
        const ids = actions.map(a => a.id).join(",");
        root.check("three ends and no more", actions.length === 3, ids);
        root.check("order runs least to most destructive", ids === "suspend,restart,poweroff", ids);
        root.check("hibernation is not on the list",
            !ids.toLowerCase().includes("hiber") &&
            !actions.some(a => String(a.label).toLowerCase().includes("hiber")), ids);

        // Every row raises its own signal, once, and nothing else.
        const expect = [["suspend", "suspendRequested"],
                        ["restart", "restartRequested"],
                        ["poweroff", "powerOffRequested"]];
        for (let i = 0; i < expect.length; i += 1) {
            root.reset();
            probe.trigger(i);
            root.check("row " + i + " raises " + expect[i][1] + " alone",
                root.log.length === 1 && root.log[0] === expect[i][0], root.log.join(","));
        }

        // Out of range: no signal, no throw.
        root.reset();
        probe.trigger(3);
        probe.trigger(-1);
        root.check("an out-of-range row does nothing", root.log.length === 0, root.log.join(","));

        // The cursor wraps in both directions.
        root.reset();
        probe.move(-1);
        root.check("up from the first row wraps to the last", probe.selected === 2, probe.selected);
        probe.move(1);
        root.check("down from the last row wraps to the first", probe.selected === 0, probe.selected);

        // The key map the keyboard actually uses.
        root.reset();
        root.check("down moves the cursor", probe.handleKey(Qt.Key_Down) && probe.selected === 1, probe.selected);
        root.check("tab moves the cursor too", probe.handleKey(Qt.Key_Tab) && probe.selected === 2, probe.selected);
        root.check("up moves it back", probe.handleKey(Qt.Key_Up) && probe.selected === 1, probe.selected);
        root.check("shift-tab moves it back too", probe.handleKey(Qt.Key_Backtab) && probe.selected === 0, probe.selected);

        root.reset();
        probe.handleKey(Qt.Key_Return);
        root.check("enter runs the row the cursor sits on",
            root.log.length === 1 && root.log[0] === "suspend", root.log.join(","));

        root.reset();
        probe.handleKey(Qt.Key_Escape);
        root.check("escape dismisses", root.log.length === 1 && root.log[0] === "dismiss", root.log.join(","));

        root.reset();
        const consumed = probe.handleKey(Qt.Key_A);
        root.check("an unrelated key is not consumed and does nothing",
            consumed === false && root.log.length === 0, consumed);

        console.log("RESULT pass=" + root.pass + " fail=" + root.fail);
        Qt.quit();
    }
}
