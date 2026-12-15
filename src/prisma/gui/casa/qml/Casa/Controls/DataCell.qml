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
    readonly property real restHeight: growing ? table.rowHeight : height
    clip: growing
    transform: Translate { y: table.closeFrom >= 0 && cell.row >= table.closeFrom ? table.closeShift : 0 }
    // The expander: what is drawn and what is clicked come from one geometry (Daniel 27/11/2026: the areas «nei posti
    // giusti»). Its sensitive area is the arrow's box with the same margin on each side, as tall as the row; DataTable's
    // pointer asks onExpander() for the click and the hand, and a host that draws beside the arrow stops at expanderLeft.
    readonly property bool hasExpander: column === 0 && (kind === 1 || kind === 2)
    readonly property real expanderMargin: 3
    readonly property real expanderLeft: expander.x - expanderMargin
    readonly property real expanderRight: expander.x + expander.width + expanderMargin
    readonly property real expanderMiddle: expander.y + expander.height / 2
    function onExpander(x) { return hasExpander && x >= expanderLeft && x < expanderRight }
    // the tree of a row's leaves (DataTable.treeLines): asked again when rows come or go (treeRevision), as a row that comes or
    // goes changes which leaf is the last; the row below from its cell, only for a leaf or an open row
    readonly property var tree: {
        table.treeRevision
        const leaf = !pooled && column === 0 && table.treeLines && kind === 0 && depth > 0
        const opens = !pooled && column === 0 && table.treeLines && hasExpander && expanded
        if (!leaf && !opens) return ({leaf: false, opens: false, last: false})
        const below = table.rowDecorOf(row + 1)
        if (below === null) return ({leaf: leaf, last: null, opens: opens && kind === 1})
        const belowDepth = below < 0 ? -1 : (below >> 1) & 127
        return ({leaf: leaf, last: leaf && belowDepth < depth,
                 opens: opens && below >= 0 && ((below >> 8) & 3) === 0 && belowDepth === depth + 1})
    }
    // the stem's axis: the open arrow's point, the middle of its box
    readonly property real stemX: expander.x + expander.width / 2
    readonly property real twigY: height / 2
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
        visible: cell.tree.leaf || cell.tree.opens }
    Rectangle { x: table.frameThickness; width: 3; height: parent.height; color: Theme.colors.accent; visible: cell.selected && cell.column === 0 }
    Loader {
        active: cell.tree.opens || cell.tree.leaf
        x: cell.stemX - table.treeLine / 2
        y: cell.tree.opens ? expander.y + (expander.height - ControlMetrics.chevronBox) / 2
                            + ControlMetrics.chevronTip + Theme.space.S : 0
        // Clip the final contour during growth, like the text. Do not bend it again on every frame.
        height: cell.restHeight - y
        sourceComponent: TreeBranch {
            id: contour
            twig: cell.tree.leaf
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
    function actionAt(x, y) {
        return !inlineStatus && actionSlot.active && actionSlot.contains(Qt.point(x - actionSlot.x, y - actionSlot.y))
    }
    function triggerAction(choice) {
        table.cellActionRequested(table.model.rowKey(row), metadata.key, choice)
    }
    Loader {
        id: actionSlot
        active: !!cell.action || cell.inlineStatus
        readonly property real available: Math.max(0, cell.width - cell.lead)
        readonly property real command: ControlMetrics.rowCommandWidth(available)
        x: cell.lead + (cell.inlineStatus ? command : 0)
        y: ControlMetrics.rowButtonTop(cell.height)
        height: ControlMetrics.rowButtonHeight(cell.height)
        width: cell.inlineStatus ? Math.min(ControlMetrics.viewArrow, available)
               : cell.action?.choices ? Math.min(available, command + ControlMetrics.viewArrow)
               : Math.min(available, ControlMetrics.rowButtonSide)
        sourceComponent: cell.inlineStatus ? statusDot : cell.action?.choices ? splitAction : plainAction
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
        x: cell.lead
        y: table.wholeText ? 4 : (cell.restHeight - height)/2
        width: Math.max(0, parent.width - x - 8 - (cell.column === 0 && (cell.kind === 1 || cell.kind === 2) ? 14 : 0))
        height: table.wholeText ? parent.height-8 : implicitHeight
        font: table.font
        color: Theme.colors.text
        textFormat: Text.PlainText
        wrapMode: table.wholeText ? Text.Wrap : Text.NoWrap
        horizontalAlignment: cell.metadata.numeric ? Text.AlignRight : Text.AlignLeft
        text: table.wholeText ? cell.contentText : table.elideText
            ? table.cutText(String(cell.display), width, font, cell.metadata.elide) : String(cell.display).replace(/\s+/g, " ").trim()
        elide: table.wholeText || table.elideText || cell.metadata.elide === "none" ? Text.ElideNone
               : cell.metadata.elide === "middle" ? Text.ElideMiddle : Text.ElideRight
    }
    Loader { id: expander; x: parent.width-20; width: 14; height: 14
        y: table.wholeText ? label.y + (table.fontLineHeight-height)/2 : (cell.restHeight-height)/2
        active: cell.hasExpander
        sourceComponent: Chevron { open: cell.expanded; color: Theme.colors.text }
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
