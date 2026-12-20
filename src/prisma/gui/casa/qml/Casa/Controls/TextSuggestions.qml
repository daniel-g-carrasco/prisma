import QtQuick
import QtQuick.Templates as T
import Casa.Theme

// A non-modal list beside a free text editor. Only choosing a row changes the draft.
Item {
    id: root
    required property Item field
    required property var source
    signal chosen(string value)
    readonly property Item hitItem: list.visible ? list.contentItem : null
    property var result: ({options: [], variant: ""})

    function refresh(query) {
        result = source ? source.suggest(query) : {options: [], variant: ""}
        choices.currentIndex = -1
        if (!choices.count) list.close()
        else if (!list.visible) list.open()
        else list.place()
    }
    function choose(row) {
        const value = row === 0 && result.variant ? result.variant
            : result.options[row - (result.variant ? 1 : 0)]
        chosen(value)
        list.close()
    }
    function handleKey(event) {
        if (event.key === Qt.Key_Down && event.modifiers & Qt.AltModifier) {
            refresh(field.text)
            return true
        }
        if (!list.visible) return false
        if (event.key === Qt.Key_Up || event.key === Qt.Key_Down) {
            const step = event.key === Qt.Key_Down ? 1 : -1
            choices.currentIndex = Math.max(-1, Math.min(choices.count - 1, choices.currentIndex + step))
            if (choices.currentIndex >= 0) choices.positionViewAtIndex(choices.currentIndex, ListView.Contain)
            return true
        }
        if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter)
                && event.modifiers === Qt.NoModifier && choices.currentIndex >= 0) {
            choose(choices.currentIndex)
            return true
        }
        if (event.key === Qt.Key_Escape) list.close()
        return false
    }
    Keys.onPressed: event => { event.accepted = handleKey(event) }
    Connections {
        target: root.field
        function onActiveFocusChanged() {
            if (root.field?.activeFocus) root.refresh("")
            else list.close()
        }
        function onTextChanged() {
            if (root.field?.activeFocus) root.refresh(root.field.text)
        }
    }
    Component.onCompleted: if (field?.activeFocus) refresh("")
    Popup {
        id: list
        objectName: "textSuggestions"
        parent: root.field
        focus: false
        closePolicy: T.Popup.CloseOnPressOutsideParent
        width: Math.min(ControlMetrics.menuWide, Math.max(Theme.size.READING / 2, parent.width))
        height: Math.min(ControlMetrics.menuTall, choices.count * Theme.size.CONTROL + topPadding + bottomPadding)
        contentItem: ListView {
            id: choices
            clip: true
            keyNavigationEnabled: false
            highlightMoveDuration: 0
            model: root.result.options.length + (root.result.variant ? 1 : 0)
            delegate: MenuItem {
                required property int index
                readonly property bool equivalent: index === 0 && !!root.result.variant
                objectName: "textSuggestion:" + index
                text: equivalent ? root.source.variantLabel.arg(root.result.variant)
                    : root.result.options[index - (root.result.variant ? 1 : 0)] || ""
                width: ListView.view ? ListView.view.width : list.availableWidth
                height: Theme.size.CONTROL
                focusPolicy: Qt.NoFocus
                textElide: Text.ElideRight
                highlighted: choices.currentIndex === index
                onClicked: root.choose(index)
            }
            T.ScrollBar.vertical: ScrollBar { fades: false; visible: size < 1 }
        }
    }
}
