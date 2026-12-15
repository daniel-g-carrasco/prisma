import QtQuick
import Casa.Dialogs
Rectangle {
 width:360; height:260; color:"#126948"
 property var testedSurface: null
 property var subjectItem: testedSurface
 QtObject { id:fakeHost; property var dialogController: fakeDialogs }
 QtObject { id:fakeDialogs
  property string current: "synthetic"
  property var content: ({title:"Synthetic dialog"})
  property var currentGeometry: [30,30,300,200]
  function set_bounds(w,h) {}
 }
 function findSurface(item) {
  if (item.surfaceId === "floating-dialog") return item
  for (const child of item.children) { const result = findSurface(child); if (result) return result }
  return null
 }
 function prepare() {
  testedSurface = findSurface(subject)
  Qt.createQmlObject('import QtQuick; Rectangle { anchors.fill:parent; color:"magenta"; z:100; Text { text:"Synthetic opaque child"; anchors.centerIn:parent } }', testedSurface.clippingItem)
 }
 DialogLayer { id:subject; anchors.fill:parent; controller:fakeHost }
}
