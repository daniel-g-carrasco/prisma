import QtQuick
import Casa.Controls as C
// A host page with the kit's table, for the keys the window's Esc must leave to the cell editor.
C.DataTable {
    objectName: "shellTable"
    model: fixtureModel; columns: fixtureColumns; state: fixtureState
    reducedMotion: true
}
