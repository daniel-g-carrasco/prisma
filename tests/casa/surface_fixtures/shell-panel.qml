import QtQuick
import Casa.Shell
Rectangle {
 width:360; height:260; color:"#126948"
 property var testedSurface: subject
 property var subjectItem: subject
 function prepare() {
  subject.surfaceId = "shell-panel"
  Qt.createQmlObject('import QtQuick; Rectangle { anchors.fill: parent; color: "magenta"; z: 100; Text { text:"Synthetic opaque child"; anchors.centerIn: parent } }', subject.clippingItem)
 }
 DockPanel { id:subject; x:30; y:30; width:300; height:200 }
}
