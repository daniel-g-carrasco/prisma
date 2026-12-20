// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme

ColumnLayout {
    spacing: Theme.space.S
    C.Label {
        objectName: "ifcGeometryWarning"
        Layout.fillWidth: true
        text: ifcViewer.warning
        visible: text !== ""
        wrapMode: Text.Wrap
    }
    C.Segments {
        id: mode
        objectName: "ifcBrowseMode"
        Layout.fillWidth: true
        model: [ifcWords.structure, ifcWords.classes]
    }
    C.TextField {
        id: search
        Component.onCompleted: Window.window.searchField = search
        objectName: "ifcSearch"
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        placeholderText: ifcWords.search
        Accessible.name: placeholderText
        Keys.onEscapePressed: clear()
        onTextChanged: delay.restart()
        onAccepted: {
            delay.stop()
            tree.query = text.trim()
            if (tree.searching && tree.count) tree.select(0)
        }
        Timer {
            id: delay
            interval: 150
            onTriggered: tree.query = search.text.trim()
        }
    }
    C.Segments {
        id: scope
        objectName: "ifcScope"
        Layout.fillWidth: true
        // Keep the first visible row under the pointer when the first
        // object disappears or the last hidden object is restored.
        visible: ifcViewer.models.length > 0
        enabled: ifcViewer.filtered
        model: [ifcWords.any, ifcWords.visibleOnly, ifcWords.hiddenOnly]
    }
    C.Label {
        Layout.fillWidth: true
        visible: tree.searching && tree.count > 0
        text: ifcWords.matches + "  " + tree.count
        textStyle: "description"
    }
    C.EmptyState {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: !tree.visible
        title: tree.searching ? ifcWords.noMatches : ifcWords.open
        iconName: tree.searching ? "search" : "folder-open"
    }
    C.Tree {
        id: tree
        objectName: "ifcTree"
        visible: count > 0
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 0
        framed: false
        rowShape: "band"
        rowMotion: false
        amountsRight: true
        multiSelect: true
        property string query: ""
        property int revision: 0
        property int visibilityRevision: 0
        readonly property bool classes: mode.currentIndex === 1
        readonly property bool searching: !!query || scope.currentIndex !== 0
        readonly property var directory: ({roots: []})
        readonly property var eyeTips: [ifcWords.show, ifcWords.mixed, ifcWords.hide].map(
            text => text + " · " + ifcWords.solo)
        visibilityFor: node => {
            const v = visibilityRevision
            const status = ifcViewer.visibilityState(node.id || "")
            if (status < 0) return null
            return { state: status, tip: eyeTips[status] }
        }
        onVisibilityRequested: (node, exclusive) => ifcViewer.toggleNode(node.id, exclusive)
        // Seven IFC levels plus space for a tag, a count and the eye.
        // On a tiled screen descend one group at a time. Folding that
        // group returns to its parent, with the same keys and selection.
        readonly property bool narrow: width < 7 * levelStep + Theme.size.CHIP
                                       + Theme.measureText("#123456  0000", "body", condensed).width
        model: {
            const current = revision
            if (searching) {
                const state = scope.currentIndex ? visibilityRevision : 0
                return JSON.parse(ifcViewer.tree([], query, "", classes, scope.currentIndex))
            }
            const opened = expandedIds
            return directory.roots.map(branch => {
                const keys = opened.filter(key => key.split("/")[0] === branch.id)
                const signature = JSON.stringify([classes, keys])
                if (branch.signature !== signature) {
                    branch.node = JSON.parse(ifcViewer.tree(keys, "", branch.id, classes, 0))[0]
                    branch.signature = signature
                }
                // Keep the file in place, including its eye. On a narrow
                // panel open groups act as a path into that file.
                const file = branch.node
                if (!narrow || keys.length < 2) return file
                let group = file
                while (group.children?.[0]?.children) {
                    const child = group.children.find(row => keys.includes(row.id))
                    // Preserve the type and its siblings in their slots when
                    // opening many products. Moving the hinge can make Qt
                    // instantiate every newly inserted row.
                    if (!child || (child.children?.[0] && !child.children[0].children)) break
                    group = child
                }
                return group === file ? file : Object.assign({}, file, {children: [group]})
            })
        }
        property string revealedKey: ""
        function reveal(reset = false) {
            const item = ifcViewer.selection
            revealedKey = item.key || ""
            selectedIds = ifcViewer.chosen
            if (narrow && reset && (!item.key || searching))
                expandedIds = expandedIds.filter(key => !key.includes("/"))
            if (!item.key) return
            if (searching && !flattened.some(row => row.node.id === item.key)) {
                search.clear()
                query = ""
                scope.choose(0)
            }
            if (!searching) {
                const path = classes ? item.classPath : item.path
                const missing = path.filter(key => !expandedIds.includes(key))
                if (narrow) {
                    const others = expandedIds.filter(key => key.split("/")[0] !== path[0])
                    if (missing.length || expandedIds.length !== others.length + path.length)
                        expandedIds = others.concat(path)
                } else if (missing.length) expandedIds = expandedIds.concat(missing)
            }
            cursorId = item.key
            if (selectedIds.length === 1) selectionAnchor = item.key
        }
        onClassesChanged: reveal(true)
        onNarrowChanged: if (directory) reveal(true)
        onSearchingChanged: if (!searching) reveal()
        onQueryChanged: if (query) cursorId = count ? flattened[0].node.id : undefined
        onActivated: node => ifcViewer.selectNode(node.id)
        onRangePicked: ids => ifcViewer.chooseNodes(ids)
        Connections {
            target: ifcViewer
            function onVisibilityChanged() {
                tree.visibilityRevision++
                if (!ifcViewer.filtered && scope.currentIndex) scope.choose(0)
            }
            function onSelectionChanged() {
                if (tree.revealedKey !== (ifcViewer.selection.key || "")) tree.reveal()
                else tree.selectedIds = ifcViewer.chosen
            }
            function onTreeChanged() {
                const ids = ifcViewer.treeRoots
                if (!ids.length) search.clear()
                const kept = tree.expandedIds.filter(key => ids.includes(key.split("/")[0]))
                const previous = tree.directory.roots
                const complete = ifcViewer.models.length
                tree.directory.roots = ids.map((id, i) => {
                    const ready = i < complete
                    const existing = previous.find(row => row.id === id)
                    if (existing?.ready === ready) return existing
                    if (!existing || kept.includes(id)) {
                        const initial = ready && !tree.classes ? ifcViewer.firstLevel(id) : [id]
                        for (const key of initial) if (!kept.includes(key)) kept.push(key)
                    }
                    return {id, ready}
                })
                tree.expandedIds = kept
                tree.revision++
                tree.visibilityRevision++
                tree.reveal()
            }
        }
    }
}
