// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme

ColumnLayout {
    objectName: "ifcProperties"
    spacing: 0
    readonly property var item: ifcViewer.selection
    C.EmptyState {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: !item.key
        iconName: "select"
        title: ifcViewer.chosen.length ? ifcWords.group : ifcWords.inspect
    }
    C.Label {
        Layout.fillWidth: true
        Layout.margins: C.ControlMetrics.cardMargin
        visible: !!item.key
        text: item.title || ""
        textStyle: "strong"
        elide: Text.ElideRight
    }
    C.DataSheet {
        id: identity
        objectName: "ifcIdentity"
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.preferredHeight: 2
        Layout.minimumHeight: 0
        embedded: true
        compact: true
        visible: !!item.key
        rows: item.identity || []
        onRowsChanged: contentY = 0
    }
    C.DataTable {
        id: values
        objectName: "ifcAttributes"
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.preferredHeight: 3
        Layout.minimumHeight: 0
        visible: item.hasValues ?? false
        model: ifcValues
        columns: ifcColumns
        state: ifcState
        rowMotion: false
        wholeText: true
        cellNumeric: (key, column) => ifcValues.numeric(key, column)
        onToggleRequested: key => ifcValues.toggle(key)
        onSortRequested: (column, order) => ifcValues.orderBy(column, order)
        onCopyRequested: (keys, columns, mode) => ifcValues.copy(keys, columns)
    }
}
