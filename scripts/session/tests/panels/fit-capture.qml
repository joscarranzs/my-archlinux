import QtQuick
import Quickshell
import "@URL@/components"
import "@URL@"

// One offscreen grab of a plaque at a scaled viewport: the frame the compositor
// leaves on a 1920x1080 output at VW x VH, exactly as the shell hands it over.
ShellRoot {
    id: root

    readonly property int vw: parseInt(Quickshell.env("VW"))
    readonly property int vh: parseInt(Quickshell.env("VH"))
    property string capturePath: "@OUT@"

    // A month's worth of cells, for the plaque that needs its data injected.
    function stubCells(count) {
        const out = [];
        for (let i = 0; i < count; i += 1)
            out.push({ day: (i % 31) + 1, inMonth: true, today: i === 12 });
        return out;
    }

    Window {
        width: root.vw
        height: root.vh
        visible: true
        color: "#404040"

        Item {
            id: frame

            anchors.fill: parent

            @PANEL@ {
                id: panel
                anchors.centerIn: parent
                Component.onCompleted: {
                    try {
                        panel.availableWidth = root.vw;
                        panel.availableHeight = root.vh;
                    } catch (e) {
                        console.log("NO-VIEWPORT-HOOK");
                    }
                    if (Quickshell.env("CELLS"))
                        panel.cells = root.stubCells(parseInt(Quickshell.env("CELLS")));
                }
            }
        }
    }

    Timer {
        interval: 700
        running: true
        onTriggered: {
            console.log("CAPTURE " + panel.width + "x" + panel.height + " in " + root.vw + "x" + root.vh);
            frame.grabToImage(function (result) {
                if (result !== null && result.saveToFile(root.capturePath))
                    console.log("RESULT saved=" + root.capturePath);
                else
                    console.log("RESULT saved=none");
                Qt.quit();
            });
        }
    }

    Timer { interval: 9000; running: true; onTriggered: Qt.quit() }
}
