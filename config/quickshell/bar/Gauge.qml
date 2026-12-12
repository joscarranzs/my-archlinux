import QtQuick
import QtQuick.Shapes

// Ring / track + arc, in the sheet's construction: a filled ring whose outer
// radius is half the box, the stroke centred inside it, the value in the middle.
// Size, stroke and type come from Appearance so every surface grows together.
Item {
    id: gauge

    property int percent: 0

    readonly property int side: Appearance.barGauge
    readonly property real stroke: Appearance.barGaugeStroke
    // Centre line of the stroke, inset by half of it.
    readonly property real radius: side / 2 - stroke / 2

    width: side
    height: side

    Shape {
        anchors.fill: parent
        layer.enabled: true
        layer.samples: 4

        ShapePath {
            strokeColor: Qt.rgba(Appearance.textInk.r, Appearance.textInk.g, Appearance.textInk.b, 0.14)
            strokeWidth: gauge.stroke
            fillColor: "transparent"
            capStyle: ShapePath.FlatCap

            PathAngleArc {
                centerX: gauge.side / 2; centerY: gauge.side / 2
                radiusX: gauge.radius; radiusY: gauge.radius
                startAngle: 0
                sweepAngle: 360
            }
        }
    }

    Shape {
        anchors.fill: parent
        visible: gauge.percent > 0
        layer.enabled: true
        layer.samples: 4

        ShapePath {
            strokeColor: Appearance.textInk
            strokeWidth: gauge.stroke
            fillColor: "transparent"
            capStyle: ShapePath.FlatCap

            PathAngleArc {
                centerX: gauge.side / 2; centerY: gauge.side / 2
                radiusX: gauge.radius; radiusY: gauge.radius
                startAngle: -90
                sweepAngle: 360 * Math.max(0, Math.min(100, gauge.percent)) / 100
            }
        }
    }

    Text {
        anchors.centerIn: parent
        text: gauge.percent + "%"
        color: Appearance.textInk
        font.family: Appearance.fontMono
        font.pixelSize: Appearance.barGaugeSize
        font.weight: Font.Medium
    }
}
