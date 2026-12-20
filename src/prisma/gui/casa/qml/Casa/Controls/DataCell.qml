import QtQuick
import Casa.Theme

// One Text per visible cell. Pointer handling and text selection live in DataTable.
Rectangle {
    id: cell
    // Pooled cells still observe table properties. Defer full text until the
    // view has assigned them a new row and column.
    property bool pooled: false
    TableView.onPooled: pooled = true
    TableView.onReused: pooled = false
    required property int row
    required property int column
    required property var display
    required property int decor
    required property var table
    readonly property var metadata: table.columnMeta[column] || ({key:"", title:"", numeric:false, elide:"right"})
    readonly property bool selected: table.selectedRows[row] === true
    readonly property int depth: (decor >> 1) & 127
    readonly property int kind: (decor >> 8) & 3
    readonly property bool expanded: (decor & 1024) !== 0
    readonly property real lead: table.leadOf(column, depth)
    // a row that comes grows from nought, its content in its place, uncovered from the top; the rows below the ones
    // that go are drawn where they were and come up (DataTable, rows that come and go)
    readonly property bool growing: row >= table.growFirst && row <= table.growLast
    readonly property real restHeight: growing ? table.growTargets[table.growKeys[row - table.growFirst]] ?? table.rowHeight : height
    clip: growing || table.wholeText
    readonly property real rowShift: table.closeFrom >= 0 && row >= table.closeFrom ? table.closeShift : 0
    transform: Translate { y: cell.rowShift }
    // The expander: what is drawn and what is clicked come from one geometry (Daniel 27/11/2026: the areas «nei posti
    // giusti»). Its sensitive area is the arrow's box with the same margin on each side, as tall as the row; DataTable's
    // pointer asks onExpander() for the click and the hand, and a host that draws beside the arrow stops at expanderLeft.
    readonly property bool folding: hasExpander && !expanded && row === table.closeFrom - 1 && table.closingBranch
    // A visible position can alternate between branch and leaf on every press.
    readonly property bool reuseBranch: column === 0 && !table.rowMotion && table.treeLines
    readonly property bool hasExpander: column === 0 && (kind === 1 || kind === 2)
    readonly property real expanderMargin: 3
    readonly property real expanderLeft: expander.x - expanderMargin
    readonly property real expanderRight: expander.x + expander.width + expanderMargin
    readonly property real expanderMiddle: expander.y + expander.height / 2
    function onExpander(x) { return hasExpander && x >= expanderLeft && x < expanderRight }
    // the tree of a row's leaves (DataTable.treeLines): asked again when rows come or go (treeRevision), as a row that comes or
    // goes changes which leaf is the last; the row below from its cell, only for a leaf or an open row
    // A number, compared by value: every layout of the view (a scroll that loads a row) asks again, and a new object
    // at each answer redrew every contour of the view even when nothing had changed (Daniel 18/12/2026, fluidity).
    // Bit 0 leaf, bit 1 opens, bit 2 last, bit 3 the row below not known yet.
    readonly property int treeShape: {
        const leaf = !pooled && column === 0 && table.treeLines && kind === 0 && depth > 0
        const opens = !pooled && column === 0 && table.treeLines && hasExpander && expanded
        if (!leaf && !opens) return 0
        // Only a live contour needs to ask again about the next row.
        table.treeRevision
        const below = table.rowDecorOf(row + 1)
        if (below === null) return (leaf ? 1 : 0) | (opens && kind === 1 ? 2 : 0) | 8
        const belowDepth = below < 0 ? -1 : (below >> 1) & 127
        return (leaf ? 1 : 0) | (opens && below >= 0 && ((below >> 8) & 3) === 0 && belowDepth === depth + 1 ? 2 : 0)
             | (leaf && belowDepth < depth ? 4 : 0)
    }
    readonly property var tree: ({leaf: (treeShape & 1) !== 0, opens: (treeShape & 2) !== 0,
                                  last: treeShape & 8 ? null : (treeShape & 4) !== 0})
    // the stem's axis: the open arrow's point, the middle of its box
    readonly property bool turning: !pooled && table.branchMotion.row === row
    readonly property real stemX: expander.x + expander.width / 2
    readonly property real twigY: height / 2
    property string clipboardIcon: ""
    property real trailingAccessory: 0
    readonly property real textEnd: width - trailingAccessory - table.trailingRoom(column, hasExpander)
    Loader {
        active: !cell.pooled && cell.column === table.clipboardColumn && cell.clipboardIcon !== ""
        visible: x >= cell.lead && cell.height >= height
        x: cell.textEnd + Theme.space.XS
        y: cell.expanderMiddle - height / 2
        width: ControlMetrics.clipboardSize; height: width
        sourceComponent: Icon {
            objectName: "clipboardMark"
            name: cell.clipboardIcon
            color: Theme.colors.accent
        }
    }
    readonly property var textItem: label
    readonly property string contentText: {
        if (pooled) return ""
        const compact = String(display)
        return table.wholeText && table.model ? table.model.fullText(table.model.rowKey(row), metadata.key) : compact
    }
    function renderedText() {
        return table.wholeText || table.elideText ? label.text : table.cutText(String(display), label.width, table.font, metadata.elide)
    }
    objectName: "dataCell-" + row + "-" + column
    implicitWidth: table.columnWidths[column] || 90
    implicitHeight: table.rowHeight
    color: table.dragKeys.length && !table.dragOutside && table.dropParentRow === row && table.dropChanges
           ? table.selectionColor : selected ? (table.selectionActive ? table.selectionColor : table.inactiveSelectionColor)
                    : (decor & 1) ? table.bandColor : table.fill
    Accessible.role: Accessible.Cell
    Accessible.name: metadata.title + ": " + String(display)
    Accessible.selected: selected
    Accessible.focused: table.currentRow === row && table.currentColumnIndex === column
    Accessible.description: kind === 1 || kind === 2 ? (expanded ? "expanded" : "collapsed") : ""
    // the lighter bar along an open row and its leaves, where the selection's bar stands (which covers it)
    Rectangle { objectName: "treeRail"; x: table.frameThickness; width: 3; height: parent.height; color: table.treeRail
        visible: cell.tree.leaf || cell.tree.opens || cell.folding }
    Rectangle { x: table.frameThickness; width: 3; height: parent.height; color: Theme.colors.accent; visible: cell.selected && cell.column === 0 }
    Loader {
        id: branchSlot
        // Immediate tables replace the contents of the same visible cells. Keep
        // one contour per first-column delegate, including while it is pooled.
        readonly property bool needed: cell.tree.opens || cell.tree.leaf || cell.folding
        active: needed || cell.reuseBranch
        visible: needed
        x: cell.stemX - table.treeLine / 2
        y: cell.tree.opens || cell.folding ? expander.y + ControlMetrics.branchTop(expander) : 0
        // Clip the final contour during growth, like the text. Do not bend it again on every frame.
        height: cell.restHeight - y
        sourceComponent: TreeBranch {
            id: contour
            scrollContent: table.view.contentItem
            scrollBase: table.branchBase
            // While hidden keep the common leaf ready for the next expansion.
            twig: cell.tree.leaf || !branchSlot.needed
            readonly property bool unfolding: table.growFirst >= 0
                && (cell.growing || (cell.tree.opens && cell.row === table.growFirst - 1))
            readonly property int distance: cell.row - table.branchMotion.row
            readonly property bool tracing: table.branchMotion.row >= 0 && (cell.turning ||
                (table.branchMotion.opening && distance > 0 && distance <= table.branchMotion.count && cell.tree.leaf))
            progress: tracing ? table.branchMotion.length : cell.folding ? 1 - table.closeProgress : unfolding ? table.growProgress : 1
            step: tracing ? distance : unfolding ? cell.row - table.growFirst + 1 : 0
            steps: tracing ? table.branchMotion.count + 1 : cell.folding ? table.closingRows.length + 1 : unfolding ? table.growKeys.length + 1 : 1
            // Keep the loaded contour while the neighbour is temporarily pooled. Do not fetch
            // a second copy of every row's decoration during a layout or model reset.
            last: false
            Binding {
                target: contour; property: "last"
                when: cell.tree.last !== null
                value: !!cell.tree.last
                restoreMode: Binding.RestoreNone
            }
            ink: table.treeInk
        }
    }
    readonly property bool numeric: {
        if (!table.cellNumeric || pooled || !table.model) return metadata.numeric
        table.treeRevision
        display
        return table.cellNumeric(table.model.rowKey(row), metadata.key) ?? metadata.numeric
    }
    readonly property var action: {
        if (!table.cellAction || pooled || !table.model) return null
        // Model updates can change the key or its action while the cell stays on screen.
        table.treeRevision
        display
        return table.cellAction(table.model.rowKey(row), metadata.key, selected)
    }
    // A status dot uses the arrow lane beside a command, even when the
    // command lives in the view overlay. Never intercept a click on the dot.
    property bool inlineStatus: false
    readonly property var progress: action?.progress ?? null
    // The software table caches its cells. Invalidate when the action becomes a ring or returns.
    onProgressChanged: if (table?.software) table.redraw()
    function actionAt(x, y) {
        return !progress && !inlineStatus && actionSlot.active && actionSlot.contains(Qt.point(x - actionSlot.x, y - actionSlot.y))
    }
    function triggerAction(choice) {
        table.cellActionRequested(table.model.rowKey(row), metadata.key, choice)
    }
    Loader {
        id: actionSlot
        active: !!cell.action || cell.inlineStatus
        readonly property real available: Math.max(0, cell.width - cell.lead)
        readonly property real command: ControlMetrics.rowCommandWidth(available)
        // beside the first line of a wrapped row (whole text), where the row's text begins
        readonly property real line: table.wholeText ? Math.min(cell.height, table.rowHeight) : cell.height
        x: cell.lead + (cell.inlineStatus ? command : 0)
        y: ControlMetrics.rowButtonTop(line)
        height: ControlMetrics.rowButtonHeight(line)
        width: cell.inlineStatus ? Math.min(ControlMetrics.viewArrow, available)
               : cell.action?.choices ? Math.min(available, command + ControlMetrics.viewArrow)
               : Math.min(available, ControlMetrics.rowButtonSide)
        sourceComponent: cell.inlineStatus ? statusDot : cell.progress ? progressRing
                         : cell.action?.check !== undefined ? table.rowCheck
                         : cell.action?.choices ? splitAction : plainAction
    }
    Component {
        id: progressRing
        Item {
            BusyRing {
                objectName: "rowProgress"
                anchors.centerIn: parent
                width: Math.min(parent.width, parent.height, Theme.icon.CONTROL + 2 * Theme.space.XS)
                height: width
                indeterminate: !cell.progress?.determinate
                value: cell.progress?.fraction || 0
                onStartAngleChanged: if (cell.table?.software) cell.table.redraw()
                onValueChanged: if (cell.table?.software) cell.table.redraw()
                onIndeterminateChanged: if (cell.table?.software) cell.table.redraw()
            }
        }
    }
    Component {
        id: statusDot
        Item {
            Rectangle {
                objectName: "rowStatusMark"
                width: Theme.space.XS; height: width; radius: width / 2
                visible: parent.width >= width && parent.height >= height
                anchors.centerIn: parent
                color: Theme.colors.text
            }
        }
    }
    Component {
        id: plainAction
        Button {
            objectName: "rowAction"
            flat: true
            padding: 0
            text: cell.action?.text || ""
            tip: text
            contentItem: Item {
                Icon { anchors.centerIn: parent; name: cell.action?.icon || ""; visible: name !== "" }
                Label { anchors.centerIn: parent; text: cell.action?.glyph || ""; visible: text !== "" }
            }
            enabled: cell.action?.enabled !== false
            onClicked: cell.triggerAction(-1)
        }
    }
    Component {
        id: splitAction
        SplitButton {
            objectName: "rowSplitAction"
            compact: true
            iconName: cell.action?.icon || ""
            text: cell.action?.text || ""
            tip: text
            mainEnabled: cell.action?.enabled !== false
            model: cell.action?.choices || []
            onClicked: cell.triggerAction(-1)
            onChosen: choice => cell.triggerAction(choice)
        }
    }
    Text {
        id: label
        visible: !cell.action && !cell.inlineStatus
                 && !(table.wholeText && table.editRow === cell.row && table.editColumn === cell.column)
        x: cell.lead
        y: table.wholeText ? 4 : (cell.restHeight - height)/2
        readonly property real margins: x + cell.width - cell.textEnd
        width: Math.max(0, cell.textEnd - x)
        height: table.wholeText ? parent.height-8 : implicitHeight
        font: table.font
        color: Theme.colors.text
        textFormat: Text.PlainText
        wrapMode: table.wholeText ? Text.Wrap : Text.NoWrap
        horizontalAlignment: cell.numeric ? Text.AlignRight : Text.AlignLeft
        // Keep the entire value available for native measurement even if
        // the host supplies its own shortening function for prose.
        text: table.wholeText ? table.previewText(cell.contentText, width)
             : cell.numeric ? String(cell.display) : table.elideText
            ? table.cutText(String(cell.display), width, font, cell.metadata.elide) : String(cell.display).replace(/\s+/g, " ").trim()
        readonly property real requiredWidth: !cell.pooled && cell.numeric && implicitWidth > width
            ? implicitWidth + margins : 0
        onRequiredWidthChanged: if (requiredWidth > 0) table.fitNumber(cell.metadata.key, requiredWidth)
        elide: table.wholeText || (!cell.numeric && table.elideText) || cell.metadata.elide === "none" ? Text.ElideNone
               : cell.metadata.elide === "middle" ? Text.ElideMiddle : Text.ElideRight
    }
    Loader { id: expander; x: parent.width-20; width: 14; height: 14
        y: table.wholeText ? label.y + (table.fontLineHeight-height)/2 : (cell.restHeight-height)/2
        active: cell.hasExpander || cell.reuseBranch
        visible: cell.hasExpander
        sourceComponent: Chevron {
            open: cell.expanded || cell.folding; color: table.treeInk
            progress: cell.turning ? table.branchMotion.angle : open ? 1 : 0
        }
    }
    // Plain-text spans are painted behind the unchanged Text. No user data is
    // ever interpreted as markup. Build them only while search is active.
    Repeater {
        model: table.highlight && label.text.toLocaleUpperCase().includes(table.highlight.toLocaleUpperCase())
               ? table.highlightSpans(cell.renderedText(), label.width, label.font) : []
        delegate: Rectangle {
            required property var modelData
            x: label.x+modelData.x; y: label.y+modelData.y; width: modelData.width; height: modelData.height
            color: table.highlightColor; opacity: 0.25
        }
    }
}
