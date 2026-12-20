import QtQuick
import QtQuick.Templates as T
import Casa.Theme
import Casa.Tables 1.0
import "TreeSelection.js" as TreeSelection
Surface {
    id: root
    property bool framed: true
    property bool sideSelection: false
    // Daniel 20/11/2026 (variant E of the sketches, F at hand): denser than Meridiana's tree.
    // `rowShape`: "inset" is the rows' shape of the kit's lists (ControlMetrics.rowInset, rowRadius, rowFill: a menu
    // entry's, lit under the pointer); "band" is Meridiana's band from side to side, the selection only.
    property string rowShape: "inset"
    // the text in the bar's condensed Plex
    property bool condensed: true
    // Allow long labels to use the row width at their own indentation.
    property bool wrapLabels: false
    property bool treeLines: true
    // how far each level goes in (Meridiana: 20)
    property real indentStep: ControlMetrics.chevronBox
    // A compact host may ask for less than the radius plus the half-chevron.
    // Leave the incoming arc and the next disclosure indicator separate.
    readonly property real levelStep: treeLines ? Math.max(indentStep, ControlMetrics.chevronBox) : indentStep
    // the air above and below the text of a row: the density chosen in the appearance settings (design.Rows)
    property real rowAir: Theme.rowAir
    // a single root (a total over everything) shown as a first row at the level of its children, without an arrow,
    // its children always shown
    property bool rootAsRow: false
    // a node's `amountRole` shown in a column at the right, in tabular figures, instead of inside its text
    property bool amountsRight: false
    property string amountRole: "amount"
    // A changed total need not replace the flattened model and all its delegates.
    property var amountsById: null
    readonly property bool inset: rowShape === "inset"
    property real rowHeight: Math.ceil(Theme.measureText("Ag", "body", condensed).height) + rowAir
    property var model: []
    property var expandedIds: []
    property var selectedId: undefined
    property var cursorId: undefined
    readonly property int currentIndex: flattened.findIndex(row => row.node.id === cursorId)
    readonly property int count: flattened.length
    readonly property bool leadRow: rootAsRow && model.length === 1 && !!model[0].children && model[0].children.length > 0
    readonly property var flattened: leadRow ? [{node: model[0], depth: 0, lead: true}].concat(flatten(model[0].children, 0))
                                             : flatten(model, 0)
    // More rows of one group with Ctrl and Shift (R439): off by default. A node's `group` says what goes together.
    property bool multiSelect: false
    property var selectedIds: []
    property string selectionAnchor: ""
    // The host owns the node names and decides which table rows a node accepts.
    // Optional eye. A host returns {state: 0 hidden, 1 mixed, 2 shown, tip} or null.
    property var visibilityFor: null
    signal visibilityRequested(var node, bool exclusive)
    signal rangePicked(var ids)
    property var canRename: null
    // Same return value as DataTable.commitEdit: empty on success, otherwise a visible reason.
    property var commitRename: null
    signal renameFinished(var node, bool saved)
    property bool savingName: false
    property var canDrop: null
    property var editingId: undefined
    signal renameRequested(var node, string text)
    signal rowsDropped(var keys, var node)
    function beginRename(id) {
        const row = flattened.find(entry => entry.node.id === id)
        if (!row || !canRename || !canRename(row.node)) return false
        if (editingId !== undefined) return false
        finishMotion()
        cursorId = id
        view.positionViewAtIndex(currentIndex, ListView.Contain)
        view.forceLayout()
        editingId = id
        return true
    }
    function finishRename(editor, save, onward, restoreFocus) {
        if (savingName || editingId === undefined) return
        const node = editor.node, value = editor.text.trim()
        const next = onward && flattened.slice(currentIndex + 1).find(row => canRename(row.node))
        const changed = save && (node.draft ? !!value : value !== node.text && (!!value || !!commitRename))
        savingName = true
        try {
            if (changed && commitRename) {
                const reason = String(commitRename(node, value) || "")
                if (reason) {
                    editor.reason = reason
                    editor.restoreFocus.ask()
                    return
                }
            }
            editingId = undefined
            if (restoreFocus) forceActiveFocus()
            if (changed) renameRequested(node, value)
            renameFinished(node, !!changed)
        } finally {
            savingName = false
        }
        if (onward) {
            advanceRename.targetId = next?.node.id
            advanceRename.ask()
        }
    }
    // The host may have rebuilt the branch. Never address a new row by its old index.
    property Later advanceRename: Later {
        property var targetId
        onTriggered: {
            const id = targetId
            targetId = undefined
            if (!root.activeFocus || root.editingId !== undefined) return
            if (id === undefined || !root.beginRename(id))
                root.nextItemInFocusChain(true).forceActiveFocus(Qt.TabFocusReason)
        }
    }
    signal activated(var node)
    function pick(id, ctrl, shift) {
        const done = TreeSelection.click(flattened.map(r => ({id: r.node.id, group: r.node.group || "", selectable: r.node.selectable})),
                                         selectedIds, selectionAnchor, id, ctrl, shift)
        selectedIds = done.selected; selectionAnchor = done.anchor
    }
    implicitWidth: Theme.size.READING / 2
    implicitHeight: root.rowHeight * Math.min(6, count)+2
    activeFocusOnTab: true
    Accessible.role: Accessible.Tree
    // A row that is the same as before keeps its object: opening a branch then leaves the bindings of the rows already
    // shown alone, instead of asking every visible row again (Daniel 18/12/2026, fluidity). One object, mutated and
    // emptied in place, never assigned again: a new value would ask for the rows again in the middle of a change of
    // model, with leadRow not yet told (the TypeError of line 43 on a SAL).
    readonly property var keptRows: ({})
    function keptRow(node, depth, last, axes) {
        // a tree made with its model asks for its rows before keptRows has its first value
        const old = keptRows ? keptRows[node.id] : undefined
        if (old && old.node === node && old.depth === depth && old.last === last && old.axes.length === axes.length
                && old.axes.every((axis, i) => axis === axes[i]))
            return old
        const row = {node: node, depth: depth, last: last, axes: axes}
        if (keptRows) keptRows[node.id] = row
        return row
    }
    function flatten(nodes, depth, stems = []) {
        let rows = []
        for (let i = 0; i < nodes.length; ++i) {
            const node = nodes[i], last = i === nodes.length - 1
            const open = node.children && node.children.length && expandedIds.indexOf(node.id) >= 0
            // Carry through only the ancestor stems that still have a sibling below this subtree.
            const axes = treeLines ? stems.slice() : []
            if (treeLines && depth) axes.push(depth - 1)
            if (treeLines && open) axes.push(depth)
            rows.push(keptRow(node, depth, last, axes))
            if (open) rows = rows.concat(flatten(node.children, depth + 1,
                    treeLines && depth && !last ? stems.concat(depth - 1) : stems))
        }
        return rows
    }
    function toggle(index) {
        if (index < 0 || index >= count) return
        const node = flattened[index].node
        if (flattened[index].lead || !node.children || !node.children.length) return
        finishMotion()
        const before = flattened
        const next = expandedIds.slice()
        const at = next.indexOf(node.id)
        if (at < 0) next.push(node.id); else next.splice(at, 1)
        // Keep the outgoing slots until we know whether the fold animates.
        // Otherwise removing and immediately reinserting them drops their
        // delegates between the model change and the first closing frame.
        if (at >= 0 && rowMotionOn) departing = before
        expandedIds = next
        if (currentIndex < 0) cursorId = node.id
        unfoldBranch(index, before)
        if (liftFrom < 0 && departing.length) departing = []
        if (turnMotionOn && count !== before.length)
            branchClock.start(index, String(node.id), at < 0, Math.min(Math.abs(count - before.length), Math.ceil(view.height / rowHeight)),
                              !rowMotionOn)
    }
    // Daniel 10/12/2026, proposal 4 of 09/12/2026: the children of a branch opened grow from nought under it, the rows
    // below coming down with them; closing, the rows below come up over the gap. Theme.motion.FAST with EASE. The
    // rows are the new ones at once; a press or a key end the motion (finishMotion). Immediate with less motion and
    // for more rows than the view shows. `rowMotion: false` leaves it out.
    TreeBranch.Motion { id: branchClock }
    // where the rows' content stands in the scene, asked once for all the contours of the tree (TreeBranch.scrollBase)
    readonly property point branchBase: ControlMetrics.scrollBase(view.contentItem)
    property bool rowMotion: true
    readonly property bool rowMotionOn: rowMotion && !Theme.reducedMotion
    onRowMotionOnChanged: if (!rowMotionOn) finishMotion()
    // The arrow and the branch move as in DataTable (`turnMotion`), also with the rows immediate.
    property bool turnMotion: true
    readonly property bool turnMotionOn: turnMotion && !Theme.reducedMotion
    onTurnMotionOnChanged: if (!turnMotionOn) branchClock.finish()
    onModelChanged: { for (const id in keptRows) delete keptRows[id]; branchClock.finish(); finishMotion() }
    onExpandedIdsChanged: finishMotion()
    property real unfold: 1
    property int arriveFirst: -1
    property int arriveLast: -1
    property int liftFrom: -1
    // Keep only the presentation of the outgoing rows until their clips close.
    // Selection and keyboard navigation already use the new flattened model.
    property var departing: []
    readonly property var painted: departing.length ? departing : flattened
    readonly property int firstMoving: liftFrom >= 0 ? liftFrom : arriveFirst
    readonly property int movingCount: liftFrom >= 0 ? departing.length - count : arriveLast - arriveFirst + 1
    readonly property real extent: liftFrom >= 0 ? 1 - unfold : unfold
    function unfoldBranch(index, before) {
        const change = count - before.length
        const shown = Math.max(1, Math.ceil(view.height / rowHeight))
        if (!rowMotionOn || !root.visible || !change || change > shown) return
        if (change > 0) { arriveFirst = index + 1; arriveLast = index + change }
        else {
            // Keep the hinge, at most one screen of children, and the new siblings.
            departing = -change <= shown ? before : before.slice(0, index + 1 + shown).concat(flattened.slice(index + 1))
            liftFrom = index + 1
        }
        unfolding.restart()
    }
    function finishMotion() {
        if (!unfolding || (arriveFirst < 0 && liftFrom < 0)) return
        unfolding.stop()
        unfold = 1; arriveFirst = -1; arriveLast = -1; liftFrom = -1; departing = []
        // the rows in their places now, not at the next frame: the press that ended the motion is released on them
        view.forceLayout()
    }
    NumberAnimation { id: unfolding; objectName: "unfoldingMotion"; target: root; property: "unfold"; from: 0; to: 1
        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE; onFinished: root.finishMotion() }
    // A click on the arrow, or a double click on the row, opens or closes a turn later: opening rebuilds the rows, and
    // the area that took the click would be destroyed while it is still handling it (the process fell on Linux,
    // 27/11/2026). The turn later is the tree's own (Later), which stays; the branch is remembered by its node, not by
    // its row.
    property var toggleAsked: undefined
    property Later toggleLater: Later {
        onTriggered: {
            const at = root.flattened.findIndex(row => row.node.id === root.toggleAsked)
            root.toggleAsked = undefined
            root.toggle(at)
        }
    }
    function toggleSoon(index) {
        if (index < 0 || index >= count) return
        toggleAsked = flattened[index].node.id
        toggleLater.ask()
    }
    function pointAtRow(index) {
        finishMotion()
        if (index >= 0 && index < count) cursorId = flattened[index].node.id
    }
    function select(index) {
        finishMotion()
        if (index >= 0 && index < count) {
            const node = flattened[index].node
            cursorId = node.id
            if (multiSelect) pick(node.id, false, false)
            else selectedId = node.id
            activated(node)
        }
    }
    Keys.onDownPressed: select(Math.min(count-1, currentIndex+1))
    Keys.onUpPressed: select(Math.max(0, currentIndex-1))
    Keys.onRightPressed: {
        if (currentIndex < 0) return
        const row = flattened[currentIndex]
        if (expandedIds.indexOf(row.node.id) < 0) toggle(currentIndex)
        else if (row.node.children && row.node.children.length) select(currentIndex+1)
    }
    Keys.onLeftPressed: {
        if (currentIndex < 0) return
        if (expandedIds.indexOf(flattened[currentIndex].node.id) >= 0) toggle(currentIndex)
        else {
            const depth = flattened[currentIndex].depth
            for (let i=currentIndex-1; i>=0; i--) if (flattened[i].depth < depth) { pointAtRow(i); break }
        }
    }
    Keys.onPressed: event => {
        finishMotion()
        if (event.key === Qt.Key_F2) event.accepted = beginRename(cursorId)
        else if (event.key === Qt.Key_Home) { select(0); event.accepted = true }
        else if (event.key === Qt.Key_End) { select(count-1); event.accepted = true }
    }
    Keys.onReturnPressed: select(currentIndex)
    surfaceKind: "control"
    fill: framed ? Theme.colors.card : "transparent"
    borderWidth: framed ? Theme.line.HAIR : 0
    rounded: framed
    ListView { id: view; objectName: "surfaceScroll"; anchors.fill: parent; anchors.margins: root.frameThickness
        onMovementStarted: { branchClock.finish(); root.finishMotion() }
        anchors.rightMargin: root.innerLane ? root.frameThickness + Theme.size.SCROLLBAR : 0
        clip: true; currentIndex: root.currentIndex
        reuseItems: true
        // An explicitly immediate fixed-height tree needs only the visible rows.
        Binding on cacheBuffer { when: !root.rowMotion && !root.wrapLabels; value: 0 }
        // Keep one model for the view's lifetime. Switching model types while
        // Qt reuses delegates can invalidate a row during a theme change.
        // During a fold painted includes the outgoing children until they close.
        model: slotsModel
        ListModel {
            id: slotsModel
            property var previous: []
            property var entries: root.painted
            onEntriesChanged: {
                const delta = entries.length - count
                if (delta) {
                    let at = 0
                    while (at < Math.min(previous.length, entries.length)
                           && previous[at].node.id === entries[at].node.id) ++at
                    if (delta > 0) insert(at, Array(delta).fill({slot: true}))
                    else remove(at, -delta)
                }
                previous = entries
            }
        }
        onCurrentIndexChanged: if (currentIndex >= 0) positionViewAtIndex(currentIndex, ListView.Contain)
        // The row is the control template itself: it draws its own ground and line (below), and the kit's MenuItem
        // built its menu entry (mark, text, keys) for every row only to throw it away, the most part of the time of a
        // branch opened for the first time (Daniel 18/12/2026, fluidity). Hover and the body font as MenuItem's.
        delegate: T.MenuItem { id: treeRow; required property int index
            hoverEnabled: true
            font.family: Theme.fontFamily
            font.pixelSize: Theme.text.body.size
            // Keep the visual slots on reorder. A retiring slot can briefly outlive its row.
            readonly property var modelData: root.painted[index] ?? ({node: {text: ""}, depth: 0})
            readonly property bool opens: !modelData.lead && !!modelData.node.children && modelData.node.children.length > 0
            readonly property var amount: !root.amountsRight ? undefined
                : root.amountsById?.[modelData.node.id] ?? modelData.node[root.amountRole]
            // the edges' rule (ControlMetrics): the ground on the body's lines, the figures rowPad before its end
            width: ListView.view.width
            readonly property real restHeight: root.wrapLabels && titleLabel.lineCount > 1
                    ? Math.max(root.rowHeight, Math.ceil(titleLabel.contentHeight) + root.rowAir)
                    : root.rowHeight
            readonly property int branchStep: index - root.firstMoving + 1
            readonly property bool moving: root.firstMoving >= 0 && branchStep > 0 && branchStep <= root.movingCount
            readonly property bool hinge: root.firstMoving >= 0 && branchStep === 0
            implicitHeight: restHeight
            height: moving ? ControlMetrics.movingEdge(restHeight, root.extent) : restHeight
            clip: moving
            leftPadding: modelData.depth * root.levelStep + (root.inset ? ControlMetrics.rowGround(root.frameThickness > 0) : 0)
            rightPadding: (root.inset ? ControlMetrics.rowGround(root.frameThickness > 0) + ControlMetrics.rowPad : Theme.space.XXS)
                          + (root.visibilityFor ? Theme.size.CHIP + Theme.space.XS : 0)
            // a row that grows keeps its content where it rests, uncovered from the top (the foot's padding below
            // nought, so the content keeps the whole row's height inside the clip)
            topPadding: 0; bottomPadding: moving ? height - restHeight : 0
            highlighted: root.multiSelect ? root.selectedIds.indexOf(modelData.node.id) >= 0
                                         : root.selectedId === modelData.node.id
            text: modelData.node.text
            Accessible.role: Accessible.TreeItem; Accessible.name: text
            Accessible.selected: highlighted
            Accessible.focused: root.activeFocus && root.currentIndex === index
            background: Rectangle {
                x: root.inset ? ControlMetrics.rowGround(root.frameThickness > 0) : 0; width: parent.width - 2 * x
                radius: root.inset ? ControlMetrics.rowRadius : 0
                color: ControlMetrics.rowFill(parent.highlighted || targetArea.containsDrag, root.inset && parent.hovered, root.enabled)
                border.width: Theme.focusRing(root) && root.currentIndex === index && !parent.highlighted ? Theme.line.FOCUS : 0
                border.color: Theme.colors.focus
                Rectangle {
                    visible: root.sideSelection && parent.parent.highlighted
                    width: Theme.space.XXS; height: parent.height - 2 * Theme.space.XXS
                    y: Theme.space.XXS; radius: width / 2; color: Theme.colors.select_fg
                }
            }
            Repeater {
                // Keep the graphical slots when a recycled row has a fresh array of axes.
                model: treeRow.modelData.axes?.length ?? 0
                delegate: TreeBranch {
                    required property int index
                    readonly property int axisDepth: treeRow.modelData.axes?.[index] ?? -1
                    scrollContent: view.contentItem
                    scrollBase: root.branchBase
                    readonly property bool tracing: (treeRow.moving || treeRow.hinge)
                        && axisDepth >= (root.painted[root.firstMoving - 1]?.depth ?? 0)
                    readonly property int distance: treeRow.index - branchClock.row
                    readonly property bool drawing: branchClock.row >= 0 && distance >= 0 && (branchClock.opening || root.liftFrom >= 0) && distance <= branchClock.count
                        && axisDepth >= (root.painted[branchClock.row]?.depth ?? 0)
                    progress: drawing ? branchClock.length : tracing ? root.extent : 1
                    step: drawing ? distance : tracing ? treeRow.branchStep : 0
                    steps: drawing ? branchClock.count + 1 : tracing ? root.movingCount + 1 : 1
                    twig: axisDepth === treeRow.modelData.depth - 1
                    last: treeRow.modelData.last
                    x: treeRow.contentItem.x + (axisDepth - treeRow.modelData.depth) * root.levelStep
                       + arrowBox.width / 2 - ControlMetrics.branchLine / 2
                    y: axisDepth === treeRow.modelData.depth
                       ? arrowBox.y + treeRow.contentItem.y + ControlMetrics.branchTop(arrowBox) : 0
                    height: Math.max(0, treeRow.restHeight - y)
                    ink: ControlMetrics.treeInk
                }
            }
            contentItem: Row { id: line; spacing: Theme.space.XXS
                Item { id: arrowBox; width: ControlMetrics.chevronBox; height: Math.min(parent.height, root.rowHeight)
                    opacity: line.parent.opens ? 1 : 0; anchors.top: parent.top
                    Chevron {
                        anchors.fill: parent; color: ControlMetrics.treeInk
                        open: treeRow.hinge || root.expandedIds.indexOf(modelData.node.id) >= 0
                        progress: branchClock.row === treeRow.index ? branchClock.angle : open ? 1 : 0
                    }
                    MouseArea {
                        anchors.fill: parent; enabled: line.parent.opens
                        onClicked: {
                            root.forceActiveFocus(Qt.MouseFocusReason)
                            root.pointAtRow(index)
                            root.toggleSoon(index)
                        }
                    }
                    // the hand where a click opens or closes (Daniel 27/11/2026, as the tables' arrow); the row's
                    // MouseArea below lies over it and gives the window its shape, so it follows this one
                    HoverHandler { id: opener; enabled: line.parent.opens; cursorShape: Qt.PointingHandCursor } }
                Label { id: titleLabel; text: modelData.node.text; enabled: root.enabled
                    anchors.verticalCenter: parent.verticalCenter
                    condensed: root.condensed
                    width: Math.max(0, line.width - arrowBox.width - Theme.space.XXS - (figures.visible ? figures.implicitWidth + Theme.space.M : 0))
                    wrapMode: root.wrapLabels ? Text.Wrap : Text.NoWrap
                    elide: root.wrapLabels ? Text.ElideNone : Text.ElideRight }
                Loader {
                    active: titleLabel.truncated && treeRow.hovered && root.editingId === undefined
                    sourceComponent: Item {
                        ToolTip { parent: treeRow; text: treeRow.text; visible: treeRow.hovered && !treeRow.pressed }
                    }
                }
                Label { id: figures; visible: line.parent.amount !== undefined && line.parent.amount !== ""
                    text: visible ? line.parent.amount : ""; enabled: root.enabled; anchors.verticalCenter: parent.verticalCenter
                    condensed: root.condensed; font.features: {"tnum": 1}
                    width: visible ? implicitWidth : 0; horizontalAlignment: Text.AlignRight }
            }
            Loader {
                id: eyeSlot
                z: 3
                active: !!root.visibilityFor
                readonly property var info: active ? root.visibilityFor(treeRow.modelData.node) : null
                visible: !!info
                width: Theme.size.CHIP; height: Math.min(width, treeRow.restHeight)
                x: treeRow.width - width - Theme.space.XXS
                y: (treeRow.restHeight - height) / 2
                sourceComponent: Button {
                    objectName: "treeVisibility"
                    flat: true; compact: true
                    iconName: "eye"
                    tip: eyeSlot.info?.tip || ""
                    Accessible.name: treeRow.text + " " + tip
                    readonly property int shown: eyeSlot.info?.state ?? 2
                    onClicked: root.visibilityRequested(treeRow.modelData.node, false)
                    Rectangle {
                        anchors.centerIn: parent
                        width: Theme.icon.CONTROL; height: Theme.line.FOCUS
                        rotation: parent.shown === 0 ? -45 : 0
                        visible: parent.shown !== 2
                        color: Theme.colors.text
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: mouse => root.visibilityRequested(treeRow.modelData.node, !!(mouse.modifiers & Qt.ControlModifier))
                    }
                }
            }
            DropArea {
                id: targetArea
                anchors.fill: parent
                keys: ["casa-table-rows"]
                enabled: !!root.canDrop
                onEntered: drag => { drag.accepted = !!drag.source && root.canDrop(drag.source.dragKeys, modelData.node) }
                onDropped: drop => {
                    drop.accepted = !!drop.source && root.canDrop(drop.source.dragKeys, modelData.node)
                    if (drop.accepted) root.rowsDropped(drop.source.dragKeys.slice(), modelData.node)
                }
            }
            Loader {
                active: root.editingId !== undefined && root.editingId === modelData.node.id
                // Only the label is covered. Its left edge and baseline stay on the original text.
                x: line.x + titleLabel.x - Theme.space.XXS
                width: titleLabel.width + Theme.space.XXS
                height: treeRow.height
                z: 2
                sourceComponent: CellText {
                    id: nameEditor
                    property var node
                    viewport: parent
                    frameLayer: parent
                    x: 0; y: 0; width: parent.width; height: parent.height
                    editing: true
                    font: titleLabel.font
                    lead: Theme.space.XXS
                    textTop: Math.max(0, line.y + titleLabel.y)
                    field.objectName: "treeNameEditor"
                    field.renderType: titleLabel.renderType
                    field.wrapMode: TextEdit.NoWrap
                    contentWidth: Math.max(width, field.contentWidth + lead + field.rightPadding)
                    function followCursor() {
                        const cursor = field.cursorRectangle
                        contentX = Math.max(0, Math.min(cursor.x - lead,
                            Math.max(contentX, cursor.x + field.rightPadding - width)))
                    }
                    Connections { target: nameEditor.field; function onCursorRectangleChanged() { nameEditor.followCursor() } }
                    property Later restoreFocus: Later {
                        onTriggered: {
                            if (nameEditor.visible && root.editingId === nameEditor.node.id)
                                nameEditor.field.forceActiveFocus()
                        }
                    }
                    Component.onCompleted: {
                        node = treeRow.modelData.node
                        text = node.draft ? "" : node.text
                        open(0)
                        field.selectAll()
                        contentX = 0
                    }
                    onCommitted: onward => root.finishRename(this, true, onward, true)
                    onDismissed: root.finishRename(this, false, false, true)
                    onFocusLeft: {
                        if (reason) restoreFocus.ask()
                        else root.finishRename(this, true, false, false)
                    }
                    CellTextGuard {
                        window: root.Window.window
                        editorItem: nameEditor
                        enabled: nameEditor.visible
                        onOutside: root.finishRename(nameEditor, true, false, false)
                        onDeactivated: root.finishRename(nameEditor, true, false, false)
                    }
                }
            }
            onPressed: root.pointAtRow(index)
            // Moving focus away from a pressed MenuItem cancels its click on Qt 6.12.
            onClicked: { root.forceActiveFocus(Qt.MouseFocusReason); root.select(index) }
            onDoubleClicked: root.toggleSoon(index)
            MouseArea { anchors.fill: parent; enabled: root.multiSelect; acceptedButtons: Qt.LeftButton
                cursorShape: opener.hovered ? Qt.PointingHandCursor : Qt.ArrowCursor
                onPressed: mouse => {
                    mouse.accepted = !!(mouse.modifiers & (Qt.ControlModifier | Qt.ShiftModifier))
                    if (mouse.accepted) {
                        root.forceActiveFocus(Qt.MouseFocusReason); root.pointAtRow(index)
                        root.pick(modelData.node.id, !!(mouse.modifiers & Qt.ControlModifier), !!(mouse.modifiers & Qt.ShiftModifier))
                        root.rangePicked(root.selectedIds)
                    }
                } }
        }
        // without a frame the bar scrolls in the card's margin beside the rows (the edges' rule, ControlMetrics)
        T.ScrollBar.vertical: ScrollBar { fades: false; parent: root; flickable: view; inMargin: !root.innerLane
            x: root.innerLane ? root.width-width-root.frameThickness : root.width
            y: root.frameThickness; height: root.height-2*y }
    }
    EdgeFades { flickable: view; spansSurface: !root.framed }
}
