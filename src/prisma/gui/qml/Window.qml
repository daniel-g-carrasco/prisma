// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import Casa.Shell
import Casa.Controls as C
import Casa.Dialogs as D
import Casa.Theme

Workbench {
    id: window
    required property string statusTitle
    readonly property var words: ifcWords
    readonly property var viewer: ifcViewer
    readonly property alias selector: fileDialog
    readonly property bool available: viewer.job.id === undefined
    readonly property bool loaded: viewer.models.length > 0 && available
    property Item stage
    property Item searchField
    property bool profiles: false
    readonly property var scene: viewport.item

    viewportPages: scene ? ["model"] : []
    title: viewer.modelNames ? viewer.modelNames + " | Prisma" : "Prisma"
    width: Math.min(Screen.desktopAvailableWidth, Theme.size.READING * 3.5)
    height: Math.min(Screen.desktopAvailableHeight * 0.9, Math.round(width * 0.7))
    escTaken: !fileOpen && phase === "model" && !!(scene?.activeFocus || searchField?.activeFocus)

    function panel(id, toggle = false) {
        const card = workspaceItem.panels.find(p => p.panelId === id)
        if (!card || !card.phaseAllowed) return
        if (!card.opened || !card.selected || toggle) workspaceItem.togglePanel(id)
    }
    function execute(key) {
        if (key === "before" || key === "after") {
            fileDialog.ask({kind: "open", purpose: key, title: words[key], filters: [words.filter]})
            return
        }
        if (key === "csv") {
            fileDialog.save("csv", words.exportCsv, words.csvFilter)
            return
        }
        if (key === "profile") {
            signature.flushPending()
            profiles = !profiles
            panel("options")
            return
        }
        if (key === "pdf" || key === "data") {
            if (key === "pdf") fileDialog.save("pdf", commandStates.pdf.text, words.pdfFilter)
            else if (exporter.document === "view") fileDialog.save("png", words.png, words.pngFilter)
            else fileDialog.save("tableCsv", words.exportCsv, words.csvFilter)
            return
        }
        const returning = phase !== "model" || fileOpen
        if (returning) controller.select_page("model")
        switch (key) {
        case "bcf": panel("bcf", !returning); break
        case "remove": removeDialog.open(); break
        case "search":
            panel("project")
            searchField.forceActiveFocus()
            searchField.selectAll()
            break
        case "openView": case "saveView": fileDialog.view(key === "saveView"); break
        case "export":
            if (scene?.measures.opened && !viewer.ruler.draft.length && viewer.ruler.editing < 0)
                scene.measures.toggle()
            if (returning) captureLater.ask()
            else printouts.capture()
            break
        case "isolate": case "all": case "hide": case "show": viewer.visibility(key); break
        default: if (scene) scene.run(key)
        }
    }
    onPhaseSelected: selected => {
        if (profiles) signature.flushPending()
        profiles = false
        if (selected !== "export" && controller.pagesShown.includes("export")) {
            viewer.clearMessage()
            hideExport.ask()
        }
    }
    C.Later {
        id: hideExport
        onTriggered: if (window.phase !== "export") window.controller.set_page_shown("export", false)
    }
    C.Later {
        id: captureLater
        onTriggered: if (window.phase === "model" && !window.fileOpen) printouts.capture()
    }
    onProfilesChanged: ifcSession.editing_profile(profiles)
    function syncScene() {
        const cut = !!scene?.cutActive
        ifcSession.state("section", loaded, cut)
        ifcSession.state("measure", loaded, !!scene?.measures.opened)
        ifcSession.state("parallel", loaded, !!scene?.pose.ortho)
        ifcSession.state("lookSection", cut && loaded, !!scene?.previousView)
        ifcSession.state("rotate", cut && loaded, scene?.sectionTool === "rotate")
        ifcSession.state("align", cut && loaded, scene?.sectionTool === "align")
        ifcSession.state("resetSection", loaded && !!scene?.sectionBox.changed, false)
        ifcSession.state("undo", loaded && !!scene?.undoAvailable, false)
    }
    onLoadedChanged: syncScene()
    onSceneChanged: syncScene()
    C.Button {
        id: restoreHidden
        objectName: "ifcRestoreHidden"
        visible: window.phase === "model" && window.viewer.filtered
        text: window.words.hiddenOnly + "  " + window.viewer.hiddenCount
        iconName: "eye"
        textStyle: "status"
        tip: window.words.all
        flat: true
        onClicked: window.viewer.visibility("all")
    }
    Component.onCompleted: {
        footer.buttons.push(restoreHidden)
        syncScene()
    }

    // Keep the expensive scene alive across page changes and IFC additions.
    Loader {
        id: viewport
        parent: window.stage || window.contentItem
        anchors.fill: parent
        visible: !!window.stage
        active: window.viewer.modelNames !== ""
        onItemChanged: window.viewer.attach(item)
        Component.onCompleted: setSource("IfcView.qml", {viewer: window.viewer, words: window.words})
    }
    Connections {
        target: window.scene
        function onToolStateChanged() { window.syncScene() }
        function onMeasuringChanged() {
            if (window.scene.measuring) window.panel("measures")
            else {
                const card = window.workspaceItem.panels.find(p => p.panelId === "measures")
                if (card?.opened && card.selected) window.panel("measures", true)
            }
        }
    }
    Connections {
        target: window.viewer
        function onSelectionChanged() {
            if (window.viewer.selection.key && window.phase === "model" && !window.scene?.measuring)
                window.panel("properties")
        }
    }

    C.Dialog {
        id: removeDialog
        objectName: "removeModelDialog"
        title: window.words.removeTitle
        rejectText: updater.labels.close
        C.ScrollPage {
            implicitHeight: Math.min(contentHeight, Theme.size.READING)
            Repeater {
                model: window.viewer.models
                C.Button {
                    required property int index
                    required property string modelData
                    text: modelData
                    width: parent.width
                    enabled: window.available
                    onClicked: { removeDialog.close(); window.viewer.removeModel(index) }
                }
            }
        }
    }
    D.SystemFileDialog {
        id: fileDialog
        objectName: "ifcFileDialog"
        function save(kind, title, filter) {
            ask({kind: "save", purpose: kind, suffix: kind === "tableCsv" ? "csv" : kind,
                 title: title, filters: [filter]})
        }
        function view(save) {
            ask({kind: save ? "save" : "open", purpose: save ? "saveView" : "openView",
                 title: save ? window.words.saveView : window.words.openView,
                 suffix: "ifcview", filters: [window.words.viewFilter]})
        }
        onAccepted: (purpose, chosen) => {
            if (purpose === "pdf" || purpose === "png" || purpose === "tableCsv")
                printouts.save(purpose === "tableCsv" ? "csv" : purpose, chosen)
            else if (purpose === "before" || purpose === "after")
                changes.choose(purpose === "before" ? 0 : 1, chosen)
            else if (purpose === "csv") changes.save(chosen)
            else if (purpose === "openBcf" || purpose === "saveBcf")
                issues.exchange(chosen, purpose === "saveBcf")
            else if (purpose) window.viewer.viewFile(chosen, purpose === "saveView")
            else window.viewer.openFile(chosen)
        }
    }

    C.Card {
        objectName: "updateNotice"
        visible: !!updater.message
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Theme.space.S
        width: Math.min(parent.width, Theme.size.READING)
        title: updater.labels.check
        closable: !updater.busy
        onClosed: updater.dismiss()
        RowLayout {
            width: parent.width
            C.Label { Layout.fillWidth: true; text: updater.message; wrapMode: Text.Wrap }
            C.Button {
                text: updater.action
                visible: text !== ""
                enabled: window.available
                onClicked: updater.act()
            }
        }
    }
}
