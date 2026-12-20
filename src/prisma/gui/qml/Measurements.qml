// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme

C.ScrollPage {
    id: root
    readonly property var ruler: ifcViewer.ruler
    C.EmptyState {
        width: parent.width
        visible: !root.ruler?.rows.length
        iconName: "measure"
        title: ifcWords.noMeasures
    }
    Repeater {
        model: root.ruler?.rows ?? []
        C.Button {
            required property int index
            required property var modelData
            width: parent.width
            flat: true
            active: root.ruler.editing === index
            text: Window.window.scene?.measures.amount(modelData) ?? ""
            tip: text
            onClicked: {
                const controls = Window.window.scene.measures
                if (!controls.opened) controls.toggle()
                controls.choose(modelData.mode)
                root.ruler.edit(index)
            }
        }
    }
}
