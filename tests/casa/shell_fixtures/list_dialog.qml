import QtQuick
import Casa.Controls as C
// The body of a registered dialog: a long list, as the search everywhere of an app
C.List { objectName: "dialogList"; implicitWidth: 300; implicitHeight: 220
    model: Array.from({length: 80}, (_, i) => "Row " + i) }
