import QtQuick
import QtQuick.Layouts
import Casa.Theme
import Casa.Controls as M
import Casa.Dialogs as D
// The profiles that sign the printouts (gui/signature.py), copied from Meridiana's Settings/SettingsRecords.qml
// (5e3c9907), its profiles' half: the profile chosen, «Add» and «Remove», then a row per field, the label at the left
// and the field at the right (the logo: its file's name, «Choose…» and «Remove»), then which profile signs by default.
// A field written is kept after a short quiet or when it is left (stageProfile, flushPending), as in Meridiana.
// `backend` is the Signature.
Column {
    id: root
    required property var backend
    property var records: backend ? backend.records : []
    property var recordFields: backend ? backend.recordFields : []
    property int current: records.length ? 0 : -1
    property var record: current >= 0 && current < records.length ? records[current] : ({})
    spacing: Theme.space.M
    onRecordsChanged: {
        if (!records.length) current = -1
        else if (current < 0) current = 0
        else if (current >= records.length) current = records.length - 1
    }
    D.SystemFileDialog {
        id: logoDialog
        onAccepted: (purpose, chosen) => root.backend.editProfile(root.current, "logo", chosen.toString())
    }
    RowLayout {
        width: parent.width
        spacing: Theme.space.S
        M.ComboBox {
            Layout.fillWidth: true
            objectName: "settingsProfileChoice"
            options: root.records.map((record, index) => ({value: index, label: record.name}))
            value: root.current
            enabled: root.records.length > 0
            onChosen: value => { root.backend.flushPending(); root.current = value }
        }
        M.Button {
            objectName: "settingsAddProfile"
            text: root.backend.text.addProfile
            onClicked: { root.backend.addProfile(); root.current = root.records.length - 1 }
        }
        M.Button {
            objectName: "settingsRemoveProfile"
            text: root.backend.text.remove
            enabled: root.current >= 0
            onClicked: root.backend.removeProfile(root.current)
        }
    }
    Repeater {
        model: root.recordFields
        delegate: GridLayout {
            required property var modelData
            width: root.width
            enabled: root.current >= 0
            columns: root.width < 520 ? 1 : 2
            columnSpacing: Theme.space.S; rowSpacing: Theme.space.XS
            M.CopyLabel { Layout.preferredWidth: root.width < 520 ? -1 : Math.max(...root.recordFields.map(f => Theme.measureText(f.label).width)); text: modelData.label }
            RowLayout {
                Layout.fillWidth: true
                M.TextField {
                    Layout.fillWidth: true
                    visible: modelData.key !== "logo"
                    placeholderText: modelData.hint || ""
                    objectName: "settingsProfile_" + modelData.key + (visible ? "" : "_hidden")
                    text: root.record[modelData.key] === undefined ? "" : String(root.record[modelData.key])
                    onCommitRequested: root.backend.flushPending()
                    onTextEdited: root.backend.stageProfile(root.current, modelData.key, text)
                }
                M.CopyLabel {
                    Layout.fillWidth: true
                    visible: modelData.key === "logo"
                    text: root.record.logo ? String(root.record.logo).split(/[\\/]/).pop() : root.backend.text.noLogo
                    elide: Text.ElideMiddle
                }
                M.Button {
                    visible: modelData.key === "logo"
                    text: root.backend.text.choose
                    onClicked: logoDialog.ask({kind: "open", title: root.backend.text.logo, filters: [root.backend.text.logoFilter]})
                }
                M.Button {
                    visible: modelData.key === "logo"
                    enabled: !!root.record.logo
                    text: root.backend.text.remove
                    onClicked: root.backend.editProfile(root.current, "logo", "")
                }
            }
        }
    }
    // which profile signs when a document chooses none (Meridiana's «Default profile» of the Report section)
    GridLayout {
        width: root.width
        columns: root.width < 520 ? 1 : 2
        columnSpacing: Theme.space.S; rowSpacing: Theme.space.XS
        M.CopyLabel { text: root.backend.text.defaultProfile }
        M.ComboBox {
            objectName: "settingsDefaultProfile"
            Layout.fillWidth: true
            options: [{value: "", label: root.backend.text.nobody}].concat(root.records.map(r => ({value: r.name, label: r.name})))
            value: root.backend.default
            onChosen: value => root.backend.setDefault(value)
        }
    }
}
