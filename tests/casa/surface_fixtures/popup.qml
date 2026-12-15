import QtQuick
import Casa.Controls as C
Rectangle {
    width: 360; height: 260; color: "#126948"
    property var testedSurface: subject.background
    property var subjectItem: subject
    function nameScroll(item) {
        if (item.contentY !== undefined && item.contentHeight !== undefined) { item.objectName = "surfaceScroll"; return true }
        for (const child of item.children) if (nameScroll(child)) return true
        return false
    }
    function prepare() {
        subject.open();
        Qt.callLater(() => nameScroll(testedSurface.clippingItem))
        if (testedSurface.shadow) testedSurface.shadow.visible = false
        testedSurface.surfaceId = "popup"
        Qt.createQmlObject('import QtQuick; Rectangle { anchors.fill: parent; color: "magenta"; z: 100; Text { text: "Synthetic opaque child"; anchors.centerIn: parent } }', testedSurface.clippingItem)
    }
    C.Popup { id: subject; x:30; y:30; width:300; height:200; Rectangle { implicitWidth: 300; implicitHeight: 200; color:"magenta"; Text{text:"Synthetic popup"}} }
}
