import QtQuick
import QtQuick.Layouts
import Casa.Theme
import Casa.Controls as M
// The deliverable's choices: its groups are the sections of one page, one open at a time (M.AccordionPage, as the
// right panel of Meridiana's Plant; Daniel 18/12/2026, Quotario: «non hai capito», the groups were tabs); the first
// section holds the choice of the document and what it says.
Item {
    id: root
    property var backend
    property var labels: ({})
    readonly property var schema: backend ? backend.groups : []
    function grid(group) { return group.choices.filter(c => c.kind !== "check" && c.kind !== "columns") }
    function ticks(group) { return group.choices.filter(c => c.kind === "check") }
    function columns(group) { return group.choices.filter(c => c.kind === "columns") }
    // the labels' column as wide as its longest label, as the grid of Meridiana's inspector
    readonly property real labelWidth: Math.ceil(Math.max(Theme.measureText(labels.document || "", "body").width,
        ...schema.map(g => grid(g)).reduce((all, list) => all.concat(list), []).map(c => Theme.measureText(c.title, "body").width)))
    M.AccordionPage {
        id: choices
        objectName: "exportChoices"
        anchors.fill: parent
        sections: root.schema.map(group => ({key: group.key, title: group.title, name: "exportSection_" + group.key}))
        body: ColumnLayout {
            id: section
            readonly property string key: parent ? parent.key : ""
            readonly property var group: root.schema.find(g => g.key === key) || null
            readonly property bool content: root.schema.length > 0 && root.schema[0].key === key
            objectName: "exportGroup_" + key
            spacing: Theme.space.M
            ColumnLayout {
                visible: section.content
                Layout.fillWidth: true; spacing: Theme.space.M
                // the kit's row of a label and its field (M.FormRow), as the rows of the grid below
                M.FormRow {
                    Layout.fillWidth: true; gap: Theme.space.L
                    label: root.labels.document || ""; labelWidth: root.labelWidth
                    M.ComboBox {
                        objectName: "exportDocument"; width: parent.width
                        options: root.backend ? root.backend.documents : []
                        value: root.backend ? root.backend.document : ""
                        Accessible.name: root.labels.document || ""
                        onChosen: value => root.backend.setDocument(value)
                    }
                }
                M.ReadableText {
                    Layout.fillWidth: true
                    visible: text !== ""
                    text: root.backend ? root.backend.documentNote : ""
                    color: Theme.colors.muted; wrapMode: Text.Wrap
                }
            }
            Repeater {
                model: section.group ? root.columns(section.group) : []
                delegate: ColumnLayout {
                    id: kept
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: Theme.space.M
                    Repeater {
                        model: kept.modelData.options
                        delegate: M.CheckBox {
                            required property var modelData
                            Layout.fillWidth: true
                            objectName: "export_column_" + modelData.value
                            text: modelData.label
                            enabled: modelData.enabled
                            checked: kept.modelData.value.indexOf(modelData.value) >= 0
                            contentItem: M.Label { text: parent.text; leftPadding: Theme.icon.CONTROL + Theme.space.M; wrapMode: Text.Wrap }
                            implicitHeight: Math.max(Theme.size.CONTROL - Theme.space.XS, contentItem.implicitHeight)
                            onToggled: {
                                const choice = kept.modelData, value = modelData.value, on = checked
                                root.backend.setValue(choice.key, choice.options.map(o => o.value).filter(
                                    v => v === value ? on : choice.value.indexOf(v) >= 0))
                            }
                            M.ToolTip { visible: parent.hovered && text !== ""; text: modelData.reason }
                        }
                    }
                }
            }
            Repeater {
                model: section.group ? root.grid(section.group) : []
                delegate: GridRow { required property var modelData; choice: modelData }
            }
            Repeater {
                model: section.group ? root.ticks(section.group) : []
                delegate: Tick { required property var modelData; choice: modelData }
            }
        }
    }

    // a row of the grid: the label, then the control (Meridiana's «Template», «Client», «Revision»), in the kit's
    // row of a label and its field (M.FormRow): the label on the line of the control's words
    component GridRow: M.FormRow {
        id: row
        property var choice
        Layout.fillWidth: true
        gap: Theme.space.L
        label: row.choice.title; labelWidth: root.labelWidth
        RowLayout {
            width: parent.width
            spacing: Theme.space.L
            M.ComboBox {
                visible: row.choice.kind === "choice" || row.choice.kind === "segments"
                objectName: "export_" + row.choice.key
                Layout.fillWidth: true
                options: row.choice.options
                value: row.choice.value
                Accessible.name: row.choice.title
                onChosen: value => root.backend.setValue(row.choice.key, value)
            }
            // Meridiana's «Profiles…» beside «Signed by»
            M.Button {
                visible: !!row.choice.action
                objectName: "export_" + row.choice.key + "_action"
                text: row.choice.action || ""
                onClicked: root.backend.requestAction(row.choice.key)
            }
            M.TextField {
                id: field
                visible: row.choice.kind === "text"
                objectName: "export_" + row.choice.key
                Layout.fillWidth: true
                placeholderText: row.choice.note || ""
                Accessible.name: row.choice.title
                onCommitRequested: root.backend.setValue(row.choice.key, text.trim())
                Binding { target: field; property: "text"; value: row.choice.value || ""; when: !field.activeFocus; restoreMode: Binding.RestoreNone }
            }
        }
    }
    // a tick as Meridiana's (its label wraps)
    component Tick: M.CheckBox {
        id: tick
        property var choice
        Layout.fillWidth: true
        objectName: "export_" + choice.key
        text: choice.title
        enabled: choice.enabled
        checked: choice.value === true
        contentItem: M.Label { text: tick.text; leftPadding: Theme.icon.CONTROL + Theme.space.M; wrapMode: Text.Wrap }
        implicitHeight: Math.max(Theme.size.CONTROL, contentItem.implicitHeight)
        onToggled: root.backend.setValue(choice.key, checked)
        M.ToolTip { visible: tick.hovered && !tick.choice.enabled && text !== ""; text: tick.choice.note || "" }
    }
}
