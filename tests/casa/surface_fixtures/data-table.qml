import QtQuick
import Casa.Controls as C
Rectangle {
    width: 360; height: 260; color: "#126948"
    property bool dataTableFixture: true
    property var fixtureModel: null
    property var fixtureColumns: null
    property var fixtureState: null
    property var testedSurface: subject
    property var subjectItem: subject
    function prepare() {
        Qt.createQmlObject('import QtQuick; Rectangle { anchors.fill: parent; color: "magenta"; z: 100; Text { text: "Synthetic opaque child"; anchors.centerIn: parent } }', subject.clippingItem)
    }
    C.DataTable {
        id: subject; x:30; y:30; width:300; height:200; surfaceId:"data-table"
        model: fixtureModel; columns: fixtureColumns; state: fixtureState
    }
}
