import QtQuick
import QtQuick.Templates as T
import QtQuick.Controls as QQC
import Casa.Theme

// Exactly one field over the original cell, never a popup: read-only to read and copy a cell's whole text, writable in
// a column the host declares editable (DataTable.editable, 21/11/2026, Quotario modifying a bill): Enter commits, Esc
// cancels, Tab commits and goes to the next editable cell; the host may refuse the value and say why (`reason`).
Flickable {
    id: editor
    Component.onCompleted: ControlMetrics.watchTouchpad(this)
    property alias text: field.text
    property alias font: field.font
    property alias selectedText: field.selectedText
    property alias field: field
    property color backgroundColor: Theme.colors.card
    property real lead: 8
    property bool litSide: false
    property real litInset: 0
    property bool editing: false
    required property Item viewport
    required property Item frameLayer
    property bool attached: true
    // A tree editor fills its own row slot. Only a table overlay can outlive its cell.
    readonly property bool inView: attached && (viewport === parent ||
        (cellX < viewport.x + viewport.width && cellX + cellWidth > viewport.x &&
         cellY < viewport.y + viewport.height && cellY + cellHeight > viewport.y))
    opacity: inView ? 1 : 0
    // Preserve keyboard focus while hidden. Keep the field outside pointer hit tests.
    // The software scissor rounds to logical units before scaling. At 2x
    // a half-unit position would otherwise clip one of the four ink pixels.
    readonly property real scaleFactor: GraphicsInfo.api === GraphicsInfo.Software ? 1 : Screen.devicePixelRatio || 1
    readonly property point corner: {
        // A split pane can move by half a pixel without moving the editor's parent.
        if (!visible || !parent) return Qt.point(0, 0)
        for (let item = parent; item; item = item.parent) { item.x; item.y }
        return parent.mapToItem(null, 0, 0)
    }
    function snap(value) { return Math.round(value * scaleFactor) / scaleFactor }
    property real cellX: 0
    property real cellY: 0
    property real cellWidth: 0
    property real cellHeight: 0
    property bool extendLine: false
    FontMetrics { id: metrics; font: field.font }
    readonly property real rightEdge: Math.min(cellX + cellWidth, viewport.x + viewport.width)
    readonly property real leftEdge: Math.max(cellX, viewport.x)
    width: snap(wantedWidth)
    readonly property real wantedWidth: {
        if (!inView) return cellWidth
        const base = Math.max(0, rightEdge - leftEdge)
        if (!editing || !extendLine || field.length > viewport.width || field.text.includes("\n")) return base
        const space = alignRight ? rightEdge - viewport.x : viewport.x + viewport.width - leftEdge
        const wanted = Math.ceil(metrics.advanceWidth(field.text)) + lead + 8 + 2 * Theme.line.FOCUS + 2
        return wanted <= space ? Math.max(base, wanted) : base
    }
    x: !inView ? viewport.x - width - 1 : ControlMetrics.pixelSnap(corner.x, alignRight ? rightEdge - width : leftEdge, scaleFactor)
    // Cap the viewport, never the editable document. A cell can itself
    // be taller than the space left below it, or start above the viewport.
    height: snap(Math.max(0, Math.min(viewport.height / 2, 10 * metrics.lineSpacing + 2 * textTop,
                                Math.max(cellHeight, field.contentHeight + 2 * textTop))))
    y: ControlMetrics.pixelSnap(corner.y, Math.max(viewport.y, Math.min(cellY, viewport.y + viewport.height - height)), scaleFactor)
    boundsBehavior: Flickable.StopAtBounds
    QQC.ScrollBar.vertical: ScrollBar { fades: false }
    property real textTop: 4
    property bool alignRight: false
    property string reason: ""
    property var suggestions: null
    readonly property Item suggestionHitItem: suggestionList.item ? suggestionList.item.hitItem : null
    Loader {
        id: suggestionList
        active: editor.visible && editor.inView && editor.editing && !!editor.suggestions
        sourceComponent: TextSuggestions {
            field: editor.field
            source: editor.suggestions
            onChosen: value => {
                field.text = value
                field.cursorPosition = field.length
            }
        }
    }
    signal dismissed()
    signal committed(bool onward)
    signal focusLeft()
    signal changed()
    onVisibleChanged: changed()
    onContentYChanged: changed()
    clip: true
    contentWidth: width
    contentHeight: Math.max(height, field.contentHeight+2*textTop)
    objectName: "cellText"
    function open(position, clickY) {
        cancelFlick()
        field.forceActiveFocus()
        field.deselect()
        field.cursorPosition = Math.max(0, Math.min(position, field.length))
        if (!editing) field.selectWord()
        // A fallback font can wrap the full document differently from the shortened preview.
        const cursor = field.cursorRectangle
        const shift = editing && clickY !== undefined ? cursor.y + cursor.height / 2 - clickY : 0
        contentY = Math.max(0, Math.min(contentHeight - height, y - cellY + shift))
        field.ensureVisible()
    }
    Rectangle { parent: editor; anchors.fill: parent; color: editor.backgroundColor; z: -1 }
    Rectangle {
        objectName: "cellEditFrame"
        // The text scissor and the surface texture can each round a
        // different edge. Draw the four sides together on the live layer.
        parent: editor.frameLayer; z: 10
        x: editor.x; y: editor.y; width: editor.width; height: editor.height
        visible: editor.visible && editor.editing && editor.inView
        color: "transparent"; border.width: editor.snap(Theme.line.FOCUS); border.color: Theme.colors.focus
    }
    T.TextArea {
        id: field
        objectName: "cellTextField"
        width: editor.width; height: Math.max(editor.height, contentHeight+2*editor.textTop)
        padding: 0; leftPadding: editor.lead; rightPadding: 8; topPadding: editor.textTop; bottomPadding: editor.textTop
        horizontalAlignment: editor.alignRight ? TextEdit.AlignRight : TextEdit.AlignLeft
        readOnly: !editor.editing; selectByMouse: true; persistentSelection: true
        wrapMode: TextEdit.Wrap
        textFormat: TextEdit.PlainText
        color: Theme.colors.text
        selectionColor: Theme.colors.accent
        background: null
        function ensureVisible() {
            if (cursorRectangle.y < editor.contentY) editor.contentY = cursorRectangle.y
            if (cursorRectangle.y+cursorRectangle.height > editor.contentY+editor.height)
                editor.contentY = cursorRectangle.y+cursorRectangle.height-editor.height
        }
        onCursorRectangleChanged: if (editor.visible) ensureVisible()
        onTextChanged: { editor.changed(); if (editor.editing) editor.reason = "" }
        onSelectionStartChanged: editor.changed()
        onSelectionEndChanged: editor.changed()
        onActiveFocusChanged: if (!activeFocus && editor.visible) editor.focusLeft()
        // Esc and Enter close the field here first, before the window's Esc (as ChecksPage.qml in Meridiana)
        Keys.onShortcutOverride: event => {
            event.accepted = event.key === Qt.Key_Escape || event.key === Qt.Key_Return || event.key === Qt.Key_Enter
                || event.matches(StandardKey.Copy)
                || editor.editing && (event.key === Qt.Key_Tab || event.matches(StandardKey.Cut) || event.matches(StandardKey.Paste))
        }
        Keys.onPressed: event => {
            if (suggestionList.item && suggestionList.item.handleKey(event)) { event.accepted = true; return }
            if (event.matches(StandardKey.Copy) || (editor.editing && event.matches(StandardKey.Cut))) {
                const cursor = cursorPosition
                const whole = selectionStart === selectionEnd
                if (whole) selectAll()
                if (event.matches(StandardKey.Cut)) cut()
                else {
                    copy()
                    if (whole) cursorPosition = cursor
                }
                event.accepted = true
                return
            }
            const enter = event.key === Qt.Key_Return || event.key === Qt.Key_Enter
            if (editor.editing && (enter && !(event.modifiers & Qt.ShiftModifier) || event.key === Qt.Key_Tab)) {
                editor.committed(event.key === Qt.Key_Tab); event.accepted = true
            } else if (event.key === Qt.Key_Escape || !editor.editing && enter) {
                editor.dismissed(); event.accepted = true
            }
        }
    }
    // the host's reason for refusing the value, under the field, until the text changes
    ToolTip { parent: editor; objectName: "cellTextReason"; text: editor.reason; visible: editor.visible && editor.reason !== "" }
    Rectangle { parent: editor; x: editor.litInset; width: 3; height: parent.height; color: Theme.colors.accent; visible: editor.litSide; z: 1 }
}
