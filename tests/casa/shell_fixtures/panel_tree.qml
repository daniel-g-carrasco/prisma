import QtQuick
import QtQuick.Layouts
import Casa.Theme
import Casa.Controls as C
// A side panel as Quotario's Categories: a choice and a button over a tree with its amounts at the right
ColumnLayout {
    anchors.fill: parent
    spacing: C.ControlMetrics.panelGap
    RowLayout {
        Layout.fillWidth: true; spacing: C.ControlMetrics.panelGap
        C.ComboBox { objectName: "edgeCombo"; Layout.fillWidth: true; model: ["Categories", "Chapters"] }
        C.Button { objectName: "edgeButton"; text: "Levels" }
    }
    C.Tree {
        objectName: "edgeTree"; Layout.fillWidth: true; Layout.fillHeight: true
        framed: false; rootAsRow: true; amountsRight: true; selectedId: "all"; cursorId: "all"
        expandedIds: ["all", "a", "b"]
        model: [{id: "all", text: "All the categories", amount: "351.667,83", children: [
            {id: "a", text: "Synthetic works, first part", amount: "160.168,15", children:
                Array.from({length: 30}, (_, i) => ({id: "a" + i, text: "Synthetic item " + i, amount: (1000 + i * 37) + ",00"}))},
            {id: "b", text: "Synthetic works, second part", amount: "4.875,87", children: [
                {id: "b1", text: "A long synthetic description that does not fit in the panel at all", amount: "871,18"}]}]}]
    }
}
