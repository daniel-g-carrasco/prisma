import QtQuick
import QtQuick.Layouts
import Casa.Theme
Segments {
    readonly property bool inCardHead: parent?.cardHead === true
    // in a card's head the tabs are a thing of a title bar (Daniel 18/12/2026, ControlMetrics.headBar): a control high,
    // as Segments, from the bar's first box to its last
    width: inCardHead ? parent.width : implicitWidth
    Layout.alignment: Qt.AlignHCenter
    Layout.maximumWidth: parent ? parent.width : implicitWidth
    dimDisabled: false
    segmentExtra: 0
    padding: inCardHead ? Theme.space.XXS : ControlMetrics.inset
}
