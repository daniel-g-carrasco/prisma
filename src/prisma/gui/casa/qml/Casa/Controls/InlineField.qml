import QtQuick
import Casa.Theme

// Keep the same text document, first baseline and frame while reading, selecting and writing.
TextArea {
    id: root
    property string value: ""
    property bool writable: true
    property bool multiline: false
    property bool numeric: false
    property string dateFormat: ""
    readonly property bool dated: dateFormat !== ""
    signal submitted(string draft, int step)
    signal cancelled()
    signal started()
    readOnly: !writable
    text: value
    horizontalAlignment: numeric ? TextEdit.AlignRight : TextEdit.AlignLeft
    font.features: numeric || dated ? ({"tnum": 1}) : ({})
    leftPadding: ControlMetrics.fieldInset
    rightPadding: leftPadding + (dated ? Theme.size.CONTROL : 0)
    FontMetrics { id: metrics; font: root.font }
    topPadding: ControlMetrics.textBaseline(Theme.size.CONTROL, metrics, Screen.devicePixelRatio) - metrics.ascent
    bottomPadding: Theme.space.XS
    framed: writable
    bare: !writable
    implicitHeight: Math.max(Theme.size.CONTROL, contentHeight + topPadding + bottomPadding)
    onActiveFocusChanged: {
        if (activeFocus && writable) {
            started()
            if (numeric || focusReason === Qt.TabFocusReason || focusReason === Qt.BacktabFocusReason)
                selectAll()
        }
    }
    function reset() {
        text = Qt.binding(() => root.value)
        deselect()
        focus = false
    }
    function handles(event) {
        if (!writable || textActions.menuActive || textActions.closingMenu) return false
        if ([Qt.Key_Escape, Qt.Key_Tab, Qt.Key_Backtab].includes(event.key)) return true
        return [Qt.Key_Return, Qt.Key_Enter].includes(event.key)
            && !(multiline && (event.modifiers & Qt.ShiftModifier))
    }
    Keys.onShortcutOverride: event => { if (handles(event)) event.accepted = true }
    Keys.onPressed: event => {
        if (!handles(event)) return
        event.accepted = true
        if (event.key === Qt.Key_Escape) {
            reset()
            cancelled()
        } else {
            const step = event.key === Qt.Key_Backtab ? -1 : event.key === Qt.Key_Tab ? 1 : 0
            submitted(text, step)
        }
    }
    Button {
        id: choose
        objectName: root.objectName + ":calendar"
        visible: root.dated && root.writable
        width: Theme.size.CONTROL; height: width
        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        flat: true
        tip: Theme.tr("Choose a date")
        Accessible.name: tip
        contentItem: Item { Arrow { anchors.centerIn: parent; active: choose.hovered } }
        onClicked: {
            root.forceActiveFocus(Qt.MouseFocusReason)
            if (!picker.active) picker.active = true
            picker.item.showDate(Date.fromLocaleDateString(Qt.locale(), root.text, root.dateFormat))
        }
        Loader {
            id: picker
            active: false
            sourceComponent: DatePicker {
                parent: choose
                onPicked: day => root.submitted(day.toLocaleDateString(Qt.locale(), root.dateFormat), 0)
            }
        }
    }
}
