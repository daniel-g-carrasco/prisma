import QtQuick
import QtQuick.Templates as T
import Casa.Theme
import Casa.Controls as M

// Register commands once. A host passes a list of {name, command, shown?}
// in viewing order, with null for a divider and models for the remove menu.
M.Surface {
    id: root
    objectName: "sceneToolbar"
    surfaceKind: "view"
    maskContent: false
    color: Theme.colors.panel
    property var actions: []
    signal removeRequested(int index)
    implicitWidth: row.width + 6
    width: Math.min(implicitWidth, parent ? Math.max(0, parent.width - 2*x) : implicitWidth)
    height: strip.height + 6
    HorizontalStrip {
        id: strip
        objectName: "sceneToolbarScroll"
        x: 3; y: 3
        width: Math.max(0, root.width - 6)
        height: row.height + (contentWidth > width ? scrollBar.implicitHeight : 0)
        contentWidth: row.width
        T.ScrollBar.horizontal: M.ScrollBar {
            id: scrollBar
            objectName: "sceneToolbarHorizontalBar"
        }
        Row {
            id: row
            spacing: 1
            Repeater {
                model: root.actions
                Loader {
                    id: entry
                    required property var modelData
                    active: modelData?.shown !== false
                    visible: active
                    anchors.verticalCenter: parent.verticalCenter
                    sourceComponent: modelData ? tool : rule
                    Component {
                        id: rule
                        Rectangle { width: Theme.line.HAIR; height: Theme.icon.CONTROL; color: Theme.colors.line }
                    }
                    Component {
                        id: tool
                        M.ToolButton {
                            readonly property var command: entry.modelData.command
                            objectName: entry.modelData.name
                            compact: true
                            focusPolicy: Qt.NoFocus
                            implicitWidth: M.ControlMetrics.viewPlainWidth
                            iconName: command.currentIcon
                            text: command.text
                            Accessible.name: text
                            tip: text + (command.shortcut ? " (" + command.shortcut + ")" : "")
                            enabled: command.enabled
                            active: command.checked
                            menu: menuLoader.item
                            onClicked: if (!menu) command.trigger()
                            Loader {
                                id: menuLoader
                                active: !!entry.modelData.models
                                sourceComponent: M.Menu {
                                    id: removeMenu
                                    Instantiator {
                                        model: entry.modelData.models || []
                                        delegate: M.MenuItem {
                                            required property int index
                                            required property string modelData
                                            objectName: "removeIfc" + index
                                            text: modelData
                                            onTriggered: root.removeRequested(index)
                                        }
                                        onObjectAdded: (index, item) => removeMenu.insertItem(index, item)
                                        onObjectRemoved: (index, item) => removeMenu.removeItem(item)
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
