import QtQuick
import QtQuick.Effects
import QtQuick.Templates as T
import Casa.Theme
T.Menu {
    id: root
    readonly property real measuredWidth: {
        const revision = Theme.revision
        let widest = Theme.size.CONTROL
        // R662: an entry left out for now (MenuItem.shown) does not widen the menu
        for (let i = 0; i < count; i++) { const entry = itemAt(i); if (entry && entry.shown !== false) widest = Math.max(widest, entry.implicitWidth + 2 * padding) }
        return widest
    }
    // R491 (Daniel 06/11/2026: «il menu si sposta di piccoli movimenti» choosing another agent): an open menu keeps
    // its width; an entry that changes (bold, a check) only widens it if it no longer fits, never narrows it.
    property real heldWidth: 0
    implicitWidth: Math.max(measuredWidth, heldWidth)
    implicitHeight: contentItem.implicitHeight + 2 * padding
    padding: ControlMetrics.menuPad
    margins: Theme.space.M
    popupType: T.Popup.Item
    // R628: over the windows and over Meridio, in Qt's overlay (design.Stack)
    z: Theme.stack.POPUP
    cascade: true
    overlap: Theme.space.XS
    // R480: the button that opened it (M.Button's `menu`), and when it last closed: a press on that button closes the
    // menu before the button hears it, so the button reads this to know its click is the second one.
    property Item opener: null
    property real closedAt: 0
    // R476: one opening for every menu, of a bar, a button or the right button: a fade with a slide of a few pixels,
    // ControlMetrics.menuReveal long with a soft end. Its size is whole from the first frame, which is drawn
    // transparent: what a menu costs the first time (its entries laid out, the shadow) is paid in that frame, which
    // is not seen. The unroll of before grew its height from 0, so the entries were laid out while it came, and
    // that frame, slow, came when the time of the roll was over: under load (the suite) the menu showed whole at
    // once (148 of 182 px). The reveal moves with the frames, at most 15 % in one: a slow frame slows it, it
    // does not skip it.
    // (R21-F2: the reveal is Reveal.qml, shared with Popup.qml)
    Reveal { id: revealer; item: root.contentItem }
    property alias reveal: revealer.reveal
    readonly property real shown: revealer.shown
    opacity: shown
    onAboutToShow: {
        ControlMetrics.menuOpening(root.parent)
        revealer.start()
        heldWidth = 0
        // Placed for its whole height before it shows, or Qt pushes it up near the bottom.
        const overlay = T.Overlay.overlay
        if (!parent || !overlay || parent.subMenu !== undefined) return
        const excess = parent.mapToItem(overlay, x, y).y + implicitHeight + margins - overlay.height
        if (excess > 0) y -= excess
    }
    // R659: a menu of an item out of reach (the plan's right button under a page of results, ToolTip.qml) closes and
    // does not open
    readonly property bool reachable: !parent || parent.enabled
    onReachableChanged: if (!reachable) close()
    onVisibleChanged: if (visible && !reachable) close()
    onOpened: heldWidth = measuredWidth
    onClosed: { revealer.stop(); heldWidth = 0; closedAt = Date.now() }
    delegate: MenuItem { }
    contentItem: ListView { implicitHeight: contentHeight; model: root.contentModel; currentIndex: root.currentIndex
        clip: true; interactive: contentHeight > height; keyNavigationEnabled: false
        T.ScrollBar.vertical: ScrollBar { fades: false; visible: size < 1 } }
    background: Surface { id: popupSurface
        Component.onCompleted: adoptSoon(); color: Theme.colors.card
        border.width: Theme.line.HAIR; border.color: Theme.colors.line
        transform: Translate { y: revealer.slide }
        property Item shadow: RectangularShadow { parent: popupSurface; anchors.fill: parent; z: -1
            radius: popupSurface.radius; blur: 16; spread: 0; offset: Qt.vector2d(0, 3); color: Theme.colors.popup_shadow }
        // R570: as M.Popup's frame
        PointerShield { radius: popupSurface.radius }
    }
    // Daniel 27/11/2026 (Quotario: a revision note open, the export's error window came under it and the note covered
    // its title, while the veil darkened only the table): what is not modal never stands over a modal window. When a
    // modal window comes after it (its veil, ModalVeil, enters Qt's overlay) it closes; what opens over a window already
    // there stays with it. Popup.qml, Menu.qml and ToolTip.qml keep the same rule.
    readonly property Item overlayLayer: T.Overlay.overlay
    property int veilsAtOpen: 0
    function closeUnderVeil() { if (root.visible && !root.modal && root.veilCount() > root.veilsAtOpen) root.close() }
    function veilCount() { return overlayLayer ? overlayLayer.children.filter(c => c.objectName === "modalVeil").length : 0 }
    property Connections veilCounter: Connections { target: root; function onAboutToShow() { root.veilsAtOpen = root.veilCount() } }
    property Connections modalWatch: Connections {
        target: root.visible && !root.modal ? root.overlayLayer : null
        // a turn later: never while Qt is still laying the window into its overlay
        function onChildrenChanged() { if (root.veilLater) root.veilLater.ask() }
    }
    // the overlay's children change also when this one leaves: the turn later is its own (Later), and goes with it
    property Later veilLater: Later { onTriggered: root.closeUnderVeil() }
}
