import QtQuick
import Casa.Controls as C

Item {
    C.TextField {
        objectName: "projectFixtureField"
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: 16
        text: "Synthetic project"
    }
}
