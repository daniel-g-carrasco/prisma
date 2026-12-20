import QtQuick
import QtQuick.Templates as T
import Casa.Theme
// A note on a thing of the window (Daniel 27/11/2026 on Quotario's revision note: the pointer on the note's sign, the
// parts «armonizzati», Esc that always closes, saved by itself, Ctrl+Z and Ctrl+Y; then «spostiamo questi due simboli
// là in alto senza descrizione», «lo stile delle note il più compatto possibile»): a Popup with the help bubble's frame
// and pointer (HelpBubble.qml), hung from the item it is about. One row with the small title and the app's few actions
// as icons alone (`actions`: their text is the tooltip and the accessible name), then the text, one line at first, that
// grows with what is written up to a cap and then scrolls (GrowingField). Inside margins the kit's least (Theme.space.S),
// as wide as the text needs up to ControlMetrics.noteBubble.
// - It opens on an item (openOn) with the text it has; the pointer turns to that item.
// - The keys are the kit's inline editing (Daniel 18/12/2026 on Quotario's note, as CellText): Return confirms and
//   closes, Shift+Return breaks the line, Esc throws the changes away and closes (a note that was empty stays empty:
//   the app is told nothing). Ctrl+Z and Ctrl+Y (also Ctrl+Shift+Z) undo and redo the typing while the text is open.
// - Whatever else closes it keeps the text, never thrown away: Ctrl+Return, a click elsewhere, the keyboard taken to
//   another place of the window, a menu or a modal window that comes, the scroll of what holds the item, an action.
//   It tells `committed` with the text before and after, once, when it changed. An empty text is the app's to read: a
//   note taken away.
// - The button that opens it opens and closes it: name it in `toggles` (a bar's command, whose press closes the note as
//   any press outside); its click then asks `toggled()`, true once when that press closed the note.
// What the app does with the text (where it is saved, its history of changes, a window of all the notes) is the
// app's. docs/31-note-e-commenti.md says when to use it.
Popup {
    id: root
    objectName: "notePopup"
    property string title: ""
    property string placeholderText: ""
    // the foot's actions: [{text, iconName}]; actionTriggered(index) closes the note first (its text kept)
    property var actions: []
    signal actionTriggered(int index)
    signal committed(string before, string after)
    // what holds the item and scrolls (a table's view): the note closes at the first move, its text kept
    property var flicks: []
    readonly property alias field: field
    readonly property string text: field.text
    // the buttons that open and close it (see the head of this file)
    property var toggles: []
    property string _before: ""
    property bool _keepFocusAway: false
    property bool _cancelled: false
    property bool _toggled: false
    // closed in this turn of the events: a toggle's press that comes now is the press that closed it
    property bool _justClosed: false
    property Later settled: Later { onTriggered: root._justClosed = false }
    function openOn(item, text) {
        if (opened && parent === item) return
        if (opened) close()
        _toggled = false
        parent = item
        _before = text
        field.text = text
        open()
    }
    // Esc: the text as it was when it opened, nothing told
    function cancel() {
        if (!opened) return
        _cancelled = true
        field.text = _before
        close()
    }
    // the click of a toggle: true once when its press closed the note (it must not open it again)
    function toggled() {
        const was = _toggled
        _toggled = false
        return was
    }
    // the keyboard went to the window (checked again a turn later: a focus that only passed through stays)
    function closeAway() {
        const item = contentItem ? contentItem.Window.activeFocusItem : null
        if (!opened || !item) return
        for (let p = item; p; p = p.parent) if (p === overlayLayer) return
        // nobody's (the window's root, after the text's own menu closed): the keyboard back to the text
        if (!item.parent) { field.area.forceActiveFocus(); return }
        close()
    }
    function commit() {
        const after = field.text
        if (after === _before) return
        const before = _before
        _before = after
        committed(before, after)
    }
    pointer: true
    align: "center"
    gap: Theme.space.XXS
    padding: Theme.space.S
    // Esc is the note's own (cancel), not Qt's closing
    closePolicy: T.Popup.CloseOnPressOutsideParent
    onOpened: { _keepFocusAway = false; field.area.forceActiveFocus(); field.area.cursorPosition = field.area.length }
    onClosed: {
        _justClosed = true
        settled.ask()
        if (_cancelled) _cancelled = false
        else commit()
    }
    // the closings a turn later, out of the signal that asked them: the note's own (Later), they go with it
    property Later closeLater: Later { onTriggered: root.close() }
    property Later awayLater: Later { onTriggered: root.closeAway() }
    // a toggle pressed while the note is open, or just closed by that very press (the press outside closes the note
    // before the button hears it, in the same turn of the events)
    property Instantiator toggler: Instantiator {
        model: root.toggles
        delegate: Connections {
            required property var modelData
            target: modelData
            ignoreUnknownSignals: true
            function onPressed() { root._toggled = root.opened || root._justClosed }
        }
    }
    property Instantiator follower: Instantiator {
        model: root.flicks
        delegate: Connections {
            required property var modelData
            target: modelData
            function onContentYChanged() { root.closeLater.ask() }
            function onContentXChanged() { root.closeLater.ask() }
        }
    }
    // as wide as the longest line of the text or the title's row, between the room of the title's row and the cap
    FontMetrics { id: textMetrics; font: field.area.font }
    readonly property real textWidth: {
        let widest = 0
        for (const line of (field.text || root.placeholderText).split("\n"))
            widest = Math.max(widest, textMetrics.advanceWidth(line))
        return Math.ceil(widest) + field.area.leftPadding + field.area.rightPadding + 2
    }
    contentItem: Item {
        id: body
        implicitWidth: Math.min(ControlMetrics.noteBubble - root.leftPadding - root.rightPadding,
                                Math.max(titleText.implicitWidth + Theme.space.XXS + actionRow.implicitWidth, root.textWidth))
        implicitHeight: column.implicitHeight
        Accessible.role: Accessible.Dialog
        Accessible.name: root.title
        // Esc from anywhere in the note (its text, an action's button): the changes thrown away
        Keys.onEscapePressed: event => { root.cancel(); event.accepted = true }
        Keys.onShortcutOverride: event => { if (event.key === Qt.Key_Escape) event.accepted = true }
        // the keyboard taken to the window (a row chosen in a table, Tab out): the note closes, its text kept; a menu or
        // a tooltip of Qt's overlay (the text's own menu) is not the window
        Connections {
            target: root.opened ? body.Window.window : null
            function onActiveFocusItemChanged() {
                const item = body.Window.activeFocusItem
                if (!item) return
                const layer = root.overlayLayer
                for (let p = item; p; p = p.parent) if (p === layer) return
                root.awayLater.ask()
            }
        }
        Column {
            id: column
            width: parent.width
            spacing: Theme.space.XS
            Row {
                id: head
                objectName: "notePopupHead"
                width: parent.width
                spacing: Theme.space.XXS
                Label { id: titleText; objectName: "notePopupTitle"; text: root.title; textStyle: "caption"; color: Theme.colors[spec.tone]
                    width: parent.width - actionRow.width - (actionRow.width > 0 ? parent.spacing : 0)
                    anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight }
                Row {
                    id: actionRow
                    objectName: "notePopupActions"
                    anchors.verticalCenter: parent.verticalCenter
                    Repeater {
                        model: root.actions
                        ToolButton {
                            required property var modelData
                            required property int index
                            objectName: "notePopupAction-" + index
                            compact: true
                            iconName: modelData.iconName || ""
                            tip: modelData.text
                            Accessible.name: modelData.text
                            onClicked: { root.close(); root.actionTriggered(index) }
                        }
                    }
                }
            }
            GrowingField {
                id: field
                objectName: "notePopupText"
                width: parent.width
                maxLines: ControlMetrics.growLines + 2
                placeholderText: root.placeholderText
                Accessible.name: root.title
                // Return and Esc are the note's, before any shortcut of the window (an app's Return or Esc on a table)
                onShortcutOverride: event => {
                    if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Escape)
                        event.accepted = true
                }
                onKeyPressed: event => {
                    const control = event.modifiers & Qt.ControlModifier
                    if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter) && (event.modifiers & Qt.ShiftModifier)) {
                        field.insertLineBreak(); event.accepted = true
                    } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                        root.close(); event.accepted = true
                    } else if (event.key === Qt.Key_Escape) {
                        root.cancel(); event.accepted = true
                    } else if (event.key === Qt.Key_Y && control) {
                        field.area.redo(); event.accepted = true
                    }
                }
            }
        }
    }
}
