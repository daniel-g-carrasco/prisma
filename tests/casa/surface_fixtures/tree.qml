import QtQuick
import Casa.Controls as C
Rectangle {
    width: 360; height: 260; color: "#126948"
    property var testedSurface: subject
    property var subjectItem: subject
    function nameScroll(item) {
        if (item.contentY !== undefined && item.contentHeight !== undefined) { item.objectName = "surfaceScroll"; return true }
        for (const child of item.children) if (nameScroll(child)) return true
        return false
    }
    function prepare() {

        Qt.callLater(() => nameScroll(testedSurface.clippingItem))
        if (testedSurface.shadow) testedSurface.shadow.visible = false
        testedSurface.surfaceId = "tree"
        Qt.createQmlObject('import QtQuick; Rectangle { anchors.fill: parent; color: "magenta"; z: 100; Text { text: "Synthetic opaque child"; anchors.centerIn: parent } }', testedSurface.clippingItem)
    }
    C.Tree { id: subject; x:30; y:30; width:300; height:200; model: Array.from({length:60},(_,i)=>({id:"node"+i,text:"Synthetic row "+i})) }
}
