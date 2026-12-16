import QtQuick
import Casa.Theme

// Animate only the group's opacity. Qt's animation clock accounts for elapsed time
// even when layout or a late frame takes more than one refresh interval.
QtObject {
    id: root
    property real shown: 0
    property NumberAnimation fade: NumberAnimation {
        target: root; property: "shown"
        from: 0; to: 1
        duration: Theme.motion.FAST
        easing.type: Theme.motion.EASE
    }
    function start() {
        stop()
        if (Theme.reducedMotion) shown = 1
        else fade.start()
    }
    function stop() { fade.stop(); shown = 0 }
    property Connections motion: Connections {
        target: Theme
        function onReducedMotionChanged() {
            if (Theme.reducedMotion && root.fade.running) root.fade.complete()
        }
    }
}
