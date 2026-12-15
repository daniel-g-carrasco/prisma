import QtQuick

// A passive hover surface for a control which may itself be disabled. Keep hoverHost
// enabled and in the same window, normally the item's enclosing Loader or layout.
Loader {
    id: root
    required property Item target
    required property Item hoverHost
    required property string text
    property bool suppressed: false
    readonly property bool hovered: !!target && target.visible && !!hoverHost && hoverHost.visible
        && hoverHost.enabled && pointer.hovered && target.contains(target.mapFromItem(hoverHost, pointer.point.position))
    HoverHandler { id: pointer; parent: root.hoverHost; enabled: !!root.hoverHost }
    property bool visited: false
    onHoveredChanged: if (hovered) visited = true
    active: visited
    sourceComponent: Item {
        ToolTip {
            objectName: "commandTip_" + (root.target ? root.target.objectName : "")
            parent: root.hoverHost
            text: root.text
            pressed: root.suppressed || (!!root.target && root.target.pressed === true)
            property bool made: false
            Component.onCompleted: made = true
            visible: made && root.hovered && root.text !== "" && !root.suppressed
        }
    }
}
