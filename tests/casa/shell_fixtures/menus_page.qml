import QtQuick
import Casa.Controls as C
// A page with a context menu and a popup holding a long list: real pointer events reach their entries and rows
FocusScope {
    objectName: "menusPage"
    property int picked: 0
    function openList() { listPopup.open() }
    C.Menu {
        id: context; objectName: "fixtureContext"
        C.MenuItem { objectName: "fixtureContextPick"; text: "Pick"; onTriggered: picked++ }
        C.MenuItem { text: "Other" }
    }
    MouseArea {
        objectName: "contextArea"; anchors.fill: parent; acceptedButtons: Qt.RightButton
        onClicked: mouse => context.popup(mouse.x, mouse.y)
    }
    C.TextField { objectName: "menusField"; x: 16; y: 16; width: 220; text: "Synthetic words" }
    C.ComboBox { objectName: "menusCombo"; x: 260; y: 16; width: 180; model: ["One", "Two", "Three"] }
    C.Popup {
        id: listPopup; objectName: "fixtureListPopup"; x: 40; y: 40; width: 260; height: 220
        C.List { objectName: "popupList"; anchors.fill: parent
            model: Array.from({length: 80}, (_, i) => "Row " + i) }
    }
}
