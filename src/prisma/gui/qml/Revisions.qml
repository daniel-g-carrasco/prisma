// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme

ColumnLayout {
    spacing: Theme.space.M
    ColumnLayout {
        Layout.fillWidth: true
        spacing: Theme.space.S
        Repeater {
            model: [ifcWords.before, ifcWords.after]
            delegate: C.Button {
                required property int index
                required property string modelData
                objectName: index ? "chooseAfter" : "chooseBefore"
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                enabled: Window.window.available
                text: modelData + (changes.files[index] ? "   " + changes.files[index] : "…")
                tip: text
                textCut: contentItem.truncated
                contentItem: C.Label {
                    text: parent.text
                    font: parent.font
                    elide: Text.ElideMiddle
                    horizontalAlignment: Text.AlignHCenter
                }
                onClicked: ifcShell.trigger(index ? "after" : "before")
            }
        }
        C.Button {
            Layout.fillWidth: true
            text: ifcWords.compare
            enabled: Window.window.commandStates.run.enabled
            onClicked: ifcShell.trigger("run")
        }
    }
    C.Label {
        Layout.fillWidth: true
        objectName: "revisionNote"
        visible: text !== ""
        text: changes.note
        wrapMode: Text.Wrap
    }
    Item { Layout.fillHeight: true }
}
