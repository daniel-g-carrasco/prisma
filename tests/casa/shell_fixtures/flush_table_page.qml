import QtQuick
import Casa.Controls as C

C.CardLayout {
    flush: true
    C.DataTable {
        anchors.fill: parent
        model: fixtureModel; columns: fixtureColumns; state: fixtureState
        reducedMotion: true
    }
}
