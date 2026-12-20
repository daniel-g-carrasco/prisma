// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import Casa.Theme
import Scene3D as Shared

// Default Casa input surface. Editing hosts can feed SceneNavigation directly.
Shared.SceneNavigation {
    id: input
    required property var preferences
    required property var configuration
    readonly property var settings: Object.assign({}, configuration.defaults, preferences.values)
    styles: configuration.styles
    navigationStyle: settings.navigation
    orbitMode: settings.orbit
    pivotMode: settings.pivot
    pivotHint: settings.pivot_hint
    reducedMotion: Theme.reducedMotion
    duration: Theme.motion.SLOW
    anchors.fill: parent

    MouseArea {
        objectName: "sceneInput"
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        hoverEnabled: true
        cursorShape: input.spaceHeld ? (pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor) : Qt.ArrowCursor
        onPressed: mouse => {
            input.scene.forceActiveFocus()
            input.begin(mouse)
        }
        onPositionChanged: mouse => input.move(mouse)
        onReleased: mouse => input.release(mouse)
        onDoubleClicked: mouse => input.doubleClick(mouse)
        onWheel: wheel => input.scroll(wheel)
        onCanceled: input.reset()
        onExited: input.hintPoint = null
    }
}
