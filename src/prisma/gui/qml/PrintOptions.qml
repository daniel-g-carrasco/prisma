// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme

Item {
    id: root
    readonly property bool editing: Window.window.profiles
    ExportInspector {
        anchors.fill: parent
        visible: !root.editing
        backend: exporter
        labels: Object.assign({}, ifcWords, {section: ifcWords.layout})
    }
    C.ScrollPage {
        id: records
        anchors.fill: parent
        visible: root.editing
        SignatureProfiles {
            width: records.availableWidth
            backend: signature
        }
    }
}
