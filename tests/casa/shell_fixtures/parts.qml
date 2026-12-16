import QtQuick
import Casa.Controls as C

Item {
    property Component panelHead: Column {
        C.Label { objectName: "panelSearch"; text: "Search" }
    }
    property Component panelFoot: C.Button { objectName: "panelApply"; text: "Apply" }
    property var panelJob: ({id: 42, title: "Download", fraction: 0.3, determinate: true})
}
