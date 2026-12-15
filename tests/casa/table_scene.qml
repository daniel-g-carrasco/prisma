import QtQuick
import Casa.Controls as C

C.DataTable {
    width: 1280; height: 800
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    property string copied: ""
    model: fixtureModel; columns: fixtureColumns; state: fixtureState
    reducedMotion: true
    function jump(row) { view.positionViewAtRow(row, TableView.AlignTop); view.forceLayout() }
    function scrollBy(amount) { view.contentY += amount }
    function uncompose() { clippingItem.layer.enabled = false; clippingItem.opacity = 1 }
    function inlineCurrent() { openText(currentRow, currentColumnIndex, 0) }
    function renderedCell(row, column) { return view.itemAtCell(Qt.point(column,row)) }
    onToggleRequested: key => fixtureModel.toggle(key)
    onSortRequested: (key, order) => fixtureModel.sortRows(key, order)
    onCopyRequested: (keys, columnKeys, mode) => {
        copied = fixtureModel.copyText(keys, columnKeys, mode)
        fixtureModel.copyClipboard(copied)
    }
}
