import QtQuick
import Casa.Controls as C
import Casa.Theme
import "ExportOutline.js" as Outline

C.CardLayout {
    id: root
    // The host sizes the viewport. Its children fill that same space.
    implicitHeight: 0
    property var backend: null
    property var labels: ({})
    flush: true
    title: backend ? backend.documentTitle : ""
    subtitle: total && backend ? backend.problem : ""
    subtitleName: "exportProblem"
    subtitleColor: Theme.colors.danger
    readonly property int total: backend ? backend.pageCount : 0
    job: backend && backend.busy ? backend.previewJob(labels.preview || "", labels.pageOf || "") : null
    tools: C.PreviewTools { preview: sheets; labels: root.labels }
    C.PagedPreview {
        id: sheets; anchors.fill: parent; labels: root.labels
        pages: root.backend ? root.backend.pages : []
        paperWidth: pages.length && pages[0].ratio > 1 ? 794 : 1123
        total: root.total
        outlineNodes: root.backend ? Outline.flat(Outline.nodesOf(Outline.rowsOf(root.backend.outline))) : []
        onShownPageChanged: page => { if (root.backend) root.backend.setShownPage(page) }
    }
    C.EmptyState {
        anchors.centerIn: parent; width: parent.width
        visible: sheets.count === 0 && !root.backend?.busy
        iconName: "file-text"
        title: root.backend?.problem || root.labels.emptyTitle || root.labels.empty || ""
    }
    Connections { target: root.backend; ignoreUnknownSignals: true
        function onPageAsked(page) { sheets.goToPage(page, false) }
        function onPageSet(i, page) { sheets.setPage(i, page) }
    }
    onVisibleChanged: if (backend) backend.setActive(visible)
    Component.onCompleted: if (backend) backend.setActive(visible)
    Component.onDestruction: if (backend) backend.setActive(false)
}
