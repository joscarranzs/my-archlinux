import QtQuick
import Quickshell
import "@URL@/components"

// Fit probe: instantiate one panel at the logical viewport a compositor scale
// leaves on a 1920x1080 output and report whether the plaque fits.
ShellRoot {
    id: root

    readonly property int vw: parseInt(Quickshell.env("VW"))
    readonly property int vh: parseInt(Quickshell.env("VH"))
    readonly property string tag: String(Quickshell.env("TAG"))

    Window {
        width: root.vw
        height: root.vh
        visible: true
        color: "transparent"

        @PANEL@ {
            id: panel
            anchors.centerIn: parent
            Component.onCompleted: {
                // The plaque's frame, as its shell injects it. Guarded: a panel
                // that has not grown the property yet still renders here.
                try {
                    panel.availableWidth = root.vw;
                    panel.availableHeight = root.vh;
                } catch (e) {
                    console.log("FIT " + root.tag + " NO-VIEWPORT-HOOK");
                }
                if (Quickshell.env("CELLS"))
                    panel.cells = root.stubCells(parseInt(Quickshell.env("CELLS")));
            }
        }
    }

    // A month's worth of cells, for the plaque that needs its data injected: the
    // calendar's grid is as tall as its model, so an empty one would measure a
    // grid the desktop never draws.
    function stubCells(count) {
        const out = [];
        for (let i = 0; i < count; i += 1)
            out.push({ day: (i % 31) + 1, inMonth: true, today: i === 12 });
        return out;
    }

    function measure(item, out) {
        if (item.width > 0 && item.height > 0)
            out.push({ w: item.width, h: item.height, t: item.objectName || item.toString() });
        for (let i = 0; i < item.children.length; i += 1)
            root.measure(item.children[i], out);
        return out;
    }

    // The scroller inside a plaque: content taller than the frame must stay
    // reachable, so the harness reports what the Flckable holds, not just that the
    // plaque shrank.
    function scrollers(item, out) {
        if (item.contentHeight !== undefined && item.contentY !== undefined)
            out.push(item);
        for (let i = 0; i < item.children.length; i += 1)
            root.scrollers(item.children[i], out);
        return out;
    }

    Timer {
        interval: 1200
        running: true
        onTriggered: {
            const w = panel.width;
            const h = panel.height;
            const iw = panel.implicitWidth !== undefined ? panel.implicitWidth : -1;
            const ih = panel.implicitHeight !== undefined ? panel.implicitHeight : -1;
            console.log("FIT " + root.tag + " vp=" + root.vw + "x" + root.vh
                + " panel=" + w.toFixed(1) + "x" + h.toFixed(1)
                + " implicit=" + iw + "x" + ih
                + " overflowW=" + (w > root.vw ? 1 : 0)
                + " overflowH=" + (h > root.vh ? 1 : 0)
                + " widthBinding=" + (panel.width !== undefined));
            const sc = root.scrollers(panel, []);
            for (let i = 0; i < sc.length; i += 1)
                console.log("SCROLL " + root.tag + " h=" + sc[i].height.toFixed(1)
                    + " content=" + sc[i].contentHeight.toFixed(1)
                    + " scrollable=" + (sc[i].contentHeight > sc[i].height ? 1 : 0));
            Qt.quit();
        }
    }
    Timer { interval: 4000; running: true; onTriggered: Qt.quit() }
}
