import QtQuick
import QtQuick.Layouts
import Casa.Theme
Segments {
    readonly property bool inCardHead: parent?.cardHead === true
    x: inCardHead ? Math.round((parent.width - width) / 2) : 0
    width: inCardHead ? Math.min(implicitWidth, parent.width) : implicitWidth
    Layout.alignment: Qt.AlignHCenter
    Layout.maximumWidth: parent ? parent.width : implicitWidth
    dimDisabled: false
    segmentExtra: 0
    padding: ControlMetrics.inset
}
