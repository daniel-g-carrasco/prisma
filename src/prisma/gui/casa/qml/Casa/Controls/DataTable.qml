import QtQuick
import QtQuick.Controls as QQC
import Casa.Theme
import Casa.Tables 1.0

Surface {
    id: root
    property var model: null
    property var columns: null
    property var state: null
    property bool wholeText: false
    property bool reducedMotion: Theme.reducedMotion
    property var measureText: null
    property var rowHeading: null
    readonly property string rowTipText: tip.visible ? tip.layout.html : ""
    function previewText(text, width) { return extension.preview(text, width, font, dpr) }
    property var elideText: null
    property var fitText: null
    // A host may supply representative longest strings for each numeric column.
    property var numericSamples: null
    onNumericSamplesChanged: numericLater.ask()
    // What the table does a turn later is its own (Later), and goes with it: the numeric widths, once for all that
    // changed in a turn; the saved row placed again once the rows are laid; a text asked on a row not yet made; the
    // row heights finished out of a scroll
    Later { id: numericLater; onTriggered: root.updateNumericWidths() }
    Later { id: settleLater; onTriggered: root.settleRestore() }
    Later { id: openLater; onTriggered: root.openPendingText() }
    Later { id: finishLater; onTriggered: extension.finish() }
    // Only loaded cells that need extra space report it. Batch them so the
    // projection is never resized during delegate construction or recycling.
    property var numericMinimums: ({})
    function fitNumber(key, width) {
        if (width <= (numericMinimums[key] || 0)) return
        numericMinimums[key] = Math.ceil(width)
        numericLater.ask()
    }
    function updateNumericWidths() {
        if (!columns) return
        const widths = {}
        for (const column of columns.allColumns) {
            if (!column.numeric || !numericSamples) continue
            const title = fontMetrics.advanceWidth(column.title) + 2 * Theme.space.M + Theme.icon.CONTROL + Theme.space.XS
            const value = fontMetrics.advanceWidth(numericSamples[column.key] || "") + 2 * Theme.space.M
            widths[column.key] = Math.ceil(Math.max(title, value))
        }
        columns.set_natural_widths(widths, numericMinimums)
    }
    property string highlight: ""
    property bool filterActive: false
    property string accessibilityName: Theme.tr("Data table")
    onFilterActiveChanged: if (state) state.set_filter_active(filterActive)
    property var totals: ({})
    property font font: Qt.font({family: Theme.fontFamily, pixelSize: Theme.type.BODY, features: {"tnum": 1}})
    readonly property real fontLineHeight: fontMetrics.height
    property real rowHeight: Math.max(28, Math.ceil(fontLineHeight)+8)
    property real headerHeight: Math.max(32, rowHeight)
    // the bar's lane and the air before it (the edges' rule, ControlMetrics): the last column never touches the bar
    property real scrollbarWidth: ControlMetrics.scrollLane + ControlMetrics.scrollBreath
    property real footerHeight: Object.keys(totals).length ? rowHeight : 0
    // In a section of a panel's page (M.AccordionPage; Quotario's price entry, Daniel 18/12/2026) the table is as tall
    // as its rows and the page scrolls, never the table (R601): its height is its implicitHeight, its rows do not flick
    property bool fitRows: false
    // taken a turn after the rows are laid (a binding on the view's contentHeight loops: a taller view lays more rows)
    property real fitHeight: 0
    implicitHeight: fitRows ? fitHeight : 0
    Later { id: fitLater
        onTriggered: root.fitHeight = root.headerHeight + rows.contentHeight + root.footerHeight
                                      + (horizontalBar.visible ? horizontalBar.height : 0) }
    onHeaderHeightChanged: if (fitRows) fitLater.ask()
    onFooterHeightChanged: if (fitRows) fitLater.ask()
    onFitRowsChanged: if (fitRows) fitLater.ask()
    property bool selectionActive: root.Window.window ? root.Window.window.active : activeFocus
    onActiveFocusChanged: if (activeFocus && rows) rows.forceActiveFocus()
    readonly property color accent: Theme.colors.accent
    readonly property color foreground: Theme.colors.text
    readonly property color selectionColor: Theme.mix(fill, accent, 0.24)
    readonly property color inactiveSelectionColor: Theme.mix(fill, accent, 0.13)
    readonly property color bandColor: Theme.mix(fill, foreground, 0.04)
    property color highlightColor: "#ffe170"
    readonly property var columnItems: columns ? columns.items : []
    // The columns without their widths, and the widths alone: a column dragged wider changes the widths only, and a
    // cell reads the rest from columnMeta, which stays the same object, so it is not evaluated again (Daniel
    // 20/11/2026: «il ridimensionamento delle colonne è molto lento e scattante»: every visible cell, its text and
    // its Python calls, ran again at each move of the mouse)
    property var columnMeta: []
    readonly property var columnWidths: columnItems.map(c => c.width)
    // The columns menu likewise: its items were made again at every move (one MenuItem for each of the columns)
    property var columnChoices: []
    function refreshMeta() {
        const next = columnItems.map(c => { const m = Object.assign({}, c); delete m.width; return m })
        if (JSON.stringify(next) !== JSON.stringify(columnMeta)) columnMeta = next
        const choices = columns ? columns.allColumns.map(c => ({key: c.key, title: c.title, visible: c.visible})) : []
        if (JSON.stringify(choices) !== JSON.stringify(columnChoices)) columnChoices = choices
    }
    // While a column is dragged (DataHeader) the rows are only laid out again (the elisions are kept by width) and keep
    // their heights; everything is measured again once, at the release
    property bool resizingColumn: false
    onResizingColumnChanged: if (!resizingColumn) invalidateHeights()
    onColumnItemsChanged: {
        // while a border is dragged only the widths change: the columns' names and kinds (a conversion from Python and
        // two JSON comparisons at every step) wait for the release
        if (!ControlMetrics.resizing) refreshMeta()
        if (!extension || !rows || !textTools) return
        if (resizingColumn || ControlMetrics.resizing) rows.forceLayout(); else invalidateHeights(true)
    }
    readonly property var view: rows
    readonly property var header: heading
    readonly property var extension: extension
    readonly property real dpr: Screen.devicePixelRatio
    onDprChanged: invalidateHeights()
    readonly property bool editing: editor.visible
    // A host can preview dependent values without committing the cell. Null also reports Escape.
    readonly property var draftText: editing && editor.editing ? editor.text : null
    readonly property int currentRow: state && model ? model.rowForKey(state.currentKey) : -1
    readonly property int currentColumnIndex: {
        const key = state ? state.currentColumn : ""
        const found = columnItems.findIndex(c => c.key === key)
        return Math.max(0, found)
    }
    readonly property var selectedRows: {
        const result = ({})
        if (state && model) for (const key of state.selectedKeys) {
            const row = model.rowForKey(key)
            if (row >= 0) result[row] = true
        }
        return result
    }
    property string sortKey: ""
    property string sortOrder: "none"
    // the headings lit under the pointer and the ordered one marked in a neutral tone (DataHeader): Daniel's choice of
    // 21/11/2026, on by default (no accent colour)
    property bool headerFeedback: true
    property string editKey: ""
    property bool committing: false
    property int editRow: -1
    property int editColumn: -1
    property var pendingOpen: null
    property int polishCount: 0
    property int liveDelegates: 0
    property int createdDelegates: 0
    property int destroyedDelegates: 0
    property int doubleClicks: 0
    property int restoreRow: -1
    property real restoreOffset: 0
    property bool restoring: false
    property bool sourceSettled: true
    property var naturalHeights: ({})
    property var rowHeights: ({})
    property bool changingHeights: false
    // the empty state (docs/22, row 9): shown when no row is left, with the reason and, if any, the action that
    // fills the table again (for a filtered one, «Remove the filters»)
    property string emptyTitle: ""
    property string emptyDescription: ""
    property string emptyActionText: ""
    property string emptyIcon: ""
    signal emptyTriggered()
    signal toggleRequested(string key)
    signal sortRequested(string columnKey, string order)
    signal copyRequested(var keys, var columnKeys, string mode)
    // An optional spreadsheet host resolves row identity and owns its clipboard changes.
    property var clipboardActions: null
    // The table owns rows. Text selection belongs to CellText or the explicit Copy cell command.
    readonly property string clipboardMode: "rows"
    function cellClipboard(action) {
        if (!clipboardActions || !state || action !== "paste" && !state.selectable(state.currentKey)) return false
        const column = columnItems[currentColumnIndex]?.key || ""
        return clipboardActions[action](state.currentKey, column, clipboardMode, chosenKeys)
    }
    signal activateRequested(string key, int modifiers)
    // The rows chosen (21/11/2026, Daniel on Quotario: «con tasto destro mi toglie la selezione complessiva e mi
    // seleziona solo una voce e non mi dà grandi capacità di controllo»): the right button on a row already chosen keeps
    // the group, on another row it chooses that row alone; Ctrl+A chooses every row shown (after the filters), Esc none.
    // The menu of the right button ends with the host's commands for the rows chosen: `contextCommands`, Command
    // objects of the catalogue (commands.py), each with its text for the number of rows (Command.counted, «Elimina 7
    // voci») and, while off, its reason beside it; contextRequested(keys) comes just before the menu opens.
    property var contextCommands: []
    signal contextRequested(var keys)
    readonly property var chosenKeys: state && model
        ? state.selectedKeys.slice().sort((a, b) => model.rowForKey(a) - model.rowForKey(b)) : []
    // Moving rows by dragging them (rowsMovable, the host's choice): past the system's drag distance the row's label (or
    // «7 rows») follows the pointer, a sharp line in the accent shows where they will land, near the top and the foot
    // the rows scroll, Esc or a release out of the table leave everything as it was; the release asks the host
    // (rowsMoveRequested: the keys in their order, the row they land before, "" at the end, and its group, the
    // nearest row above it less deep, "" at the top level). The host decides, and may ask first. The look of the
    // columns moved by their titles (DataHeader).
    // Optional host contracts for compact actions and the editable insertion row.
    // cellAction(key, column, selected) returns {icon or glyph, text, enabled?, choices?}, or a check (DataCell).
    // A choices array uses SplitButton's {text, enabled?} entries. -1 is the main command.
    // A mixed-value column can align individual numbers without moving adjacent text.
    property var cellNumeric: null
    property var cellAction: null
    signal cellActionRequested(string key, string column, int choice)
    // The column whose cellAction is a check ({check: 0, 1 or 2}): Space turns the current row's, as a click does.
    property string checkColumn: ""
    // A table of things to open (a library, a list of files): the double click opens the row (activateRequested, as
    // Return does) instead of the cell's text.
    property bool activateOnDoubleClick: false
    // A check of a row (cellAction returns {check: 0 off, 1 on, 2 partly, text, name?, enabled?}), shown in the cell's
    // slot for its actions: the host keeps the state and turns it on cellActionRequested, here and with Space on the
    // current row (checkColumn). The click makes the row the current one, as a click on its text would. One component
    // for the table, made only in the cells that ask for it (one in each cell slowed the software surface's drawing).
    readonly property Component rowCheck: Component {
        CheckBox {
            readonly property Item cell: parent ? parent.parent : null
            objectName: cell?.action?.name || "rowCheck"
            activeFocusOnTab: false
            focusPolicy: Qt.NoFocus
            enabled: cell?.action?.enabled !== false
            checkState: cell?.action?.check === 2 ? Qt.PartiallyChecked : cell?.action?.check ? Qt.Checked : Qt.Unchecked
            // the host's answer sets the state, the click alone does not
            nextCheckState: () => checkState
            Accessible.name: cell?.action?.text || ""
            onClicked: {
                const key = root.model.rowKey(cell.row)
                if (root.state && (root.state.currentKey !== key || root.state.selectedKeys.length !== 1))
                    root.state.choose(key, 0)
                if (root.state && root.state.currentColumn !== cell.metadata.key) root.state.set_column(cell.metadata.key)
                if (!rows.activeFocus) rows.forceActiveFocus()
                cell.triggerAction(-1)
            }
        }
    }
    property var isNewRow: null
    // On the first character the host can insert a normal row and return its stable key.
    property var materializeNewRow: null
    property string insertionKey: ""
    property string insertionColumn: ""
    Connections {
        target: editor.field
        function onTextChanged() {
            if (!editor.visible || !editor.editing || !editor.text || !root.insertionKey || !root.materializeNewRow) return
            const draft = root.insertionKey, column = root.insertionColumn, value = editor.text
            root.insertionKey = ""
            const key = root.materializeNewRow(draft, column, value)
            const row = key ? root.model.rowForKey(key) : -1
            if (row >= 0) {
                root.editKey = key
                root.editRow = row
                root.state.choose(key, 0)
            }
        }
    }
    property bool singleSelection: false
    onSingleSelectionChanged: if (state) state.set_single_selection(singleSelection)
    property bool rowsMovable: false
    // canDrop(keys, beforeKey, parentKey) decides both feedback and delivery.
    property var canDrop: null
    property int dropParentRow: -1
    readonly property string dropParentKey: dropParentRow >= 0 && model ? model.rowKey(dropParentRow) : ""
    readonly property string dropBeforeKey: model && dropRow >= 0 && dropRow < rows.rows ? model.rowKey(dropRow) : ""
    signal rowsMoveRequested(var keys, string beforeKey, string parentKey)
    property var dragKeys: []
    property int dropRow: -1
    property real dragX: 0
    property real dragY: 0
    property bool dragOutside: false
    readonly property bool dropChanges: {
        if (!dragKeys.length || dropRow < 0 || !model) return false
        const rowsOf = dragKeys.map(k => model.rowForKey(k)).sort((a, b) => a - b)
        const contiguous = rowsOf[rowsOf.length - 1] - rowsOf[0] === rowsOf.length - 1
        if (contiguous && dropRow >= rowsOf[0] && dropRow <= rowsOf[rowsOf.length - 1] + 1
                && rowParentIndex(rowsOf[0]) === dropParentRow) return false
        return !canDrop || canDrop(dragKeys, dropBeforeKey, dropParentKey)
    }
    // The indent of a cell's text, in one place (Daniel 27/11/2026: «9 + depth * 14» was written in three files): the
    // first column steps in with the row's depth, the others keep the same margin. DataCell, measureRow and an app
    // that indents another column (Quotario's number beside its class column) ask here.
    // Reserve the clipboard lane before a copy, including when measuring wrapped rows.
    property int clipboardColumn: -1
    function trailingRoom(column, opens) {
        return 8 + (opens ? 14 : 0) + (column === clipboardColumn ? ControlMetrics.clipboardSize + Theme.space.XS : 0)
    }
    function leadOf(column, depth) { return column === 0 ? 9 + depth * 14 : 8 }
    // The tree of a row's leaves (Daniel 28/11/2026 on Quotario's measure lines, «rametti corti», the sketch
    // bozzetto-gerarchia-misure-R02): under the open arrow a thin stem on the axis of its point, a short rounded twig to
    // each leaf, the last one closing the stem with its curve; at the table's edge, where the selection's bar stands,
    // a lighter bar along the open row and its leaves. Only leaves (rows with nothing to open) get twigs: a group of
    // rows that open again keeps its arrows. DataCell draws them; `treeLines: false` leaves them out.
    property bool treeLines: true
    readonly property real treeLine: ControlMetrics.branchLine
    readonly property color treeInk: ControlMetrics.treeInk
    readonly property color treeRail: Theme.mix(fill, foreground, 0.12)
    // Read the next cell when loaded. Only the bottom edge needs a look ahead:
    // a recycled delegate must already know how its stem ends when it enters.
    function rowDecorOf(row) {
        if (row < 0 || row >= rows.rows) return -1
        if (restoreRow < 0 && rows.bottomRow >= 0 && row === rows.bottomRow + 1) return projection?.rowDecor(row) ?? null
        const cell = rows.itemAtCell(Qt.point(0, row))
        // A pooled or not-yet-loaded neighbour must not change the shape of the last twig.
        return cell && !cell.pooled && cell.row === row ? cell.decor : null
    }
    // bumped when rows come or go and when the view lays them out, so that a leaf that becomes or stops being the last
    // asks again
    property int treeRevision: 0
    readonly property alias branchMotion: branchClock
    // where the rows' content stands in the scene, asked once for all the contours of the view (TreeBranch.scrollBase)
    readonly property point branchBase: ControlMetrics.scrollBase(rows.contentItem)
    TreeBranch.Motion { id: branchClock; onPhaseChanged: root.redraw() }
    property int collapsingRow: -1
    // The person's commands are the only changes of the rows that move (rowMotion): the arrow and the keys (toggleAt),
    // and the host's answer to a command that adds or takes rows, run through commanded() (Daniel 19/12/2026: the «+»
    // of the insertion row and «Remove rows», proposals 5 and 6 of 10/12/2026), as
    // `onCellActionRequested: (key, column, choice) => commanded(() => rows.add(key))`; its result is returned. The
    // menu's commands named in movingCommands (their ids) run the same way. Everything else the host changes (an
    // edit, a paste, undo, redo, Duplicate) is there at once. `commanding` is true while the host answers.
    property bool commanding: false
    property var movingCommands: []
    function commanded(action) {
        const was = commanding
        commanding = true
        try { return action() } finally { commanding = was }
    }
    // without wasOpen, the row's own state: a host's double click opens as the arrow does
    function toggleAt(key, row, wasOpen = (projection.rowDecor(row) & 1024) !== 0) {
        const before = projection.countRows()
        collapsingRow = wasOpen ? row : -1
        try { commanded(() => toggleRequested(key)) } finally { collapsingRow = -1 }
        const change = Math.abs(projection.countRows() - before)
        if (!turnMotionOn || !change) { branchClock.finish(); return }
        branchClock.start(row, key, !wasOpen, Math.min(change, Math.max(1, rows.bottomRow - row)), !rowMotionOn)
    }
    // The arrow turns, then the branch comes out of its tip as an entry opens; closing, the other way round (Daniel
    // 14 and 16/12/2026, «il tutto fast»: TreeBranch.Motion, within Theme.motion.FAST). Also in a table whose rows are
    // immediate (`rowMotion: false`): the rows are all there at the first frame, only the drawing moves. Immediate
    // with less motion; `turnMotion: false` leaves it out.
    property bool turnMotion: true
    readonly property bool turnMotionOn: turnMotion && !reducedMotion
    onTurnMotionOnChanged: if (!turnMotionOn) branchClock.finish()
    // Rows that open and close move (Daniel 10/12/2026, proposals 3, 5 and 6 of 09/12/2026): the rows of an entry
    // opened or added by a command grow from nought, those below coming down with them; those of an entry closed or
    // taken by a command close and fade where they were, those below coming up. Theme.motion.FAST with EASE. The
    // model has changed already: the first frame shows the result on its way, and a press, a key or a scroll end the
    // motion at once (finishMotion). Immediate with less motion, out of view, for more rows than the view shows, and
    // when a frame of the heights costs more than 16 ms (RowExtension). Only the person's commands move (toggleAt,
    // commanded(), `commanding`): rows the host inserts or removes by itself (an edit, a paste, undo, redo, Daniel
    // 18/12/2026) and a reset (a file opened, a filter, a sort) are there at once, with their cells. `rowMotion:
    // false` leaves it out.
    property bool rowMotion: true
    readonly property bool rowMotionOn: rowMotion && !reducedMotion
    property int growFirst: -1
    property int growLast: -1
    property var growKeys: []
    property var growOffsets: []
    property var growTargets: ({})
    // Read the same eased height that the row provider uses, including wrapped rows.
    readonly property real growProgress: growFirst < 0 ? 1
        : (rowHeights[growKeys[0]] ?? 0) / growTargets[growKeys[0]]
    readonly property bool closingBranch: closingRows.length > 0 && closingRows[0].stem !== null
    property int closeFrom: -1
    property real closeHeight: 0
    property real closeProgress: 1
    readonly property real closeShift: closeHeight * (1 - closeProgress)
    property real closingTop: 0
    property var closingRows: []
    function motionFits(first, last) {
        // never under a cell's text being written: the row made by its first character is there at once
        return rowMotionOn && commanding && root.visible && sourceSettled && restoreRow < 0 && !resizingColumn && !ControlMetrics.resizing
            && !editor.visible
            && rows.rows > 0 && first >= rows.topRow && first <= rows.bottomRow + 1
            && last - first < Math.max(1, rows.bottomRow - rows.topRow + 1)
    }
    function growRows(first, last) {
        if (!motionFits(first, last)) return
        const starts = ({}), targets = ({}), keys = [], offsets = [0]
        for (let row = first; row <= last; row++) {
            const key = model.rowKey(row)
            starts[key] = 0
            targets[key] = measureRow(row)
            offsets.push(offsets[offsets.length - 1] + targets[key])
            keys.push(key)
        }
        growOffsets = offsets; growTargets = targets; growKeys = keys; growFirst = first; growLast = last
        // the view lays the rows out once, for the insertion, already with their start heights: no layout of its own
        changingHeights = true
        extension.grow(starts, targets)
        changingHeights = false
        if (!extension.busy) { growFirst = -1; growLast = -1 }
    }
    // the rows going, as they are drawn, into closingRows: their ground and their texts close and fade over the gap
    function closeRows(first, last) {
        // On an explicit collapse only the visible leaves retract. Bulk
        // changes still bypass motion and never allocate off-screen ghosts.
        if (collapsingRow >= 0 && first === collapsingRow + 1) last = Math.min(last, rows.bottomRow)
        if (!motionFits(first, last) || first > rows.bottomRow) return
        const left = Math.max(0, rows.leftColumn), ghost = []
        let top = -1, height = 0
        for (let row = first; row <= Math.min(last, rows.bottomRow); row++) {
            const lead = rows.itemAtCell(Qt.point(left, row))
            if (!lead) return
            if (top < 0) top = lead.y
            const cells = []
            for (let column = left; column <= rows.rightColumn; column++) {
                const cell = rows.itemAtCell(Qt.point(column, row))
                if (cell && !cell.action) cells.push({x: cell.x + cell.textItem.x, y: cell.textItem.y, width: cell.textItem.width,
                                                       text: cell.textItem.text, right: !!cell.metadata.numeric,
                                                       elide: cell.textItem.elide})
            }
            const stem = lead.tree.leaf ? lead.x + lead.stemX - treeLine / 2 : null
            ghost.push({y: lead.y - top, height: lead.height, color: lead.color, cells: cells,
                        stem: stem, last: !!lead.tree.last})
            height += lead.height
        }
        closingTop = top; closingRows = ghost
        closeFrom = first; closeHeight = height
        closing.restart()
    }
    function finishClosing() {
        closing.stop()
        closeProgress = 1; closeHeight = 0; closeFrom = -1
        if (closingRows.length) closingRows = []
    }
    // every motion of the table ends here, at its last frame: a press, a key, a scroll, a new source
    function finishMotion() {
        if (!extension) return
        if (extension.busy) extension.finish()
        finishClosing()
        dropSlide.stop(); dropLag = 0
        landing.complete()
        if (copyFlash.length) copyFlash = []
    }
    NumberAnimation { id: closing; objectName: "closingMotion"; target: root; property: "closeProgress"; from: 0; to: 1
        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE; onFinished: root.finishClosing() }
    // each step drawn again by the software compositor as well, which keeps the rows in a raster (Surface)
    onCloseProgressChanged: redraw()
    function rowParent(row) {
        const index = rowParentIndex(row)
        return index >= 0 ? model.rowKey(index) : ""
    }
    function rowParentIndex(row) {
        if (!model || row < 0 || row >= rows.rows) return -1
        const depth = (projection.rowDecor(row) >> 1) & 127
        if (!depth) return -1
        let mother = row - 1
        while (mother >= 0 && ((projection.rowDecor(mother) >> 1) & 127) >= depth) mother--
        return depth > 0 ? mother : -1
    }
    function rowTop(row) {
        if (row <= 0) return 0
        const cell = rows.itemAtCell(Qt.point(Math.max(0, rows.leftColumn), Math.min(row, rows.rows - 1)))
        if (!cell) return row * rowHeight
        return row < rows.rows ? cell.y : cell.y + cell.height
    }
    function followRows(x, y) {
        // x, y in the table's coordinates
        dragX = x; dragY = y
        dragOutside = x < 0 || x > width || y < 0 || y > height
        const at = y - rows.y + rows.contentY
        const found = rows.cellAtPosition(Qt.point(rows.contentX + 1, Math.max(0, Math.min(rows.contentHeight - 1, at))), false)
        const cell = found.y >= 0 ? rows.itemAtCell(found) : null
        dropRow = cell ? found.y + (at > cell.y + cell.height / 2 ? 1 : 0) : at <= 0 ? 0 : rows.rows
        dropParentRow = rowParentIndex(cell ? found.y : Math.min(dropRow, rows.rows - 1))
        if (cell && ((cell.decor >> 8) & 3) === 2) {
            dropParentRow = found.y
            dropRow = found.y + 1
        }
        redraw()          // the label and the line drawn again by the software compositor as well
    }
    function cancelRowDrag() {
        const had = dragKeys.length > 0
        dragKeys = []; dropRow = -1; dropParentRow = -1; dragOutside = false
        dropLineTop = -1; dropSlide.stop(); dropLag = 0
        if (had) redraw()
    }
    // Daniel 10/12/2026, proposal 7: the line slides from the gap it left to the new one (the rows' top in the
    // content, so a scroll does not slide it), and at the release the label carried comes down onto the rows landed
    // and fades, Theme.motion.FAST with EASE. The rows are in their places at once; the label only says where.
    property real dropLag: 0
    property real dropLineTop: -1
    NumberAnimation { id: dropSlide; target: root; property: "dropLag"; to: 0
        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE }
    onDropLagChanged: redraw()
    onDropRowChanged: {
        const top = dropRow >= 0 && dragKeys.length ? rowTop(dropRow) : -1
        if (rowMotionOn && dropLineTop >= 0 && top >= 0) { dropLag += dropLineTop - top; dropSlide.restart() }
        else { dropSlide.stop(); dropLag = 0 }
        dropLineTop = top
    }
    property real landProgress: 1
    property real landX: 0
    property real landFrom: 0
    property real landTo: 0
    property string landText: ""
    property string landKey: ""
    NumberAnimation { id: landing; target: root; property: "landProgress"; from: 0; to: 1
        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE }
    onLandProgressChanged: redraw()
    // the row landed is placed by the host, maybe a turn later: the label goes where it is once it is there
    Later { id: landLater; onTriggered: {
        const row = root.model ? root.model.rowForKey(root.landKey) : -1
        const cell = landing.running && row >= 0 ? rows.itemAtCell(Qt.point(Math.max(0, rows.leftColumn), row)) : null
        if (cell) root.landTo = rows.y + cell.y - rows.contentY + (cell.height - rowDragLabel.height) / 2
    } }
    function finishRowDrag() {
        const lands = dragKeys.length > 0 && !dragOutside && dropChanges && rowMotionOn
        if (lands) {
            landX = rowDragLabel.x; landFrom = rowDragLabel.y; landText = rowDragText.text; landKey = dragKeys[0]
            landTo = rowDropLine.y + rowDropLine.height / 2 - rowDragLabel.height / 2
        }
        if (dragKeys.length && dragOutside) dragPoint.Drag.drop()
        else if (dropChanges) rowsMoveRequested(dragKeys.slice(), dropBeforeKey, dropParentKey)
        cancelRowDrag()
        if (lands) { landing.restart(); landLater.ask() }
    }
    // Editing in a cell (21/11/2026, Quotario's study: «DataTable.editable(row, column) e un segnale cellEdited»): the
    // host says which cells may be written (`editable(key, column)`), may refuse a value with its reason
    // (`commitEdit(key, column, text)` returns "" or the reason) and hears the value accepted (cellEdited). F2, a double
    // click or the cell's menu open the field; the other columns keep the read-only field of the whole text.
    property var editable: null
    property var commitEdit: null
    // A short value can grow sideways while typing. Wrapped text keeps the
    // cell's line breaks so the word under the pointer stays in place.
    property bool expandEdit: false
    readonly property alias cellEditor: editor
    signal cellEdited(string key, string column, string text)
    function cellEditable(row, column) {
        return !!editable && row >= 0 && column >= 0 && column < columnItems.length
            && editable(model.rowKey(row), columnItems[column].key) === true
    }
    // The host may reorder the model, resize the table or change focus synchronously during a commit.
    function commitText(onward, restoreFocus = true) {
        if (committing || !editor.visible) return
        if (!editor.editing) { hideText(); return }
        const key = editKey, column = insertionColumn, text = editor.text
        committing = true
        try {
            const reason = commitEdit && !insertionKey ? String(commitEdit(key, column, text) || "") : ""
            if (reason) { editor.reason = reason; editor.field.forceActiveFocus(); return }
            const draft = !!insertionKey
            hideText()
            if (restoreFocus) rows.forceActiveFocus()
            if (!draft) cellEdited(key, column, text)
        } finally {
            committing = false
        }
        if (!onward) return
        const row = model.rowForKey(key), at = columnItems.findIndex(c => c.key === column)
        if (row < 0 || at < 0) return
        for (let c = at + 1; c < columnItems.length; c++) {
            if (!cellEditable(row, c)) continue
            rows.positionViewAtCell(Qt.point(c, row), TableView.Contain)
            rows.forceLayout()
            openText(row, c, 0)
            break
        }
    }
    QtObject { id: revision; signal changed() }
    revisionSource: revision
    property string layoutAnchor: ""
    property real layoutOffset: 0

    function rememberRowPosition(first) {
        if (layoutAnchor || !model) return
        if (restoreRow >= 0) {
            layoutAnchor = model.rowKey(restoreRow)
            layoutOffset = restoreOffset
            return
        }
        if (first > rows.topRow || rows.topRow < 0 || !rows.rows) return
        const cell = rows.itemAtCell(Qt.point(Math.max(0, rows.leftColumn), rows.topRow))
        if (cell) {
            layoutAnchor = model.rowKey(rows.topRow)
            layoutOffset = rows.contentY - cell.y
        }
    }
    function updateRowPositions() {
        rows.clearRowHeights()
        treeRevision++
        redraw()
        if (!layoutAnchor) return
        let row = model.rowForKey(layoutAnchor)
        if (row < 0 && state) row = model.rowForKey(state.anchorKey)
        layoutAnchor = ""
        if (row < 0) { restoreRow = -1; return }
        if (row === rows.topRow && restoreRow < 0) return
        restoreRow = row
        restoreOffset = layoutOffset
        settleLater.ask()
    }
    function redraw() { revision.changed() }
    onHighlightChanged: redraw()
    onTotalsChanged: redraw()
    onRowMotionOnChanged: if (!rowMotionOn) finishMotion()
    surfaceKind: "view"
    surfaceId: "data-table"
    activeFocusOnTab: true
    Accessible.role: Accessible.Table
    Accessible.name: root.accessibilityName
    headerItem: heading
    footerItem: totalRow
    barItem: verticalBar

    TableProjection {
        id: projection; sourceModel: root.model; columns: root.columns
        viewportUpdatesOnly: true
        keepVisibleSlots: !root.rowMotion && !root.wholeText
        firstVisibleRow: Math.max(0, rows.topRow-1)
        lastVisibleRow: rows.bottomRow+1
    }
    FontMetrics { id: fontMetrics; font: root.font }
    TableText { id: textTools }
    RowExtension { id: extension
        onChanged: {
            if (root.changingHeights) { root.rowHeights = extension.heightsMap; return }
            root.changingHeights = true
            root.rowHeights = extension.heightsMap; rows.forceLayout()
            root.changingHeights = false
            root.redraw()
        }
        onFinished: { root.growFirst = -1; root.growLast = -1 } }
    function cutText(text, width, font, mode) {
        return elideText ? elideText(text, width, font, mode) : textTools.elide(text, width, font, mode)
    }
    function highlightSpans(text, width, font) { return textTools.spans(text, highlight, width, font, wholeText) }
    function columnAt(x) {
        let end = 0
        for (let i=0; i<columnItems.length; i++) { end += columnItems[i].width; if (x < end) return i }
        return -1
    }
    function updateColumns() {
        if (columns) columns.layout(width, scrollbarWidth)
        rows.forceLayout()
    }
    // while a border is dragged the columns follow at every frame and the rows keep their heights (ControlMetrics.resizing,
    // as a column dragged: resizingColumn); the heights and the wrapped texts once at the release
    onWidthChanged: { closeText(); if (!ControlMetrics.resizing) { extension.invalidate(); naturalHeights = ({}) } updateColumns() }
    Connections { target: ControlMetrics; function onResizingChanged() { if (!ControlMetrics.resizing) { root.refreshMeta(); root.invalidateHeights() } } }
    // as tall as its rows (fitRows) the height follows the rows' layout: the view loads what comes into it by itself
    onHeightChanged: if (!fitRows) rows.forceLayout()
    onRowHeightChanged: if (rows) rows.forceLayout()
    onColumnsChanged: { numericMinimums = ({}); updateColumns(); numericLater.ask() }
    onModelChanged: {
        restoreRow = -1; pendingOpen = null
        finishMotion()
        sortKey = ""; sortOrder = "none"
        naturalHeights = ({})
        if (extension) extension.invalidate()
        if (editor) closeText()
        if (tip) tip.visible = false
        if (state) state.bind_model(model)
    }
    onStateChanged: if (state) { state.bind_model(model); state.set_single_selection(singleSelection); state.set_filter_active(filterActive) }
    onFontChanged: { invalidateHeights(); numericLater.ask() }
    function invalidateHeights(columnsChanged = false) {
        rows.clearRowHeights()
        // Scrolling can expose a longer number. Updating the natural
        // widths must not dismiss a draft on the same row and column.
        if (!columnsChanged || !editor.editing || columnItems[editColumn]?.key !== insertionColumn) closeText()
        textTools.invalidate()
        naturalHeights = ({})
        extension.invalidate()
        rows.forceLayout()
        if (editor.visible && editor.editing) followEditor()
    }
    function invalidateRows(first, last, removing) {
        // Rows still growing told again (a host that tells all its rows again after adding some, as Quotario's book)
        // go on growing to their heights, or take them at once if their text now asks for others: dropped from the
        // motion they would stay at nought, and the view would leave them without a cell.
        let growing = growFirst >= 0 && first <= growLast && last >= growFirst
        for (let row = Math.max(first, growFirst); growing && row <= Math.min(last, growLast); row++) {
            const key = model.rowKey(row)
            delete naturalHeights[key]
            if (measureRow(row) !== growTargets[key]) { extension.finish(); growing = false }
        }
        // A renumbering can affect thousands of rows with just a few known heights.
        // During an extension also visit pending rows, whose heights are not cached yet.
        const natural = Object.keys(naturalHeights), grown = Object.keys(rowHeights)
        const sparse = !extension.busy && natural.length + grown.length < last - first + 1
        const cached = sparse ? Array.from(new Set(natural.concat(grown))) : null
        const count = sparse ? cached.length : last - first + 1
        const keys = []
        for (let i = 0; i < count; ++i) {
            const key = sparse ? cached[i] : model.rowKey(first + i)
            const row = sparse ? model.rowForKey(key) : first + i
            if (row < first || row > last || growing && row >= growFirst && row <= growLast) continue
            const oldHeight = rowHeights[key] ?? naturalHeights[key]
            if (oldHeight === undefined && !extension.busy) continue
            keys.push(key)
            delete naturalHeights[key]
            if (!removing && wholeText && row >= rows.topRow && row <= rows.bottomRow) {
                const height = measureRow(row)
                if (oldHeight !== height) rows.setRowHeight(row, height)
            }
        }
        if (!keys.length) return
        // Keep the shared text cache and the rest of the viewport, including an editor on another cell.
        changingHeights = true
        extension.discard(keys)
        changingHeights = false
    }
    onWholeTextChanged: changeWholeText()
    function measureRow(row) {
        if (!wholeText || !model || row < 0 || row >= rows.rows) return rowHeight
        const key = model.rowKey(row)
        if (naturalHeights[key] !== undefined) return naturalHeights[key]
        let height = rowHeight
        const decor = projection.rowDecor(row), depth = (decor >> 1) & 127, kind = (decor >> 8) & 3
        for (let i=0; i<columnItems.length; i++) {
            const col = columnItems[i]
            const lead = leadOf(i, depth)
            const room = Math.max(1, col.width - lead - trailingRoom(i, i === 0 && (kind === 1 || kind === 2)))
            const text = model.fullText(key, col.key)
            const measured = measureText ? measureText(previewText(text, room), room, font, dpr)
                                         : extension.measure(text, room, font, dpr)
            height = Math.max(height, measured)
        }
        naturalHeights[key] = height
        return height
    }
    function changeWholeText() {
        if (!rows || !model) return
        closeText()
        const start = Date.now(), starts = ({}), targets = ({})
        const top = Math.max(0, rows.topRow), bottom = Math.min(rows.rows-1, rows.bottomRow)
        for (let r=top; r<=bottom; r++) {
            const key = model.rowKey(r)
            starts[key] = rowHeights[key] !== undefined ? rowHeights[key] : (wholeText ? rowHeight : naturalHeights[key] || rowHeight)
            targets[key] = wholeText ? measureRow(r) : rowHeight
        }
        extension.startTransition(starts, targets, reducedMotion, Date.now()-start)
        rows.forceLayout()
    }
    // Never retain a pooled delegate. Keep the live field, cursor and selection
    // while the row is outside the viewport, then attach it by identity again.
    function followEditor(cell) {
        if (!cell) {
            if (!editor.visible) return
            if (!editor.editing) { closeText(); return }
            cell = rows.itemAtCell(Qt.point(editColumn, editRow))
            if (!cell || cell.pooled || cell.row !== editRow || cell.column !== editColumn
                    || model.rowKey(editRow) !== editKey) {
                editor.attached = false
                return
            }
        }
        editor.cellX = rows.x + cell.x - rows.contentX
        editor.cellY = rows.y + cell.y + cell.rowShift - rows.contentY
        editor.cellWidth = cell.width; editor.cellHeight = cell.height
        editor.attached = true
    }
    function hideText() {
        pendingOpen = null
        editor.visible = false; editRow = -1; editColumn = -1
    }
    function closeText() {
        if (!editor.visible || committing) return
        hideText(); rows.forceActiveFocus()
    }
    function openPendingText() {
        if (!pendingOpen) return
        const saved = pendingOpen
        pendingOpen = null
        if (model === saved.source && rows.activeFocus)
            openText(model.rowForKey(saved.key), columnItems.findIndex(c=>c.key === saved.column), saved.position)
    }
    function openText(row, column, position, clickY) {
        if (!model || !state || row < 0 || column < 0 || column >= columnItems.length) return
        let cell = rows.itemAtCell(Qt.point(column, row))
        if (!cell) {
            rows.positionViewAtCell(Qt.point(column,row), TableView.Contain)
            rows.forceLayout()
            cell = rows.itemAtCell(Qt.point(column,row))
            if (!cell) {
                pendingOpen = ({source:model, key:model.rowKey(row), column:columnItems[column].key, position:position})
                openLater.ask()
                return
            }
        }
        insertionKey = ""
        editKey = model.rowKey(row); editRow = row; editColumn = column
        followEditor(cell)
        editor.textTop = wholeText ? 4 : Math.max(0, (rowHeight - fontMetrics.height) / 2)
        editor.alignRight = !!columnItems[column].numeric
        editor.lead = cell.lead
        editor.text = model.fullText(editKey, columnItems[column].key)
        editor.litSide = column === 0 && cell.selected
        editor.litInset = frameThickness
        editor.editing = cellEditable(row, column); editor.reason = ""
        editor.backgroundColor = editor.editing ? Theme.colors.card : cell.color
        insertionKey = editor.editing && materializeNewRow && isNewRow && isNewRow(editKey) ? editKey : ""
        insertionColumn = columnItems[column].key
        editor.visible = true; editor.open(position || 0, clickY)
        if (editor.editing && editor.alignRight) editor.field.selectAll()
    }
    function requestSort(key) {
        sortOrder = sortKey !== key ? "ascending" : sortOrder === "none" ? "ascending" : sortOrder === "ascending" ? "descending" : "none"
        sortKey = key; sortRequested(key, sortOrder)
    }
    function fitColumn(key) {
        if (!columns) return
        columns.resize(key, fitText ? fitText(key) : key === "description" ? 260 : 90)
    }
    function openColumnsMenu() { columnMenu.popup() }
    function showTooltip(row, column) {
        if (model && columnItems[column]) {
            const key = model.rowKey(row)
            tip.heading = rowHeading ? rowHeading(key) : ""
            tip.text = textTools.tooltip(model.fullText(key, columnItems[column].key))
            tip.shownAt = pointer.mapToItem(root.clippingItem, pointer.hoverPoint.x, pointer.hoverPoint.y)
            tip.visible = true
        }
    }
    function copy(mode) {
        if (!model || !state || !columnItems.length) return
        if (mode === "cell" && !state.selectable(state.currentKey)) return
        const keys = mode === "cell" ? [state.currentKey] : state.selectedKeys.slice().sort((a,b)=>model.rowForKey(a)-model.rowForKey(b))
        const cols = mode === "cell" ? [columnItems[currentColumnIndex].key]
                   : mode === "description" ? ["description"] : columnItems.map(c=>c.key)
        copyRequested(keys, cols, mode)
        flashCopied(keys, mode === "cell" ? currentColumnIndex : -1)
    }
    // Daniel 10/12/2026, proposal 8: what was copied (the cell, or each run of rows in view) gets the kit's one
    // highlight, which arrives, settles and goes: nothing stays lit. Its time: Theme.highlight.SETTLE, two
    // Theme.motion.NORMAL still, Theme.highlight.FADE. A host that marks what waits to be pasted (Quotario's icon
    // until Esc) draws that apart; `copyThread: false` leaves this out.
    property bool copyThread: true
    property var copyFlash: []
    readonly property int copyHold: Theme.highlight.SETTLE + 2 * Theme.motion.NORMAL
    function flashCopied(keys, column) {
        const runs = []
        if (copyThread && model) {
            const shown = keys.map(k => model.rowForKey(k)).filter(r => r >= rows.topRow && r <= rows.bottomRow).sort((a, b) => a - b)
            for (const row of shown) {
                const last = runs[runs.length - 1]
                if (last && last.last === row - 1) last.last = row; else runs.push({first: row, last: row})
            }
        }
        const left = Math.max(0, rows.leftColumn), rowsWidth = rowsEnd + rows.contentX
        copyFlash = runs.map(run => {
            const top = rows.itemAtCell(Qt.point(column >= 0 ? column : left, run.first))
            const bottom = rows.itemAtCell(Qt.point(column >= 0 ? column : left, run.last))
            if (!top || !bottom) return null
            const x = column >= 0 ? top.x : rows.contentX
            return {x: x, y: top.y, height: bottom.y + bottom.height - top.y,
                    width: column >= 0 ? top.width : Math.min(rowsWidth, rows.contentX + rows.width - scrollbarWidth) - x}
        }).filter(run => run !== null)
        if (copyFlash.length) copyGone.restart()
    }
    // over the rows, in the surface's live layer (frameLayer, where its frame is): drawing the thread makes the
    // software compositor take no new raster of the table
    Item {
        parent: root.frameLayer; z: 100
        x: rows.x; y: rows.y; width: rows.width; height: rows.height; clip: true
        Repeater { model: root.copyFlash
            delegate: Highlight { required property var modelData
                objectName: "copyFlash"; inside: true; hold: root.copyHold
                targetRect: Qt.rect(modelData.x - rows.contentX, modelData.y - rows.contentY, modelData.width, modelData.height)
                target: modelData
                Component.onCompleted: active = true }
        }
    }
    Timer { id: copyGone; interval: root.copyHold + Theme.highlight.FADE; onTriggered: root.copyFlash = [] }
    function captureAnchor() {
        if (!state || !model) return
        const row = Math.max(0, rows.topRow)
        const cell = rows.itemAtCell(Qt.point(Math.max(0, rows.leftColumn), row))
        state.set_anchor(model.rowKey(row), cell ? rows.contentY-cell.y : 0)
    }
    // After a source reset the view goes straight to the saved row and loads
    // its visible cells once, in the same call that follows the reset. Before
    // P1b3 the next frame drew the top of the table, then the saved row.
    function aimRestore(count) {
        const uniform = !wholeText && !extension.busy
        const step = uniform || rows.rows <= 0 || rows.contentHeight <= 0 ? rowHeight : rows.contentHeight/rows.rows
        const end = Math.max(0, count*step-rows.height)
        const target = Math.min(end, Math.min(restoreRow, count-1)*step+(uniform ? restoreOffset : 0))
        changingHeights = true
        // TableView rebuilds at the viewport only after a move longer than a
        // page: a shorter one would refill around the rows of the old source.
        rows.contentY = rows.contentY+2*rows.height+1
        rows.contentY = Math.max(0, target)
        changingHeights = false
    }
    // True when the visible cells were rebuilt and hold the new data.
    function settleRestore() {
        if (restoring || restoreRow < 0) return false
        const count = projection.countRows()
        if (count === 0 || rows.columns === 0) { restoreRow = -1; return false }
        // A view with no room (a page not shown, a pane folded to nothing) lays out no row, so the saved row could
        // never be found: it stays saved, and the layout that gives the view its room asks again (onLayoutChanged).
        // Trying here forced two layouts, each asking for this again at once, for ever (12/12/2026: in Quotario the
        // hidden tables of the prices, reset by a drop in the bill, kept the window at 60 frames a second and a core
        // full until it closed)
        if (rows.width <= 0 || rows.height <= 0) return false
        restoring = true
        const left = Math.max(0, rows.leftColumn), wanted = Math.min(restoreRow, count-1)
        // The projection changes rows at its tail only, so a loaded row
        // below both counts keeps its place. When the saved row is still at
        // the top the cells are refreshed where they are. A longer move
        // would load the rows in between one by one: rebuild instead.
        let cell = wanted < rows.rows ? rows.itemAtCell(Qt.point(left, wanted)) : null
        if (cell && Math.abs(cell.y+Math.max(0, Math.min(restoreOffset, cell.height-1))-rows.contentY) > rowHeight) cell = null
        const rebuilt = !cell
        if (rebuilt) {
            aimRestore(count)
            rows.forceLayout()
            if (rows.rows !== count) { restoring = false; return true }
            cell = rows.itemAtCell(Qt.point(left, wanted))
            if (!cell) {
                rows.positionViewAtRow(wanted, TableView.AlignTop)
                rows.forceLayout()
                cell = rows.itemAtCell(Qt.point(left, wanted))
            }
        }
        if (cell) {
            const uniform = !wholeText && !extension.busy
            const end = rows.rows === count ? Math.max(0, rows.contentHeight-rows.height)
                      : uniform ? Math.max(0, count*rowHeight-rows.height) : Infinity
            // Never past the last row: the saved row can be on the last page.
            rows.contentY = Math.min(end, cell.y+Math.max(0, Math.min(restoreOffset, cell.height-1)))
            restoreRow = -1
        }
        restoring = false
        return rebuilt
    }
    Connections { target: root.state
        function onChanged() { root.redraw() }
        function onBeforeReset() {
            root.captureAnchor(); root.closeText(); root.finishClosing(); branchClock.finish()
            // Do not lay out the old rows while the source is resetting. The
            // view stays where it is until the reset has settled its row.
            root.changingHeights = true
            extension.invalidate()
            root.changingHeights = false
            root.sourceSettled = false
        }
        function onRestoreRequested(row, offset) {
            root.restoreRow = row; root.restoreOffset = offset; root.naturalHeights = ({})
            // The projection reuses loaded rows after a reset, even when the
            // text changed under the same key. Refresh their geometry too.
            if (root.wholeText && rows.width > 0 && rows.height > 0) {
                rows.clearRowHeights()
                rows.forceLayout()
            }
            // Place the view before the next frame, or Quick first draws
            // the top of the table and loads every visible cell twice.
            if (root.sourceSettled) root.settleRestore()
            settleLater.ask()
        }
    }
    Connections { target: projection
        function onRefreshed() {
            root.sourceSettled = true
            if (!root.settleRestore()) projection.refreshVisible()
        }
    }
    Connections { target: root.model
        function onDataChanged(first, last) { root.invalidateRows(first.row, last.row, false) }
        function onLayoutAboutToBeChanged() { root.rememberRowPosition(0) }
        function onRowsAboutToBeRemoved(parent, first, last) {
            root.finishMotion(); root.closeRows(first, last)
            root.rememberRowPosition(first); root.invalidateRows(first, last, true)
        }
        function onRowsAboutToBeMoved(parent, first, last, dest, row) { root.rememberRowPosition(Math.min(first, row)) }
        function onLayoutChanged() { root.updateRowPositions() }
        function onRowsMoved() { root.updateRowPositions() }
        function onRowsAboutToBeInserted(parent, first, last) { root.finishMotion(); root.rememberRowPosition(first) }
        function onRowsInserted(parent, first, last) { root.updateRowPositions(); root.growRows(first, last) }
        function onRowsRemoved() { root.updateRowPositions() }
    }
    DataHeader { id: heading; table: root; width: root.width; height: root.headerHeight }
    Item {
        id: totalRow; y: root.height-height-(horizontalBar.visible ? horizontalBar.height : 0); height: root.footerHeight; width: root.width; clip: true
        // the band of the totals to the table's right edge, under the bar's lane (Daniel 21/11/2026); the bar over it
        Rectangle { anchors.fill: parent; color: Theme.colors.panel; z: -1 }
        Row { x: rows.x - rows.contentX
            // Keep delegates alive across width changes, including numeric
            // measurements delivered while the page is still incubating.
            Repeater {
                model: root.footerHeight ? root.columnItems.length : 0
                delegate: Rectangle {
                    required property int index
                    readonly property var modelData: root.columnItems[index]
                    width: modelData.width; height: totalRow.height; color: Theme.colors.panel
                    Text {
                        objectName: "total-" + modelData.key
                        x: root.leadOf(index, 0)
                        readonly property real margins: x + root.trailingRoom(index, false)
                        width: Math.max(0, parent.width - margins)
                        horizontalAlignment: modelData.numeric ? Text.AlignRight : Text.AlignLeft
                        text: root.totals[modelData.key] || ""; textFormat: Text.PlainText
                        readonly property real requiredWidth: modelData.numeric && implicitWidth > width ? implicitWidth + margins : 0
                        onRequiredWidthChanged: if (requiredWidth > 0) root.fitNumber(modelData.key, requiredWidth)
                        font: root.font; color: Theme.colors.text; anchors.verticalCenter: parent.verticalCenter }
                }
            }
        }
    }
    // the horizontal bar's lane takes the ground of the band beside it (the totals', the heading's), to the table's
    // edges and into its rounded corners: no strip of the rows' ground under a band (Daniel 21/11/2026; the rule in
    // ControlMetrics, «The edges»)
    Rectangle {
        objectName: "horizontalLane"; parent: root.clippingItem; z: 2
        x: 0; y: root.height-height; width: root.width; height: horizontalBar.visible ? horizontalBar.height : 0
        visible: horizontalBar.visible; color: Theme.colors.panel
    }
    TableView {
        id: rows; objectName: "dataViewport"
        readonly property bool panning: panButton.active && dragging && !root.dragKeys.length
        onPanningChanged: dragGrip.track(rows, panning, Qt.SizeAllCursor)
        x: 0; y: root.headerHeight; width: Math.max(0, root.width)
        height: Math.max(0, root.height-y-root.footerHeight-(horizontalBar.visible ? horizontalBar.height : 0))
        // The Surface carries this bar out of the view to draw it above the cells (barItem); out of its Flickable Qt
        // no longer places an attached bar (it stayed 0 px high, Daniel 20/11/2026: «non ci sono barre di
        // scorrimento»), so it follows the view here
        QQC.ScrollBar.vertical: ScrollBar { id: verticalBar; objectName: "dataVerticalBar"; fades: false; detachedView: rows
            x: rows.x+rows.width-width; y: rows.y; height: rows.height }
        // In its Flickable Qt lays the bar over the last row (Daniel 20/11/2026, the bar covered the last visible
        // row): out of it, at the table's foot, in the room the view and the totals leave it, as the vertical one
        QQC.ScrollBar.horizontal: ScrollBar { id: horizontalBar; objectName: "dataHorizontalBar"; fades: false
            onVisibleChanged: if (root.fitRows) fitLater.ask()
            parent: root.clippingItem; z: 3; x: rows.x; y: root.height-height; width: rows.width }
        model: projection
        interactive: !root.fitRows
        onContentHeightChanged: if (root.fitRows) fitLater.ask()
        clip: true; reuseItems: true; boundsBehavior: Flickable.StopAtBounds
        animate: false
        editTriggers: TableView.NoEditTriggers
        pointerNavigationEnabled: false
        keyNavigationEnabled: false
        columnSpacing: 0; rowSpacing: 0
        // Never let TableView estimate the widths of columns outside
        // the viewport. A jump to the end would shift all cells together.
        contentWidth: root.columnsWidth
        columnWidthProvider: column => root.columnItems[column] ? root.columnItems[column].width : 0
        rowHeightProvider: row => {
            // rows that grow: only theirs is asked, by its place among them (no call to the model for every row)
            if (root.growFirst >= 0) {
                if (row >= root.growFirst && row <= root.growLast) {
                    const i = row - root.growFirst
                    return ControlMetrics.movingEdge(root.growOffsets[i + 1], root.growProgress)
                         - ControlMetrics.movingEdge(root.growOffsets[i], root.growProgress)
                }
                if (!root.wholeText) return root.rowHeight
            }
            if (!root.wholeText && !extension.busy) return root.rowHeight
            if (!root.model) return root.rowHeight
            const key = root.model.rowKey(row)
            return root.rowHeights[key] !== undefined ? root.rowHeights[key] : root.measureRow(row)
        }
        // the rows going, over the gap they leave: their ground and their texts close upwards and fade (closeRows)
        Item {
            objectName: "closingRows"; parent: rows.contentItem; z: 1
            x: 0; y: root.closingTop; width: rows.contentWidth; height: root.closeShift
            visible: root.closingRows.length > 0 && height > 0; clip: true
            Repeater { model: root.closingRows
                delegate: Item {
                    id: ghostRow
                    required property var modelData
                    required property int index
                    readonly property real remaining: 1 - root.closeProgress
                    y: ControlMetrics.movingEdge(modelData.y, remaining)
                    width: parent.width
                    height: ControlMetrics.movingEdge(modelData.y + modelData.height, remaining) - y
                    clip: true
                    Rectangle { anchors.fill: parent; color: ghostRow.modelData.color; opacity: ghostRow.remaining }
                    Loader {
                        active: ghostRow.modelData.stem !== null
                        x: ghostRow.modelData.stem ?? 0
                        height: ghostRow.modelData.height
                        sourceComponent: TreeBranch {
                            twig: true; last: ghostRow.modelData.last; ink: root.treeInk
                            progress: branchClock.row === root.closeFrom - 1 ? branchClock.length : ghostRow.remaining
                            step: ghostRow.index + 1; steps: root.closingRows.length + 1
                        }
                    }
                    Repeater { model: modelData.cells
                        delegate: Text { required property var modelData
                            opacity: ghostRow.remaining
                            x: modelData.x; y: modelData.y; width: modelData.width; text: modelData.text
                            font: root.font; color: Theme.colors.text; textFormat: Text.PlainText; elide: modelData.elide
                            horizontalAlignment: modelData.right ? Text.AlignRight : Text.AlignLeft }
                    }
                }
            }
        }
        delegate: DataCell { table: root
            Component.onCompleted: { root.liveDelegates++; root.createdDelegates++ }
            Component.onDestruction: { root.liveDelegates--; root.destroyedDelegates++ }
        }
        // a layout the restore makes itself (its forceLayout) never asks for another restore: a row it could not
        // place waits for the view's next layout (a scroll, a size, new rows), or the two would ask each other for ever
        onLayoutChanged: { root.polishCount++; root.treeRevision++; if (!pointer.pressed) pointer.settle(); if (editor.visible && editor.editing) root.followEditor(); root.redraw(); if (root.restoreRow >= 0 && !root.restoring) settleLater.ask() }
        onContentYChanged: {
            root.followEditor(); tipTimer.stop(); tip.visible = false; if (!pointer.pressed) pointer.settle()
            if (extension.busy && !root.changingHeights) finishLater.ask()
            root.redraw()
        }
        onMovementStarted: { branchClock.finish(); root.finishMotion() }
        onContentXChanged: { root.followEditor(); tipTimer.stop(); tip.visible = false; if (!pointer.pressed) pointer.settle(); root.redraw() }
        Keys.onPressed: event => root.handleKey(event)
        // the table's Esc and Ctrl+A before the window's shortcuts, while they have something to do here
        Keys.onShortcutOverride: event => {
            event.accepted = event.key === Qt.Key_Escape && root.state
                && (root.dragKeys.length > 0 || root.clipboardActions?.marked() || root.state.selectedKeys.length > 0)
                || root.clipboardActions && ((event.matches(StandardKey.Copy) && !(event.modifiers & Qt.ShiftModifier))
                   || event.matches(StandardKey.Cut) || event.matches(StandardKey.Paste))
                || event.key === Qt.Key_A && (event.modifiers & Qt.ControlModifier) && !(event.modifiers & Qt.ShiftModifier)
        }
        MouseArea {
            id: pointer
            objectName: "dataPointer"
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            propagateComposedEvents: true
            hoverEnabled: true
            property point hoverPoint: Qt.point(0,0)
            // the hand over the expander's arrow, exactly where a click opens or closes the row (DataCell.onExpander);
            // not while rows are carried or a cell's text is open (Daniel 27/11/2026: over the arrow the pointer stayed
            // an arrow). While the button is held and the view is dragged (rows that do not move: a read-only bill)
            // the four arrows (Daniel 28/11/2026: «quella croce con 4 frecce quando sto tenendo premuto», only then);
            // rows carried keep their label and line and the pointer as it is
            property bool overExpander: false
            // Where the pointer is in the window: it stays while the pointer stays, whatever moves under it. Qt gives
            // this area no new move when its rows open, close or move and the pointer does not, and its moves come
            // before the view lays out the rows they bring: every layout looks again (Daniel 18/12/2026, after a
            // click on the arrow, still, the hand became an arrow)
            property point scenePoint: Qt.point(0, 0)
            function settle() {
                const p = mapFromItem(null, scenePoint.x, scenePoint.y)
                const at = containsMouse ? rows.cellAtPosition(p, false) : Qt.point(-1, -1)
                const cell = at.x === 0 && at.y >= 0 ? rows.itemAtCell(at) : null
                overExpander = !!cell && cell.onExpander(p.x - cell.x)
            }
            // Phased pixel wheels can also set Flickable.dragging. Track the button passively:
            // MouseArea.pressed is cancelled when the view takes the mouse grab.
            PointHandler {
                id: panButton
                acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
                acceptedButtons: Qt.LeftButton
            }
            cursorShape: overExpander && !root.dragKeys.length && !editor.visible ? Qt.PointingHandCursor : Qt.ArrowCursor
            onExited: { tipTimer.stop(); tip.visible = false; overExpander = false }
            // a drag of rows is the table's, not the view's flick
            preventStealing: root.rowsMovable
            property point pressPoint: Qt.point(0, 0)
            property string pressKey: ""
            // a press on a row of a group already chosen: the group stays for a drag, the row alone at the release
            property string deferredKey: ""
            onPressed: mouse => {
                root.finishMotion()
                tipTimer.stop(); tip.visible = false; root.pendingOpen = null
                if (editor.visible && editor.reason) return
                root.closeText(); rows.forceActiveFocus()
                pressKey = ""; deferredKey = ""; root.cancelRowDrag()
                const point = Qt.point(mouse.x, mouse.y)
                const at = rows.cellAtPosition(point, false)
                if (at.y < 0 || at.x < 0 || !root.state || !root.model) return
                const cell = rows.itemAtCell(at)
                const key = root.model.rowKey(at.y), chosen = root.selectedRows[at.y] === true
                if (cell && cell.actionAt(mouse.x - cell.x, mouse.y - cell.y)) { mouse.accepted = false; return }
                if (mouse.button === Qt.RightButton && !root.state.selectable(key)) return
                if (mouse.button === Qt.RightButton && chosen) root.state.set_current(key)
                else if (root.rowsMovable && mouse.button === Qt.LeftButton && chosen && !mouse.modifiers
                         && root.state.selectedKeys.length > 1) { deferredKey = key; root.state.set_current(key) }
                else root.state.choose(key, mouse.modifiers)
                root.state.set_column(root.columnItems[at.x].key)
                if (mouse.button === Qt.RightButton) { root.contextRequested(root.chosenKeys); contextMenu.popup() }
                else if (at.x === 0 && cell && cell.onExpander(mouse.x - cell.x))
                    root.toggleAt(key, at.y, cell.expanded)
                else if (root.isNewRow && root.isNewRow(key)) {
                    if (root.cellEditable(at.y, at.x)) root.openText(at.y, at.x, 0)
                }
                else if (root.state.selectable(key) && mouse.button === Qt.LeftButton && !mouse.modifiers) { pressKey = key; pressPoint = point }
            }
            onPressedChanged: dragGrip.track(this, pressed)
            onPositionChanged: mouse => {
                hoverPoint = Qt.point(mouse.x,mouse.y)
                if (!pressed) { scenePoint = mapToItem(null, mouse.x, mouse.y); settle() }
                if (!pressed && !editor.visible) { tip.visible = false; tipTimer.restart() }
                if (!pressed || !root.rowsMovable || !pressKey || !(pressedButtons & Qt.LeftButton)) return
                const p = mapToItem(root, mouse.x, mouse.y)
                if (!root.dragKeys.length) {
                    if (Math.abs(mouse.y - pressPoint.y) < Qt.styleHints.startDragDistance
                        && Math.abs(mouse.x - pressPoint.x) < Qt.styleHints.startDragDistance) return
                    root.dragKeys = root.chosenKeys.indexOf(pressKey) >= 0 ? root.chosenKeys : [pressKey]
                    deferredKey = ""
                }
                root.followRows(p.x, p.y)
            }
            onReleased: mouse => {
                if (root.dragKeys.length) {
                    const p = mapToItem(root, mouse.x, mouse.y)
                    root.followRows(p.x, p.y)
                    root.finishRowDrag()
                } else if (deferredKey && root.state) root.state.choose(deferredKey, 0)
                pressKey = ""; deferredKey = ""
            }
            onCanceled: { root.cancelRowDrag(); pressKey = ""; deferredKey = "" }
            onDoubleClicked: mouse => {
                root.doubleClicks++
                const at = rows.cellAtPosition(Qt.point(mouse.x, mouse.y), false)
                const cell = rows.itemAtCell(at)
                if (!cell || !root.model) return
                // two quick clicks on the arrow open and close the row: they never open the cell's text over it (Daniel
                // 27/11/2026, «dopo averlo aperto chiuso un po' di volte sparisce il pallino»: the empty field covered
                // the first cell, its arrow and the host's marks, until the next click elsewhere)
                if (at.x === 0 && cell.onExpander(mouse.x - cell.x)) return
                if (root.activateOnDoubleClick) {
                    root.activateRequested(root.model.rowKey(at.y), mouse.modifiers)
                    return
                }
                const p = cell.textItem.mapFromItem(rows.contentItem, mouse.x, mouse.y)
                const rendered = cell.renderedText()
                const hit = textTools.hit(rendered, cell.textItem.width, root.font, root.wholeText, p.x, p.y, cell.metadata.numeric)
                const full = root.model.fullText(root.model.rowKey(at.y), root.columnItems[at.x].key)
                root.openText(at.y, at.x, root.wholeText ? hit : textTools.fullPosition(full, rendered, hit),
                              root.wholeText ? p.y + cell.textItem.y : undefined)
            }
        }
    }
    // Past the last column Tab goes on to the next control of the window, before the first one
    // Shift+Tab to the previous: the table's own parts (the rows, the header) are skipped.
    function leaveTable(forward) {
        const inside = item => { for (let p = item; p; p = p.parent) if (p === root) return true; return false }
        let next = root.nextItemInFocusChain(forward)
        for (let guard = 0; next && inside(next) && guard < 200; guard++) next = next.nextItemInFocusChain(forward)
        if (next && !inside(next)) next.forceActiveFocus(forward ? Qt.TabFocusReason : Qt.BacktabFocusReason)
    }
    function handleKey(event) {
        finishMotion()
        if (!model || !state || !rows.rows) return
        const control = event.modifiers & Qt.ControlModifier
        const shift = event.modifiers & Qt.ShiftModifier
        const hadCurrent = currentRow >= 0
        let row = hadCurrent ? currentRow : 0
        let col = currentColumnIndex
        if (event.key === Qt.Key_C && control) {
            copy(shift ? "with_headers" : clipboardMode)
            event.accepted = true
            return
        }
        if (clipboardActions && (event.matches(StandardKey.Cut) || event.matches(StandardKey.Paste))) {
            cellClipboard(event.matches(StandardKey.Cut) ? "cut" : "paste")
            event.accepted = true
            return
        }
        if (event.key === Qt.Key_Escape) {
            if (dragKeys.length) { cancelRowDrag(); pointer.pressKey = ""; event.accepted = true }
            else if (clipboardActions?.clear()) event.accepted = true
            else if (state.selectedKeys.length) { state.clear_selection(); event.accepted = true }
            return
        }
        if (event.key === Qt.Key_A && control && !shift) { state.select_all(); event.accepted = true; return }
        if (event.key === Qt.Key_F2) { openText(row, col, 0); event.accepted = true; return }
        if (event.key === Qt.Key_Space && !event.modifiers && checkColumn && cellAction && hadCurrent) {
            const check = cellAction(state.currentKey, checkColumn, true)
            if (check && check.check !== undefined && check.enabled !== false)
                cellActionRequested(state.currentKey, checkColumn, -1)
            event.accepted = true
            return
        }
        if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Right || event.key === Qt.Key_Left) {
            const decor = projection.rowDecor(row)
            const kind = (decor >> 8) & 3, expanded = (decor & 1024) !== 0
            const depth = (decor >> 1) & 127
            const key = model.rowKey(row)
            if (control && (event.key === Qt.Key_Return || event.key === Qt.Key_Enter)) activateRequested(key,event.modifiers)
            else if (event.key === Qt.Key_Left && depth > 0 && !expanded) {
                let mother = row-1
                while (mother >= 0 && ((projection.rowDecor(mother) >> 1) & 127) >= depth) mother--
                if (mother >= 0) { state.choose(model.rowKey(mother), event.modifiers); rows.positionViewAtRow(mother, TableView.Contain) }
            } else if (kind === 1 || kind === 2) {
                if (event.key !== Qt.Key_Right && event.key !== Qt.Key_Left || event.key === Qt.Key_Right && !expanded || event.key === Qt.Key_Left && expanded) toggleAt(key, row, expanded)
            } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) activateRequested(key,event.modifiers)
            event.accepted = true; return
        }
        if (event.key === Qt.Key_Up) { if (hadCurrent) row-- }
        else if (event.key === Qt.Key_Down) { if (hadCurrent) row++ }
        else if (event.key === Qt.Key_Home) row=0
        else if (event.key === Qt.Key_End) row=rows.rows-1
        else if (event.key === Qt.Key_PageUp) row-=Math.max(1, rows.bottomRow-rows.topRow)
        else if (event.key === Qt.Key_PageDown) row+=Math.max(1, rows.bottomRow-rows.topRow)
        else if (event.key === Qt.Key_Tab || event.key === Qt.Key_Backtab) {
            col += shift || event.key === Qt.Key_Backtab ? -1 : 1
            if (col < 0 || col >= columnItems.length) { leaveTable(col >= 0); event.accepted=true; return }
        } else return
        row=Math.max(0, Math.min(rows.rows-1,row))
        if (!control || shift) state.choose(model.rowKey(row),event.modifiers)
        else state.set_current(model.rowKey(row))
        if (columnItems[col]) state.set_column(columnItems[col].key)
        rows.positionViewAtRow(row,TableView.Contain)
        event.accepted=true
    }
    // Keep the shade over the visible cells when the last column leaves spare room.
    readonly property real columnsWidth: columnItems.reduce((sum, column) => sum + column.width, 0)
    readonly property real rowsEnd: columnsWidth - rows.contentX
    EdgeFades { flickable: rows; spansSurface: false; contentEdge: root.rowsEnd; ground: root.fill; z: 1 }
    // The bars' states (thin, wide with the lane, dragged) drawn again by the software compositor as well
    Connections { target: verticalBar; function onAppearanceChanged() { root.redraw() } }
    Connections { target: horizontalBar; function onAppearanceChanged() { root.redraw() } }
    CellText { id: editor; visible: false; z: 10; font: root.font
        viewport: rows; frameLayer: root.frameLayer
        extendLine: root.expandEdit && !root.wholeText
        onDismissed: root.closeText(); onFocusLeft: root.commitText(false, false)
        onCommitted: onward => root.commitText(onward) }
    CellTextGuard {
        window: root.Window.window
        editorItem: editor
        enabled: editor.visible
        onOutside: point => {
            for (const bar of [verticalBar, horizontalBar])
                if (bar.visible && bar.contains(bar.mapFromItem(null, point))) return
            root.commitText(false, false)
        }
        onDeactivated: root.commitText(false, false)
    }
    Connections { target: editor; function onChanged() { root.redraw() } }
    onSelectionActiveChanged: redraw()
    onAccentChanged: redraw()
    onForegroundChanged: redraw()
    onFillChanged: redraw()
    Timer { id: tipTimer; interval: ControlMetrics.tipDelay; onTriggered: {
        const cell = rows.cellAtPosition(pointer.hoverPoint,false)
        if (!editor.visible && pointer.containsMouse && cell.y >= 0) root.showTooltip(cell.y,cell.x)
    } }
    ToolTip { id: tip; visible: false; delay: 0; placed: true }
    Menu { id: contextMenu; objectName: "dataContextMenu"
        MenuItem { text: Theme.tr("Cell text"); onTriggered: root.openText(root.currentRow,root.currentColumnIndex,0) }
        MenuItem { objectName: "contextCopyCell"; text: Theme.tr("Copy cell"); onTriggered: root.copy("cell") }
        MenuItem { text: Theme.tr("Copy rows"); onTriggered: root.copy("rows") }
        MenuItem { text: Theme.tr("Copy description"); onTriggered: root.copy("description") }
        MenuItem { objectName: "contextCopyWithHeaders"; text: Theme.tr("Copy with headers")
            onTriggered: root.copy("with_headers") }
        // A Repeater places its delegates among Menu's static items. Insert the commands after their own rule.
        readonly property var shownCommands: root.contextCommands.filter(command => command.shown !== false)
        MenuItem { objectName: "contextCut"
            text: root.clipboardActions?.cutRowsText || ""
            shown: !!root.clipboardActions
            enabled: root.cellClipboard("canCut")
            onTriggered: root.cellClipboard("cut") }
        MenuItem { objectName: "contextPaste"; text: root.clipboardActions?.pasteText || ""
            shown: !!root.clipboardActions
            enabled: root.cellClipboard("canPaste")
            onTriggered: root.cellClipboard("paste") }
        MenuItem { id: commandRule; objectName: "contextCommandRule"; rule: true
            shown: contextMenu.shownCommands.length > 0 }
        Instantiator {
            model: contextMenu.shownCommands
            delegate: MenuEntry { required property var modelData
                objectName: "contextCommand-" + modelData.id
                entry: ({text: modelData.textFor(root.chosenKeys.length), enabled: modelData.enabled, note: modelData.note,
                         keys: modelData.shortcut ? [modelData.shortcut] : []})
                onTriggered: root.movingCommands.includes(modelData.id) ? root.commanded(() => modelData.trigger())
                                                                         : modelData.trigger()
            }
            onObjectAdded: (index, item) => {
                for (let row = 0; row < contextMenu.count; ++row) {
                    if (contextMenu.itemAt(row) === commandRule) {
                        contextMenu.insertItem(row + 1 + index, item)
                        return
                    }
                }
                contextMenu.addItem(item)
            }
            onObjectRemoved: (index, item) => contextMenu.removeItem(item)
        }
    }
    // the rows carried: the label at the pointer and the line where they will land, as the columns' (DataHeader)
    Timer {
        objectName: "rowDragScroll"; interval: 16; repeat: true
        running: root.dragKeys.length > 0 && !root.dragOutside
                 && (root.dragY < rows.y + Theme.space.XXL && !rows.atYBeginning
                     || root.dragY > rows.y + rows.height - Theme.space.XXL && !rows.atYEnd)
        onTriggered: {
            const step = root.dragY < rows.y + Theme.space.XXL ? -Theme.space.L : Theme.space.L
            rows.contentY = Math.max(0, Math.min(Math.max(0, rows.contentHeight - rows.height), rows.contentY + step))
            root.followRows(root.dragX, root.dragY)
        }
    }
    Item {
        id: dragPoint
        x: root.dragX; y: root.dragY
        Drag.active: root.dragKeys.length > 0
        Drag.source: root
        Drag.keys: ["casa-table-rows"]
    }
    Rectangle {
        id: rowDragLabel
        objectName: "rowDragLabel"; z: 20
        readonly property bool lands: landing.running
        visible: root.dragKeys.length > 0 || lands
        width: Math.min(rowDragText.implicitWidth + 2 * Theme.space.M, 2 * Theme.size.READING / 3)
        height: Math.max(0, root.rowHeight - 2 * Theme.space.XS)
        x: lands ? root.landX : Math.round(Math.max(0, Math.min(root.width - width, root.dragX + Theme.space.L)))
        y: lands ? Math.round(root.landFrom + (root.landTo - root.landFrom) * root.landProgress) : Math.round(root.dragY - height / 2)
        radius: Theme.radius.CARD; color: Theme.colors.select_bg; border.width: 1; border.color: Theme.colors.accent
        opacity: 0.85 * (lands ? 1 - root.landProgress : 1)
        Text { id: rowDragText; anchors.centerIn: parent; width: parent.width - 2 * Theme.space.M
            text: rowDragLabel.lands ? root.landText : root.dragKeys.length === 1 && root.model && root.columnItems.length
                ? root.model.fullText(root.dragKeys[0], root.columnItems[Math.max(0, root.columnItems.findIndex(c => c.key === "description"))].key).split("\n")[0]
                : Theme.tr("%n row", "%n rows", root.dragKeys.length)
            textFormat: Text.PlainText; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter
            font.family: root.font.family; font.pixelSize: root.font.pixelSize; color: Theme.colors.text }
    }
    Rectangle {
        id: rowDropLine
        objectName: "rowDropLine"; z: 21; antialiasing: false
        visible: root.dropChanges && !root.dragOutside
        x: root.dropParentRow < 0 ? 0 : Math.max(0, root.leadOf(0, 1 + ((projection.rowDecor(root.dropParentRow) >> 1) & 127)) - rows.contentX)
        width: Math.max(0, Math.min(root.width - root.scrollbarWidth, root.rowsEnd) - x); height: 2
        y: Math.round(Math.max(rows.y, Math.min(rows.y + rows.height - height, rows.y + root.rowTop(root.dropRow) + root.dropLag - rows.contentY - height / 2)))
        color: Theme.colors.accent
    }
    Menu { id: columnMenu
        Repeater { model: root.columnChoices
            delegate: MenuItem { required property var modelData; text: modelData.title
                checkable: true; checked: modelData.visible
                onTriggered: root.columns.set_visible(modelData.key, !modelData.visible)
            }
        }
    }
    EmptyState {
        objectName: "dataEmpty"; z: 4
        x: 0; y: root.headerHeight; width: root.width; height: Math.max(0, root.height - y - root.footerHeight)
        visible: rows.rows === 0 && root.emptyTitle !== ""
        title: root.emptyTitle; description: root.emptyDescription; actionText: root.emptyActionText
        iconName: root.emptyIcon; onTriggered: root.emptyTriggered()
    }
    Component.onCompleted: { refreshMeta(); updateColumns(); if (state) state.bind_model(model) }
}
