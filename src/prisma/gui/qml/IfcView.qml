// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick3D
import Casa.Theme
import Casa.Controls as C
import Scene3D as Shared

Shared.IfcScene {
    id: viewport
    objectName: "ifcViewport"
    required property var viewer
    required property var words
    inspector: viewer
    pieces: viewer.pieces
    accent: Theme.colors.accent
    centre: viewer.focus
    radius: viewer.radius
    sectionBox: Shared.SectionBox { id: section }
    readonly property alias undoAvailable: section.undoAvailable
    readonly property alias sectionTool: section.tool
    clip: true
    environment: SceneEnvironment {
        antialiasingMode: SceneEnvironment.MSAA
        antialiasingQuality: SceneEnvironment.High
        backgroundMode: SceneEnvironment.Color
        clearColor: Theme.colors.window
    }
    onRequested: (state, animate) => pose = state
    function fit() { frameScene(false) }
    function toggleSection() { section.command("section_toggle") }
    function resetSection() { forceActiveFocus(); section.command("section_reset") }
    function undoBox() { forceActiveFocus(); section.command("section_undo") }
    function applyAngle(degrees) { section.applyAngle(degrees) }
    function startSectionTool(tool) { forceActiveFocus(); section.startTool(tool) }
    function refresh() {
        section.setContent(viewer.sectionBounds)
        fit()
    }
    Component.onCompleted: refresh()
    Connections {
        target: viewport.viewer
        function onSceneChanged() { viewport.refresh() }
    }
    Keys.onShortcutOverride: event => {
        if (section.takesKey(event)) event.accepted = true
    }
    Keys.onReleased: event => {
        if (event.key === Qt.Key_Shift && section.turn) section.showTurn(false)
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        property var nav: Shared.Navigation.create({
            orbit: [[["left"], []], [["middle"], ["shift"]]],
            pan: [[["middle"], []]], zoom: [], select: [[["left"], []]]
        })
        property var pressedHit: null
        function button(b) { return b === Qt.MiddleButton ? "middle" : "left" }
        function mods(m) { return m & Qt.ShiftModifier ? ["shift"] : [] }
        function actions(events) {
            for (const e of events) {
                if (e.kind === "select") viewport.selectHit(pressedHit)
                if (e.phase === "move")
                    viewport.pose = viewport.moved(e, viewport.pose.target, "turntable", null)
            }
        }
        onPressed: m => {
            viewport.forceActiveFocus()
            pressedHit = viewport.hitAt(m.x, m.y)
            actions(Shared.Navigation.press(nav, button(m.button), mods(m.modifiers), m.x, m.y))
        }
        onPositionChanged: m => actions(Shared.Navigation.move(nav, m.x, m.y, mods(m.modifiers)))
        onReleased: m => actions(Shared.Navigation.release(nav, button(m.button), mods(m.modifiers), m.x, m.y))
        onCanceled: Shared.Navigation.reset(nav)
        onWheel: wheel => {
            viewport.pose = viewport.wheelPose(wheel, false, null, (x, y) => viewport.hitAt(x, y)).state
            wheel.accepted = true
        }
    }
    Keys.onPressed: event => {
        if (section.handleKey(event)) return
        if (event.key === Qt.Key_F) fit()
        else if (event.key === Qt.Key_Home) home()
        else if (event.key === Qt.Key_P) projectParallel(!pose.ortho)
        else if (event.key === Qt.Key_Plus || event.key === Qt.Key_Equal) zoomBy(1)
        else if (event.key === Qt.Key_Minus) zoomBy(-1)
        else if (event.key === Qt.Key_Escape) selectHit(null)
        else return
        event.accepted = true
    }
    Shared.SceneCube {
        scene: viewport
        styleTokens: Theme
        z: 3
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: Theme.space.S
        bearing: Shared.CameraMath.bearing(viewport.pose)
        elevation: Shared.CameraMath.elevation(viewport.pose)
        orthographic: viewport.pose.ortho
    }
    Shared.SectionControls {
        anchors.fill: parent
        z: 1
        scene: viewport
        fill: Theme.colors.panel
        styleTokens: Theme
        button: C.Button { flat: true }
        numberField: C.NumberField {}
        words: viewport.words
        onGestureStarted: viewport.forceActiveFocus()
    }
}
