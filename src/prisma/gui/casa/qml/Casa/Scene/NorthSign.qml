import QtQuick
import QtQuick.Shapes
import Casa.Theme
import Casa.Controls as MC

// Two-tone needle from app/interface/north_sign.py, on the shared overlay.
Item {
    id: root
    readonly property real pillHeight: 18
    property real north: 0                  // where North points, degrees clockwise from the top of the screen
    property string degreesText: ""         // the pill under the sign: "" none
    property string tooltipText: ""
    property color ink: Theme.colors.overlay.ink
    property color ground: Theme.colors.overlay.glass
    property color hoverLayer: Theme.colors.overlay.hover
    readonly property var drawing: ({"box": 100.0, "soft": 0.42, "north": "M50,10 L60,50 L40,50 Z", "south": "M40,50 L60,50 L50,90 Z"})
    readonly property real side: 40
    readonly property bool turned: Math.round((((north % 360) + 360) % 360) * 10) % 3600 !== 0
    readonly property bool hovered: mouse.containsMouse
    signal clicked()
    width: side
    height: side + (degreesText.length > 0 ? Theme.space.XS + pillHeight : 0)

    readonly property color _floor: hovered && turned ? Qt.tint(ground, hoverLayer) : ground

    Rectangle {
        objectName: "northDisc"
        width: root.side; height: root.side; radius: width / 2
        color: root._floor
    }
    Item {
        objectName: "northNeedle"
        width: root.drawing.box; height: root.drawing.box
        transform: [Rotation { origin.x: root.drawing.box / 2; origin.y: root.drawing.box / 2; angle: root.north },
                    Scale { xScale: root.side / root.drawing.box; yScale: root.side / root.drawing.box }]
        Shape {
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: "transparent"
                fillColor: Qt.rgba(root.ink.r, root.ink.g, root.ink.b, root.drawing.soft)
                PathSvg { path: root.drawing.south }
            }
            ShapePath {
                strokeColor: "transparent"
                fillColor: root.ink
                PathSvg { path: root.drawing.north }
            }
        }
    }
    Rectangle {
        objectName: "northDegrees"
        visible: root.degreesText.length > 0
        y: root.side + Theme.space.XS
        x: (root.side - width) / 2
        width: degrees.implicitWidth + 2 * Theme.space.S
        height: pillHeight
        radius: Theme.radius.CONTROL
        color: root._floor
        Text {
            id: degrees
            anchors.centerIn: parent
            text: root.degreesText
            color: root.ink
            font.family: Theme.fontFamily
            font.pixelSize: Theme.text.label.size
            font.weight: Theme.text.label.weight
            font.features: { "tnum": 1 }
        }
    }
    MouseArea {
        id: mouse
        width: root.side; height: root.side
        hoverEnabled: true
        cursorShape: root.turned ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: root.clicked()
    }
    MC.ToolTip { pressed: mouse.pressed; visible: mouse.containsMouse && root.tooltipText.length > 0; text: root.tooltipText }
}
