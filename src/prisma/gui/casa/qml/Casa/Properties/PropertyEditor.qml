import QtQuick
import QtQuick.Layouts
import Casa.Controls as M
import Casa.Theme

Item {
    id: root
    required property var field
    required property var backend
    property bool interactive: true
    property real labelWidth: 0
    property var labelHint: ({width: 0, wrapped: false})
    property var companion: null
    property bool omitLabel: false
    readonly property var spec: field.data
    // the key of the field's help: the help key on it opens its bubble beside it (Workbench.contextHelp, Help.show)
    readonly property string helpId: spec.help || ""
    readonly property bool hasLabel: !omitLabel && spec.label !== "" && spec.kind !== "check" && spec.kind !== "action"
    readonly property real companionWidth: !companion ? 0 : companion.data.kind === "number" ? 70 : Math.max(60, Math.ceil(Theme.measureText(companion.data.label, "strong").width) + 26)
    readonly property real fieldMinimum: (labelHint.minimum || (spec.kind === "choice" ? 124 : 80))
                                        + (companion ? companionWidth + Theme.space.S : 0)
    readonly property bool inlineField: hasLabel && spec.kind !== "growing" && labelWidth + fieldMinimum + Theme.space.S < width
    implicitHeight: body.implicitHeight
    height: implicitHeight
    function send(value, epoch) { return interactive && backend.commit(spec.id, value, epoch) }
    // the kit's one row of a label and its field (M.FormRow): the label on the line of the field's words
    M.FormRow {
        id: body
        width: parent.width
        label: root.hasLabel ? root.spec.label : ""
        labelWidth: root.labelWidth
        wrapWidth: root.labelHint.width || 0
        fieldMinimum: root.fieldMinimum
        stacked: root.hasLabel && !root.inlineField
        stackGap: Theme.space.S
        RowLayout {
            width: parent.width
            spacing: Theme.space.S
          Loader {
            id: loader
            Layout.fillWidth: true
            Layout.minimumWidth: root.inlineField ? 60 : 0
            sourceComponent: root.spec.kind === "number" || root.spec.kind === "text" ? editorComponent :
                root.spec.kind === "growing" ? growingComponent :
                root.spec.kind === "choice" ? choiceComponent : root.spec.kind === "check" ? checkComponent :
                root.spec.kind === "action" ? actionComponent : noteComponent
          }
          M.CopyLabel { visible: root.companion !== null && root.spec.id === "window.day"; text: "/" }
          Loader {
            id: paired
            active: root.companion !== null
            visible: active
            Layout.preferredWidth: root.companionWidth
            // the companion is found again whenever a field of the section tells a change (its binding reads them
            // all): made again only when it is another field (R598: a tip of «Fill» changed remade «Empty»)
            property var loadedFor: undefined
            function loadCompanion() {
                if (root.companion === loadedFor) return
                loadedFor = root.companion
                if (root.companion) setSource("PropertyEditor.qml", {field: root.companion,
                    backend: root.backend, interactive: root.interactive, omitLabel: true})
                else source = ""
            }
            Component.onCompleted: loadCompanion()
            Connections { target: root; function onCompanionChanged() { paired.loadCompanion() } }
            // R629: a kept form is made hidden (not interactive) and shown later; its companion follows, or «Catalogue…»,
            // «Automatic» and «Empty» beside their fields were dead buttons ("previous:") on the form on show
            Binding { target: paired.item; property: "interactive"; value: root.interactive; when: paired.item !== null }
          }
        }
    }
    Component {
        id: growingComponent
        M.GrowingField {
            id: growing
            objectName: (root.interactive ? "editor:" : "previous:") + root.spec.id
            enabled: root.spec.enabled
            maxLines: root.spec.maxLines ?? M.ControlMetrics.growLines
            area.Accessible.name: root.spec.label
            area.Accessible.description: root.spec.tip
            textActions.identity: root.backend.epoch
            textActions.focusExit: () => confirm()
            property int draftEpoch: -1
            function sync() {
                draftEpoch = root.backend.epoch
                text = root.spec.display
                invalid = false
            }
            function confirm() {
                if (!root.interactive || !enabled || draftEpoch !== root.backend.epoch || text === root.spec.display) return
                const ok = root.send(text, draftEpoch)
                sync()
                invalid = !ok
            }
            Component.onCompleted: sync()
            Connections { target: root.field; function onChanged() { growing.sync() } }
            Connections { target: root.backend; function onEpochChanged() { growing.sync() } }
            onAccepted: confirm()
            onActiveFocusChanged: {
                if (activeFocus) return
                if (textActions.menuActive) textActions.pendingExit = true
                else confirm()
            }
            onShortcutOverride: event => {
                if (event.key === Qt.Key_Escape) event.accepted = true
            }
            onKeyPressed: event => {
                if (event.key === Qt.Key_Escape) { sync(); event.accepted = true }
                else if (event.key === Qt.Key_Tab || event.key === Qt.Key_Backtab) {
                    confirm()
                    nextItemInFocusChain(event.key === Qt.Key_Tab).forceActiveFocus()
                    event.accepted = true
                }
            }
        }
    }
    Component {
        id: editorComponent
        M.TextField {
            id: input
            objectName: (root.interactive ? "editor:" : "previous:") + root.spec.id
            width: loader.width
            enabled: root.spec.enabled
            placeholderText: root.spec.mixed === true ? root.spec.mixedText : ""
            suggestions: root.interactive ? root.spec.suggestions || null : null
            textActions.numericPolicy: root.spec.kind === "number" ? ({unit: root.spec.unit || "", kind: "", minimum: root.spec.minimum, maximum: root.spec.maximum, decimals: root.spec.decimals, locale: Qt.locale()}) : null
            textActions.description: root.spec.tip
            textActions.identity: root.backend.epoch
            property bool dirty: false
            property int draftEpoch: root.backend.epoch
            property bool rejected: false
            invalid: rejected || textActions.pasteError !== ""
            Accessible.name: root.spec.label
            Accessible.description: root.spec.tip
            function sync(force) {
                if (force || !dirty) {
                    text = root.spec.display
                    dirty = false
                    rejected = false
                    textActions.pasteError = ""
                    draftEpoch = root.backend.epoch
                }
            }
            function confirm() {
                if (!dirty) return
                dirty = false
                const ok = root.send(text, draftEpoch)
                sync(true)
                rejected = !ok
            }
            function step(direction) {
                confirm()
                root.send(Math.max(root.spec.minimum, Math.min(root.spec.maximum, root.spec.value + direction * root.spec.step)), root.backend.epoch)
                sync(true)
            }
            // a number at the right with its unit after it, before the steps, as M.NumberField (docs/27); a text at the left
            readonly property bool number: root.spec.kind === "number"
            horizontalAlignment: number ? TextInput.AlignRight : TextInput.AlignLeft
            rightPadding: number ? 22 + (unitLabel.text !== "" ? unitLabel.implicitWidth + 3 : 0) : Theme.space.M
            M.Label { id: unitLabel; objectName: "propertyUnit"; visible: input.number && text !== ""
                text: input.number ? root.spec.unit || "" : ""; enabled: input.enabled
                x: input.width - input.rightPadding + 3; anchors.baseline: parent.baseline }
            // R592: the number's steps, as M.NumberField's; R598: made only for a number (a text field had them hidden)
            Loader {
                active: root.spec.kind === "number"
                anchors.right: parent.right; anchors.rightMargin: 3; y: Theme.space.XS; height: parent.height - 2 * Theme.space.XS
                sourceComponent: M.Steppers { onStepped: direction => input.step(direction) }
            }
            WheelHandler { enabled: input.activeFocus && root.spec.kind === "number"
                onWheel: event => { input.step(event.angleDelta.y > 0 ? 1 : -1); event.accepted = true } }
            Component.onCompleted: sync(true)
            onTextEdited: {
                if (root.spec.beginOnInput && text.length) {
                    const value = text, position = cursorPosition
                    if (!root.backend.beginEdit(draftEpoch)) { sync(true); return }
                    // Changing the selected row synchronises the form, including this editor.
                    text = value
                    cursorPosition = position
                    draftEpoch = root.backend.epoch
                }
                dirty = true
                rejected = false
            }
            onActiveFocusChanged: {
                if (activeFocus && !textActions.menuActive && !textActions.closingMenu) { draftEpoch = root.backend.epoch; selectAll() }
                if (root.spec.side >= 0 && root.interactive) root.backend.highlightSide(activeFocus || hover.hovered ? root.spec.side : -1)
            }
            onCommitRequested: confirm()
            Keys.onEscapePressed: event => { sync(true); event.accepted = true }
            Keys.onUpPressed: event => {
                if (root.spec.kind === "number") {
                    confirm()
                    root.send(Math.min(root.spec.maximum, root.spec.value + root.spec.step), root.backend.epoch)
                    sync(true)
                    event.accepted = true
                }
            }
            Keys.onDownPressed: event => {
                if (root.spec.kind === "number") {
                    confirm()
                    root.send(Math.max(root.spec.minimum, root.spec.value - root.spec.step), root.backend.epoch)
                    sync(true)
                    event.accepted = true
                }
            }
            Keys.onPressed: event => {
                if (event.key === Qt.Key_F1 && root.helpId !== "") { M.Help.show(root.helpId, root); event.accepted = true }
            }
            Connections { target: root.field; function onChanged() { input.sync(false) } }
            Connections { target: root.backend; function onEpochChanged() { input.sync(true) } }
            HoverHandler {
                id: hover
                onHoveredChanged: if (root.spec.side >= 0 && root.interactive) root.backend.highlightSide(hovered || input.activeFocus ? root.spec.side : -1)
            }
            // R598: made only for a field that has a tip
            Loader { active: root.spec.tip !== ""
                sourceComponent: Item { M.ToolTip { parent: input; text: root.spec.tip; visible: hover.hovered && text !== "" } } }
        }
    }
    Component {
        id: choiceComponent
        M.ComboBox {
            objectName: (root.interactive ? "editor:" : "previous:") + root.spec.id
            width: loader.width
            options: root.spec.options
            value: root.spec.value
            emptyText: root.spec.mixed === true ? root.spec.mixedText : ""
            searchable: root.spec.searchable === true
            searchHint: root.backend.labels.search
            enabled: root.spec.enabled
            accessibleName: root.spec.label
            onChosen: value => root.send(value, root.backend.epoch)
        }
    }
    Component {
        id: checkComponent
        RowLayout {
            width: loader.width
            M.CheckBox {
                Layout.fillWidth: true
                objectName: (root.interactive ? "editor:" : "previous:") + root.spec.id
                checkState: root.spec.mixed === true ? Qt.PartiallyChecked : root.spec.value ? Qt.Checked : Qt.Unchecked
                text: root.spec.label
                enabled: root.spec.enabled
                implicitHeight: Math.max(Theme.size.CONTROL, contentItem.implicitHeight + 4)
                // Align the box to the middle of its wrapped label.
                contentItem: M.Label { text: root.spec.label; wrapMode: Text.Wrap; leftPadding: Theme.icon.CONTROL + Theme.space.M
                    verticalAlignment: Text.AlignVCenter }
                onClicked: root.send(checked, root.backend.epoch)
            }
            M.HelpMark {
                objectName: "property-help:" + root.spec.id
                visible: root.interactive && helpKey !== ""
                helpKey: root.helpId
                helpPlace: "field"
            }
        }
    }
    Component {
        id: actionComponent
        M.Button {
            // the label is the button's words, not a selectable text: a click on it is the button's (R683 made it a
            // ReadableText, which took the click; the words are copied from the button's own menu)
            // ui/style.wrap_button: on more lines rather than widen the panel; the height from the lines laid out.
            implicitHeight: Math.max(Theme.size.CONTROL, word.contentHeight + 2 * Theme.space.XS)
            objectName: (root.interactive ? "action:" : "previous:") + root.spec.id
            width: loader.width
            text: root.spec.label
            enabled: root.spec.enabled
            tip: root.spec.tip
            contentItem: M.Label { id: word; text: root.spec.label; wrapMode: Text.Wrap; textStyle: "strong"; horizontalAlignment: Text.AlignHCenter }
            onClicked: if (root.interactive) root.backend.trigger(root.spec.id)
        }
    }
    Component {
        id: noteComponent
        M.ReadableText {
            width: loader.width
            text: root.spec.display
            textStyle: root.spec.kind === "heading" ? "strong" : "body"
            wrapMode: Text.Wrap
        }
    }
}
