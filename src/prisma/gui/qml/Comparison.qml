// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme

ColumnLayout {
    id: root
    property string category: ""
    spacing: Theme.space.S

    function refresh() {
        delay.stop()
        changes.filterRows(category, query.text)
        if (table.sortKey) changes.orderBy(table.sortKey, table.sortOrder)
    }
    Connections {
        target: changes
        function onChanged() {
            root.category = ""
            query.clear()
            delay.stop()
            if (table.sortKey) changes.orderBy(table.sortKey, table.sortOrder)
        }
    }

    Flow {
        Layout.fillWidth: true
        spacing: Theme.space.XS
        visible: changes.filters.length > 1
        Repeater {
            model: changes.filters
            delegate: C.Button {
                required property var modelData
                objectName: "filter-" + modelData.key
                text: modelData.title + "  " + modelData.count
                iconName: ({added: "plus", removed: "x", moved: "move", geometry: "section_toggle",
                            properties: "list-checks", ambiguous: "circle-question-mark"})[modelData.key] || ""
                flat: true
                active: root.category === modelData.key
                onClicked: {
                    root.category = modelData.key
                    root.refresh()
                }
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        visible: changes.filters.length > 1
        C.TextField {
            id: query
            objectName: "filterChanges"
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            placeholderText: ifcWords.filterRows
            Accessible.name: placeholderText
            Keys.onEscapePressed: clear()
            onTextChanged: delay.restart()
            onAccepted: root.refresh()
            Timer { id: delay; interval: 150; onTriggered: root.refresh() }
        }
        C.Label { text: changes.count }
    }
    C.DataTable {
        id: table
        objectName: "revisionChanges"
        visible: changes.filters.length > 1
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 0
        model: changes
        columns: changeColumns
        state: changeState
        filterActive: !!root.category || !!query.text
        highlight: query.text.trim()
        onSortRequested: (column, order) => changes.orderBy(column, order)
        onCopyRequested: (keys, columns, mode) => changes.copy(keys, columns)
    }
    C.EmptyState {
        visible: !table.visible
        Layout.fillHeight: true
        Layout.fillWidth: true
        iconName: "git-compare"
        title: ifcWords.noChanges
        description: ifcWords.chooseRevisions
    }
}
