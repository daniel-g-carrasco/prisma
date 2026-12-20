// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick3D
import Casa.Theme
import Casa.Controls as C
import Scene3D as Shared
import Casa.Scene as Scene

Shared.IfcScene {
    id: viewport
    objectName: "ifcViewport"
    // The camera is constructed before the loader gets its first layout.
    implicitHeight: 1
    implicitWidth: 1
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
    property bool printing: false
    readonly property bool cutActive: section.active
    readonly property real viewMetres: pose.ortho ? height / magnification : 0
    clip: true
    environment: SceneEnvironment {
        antialiasingMode: SceneEnvironment.MSAA
        antialiasingQuality: SceneEnvironment.High
        backgroundMode: SceneEnvironment.Color
        clearColor: Theme.colors.window
    }
    onRequested: (state, animate) => { autoFit = false; navigation.go(state, animate) }
    visibleBounds: viewer.visibleBounds
    signal objectClick(var hit, string kind, var mods, real x, real y)
    VisibilityMenu { viewport: viewport }
    readonly property alias measures: measures
    property bool autoFit: true
    function fit() {
        frameScene(false)
        autoFit = true
    }
    function resizeFit() {
        if (autoFit && width > 1 && height > 1 && viewer && viewer.models.length) fit()
    }
    onWidthChanged: resizeFit()
    onHeightChanged: resizeFit()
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
        if (measures.handles(event) || section.takesKey(event) || event.key === Qt.Key_Escape) event.accepted = true
    }
    Keys.onReleased: event => {
        if (event.key === Qt.Key_Shift && section.turn) section.showTurn(false)
        navigation.keyUp(event)
    }
    onActiveFocusChanged: if (!activeFocus) navigation.reset()
    Navigation3D {
        id: navigation
        scene: viewport
        preferences: scenePreferences
        sectionShortcuts: Window.window?.phase === "model" && !Window.window.fileOpen
        sectionAction: name => { viewport.forceActiveFocus(); section.command(name) }
        configuration: sceneNavigation
        onApplied: state => viewport.pose = state
        onInteracted: viewport.autoFit = false
        onClicked: action => {
            if (action.kind === "select" && measures.opened) measures.place(action.x, action.y)
            else viewport.objectClick(pressedHit, action.kind, action.mods, action.x, action.y)
        }
        onFitAll: viewport.frameScene()
        onCommand: name => {
            if (name === "fit") viewport.frameSelection()
            else viewport.zoomBy(name === "zoom_in" ? 1 : -1)
        }
        Rectangle {
            readonly property var point: navigation.orbiting ? navigation.orbitPoint : navigation.hintPoint
            readonly property var pixel: point ? viewport.project(point) : null
            visible: navigation.pivotHint && !!pixel && !viewport.printing
            x: pixel ? pixel[0] - radius : 0
            y: pixel ? pixel[1] - radius : 0
            width: 18; height: width; radius: width/2
            color: "transparent"; border.width: 2; border.color: viewport.accent
        }
    }
    Keys.onPressed: event => {
        if (measures.key(event) || section.handleKey(event) || navigation.key(event)) return
        if (event.key === Qt.Key_Escape) { selectHit(null); event.accepted = true }
    }
    onPreviousViewChanged: toolStateChanged()
    signal toolStateChanged()
    readonly property bool resetEnabled: section.changed
    readonly property bool measuring: measures.opened
    readonly property bool parallel: pose.ortho
    onUndoAvailableChanged: toolStateChanged()
    onResetEnabledChanged: toolStateChanged()
    onMeasuringChanged: toolStateChanged()
    onParallelChanged: toolStateChanged()
    onSectionToolChanged: toolStateChanged()
    onCutActiveChanged: toolStateChanged()
    function run(key) {
        forceActiveFocus()
        switch (key) {
        case "home": cube.homeRequested(); break
        case "setHome": cube.setHomeRequested(); break
        case "parallel": cube.orthographicRequested(!pose.ortho); break
        case "fit": cube.fitRequested(); break
        case "lookSection": if (previousView) returnView(); else lookAtSection(); break
        case "zoomIn": zoomBy(1); break
        case "zoomOut": zoomBy(-1); break
        case "section": toggleSection(); break
        case "rotate": case "align": startSectionTool(key); break
        case "resetSection": resetSection(); break
        case "undo": undoBox(); break
        case "measure": measures.toggle(); break
        }
    }
    Shared.SceneCube {
        id: cube
        dark: Theme.dark
        visible: !viewport.printing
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
    Scene.NorthSign {
        objectName: "sceneNorth"
        visible: cube.visible
        z: cube.z
        x: cube.x + (cube.width - width) / 2
        y: Math.max(cube.y + cube.height, tools.x + tools.width > x ? tools.y + tools.height : 0) + Theme.space.S
        north: Math.atan2(-cube.basis.right[2], -cube.basis.up[2]) * 180 / Math.PI
        tooltipText: turned ? viewport.words.north : viewport.words.facingNorth
        onClicked: if (turned) cube.orientRequested(0, cube.elevation)
    }
    Scene.SceneToolbar {
        id: tools
        z: cube.z
        visible: cube.visible
        x: Theme.space.M
        y: x + width > cube.x ? cube.y + cube.height + x : x
        readonly property var commands: Window.window.commandStates
        actions: [
            {name: "openIfc", command: commands.openIfc},
            {name: "removeIfc", command: commands.remove, models: viewport.viewer.models},
            {name: "sceneHome", command: commands.home},
            {name: "sceneParallel", command: commands.parallel},
            {name: "sceneFit", command: commands.fit},
            {name: "sceneSetHome", command: commands.setHome},
            null,
            {name: "sectionToggle", command: commands.section},
            {name: "sectionLook", command: commands.lookSection, shown: viewport.cutActive},
            {name: "sectionRotate", command: commands.rotate, shown: viewport.cutActive},
            {name: "sectionAlign", command: commands.align, shown: viewport.cutActive},
            {name: "sectionReset", command: commands.resetSection},
            {name: "sceneZoomIn", command: commands.zoomIn},
            {name: "sceneZoomOut", command: commands.zoomOut}
        ]
        onRemoveRequested: index => viewport.viewer.removeModel(index)
    }
    Shared.MeasureControls {
        id: measures
        anchors.fill: parent
        z: 2
        controls: sectionControls
        pill: C.Pill { variant: "view" }
        words: viewport.words
        onFocusRequested: viewport.forceActiveFocus()
    }
    Shared.SectionControls {
        id: sectionControls
        visible: !measures.opened && !viewport.printing
        anchors.fill: parent
        z: 1
        scene: viewport
        fill: Theme.colors.panel
        styleTokens: Theme
        button: C.Button { flat: true }
        numberField: C.NumberField {}
        words: viewport.words
        onGestureStarted: { viewport.forceActiveFocus(); navigation.stop() }
    }
}
