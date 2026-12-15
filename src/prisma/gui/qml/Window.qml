// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls.Basic
import Casa.Dialogs as D
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme
import Casa.Shell as Shell

ApplicationWindow {
    id: window

    required property string statusTitle
    required property var viewer
    required property var words

    width: Theme.size.READING + 4 * Theme.space.XL
    height: Math.round(width * 0.65)
    minimumWidth: 480
    minimumHeight: 320
    color: Theme.colors.window

    footer: Shell.StatusBar {
        hint: window.viewer.modelNames || window.statusTitle
        measure: window.viewer.selection.title || ""
    }

    D.SystemFileDialog {
        id: fileDialog
        objectName: "ifcFileDialog"
        function choose() {
            ask({kind: "open", title: openButton.text, filters: [window.words.filter]})
        }
        onAccepted: (purpose, chosen) => window.viewer.openFile(chosen)
    }

    Shortcut {
        sequences: [StandardKey.Open]
        enabled: openButton.enabled
        onActivated: fileDialog.choose()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.space.M
        spacing: Theme.space.S

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.space.S

            C.Button {
                id: openButton
                objectName: "openIfcButton"
                text: viewport.active ? window.words.add : window.words.open
                iconName: viewport.active ? "file-plus" : "folder-open"
                enabled: window.viewer.job.id === undefined
                onClicked: fileDialog.choose()
            }
            C.Button {
                text: window.words.fit
                visible: viewport.active
                onClicked: viewport.item.fit()
            }
            Item { Layout.fillWidth: true }
            C.Button {
                objectName: "undoSection"
                visible: viewport.item?.sectionBox.active ?? false
                text: window.words.undo
                enabled: viewport.item?.undoAvailable ?? false
                onClicked: viewport.item.undoBox()
            }
        }

        Flow {
            Layout.fillWidth: true
            spacing: Theme.space.S
            visible: viewport.status === Loader.Ready

            C.Button {
                objectName: "removeIfc"
                text: window.words.remove
                enabled: window.viewer.job.id === undefined
                menuArrow: true
                menu: C.Menu {
                    id: removeMenu
                    Instantiator {
                        model: window.viewer.models
                        delegate: C.MenuItem {
                            required property int index
                            required property string modelData
                            objectName: "removeIfc" + index
                            text: modelData
                            onTriggered: window.viewer.removeModel(index)
                        }
                        onObjectAdded: (index, item) => removeMenu.insertItem(index, item)
                        onObjectRemoved: (index, item) => removeMenu.removeItem(item)
                    }
                }
            }
            C.Button {
                objectName: "toggleSection"
                text: window.words.section
                active: viewport.item?.sectionBox.active ?? false
                onClicked: viewport.item.toggleSection()
            }
            C.Button {
                objectName: "resetSection"
                visible: viewport.item?.sectionBox.active ?? false
                text: window.words.resetSection
                enabled: viewport.item?.sectionBox.changed ?? false
                onClicked: viewport.item.resetSection()
            }
            C.Button {
                objectName: "rotateSection"
                visible: viewport.item?.sectionBox.active ?? false
                text: window.words.rotateSection
                tip: window.words.rotateHint
                active: viewport.item?.sectionTool === "rotate"
                onClicked: viewport.item.startSectionTool("rotate")
            }
            C.Button {
                objectName: "alignSection"
                visible: viewport.item?.sectionBox.active ?? false
                text: window.words.alignSection
                tip: window.words.alignHint
                active: viewport.item?.sectionTool === "align"
                onClicked: viewport.item.startSectionTool("align")
            }
        }

        Flow {
            Layout.fillWidth: true
            spacing: Theme.space.XS
            visible: viewport.item?.sectionTool === "rotate"
            enabled: !viewport.item?.sectionTurn
            Repeater {
                model: ["X", "Y", "Z"]
                delegate: C.Button {
                    required property int index
                    required property string modelData
                    text: modelData
                    objectName: "axis" + modelData
                    flat: true
                    active: viewport.item?.turnAxis === index
                    onClicked: viewport.item.turnAxis = index
                }
            }
            Repeater {
                model: [1, 5, 15]
                delegate: C.Button {
                    required property int modelData
                    text: modelData + "°"
                    objectName: "snap" + modelData
                    flat: true
                    active: viewport.item?.turnStep === modelData
                    onClicked: viewport.item.turnStep = modelData
                }
            }
            C.NumberField {
                id: degrees
                objectName: "angleInput"
                width: Theme.size.CONTROL * 4
                unit: "°"
                minimum: -360
                maximum: 360
                stepSize: viewport.item?.turnStep ?? 5
                onAccepted: if (acceptableInput) viewport.item.applyAngle(currentValue)
            }
            C.Button {
                objectName: "applyAngle"
                text: window.words.apply
                enabled: degrees.acceptableInput && degrees.currentValue !== 0
                onClicked: viewport.item.applyAngle(degrees.currentValue)
            }
        }
        C.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            visible: viewport.item?.sectionTool === "rotate"
            text: viewport.item?.sectionTurn
                ? ["X", "Y", "Z"][viewport.item.turnAxis] + "  " + viewport.item.angle.toLocaleString(Qt.locale(), 'f', 2) + "°"
                : window.words.rotateHint
        }
        C.Label {
            objectName: "ifcOpenError"
            Layout.fillWidth: true
            text: window.viewer.error
            visible: text !== ""
            wrapMode: Text.WordWrap
        }
        C.Label {
            objectName: "ifcGeometryWarning"
            Layout.fillWidth: true
            text: window.viewer.warning
            visible: text !== ""
            wrapMode: Text.WordWrap
        }

        C.EmptyState {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !viewport.active
            title: window.statusTitle
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.space.S
            visible: viewport.active

            Loader {
                id: viewport
                Layout.fillWidth: true
                Layout.fillHeight: true
                active: window.viewer.modelNames !== ""
                Component.onCompleted: setSource("IfcView.qml", {
                    viewer: window.viewer
                })
            }
            C.Card {
                title: window.words.properties
                implicitHeight: 0
                Layout.preferredWidth: Math.min(Theme.size.READING * 0.58, window.width * 0.36)
                Layout.fillHeight: true

                C.ScrollPage {
                    anchors.fill: parent
                    leftMargin: Theme.space.M
                    rightMargin: Theme.space.S
                    spacing: Theme.space.S
                    onContentHeightChanged: contentY = 0

                    C.Label {
                        width: parent.width
                        text: window.viewer.selection.title || window.words.select
                        textStyle: "secondary"
                        wrapMode: Text.Wrap
                    }
                    Repeater {
                        model: window.viewer.selection.rows || []
                        delegate: Column {
                            required property var modelData
                            width: parent.width
                            C.Label { width: parent.width; text: modelData[0]; textStyle: "caption"; wrapMode: Text.Wrap }
                            C.CopyLabel {
                                width: parent.width
                                text: modelData[1]
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                }
            }
        }
    }
}
