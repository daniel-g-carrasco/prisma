import QtQuick
import QtQuick.Templates as T
import Casa.Theme
T.ToolTip {
    id: root
    readonly property var layout: Theme.tooltipLayout(text)
    // R379, R468, R550: the wait has one source, in ControlMetrics, the same for every tooltip
    delay: ControlMetrics.tipDelay
    timeout: -1
    // R628: over the windows and over Meridio, in Qt's overlay (design.Stack)
    z: Theme.stack.POPUP
    padding: Theme.space.M
    topPadding: Theme.space.S
    bottomPadding: Theme.space.S
    margins: Theme.space.M
    implicitWidth: layout.width
    implicitHeight: layout.height
    // R550: `shownAt` is the pointer, in the parent's coordinates; where the tooltip goes beside it is
    // ControlMetrics.besidePointer's, inside the window
    property point shownAt: Qt.point(0, parent ? parent.height : 0)
    readonly property point spot: parent ? ControlMetrics.besidePointer(shownAt, implicitWidth, implicitHeight, ControlMetrics.roomOf(parent, false)) : shownAt
    x: spot.x
    y: spot.y
    HoverHandler { id: pointer; parent: root.parent }
    // where the pointer was last seen on the control, for a tooltip that opens when the hover has gone quiet
    property point lastAt: shownAt
    // (the handler goes first when the tooltip is taken apart)
    readonly property point pointerNow: pointer ? pointer.point.position : lastAt
    onPointerNowChanged: if (pointer && pointer.hovered) lastAt = pointerNow
    // A press hides the tip until the pointer leaves and comes back, as QToolTip does, at once (R476: fading out under
    // a menu that comes it left a dark slab for two frames at the press, frame by frame from a tool's arrow). close() does not touch the
    // caller's visible binding: it opens again when that binding next turns true.
    property bool pressed: parent && parent.pressed === true
    // Held after a press until the pointer has been off the control for a moment: at the press Qt sends the control a
    // hover off and on again, and the tooltip came back for three frames under the menu that opened (R476, when the
    // next tooltip still came at once).
    property bool held: false
    // what it shows goes at once (its own fade out, captured when it starts, would still be seen)
    onPressedChanged: if (pressed) { held = true; close() }
    // R659 (Daniel 15/11/2026: a module's tooltip of the plan over the formulas of Balance, «grave»): the views out of
    // sight (the plan and the 3D under a page of results, File, the Settings) are only disabled (Workbench, `views`);
    // a tooltip stands in Qt's overlay, follows neither the opacity nor the enabled state of its control, and a
    // MouseArea disabled under the pointer keeps its containsMouse. A tooltip of an item out of reach closes and does
    // not open (Popup.qml and Menu.qml keep the same rule)
    // A control off by itself in a place that is on (a command off in the bar) stays reachable: its tooltip is where
    // the reason is read (the showcase, 20/11/2026: it closed at once). Off because its place is off (R659), it is not
    readonly property bool reachable: !parent || parent.enabled || !parent.parent || parent.parent.enabled
    onReachableChanged: if (!reachable) close()
    onVisibleChanged: if (visible && (held || !reachable)) close()
    // the control may be gone when it fires (a row deleted under the pointer): no pointer, nothing held
    Timer { id: away; interval: 150; onTriggered: if (!pointer || !pointer.hovered) root.held = false }
    Connections { target: pointer; function onHoveredChanged() { if (!pointer.hovered) away.restart() } }
    // Who sets shownAt keeps it: a tooltip that follows a pointer of its own (R425: the plan's module under the
    // pointer); the others take the pointer where it is when they appear (R550)
    property bool placed: false
    onAboutToShow: if (!placed) shownAt = pointer.hovered ? pointer.point.position : lastAt
    // R615: the theme's text on the ground of the menus at Theme's TIP_ALPHA (`tooltip_bg`), their line and corner
    contentItem: Label { opacity: root.held ? 0 : 1; text: root.layout.html; textFormat: Text.RichText; textStyle: "body"; color: Theme.colors.text; wrapMode: Text.WordWrap }
    background: Rectangle { objectName: "tipGround"; opacity: root.held ? 0 : 1; color: Theme.colors.tooltip_bg; radius: Theme.radius.CARD
        border.width: Theme.line.HAIR; border.color: Theme.colors.line }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.reducedMotion ? 0 : ControlMetrics.tipEnter } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.reducedMotion ? 0 : ControlMetrics.tipExit } }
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
