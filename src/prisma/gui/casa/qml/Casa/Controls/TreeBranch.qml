import QtQuick
import QtQuick.Shapes
import Casa.Theme

// A single silhouette, also where an intermediate twig meets the continuing stem.
Item {
    id: branch
    // One decorative clock per view. Model changes and keyboard focus never
    // wait for it. Reversal starts at the current angle or length. `bare`: the
    // rows came or went at once (no row motion), so a closing has no branch
    // left to retract and the arrow turns back straight away.
    component Motion: Item {
        id: motion
        objectName: "branchMotion"
        property int row: -1
        property int count: 0
        property string key: ""
        property real phase: 0
        property bool opening: false
        readonly property real angle: Math.min(1, phase)
        readonly property real length: Math.max(0, phase - 1)
        readonly property int half: Math.min(90, Math.round(Theme.motion.FAST * 0.7))
        function finish() { part.stop(); row = -1; key = "" }
        function start(index, id, opens, lines, bare) {
            part.stop()
            if (row !== index || key !== id) phase = opens ? 0 : 2
            if (bare && !opens) phase = Math.min(phase, 1)
            key = id; row = index; count = lines; opening = opens
            advance()
        }
        function advance() {
            if (phase === (opening ? 2 : 0)) { finish(); return }
            part.to = opening ? (phase < 1 ? 1 : 2) : (phase > 1 ? 1 : 0)
            part.duration = Math.max(1, Math.round(half * Math.abs(part.to - phase)))
            part.start()
        }
        NumberAnimation {
            id: part
            target: motion; property: "phase"
            easing.type: Theme.motion.EASE
            onFinished: motion.advance()
        }
    }
    objectName: "treeBranch"
    required property bool twig
    required property bool last
    required property color ink
    // One moving edge, from the arrow (step zero) through the children in display order.
    // The row already clips the content to its current height. Keep the final arc intact.
    property real progress: 1
    property int step: 0
    property int steps: 1
    readonly property real revealed: Math.max(0, Math.min(1, progress * steps - step))
    readonly property real line: ControlMetrics.branchLine
    readonly property real bend: Theme.radius.CARD
    implicitWidth: bend + line / 2
    readonly property real dpr: Screen.devicePixelRatio
    // Snap the raster once in content coordinates. Fractional scrolling moves the
    // scene graph, never the SVG viewBox or the contour of a stationary branch.
    property Item scrollContent: null
    // The host's one answer for the place of its scrolled content (ControlMetrics.scrollBase): each contour then walks
    // only up to the content, not every item up to the window, thousands of dependencies fewer when the rows of a
    // branch move (Daniel 18/12/2026, fluidity). Without it the contour walks up to the window.
    property point scrollBase: Qt.point(NaN, NaN)
    readonly property point origin: {
        let left = 0, top = 0, item = branch
        if (scrollContent && !isNaN(scrollBase.x)) {
            for (; item && item !== scrollContent; item = item.parent) { left += item.x; top += item.y }
            if (item) return Qt.point(left + scrollBase.x, top + scrollBase.y)
            left = 0; top = 0; item = branch
        }
        for (; item; item = item.parent) {
            left += item.x
            if (item !== branch.scrollContent) top += item.y
        }
        return Qt.point(left, top)
    }
    // Chevron draws a 20-unit icon snapped at its left edge. Align
    // the centre of the stroke to exactly the same physical pixel grid.
    readonly property real axis: origin.x + line / 2
    readonly property real shift: ControlMetrics.pixelSnap(axis, -ControlMetrics.chevronBox / 2, dpr)
                                  + ControlMetrics.chevronBox / 2
    readonly property real topPx: Math.round(origin.y * dpr)
    readonly property real bottomPx: Math.round((origin.y + height) * dpr)
    readonly property real middle: (topPx + bottomPx) / (2 * dpr) - origin.y
    readonly property real base: middle + line / 2
    readonly property real tangent: middle - bend

    function contour(top, bottom) {
        const w = line, outer = implicitWidth, inner = outer - w
        if (!twig) return "M0 " + top + "H" + w + "V" + bottom + "H0Z"
        // Concentric quarter circles end at their common centre's x: no horizontal tail.
        let path = "M0 " + top + "H" + w + "V" + tangent
                 + "A" + inner + " " + inner + " 0 0 0 " + outer + " " + (base - w)
                 + "A" + w/2 + " " + w/2 + " 0 0 1 " + outer + " " + base
                 + "A" + outer + " " + outer + " 0 0 1 "
        if (last) return path + "0 " + tangent + "Z"
        const join = tangent + Math.sqrt(w * (2 * outer - w))
        return path + w + " " + join + "V" + bottom + "H0Z"
    }

    Loader {
        width: branch.width
        height: branch.height * branch.revealed
        visible: height > 0
        clip: branch.revealed < 1
        sourceComponent: GraphicsInfo.api === GraphicsInfo.Software ? softwareContour : rasterContour
    }
    Component {
        id: softwareContour
        Shape {
            x: branch.shift
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: "transparent"
                fillColor: branch.ink
                PathSvg { path: branch.contour(0, branch.height) }
            }
        }
    }
    // The same contour in the raster's own physical pixels. Its left edge lies a constant fraction into the first
    // pixel column (the stroke is snapped to the arrow's grid) and its twig at half the raster's height, so the drawing
    // depends only on the raster's size, never on where the row stands: every twig of the same height shares one
    // decoded image (Daniel 18/12/2026, «ultra rapide»: each row's own source was decoded again at every opening).
    function pixelContour(left, high) {
        const s = dpr, w = line * s, outer = implicitWidth * s, inner = outer - w
        const q = v => Math.round(v * 1024) / 1024
        const x0 = q(left), x1 = q(left + w), x2 = q(left + outer)
        if (!twig) return "M" + x0 + " 0H" + x1 + "V" + high + "H" + x0 + "Z"
        const middle = high / 2, tangent = q(middle - bend * s), base = q(middle + line / 2 * s)
        const path = "M" + x0 + " 0H" + x1 + "V" + tangent + "A" + q(inner) + " " + q(inner) + " 0 0 0 " + x2 + " " + q(base - w)
                   + "A" + q(w / 2) + " " + q(w / 2) + " 0 0 1 " + x2 + " " + base + "A" + q(outer) + " " + q(outer) + " 0 0 1 "
        if (last) return path + x0 + " " + tangent + "Z"
        return path + x1 + " " + q(tangent + Math.sqrt(w * (2 * outer - w))) + "V" + high + "H" + x0 + "Z"
    }
    // the raster's place on the physical pixel grid, with one transparent column at either side
    readonly property real leftPx: Math.floor((origin.x + shift) * dpr) - 1
    readonly property int pixelsWide: Math.ceil((origin.x + shift + width + line / 2) * dpr) - leftPx + 1
    readonly property int pixelsHigh: Math.max(1, bottomPx - topPx)
    function raster() {
        if (height <= 0) return ""
        const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + pixelsWide + '" height="' + pixelsHigh
                  + '" viewBox="0 0 ' + pixelsWide + ' ' + pixelsHigh + '"><path fill="' + ink + '" d="'
                  + pixelContour((origin.x + shift) * dpr - leftPx, pixelsHigh) + '"/></svg>'
        return "data:image/svg+xml," + encodeURIComponent(svg)
    }
    Component {
        id: rasterContour
        Item {
            Image {
                x: branch.leftPx / branch.dpr - branch.origin.x
                y: branch.topPx / branch.dpr - branch.origin.y
                width: branch.pixelsWide / branch.dpr
                height: branch.pixelsHigh / branch.dpr
                smooth: false
                source: branch.raster()
            }
        }
    }
}
