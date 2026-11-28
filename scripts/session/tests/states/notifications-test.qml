import QtQuick
import Quickshell
import Quickshell.Services.Notifications
import "@URL@/bar/components"

// The toast's own states, forced offscreen: what a toast says and the ink it says
// it in -- the three rungs of its text, the urgency on its edge, and the copy
// target that only a critical or a warning message carries.
//
// The identity mark is gone on purpose, so this harness asserts its absence by
// name (`mark-image`) as well as the absence of the plate that would hold it: a
// tile with nothing in it is the failure mode that a string-only check cannot see,
// and it is exactly what the toast looked like when the theme lookup missed.
//
// The material states come last and come apart in time: the shared recipe animates
// the fill over `motionControlDuration`, so a hover read in the same tick as the
// hook that forces it still returns the resting value.
ShellRoot {
    id: root

    property int pass: 0
    property int fail: 0

    function check(name, condition, detail) {
        if (condition) {
            root.pass += 1;
            console.log("PASS " + name);
        } else {
            root.fail += 1;
            console.log("FAIL " + name + " :: " + (detail === undefined ? "" : detail));
        }
    }

    function byText(item, text, found) {
        if (item.text !== undefined && item.text === text)
            found.push(item);
        for (let i = 0; i < item.children.length; i += 1)
            root.byText(item.children[i], text, found);
        return found;
    }

    function byObjectName(item, name, found) {
        if (item.objectName === name)
            found.push(item);
        for (let i = 0; i < item.children.length; i += 1)
            root.byObjectName(item.children[i], name, found);
        return found;
    }

    function one(parent, name) {
        return root.byObjectName(parent, name, [])[0];
    }

    // The notification object the popup reads: the panel only ever consumes these
    // fields, so a plain object is a faithful stub for the bus.
    function stub(props) {
        return Object.assign({
            urgency: NotificationUrgency.Normal,
            appIcon: "",
            appName: "KITTY",
            summary: "Summary line",
            body: "Body line",
            dismiss: function () {},
        }, props);
    }

    Window {
        width: 400
        height: 620
        visible: true

        Column {
            anchors.centerIn: parent
            spacing: 12

            // A plain message: no copy target, and no mark even though the sender
            // names an icon that really exists on this machine.
            NotificationPopup {
                id: plain
                notification: root.stub({ appIcon: "firefox" })
            }

            // A warning sent at Normal urgency, which is what most senders do: the
            // word in the text is what makes it copyable, not the urgency.
            NotificationPopup {
                id: warning
                notification: root.stub({
                    summary: "Deprecation warning",
                    body: "the old flag stops working next release",
                })
            }

            // A critical message with an error in its text: the edge goes danger and
            // the message becomes copyable.
            NotificationPopup {
                id: critical
                notification: root.stub({
                    urgency: NotificationUrgency.Critical,
                    summary: "Deploy failed",
                    body: "traceback: connection refused",
                })
            }
        }
    }

    // 1. Everything that does not need the shared recipe settled.
    Timer {
        interval: 400
        running: true
        onTriggered: {
            const appearance = plain.appearance;

            // --- no mark, no plate ----------------------------------------------
            // The card still declares the image -- it is the shared card -- so the
            // state to assert is "drawn nowhere", not "not there".
            const noMark = root.one(plain, "mark-image");
            root.check("a toast draws no image and reserves no plate for one",
                noMark !== undefined && noMark.visible === false && noMark.ready === false
                && String(noMark.source) === "" && noMark.parent.visible === false,
                noMark === undefined ? "no mark-image"
                    : "visible=" + noMark.visible + " ready=" + noMark.ready
                        + " source=[" + noMark.source + "] plate=" + noMark.parent.visible);
            root.check("the card header draws no empty tile",
                root.byText(plain, "notifications", []).length === 0
                && root.byText(plain, "priority_high", []).length === 0,
                "an urgency glyph is still drawn");
            root.check("the app icon the sender names is never resolved",
                plain.appIconPath === undefined,
                String(plain.appIconPath));

            // --- the message in two voices --------------------------------------
            const headline = root.byText(plain, "Summary line", [])[0];
            const body = root.byText(plain, "Body line", [])[0];
            root.check("the headline takes the title rung",
                headline !== undefined && headline.font.pixelSize === appearance.fontSizeTitle,
                headline === undefined ? "no headline" : headline.font.pixelSize);
            root.check("the headline is bright ink, not a wash",
                headline !== undefined && Qt.colorEqual(headline.color, appearance.textBright)
                && headline.font.bold === true,
                headline === undefined ? "no headline" : headline.color);
            root.check("the body takes the caption rung",
                body !== undefined && body.font.pixelSize === appearance.fontSizeCaption,
                body === undefined ? "no body" : body.font.pixelSize);
            root.check("the body is muted ink",
                body !== undefined && Qt.colorEqual(body.color, appearance.textMuted)
                && body.opacity === 1,
                body === undefined ? "no body" : body.color);

            const appName = root.byText(plain, "KITTY", [])[0];
            root.check("the app name keeps the eyebrow rung",
                appName !== undefined && appName.font.pixelSize === appearance.fontSizeSmall,
                appName === undefined ? "no app name" : appName.font.pixelSize);

            // --- the urgency on the edge ----------------------------------------
            root.check("a normal toast keeps the plaque's gilt edge",
                Qt.colorEqual(root.one(plain, "toast-card").border.color, appearance.gilt),
                root.one(plain, "toast-card").border.color);
            root.check("a critical toast is framed in danger",
                Qt.colorEqual(root.one(critical, "toast-card").border.color, appearance.danger),
                root.one(critical, "toast-card").border.color);

            const chip = root.one(critical, "chip");
            const wanted = "CRITICAL \u00b7 " + critical.clockLabel;
            root.check("a critical toast names its type",
                chip !== undefined && chip.text === wanted,
                "chip=[" + (chip === undefined ? "none" : chip.text) + "] wanted=[" + wanted + "]");
            root.check("a critical toast marks the chip with a dot",
                chip !== undefined && chip.showDot === true);

            // --- the copy target, at rest ----------------------------------------
            root.check("a normal message offers nothing to copy",
                root.one(plain, "copy-row").visible === false,
                root.one(plain, "copy-row").visible);

            root.check("a warning at normal urgency offers a copy target",
                root.one(warning, "copy-row").visible === true,
                root.one(warning, "copy-row").visible);

            const copy = root.one(critical, "copy-button");
            root.check("a critical message offers a copy target",
                root.one(critical, "copy-row").visible === true && copy !== undefined,
                root.one(critical, "copy-row").visible);

            if (copy !== undefined) {
                root.check("the copy target is a button, not a bare glyph",
                    copy.width === appearance.iconButtonSize
                    && copy.height === appearance.iconButtonSize
                    && copy.radius === appearance.radius,
                    copy.width + "x" + copy.height + " r=" + copy.radius
                        + " want=" + appearance.iconButtonSize + " r=" + appearance.radius);
                root.check("the copy target rests with no fill and no edge",
                    Qt.colorEqual(copy.color, "transparent")
                    && Qt.colorEqual(copy.border.color, "transparent"),
                    copy.color + " / " + copy.border.color);

                critical.forceHover = true;
            }
        }
    }

    // 2. Hover, once the shared recipe has had its `motionControlDuration` to run.
    Timer {
        interval: 700
        running: true
        onTriggered: {
            const appearance = critical.appearance;
            const copy = root.one(critical, "copy-button");

            root.check("hover steps the copy target's own fill up and ignites its edge",
                Qt.colorEqual(copy.color, appearance.hoverFill)
                && Qt.colorEqual(copy.border.color, appearance.gilt),
                copy.color + " / " + copy.border.color);

            critical.forcePressed = true;
        }
    }

    // 3. Press, and the verdict.
    Timer {
        interval: 1000
        running: true
        onTriggered: {
            const copy = root.one(critical, "copy-button");
            root.check("press steps the fill back down",
                Qt.colorEqual(copy.color, critical.appearance.pressFill),
                copy.color);

            console.log("RESULT pass=" + root.pass + " fail=" + root.fail);
            Qt.quit();
        }
    }

    Timer {
        interval: 8000
        running: true
        onTriggered: Qt.quit()
    }
}
