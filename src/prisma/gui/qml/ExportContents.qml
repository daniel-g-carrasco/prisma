import QtQuick
import Casa.Theme
import Casa.Controls as M
import "ExportOutline.js" as Outline

// Copied from Meridiana's Report/ReportContents.qml (a045d82f) for the Export phase: the contents of the document
// shown (report_table.outline: its sections, then its items or its first-level rows), a card of the workbench.
// Meridiana's words: the report's contents (Daniel 21/11/2026: «come mai in Relazione l'Indice non è una scheda come tutte le altre?»):
// the chapters and paragraphs of the preview in the common tree, a card of the workbench (Workbench.qml, «contents»)
// or the card beside the preview of the page alone (ReportPage.showContents). It speaks with the preview through the
// backend only: `askPage` to go to a chapter, `shownPage` the page the preview shows. The row chosen is lit at once
// and stays lit while the preview gets there: before, the preview's scroll walked through the pages between and the
// light went through every chapter on its way (and every page swept was drawn).
Item {
    id: root
    property var backend
    property var labels: ({})
    readonly property var outlineRows: backend ? Outline.rowsOf(backend.outline) : []
    readonly property alias tree: contentsTree
    // the first row as Meridiana's «Contents»: the document itself (its head's title), its first page; its sections
    // under it
    function sync() {
        const sections = Outline.nodesOf(outlineRows)
        const nodes = sections.length ? [{id: "document", key: "document", parentKey: "", page: 1,
                                          text: backend ? backend.documentHead : "", children: sections}] : []
        contentsTree.model = nodes
        // the document and its sections open, as Meridiana's chapters; a bill's categories closed on their items: a
        // long bill would lay out every item's row at once (1.1 s for 400 items, 28/11/2026)
        contentsTree.expandedIds = nodes.concat(sections).map(n => n.id)
        follow()
    }
    // the last row starting at or before the page shown; the row chosen stays if it starts on the same page
    function follow() {
        if (!visible || !backend) return
        const page = backend.shownPage, rows = contentsTree.flattened
        let found = -1
        for (let i = 0; i < rows.length; ++i) if (rows[i].node.page <= page) found = i
        const now = contentsTree.currentIndex
        if (found >= 0 && now >= 0 && now < rows.length && rows[now].node.page === rows[found].node.page) return
        // the kit's tree chooses by id (model PR #11): the row's node is the cursor and the one chosen
        const id = found >= 0 ? rows[found].node.id : undefined
        contentsTree.cursorId = id
        contentsTree.selectedId = id
    }
    onOutlineRowsChanged: sync()
    onVisibleChanged: if (visible) follow()
    Component.onCompleted: sync()
    Connections {
        target: root.backend; ignoreUnknownSignals: true
        function onShownPageChanged() { root.follow() }
    }
    M.Tree {
        id: contentsTree; objectName: "exportOutline"
        anchors.fill: parent; framed: false; rootAsRow: true
        rowHeight: Math.max(Theme.size.CHIP, Math.ceil(Theme.measureText("Ag", "body", condensed).height))
        onActivated: node => { if (root.backend) root.backend.askPage(node.page) }
        onFlattenedChanged: root.follow()
    }
    M.EmptyState {
        objectName: "exportOutlineEmpty"
        anchors.fill: parent
        iconName: "file-text"
        visible: contentsTree.count === 0
        title: root.labels.contentsEmpty || ""
    }
}
