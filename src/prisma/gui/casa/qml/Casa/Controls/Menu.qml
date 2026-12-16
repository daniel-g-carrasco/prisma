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
    Reveal { id: revealer }
    readonly property real shown: revealer.shown
    opacity: shown
    onAboutToShow: {
        heldWidth = 0
        revealer.start()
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
        property Item shadow: RectangularShadow { parent: popupSurface; anchors.fill: parent; z: -1
            radius: popupSurface.radius; blur: 16; spread: 0; offset: Qt.vector2d(0, 3); color: Theme.colors.popup_shadow }
        // R570: as M.Popup's frame
        PointerShield { radius: popupSurface.radius }
    }
    readonly property Item overlayLayer: T.Overlay.overlay
    property PopupGuard popupGuard: PopupGuard { popup: root; layer: root.overlayLayer }
}
