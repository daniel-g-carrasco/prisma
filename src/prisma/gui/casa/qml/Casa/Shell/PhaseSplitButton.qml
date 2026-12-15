import QtQuick
import QtQuick.Shapes
import QtQml.Models
import Casa.Theme
import Casa.Controls as M

// Ribbon-specific adapter: the shared split control does not expose action
// tips, destructive separators or the opening-on-press behaviour of R364.
Item {
    id: root
    property alias text: main.text
    property string fullName: text
    // the command's own tooltip: the face shows the job's instead while it runs (PhaseToolButton.busyTip, R731)
    property alias tip: main.faceTip
    property alias busyTip: main.busyTip
    property alias iconName: main.iconName
    property alias mode: main.mode
    property alias inlineLabel: main.inlineLabel
    property alias large: main.large
    property alias mainEnabled: main.enabled
    property alias tipHost: main.tipHost
    property alias disabledReason: main.disabledReason
    property alias active: main.active
    property var model: []
    property string stripTip: ""
    property bool stripActive: false
    property real stripWidth: Theme.bar.STRIP
    // The menu is made the first time it is wanted: the arrow under the pointer, its press, a key or the right button
    // (27/11/2026: made with every button it was three quarters of a split button's cost, 7.6 of 10.1 ms on the laptop).
    // Its entries read the commands' state when they are made, so a menu never opened is never stale.
    property bool menuMade: false
    readonly property var popup: menuMaker.item ? menuMaker.item.menu : null
    readonly property var menu: popup
    readonly property bool menuOpened: !!popup && popup.visible
    function busyReason(entry) {
        return typeof work !== "undefined" && work ? work.busyCommands[entry.command] || "" : ""
    }
    function entryEnabled(entry) {
        return !!entry.enabled && commandStates[entry.command]?.enabled !== false && !busyReason(entry)
    }
    onVisibleChanged: if (!visible && menuOpened) dismissMenu()
    function dismissMenu() { if (popup) popup.close() }
    signal clicked()
    signal chosen(int index)
    implicitWidth: main.implicitWidth+stripWidth
    implicitHeight: main.implicitHeight
    // R644: one ground for the two halves, the common rule of the split buttons
    M.SplitGround {
        id: ground
        entries: root.model
        entryEnabled: root.entryEnabled
        objectName: root.objectName+"Ground"; anchors.fill: parent; split: main.width
        on: main.active || root.stripActive; commandEnabled: main.enabled
        commandHovered: main.hovered; commandDown: main.down
        arrowHovered: arrow.hovered; arrowDown: arrow.down; menuOpen: root.menuOpened
    }
    TapHandler { enabled: arrow.enabled; acceptedButtons: Qt.RightButton; onTapped: arrow.openMenu() }
    // R614: the command is the plain button of the bar, with its icon and word in the same places and margins
    PhaseToolButton {
        id: main; Accessible.name: root.fullName; width: parent.width-arrow.width; height: parent.height; focusPolicy: Qt.NoFocus
        objectName: root.objectName+"Face"
        tipMenuShown: root.menuOpened
        onClicked: root.clicked()
        background: Item {}
    }
    M.Button {
        id: arrow; objectName: root.objectName+"Arrow"; x: main.width; width: root.stripWidth; height: parent.height
        enabled: ground.menuAvailable
        hoverEnabled: enabled
        onEnabledChanged: if (!enabled && root.menuOpened) root.dismissMenu()
        padding: 0; flat: true; focusPolicy: Qt.NoFocus; tip: enabled ? root.stripTip : ""; Accessible.name: tip
        background: Item {}
        contentItem: Item { M.Arrow { anchors.fill: parent; active: arrow.hovered || arrow.down || root.menuOpened } }     // R592
        // R476, R480: the menu is the arrow's (M.Button `menu`), opened at the press as QToolButton's arrow; the arrow
        // stays pressed while it is open and a second press closes it. The flicker at the press (Daniel: «il flicker
        // c'è nel momento in cui preme il pulsante») was the arrow's tooltip coming back for three frames (ToolTip.held).
        menu: root.popup; menuBelow: false; menuOnPress: true
        onHoveredChanged: if (hovered) root.menuMade = true
        onMenuWanted: root.menuMade = true
        Keys.onDownPressed: openMenu()
    }
    Loader { id: menuMaker; active: root.menuMade
        sourceComponent: Item { readonly property alias menu: popup
    M.Menu {
        id: popup; objectName: root.objectName+"Menu"; y: root.height
        Instantiator {
            model: root.model
            // R564: the common entry; «Fill» off on a sub-field already full says why in the column of the keys
            delegate: M.MenuEntry {
                required property var modelData
                required property int index
                objectName: "phaseMenu_"+modelData.command
                // R731: a command whose job runs says how to stop it and is not started again
                readonly property string busyTip: root.busyReason(modelData)
                entry: ({text: modelData.title, icon: commandStates[modelData.command]?.currentIcon || modelData.icon, keys: modelData.keys, tip: modelData.tip,
                         danger: modelData.danger, note: busyTip || commandStates[modelData.command]?.note || "",
                         checked: commandStates[modelData.command]?.checked === true,
                         enabled: root.entryEnabled(modelData)})
                onTriggered: root.chosen(index)
            }
            onObjectAdded: (index, object) => popup.insertItem(index,object)
            onObjectRemoved: (index, object) => popup.removeItem(object)
        }
    } } }
    Keys.onDownPressed: event => { event.accepted = arrow.enabled; if (arrow.enabled) arrow.openMenu() }
}
