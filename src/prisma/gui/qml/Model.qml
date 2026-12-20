// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme

Item {
    id: stage
    Component.onCompleted: Window.window.stage = stage
    C.EmptyState {
        anchors.fill: parent
        visible: !ifcViewer.modelNames
        title: Window.window.statusTitle
        iconName: "export_ifc"
        actionText: ifcWords.open
        job: ifcViewer.job
        onTriggered: ifcShell.trigger("openIfc")
    }
}
