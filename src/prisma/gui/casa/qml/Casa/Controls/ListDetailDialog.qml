import QtQuick
import QtQuick.Layouts
import Casa.Theme
// A window of a set of things: all of them in a list at the left, the one chosen whole at the right (Daniel
// 27/11/2026 on Quotario's notes: «tutte le note ben intabellate», never one at a time from a drop-down, and not «tutti
// i tasti ammucchiati in basso a sinistra»). Over the two: the search and how many there are, and a «…» menu with the
// rare actions (`moreActions`: MenuEntry's {text, enabled, separator, danger, tip}); at the foot Close alone. The app
// puts its list (a Table or a DataTable) in `list`, framed with round corners by the window, and its detail in
// `detail`; when the set is empty the list's own empty state says it. Ctrl+F goes to the search. docs/31-note-e-commenti.md says when to use it.
Dialog {
    id: root
    objectName: "listDetailDialog"
    property alias searchText: search.text
    property string searchPlaceholder: ""
    property string countText: ""
    property string moreTip: ""
    property var moreActions: []
    signal searchEdited(string text)
    signal moreTriggered(int index)
    property alias list: listSlot.data
    property alias detail: detailSlot.data
    readonly property alias searchField: search
    // the part of the width the list takes
    property real listShare: 0.55
    implicitWidth: ControlMetrics.dialogSize.compare.width
    implicitHeight: ControlMetrics.dialogSize.compare.height
    bodyScrolls: false
    acceptOnReturn: false
    Shortcut { sequences: [StandardKey.Find]; enabled: root.opened; onActivated: search.forceActiveFocus() }
    ColumnLayout {
        spacing: Theme.space.M
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.space.S
            TextField {
                id: search
                objectName: "listDetailSearch"
                Layout.fillWidth: true
                placeholderText: root.searchPlaceholder
                onTextEdited: root.searchEdited(text)
            }
            ReadableText { objectName: "listDetailCount"; text: root.countText; textStyle: "secondary"
                visible: text !== "" }
            ToolButton {
                id: more
                objectName: "listDetailMore"
                compact: true
                iconName: "ellipsis"
                tip: root.moreTip
                visible: root.moreActions.length > 0
                Accessible.name: root.moreTip
                onClicked: moreMenu.popup(more, 0, more.height)
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.space.L
            Item {
                id: listSlot
                objectName: "listDetailList"
                Layout.fillHeight: true
                Layout.preferredWidth: root.listShare * 1000
                Layout.fillWidth: true
                // the one child fills the slot, in its own round outline (Daniel 27/11/2026: «i suoi vertici devono essere
                // arrotondati»): a Table or a List framed, its shades inside the curve (Table.qml, R555)
                onChildrenChanged: {
                    for (const child of children) {
                        child.anchors.fill = listSlot
                        if (child.framed !== undefined) child.framed = true
                    }
                }
            }
            Item {
                id: detailSlot
                objectName: "listDetailDetail"
                Layout.fillHeight: true
                Layout.preferredWidth: (1 - root.listShare) * 1000
                Layout.fillWidth: true
                onChildrenChanged: { for (const child of children) child.anchors.fill = detailSlot }
            }
        }
    }
    Menu {
        id: moreMenu
        objectName: "listDetailMoreMenu"
        Instantiator {
            model: root.moreActions
            delegate: MenuEntry {
                required property var modelData
                required property int index
                objectName: "listDetailMore-" + index
                entry: modelData
                onTriggered: root.moreTriggered(index)
            }
            onObjectAdded: (index, item) => moreMenu.insertItem(index, item)
            onObjectRemoved: (index, item) => moreMenu.removeItem(item)
        }
    }
}
