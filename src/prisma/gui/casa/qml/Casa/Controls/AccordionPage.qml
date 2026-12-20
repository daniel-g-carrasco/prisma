import QtQuick
import Casa.Theme

// Daniel 18/12/2026 (Quotario, «Sottoschede come la scheda destra di Impianto in Meridiana»): the parts of a side panel
// are not tabs but the sections of one page, as Meridiana's Plant (gui/qml/Meridiana/Plant/PlantSide.qml, R277, R631):
//  - the panel's only scroll (PanelPage, the body of every side panel), its sections in the order of the work;
//  - one open at a time: a click on the head of the open one closes it, on another opens that one and closes the first;
//  - each as tall as what it holds, nothing scrolls inside it (R601); the heads stay in view while it scrolls (R633,
//    HeldHeads); another section opened brings the page back to its top, where the heads are;
//  - an independent section may stand first (`lead`, Meridiana's Products): it opens and closes by itself.
// A body is made when its section is first opened and kept (WholeLoader, R625); it reads its entry as `parent.entry`.
//     M.AccordionPage {
//         sections: [{key: "build", title: qsTr("How the price is built"), help: "", density: "flush", body: build}, …]
//         open: backend.section; onToggled: key => backend.section = key
//     }
PanelPage {
    id: root
    // [{key, title, help: a help key or "", density: Section's ("form" if not said), name: the head's objectName,
    //   body: a Component (`body` below if not said)}]
    property var sections: []
    property Component body: null
    // the key of the open section, "" when all are closed; an owner that keeps it binds it and follows `toggled`
    property string open: sections.length ? sections[0].key : ""
    property Component lead: null
    property string leadTitle: ""
    property string leadName: ""
    property string leadHelp: ""
    signal toggled(string key)
    function toggle(key) { open = open === key ? "" : key; toggled(open) }
    function show(key) { if (open !== key) { open = key; toggled(open) } }
    onOpenChanged: contentY = 0
    Section {
        objectName: "accordionLead"
        visible: root.lead !== null
        width: parent.width
        title: root.leadTitle
        headName: root.leadName || "section:" + root.leadTitle
        helpId: root.leadHelp
        density: "form"
        Loader { width: parent.width; active: root.lead !== null; sourceComponent: root.lead }
    }
    Repeater {
        model: root.sections
        Section {
            id: section
            required property var modelData
            width: parent.width
            title: modelData.title
            headName: modelData.name || "section:" + modelData.key
            density: modelData.density || "form"
            helpId: modelData.help || ""
            expanded: root.open === modelData.key
            onToggled: root.toggle(modelData.key)
            WholeLoader {
                id: made
                objectName: "accordionBody_" + section.modelData.key
                readonly property var entry: section.modelData
                readonly property string key: section.modelData.key
                // an empty body has no height, and its section would stay shut on nothing: made once first opened
                property bool opened: false
                shown: section.expanded && root.visible
                onShownChanged: if (shown) opened = true
                Component.onCompleted: if (shown) opened = true
                wanted: opened
                width: parent.width
                height: item ? item.implicitHeight : 0
                sourceComponent: section.modelData.body || root.body
            }
        }
    }
}
