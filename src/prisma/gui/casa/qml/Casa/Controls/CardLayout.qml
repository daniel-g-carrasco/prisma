import QtQuick
import Casa.Theme
Item {
    id: root
    property string title: ""
    // R528: false when something under the head says the title already (the tabs of the cards in a group)
    property bool titleShown: true
    property bool closable: false
    property string closeTip: ""
    property alias headerExtra: extras.data
    // R597, R564: the «?» of the card stands where a section's does, at the right end of its head (before the cross):
    // one place for every «?» of a head. `helpKey` is what it explains, `helpShown` whether the card has one now.
    property string helpKey: ""
    property bool helpShown: helpKey !== ""
    property string helpName: "cardHelp"
    readonly property Item helpAnchor: help
    // R632: the head's row left of the «?» and the cross, where the title stands: a band laid there (the docked cards'
    // tabs, Shell/DockPanel.qml) takes the title's place, and the row is as tall as the taller of the two
    readonly property Item headRow: extras
    default property alias content: body.data
    readonly property Item bodyItem: body
    property bool flush: false
    property string subtitle: ""
    property var job: null
    property alias tools: toolsRow.data
    property alias headRows: extraHead.data
    property alias footRows: foot.data
    readonly property Item flushItem: body
    readonly property real seamY: seam.y
    signal closed()
    // R518: inside an M.Dialog the window is the frame: no ground, no line, no title (the window's), no margins
    property bool bare: false
    readonly property real titleHeight: Math.ceil(Theme.measureText(title, "title").height)
    implicitHeight: bare ? body.childrenRect.height : heading.y + heading.height + body.childrenRect.height + Theme.layout.PAD + ControlMetrics.titleGap
    implicitWidth: Theme.size.READING
    // over the hit area a panel lays on its title to carry it (DockPanel's TitleDrag): what takes a click in the head
    // (the «?» beside the title, the cross) takes it, the title's text lets it through
    // R740: with a margin of its own (a docked card) the title stands on the body's left line too
    readonly property real titleX: ControlMetrics.cardMargin
    // R755 (Daniel 22/11/2026: «non era rispettato il margine tra le linguette in alto e il bordo alto della scheda»):
    // in a card with a margin of its own (a docked card) a band in the head's row (the tabs of a group, the Checks'
    // segments) stands that margin from the card's top, as the body from its sides; the title alone keeps its line
    readonly property real headTop: bodyMargin >= 0 ? bodyMargin : ControlMetrics.titleLine
    // the height of a band a page lays in the head's row by itself (the Checks' segments): the row is as tall, its
    // title on the row's middle
    property real bandHeight: 0
    readonly property real _titlePad: Math.max(0, Math.ceil((Math.max(bandHeight, toolsRow.implicitHeight) - titleHeight) / 2))
    Item { id: heading; parent: root; x: root.titleX; width: parent.width-2*x; z: 2
        y: root.bodyMargin >= 0 && height > root.titleHeight ? root.headTop : ControlMetrics.titleLine-Math.ceil(Math.max(0, height-root.titleHeight)/2)
        visible: !root.bare
        height: !root.bare && (root.title || root.closable || extras.children.length > 1 || toolsRow.implicitWidth > 0) ? Math.max(root.titleHeight, root.bandHeight, extras.implicitHeight, toolsRow.implicitHeight) : 0
        Flow { id: extras; width: Math.max(0, parent.width-(toolsRow.implicitWidth > 0 ? toolsRow.implicitWidth + Theme.space.S : 0)-(root.closable ? close.width+Theme.space.S-4 : 0)
                                           -(help.visible ? help.width+Theme.space.M : 0)); spacing: Theme.space.M
            Label { text: root.title; textStyle: "title"; color: Theme.colors.text; width: Math.min(implicitWidth, extras.width)
                topPadding: root._titlePad; bottomPadding: root._titlePad; height: root.titleHeight + 2 * root._titlePad
                elide: Text.ElideRight; visible: text !== "" && root.titleShown }
        }
        Row { id: toolsRow
            anchors.right: help.visible ? help.left : close.visible ? close.left : parent.right
            anchors.verticalCenter: parent.verticalCenter; spacing: Theme.space.XS
        }
        HelpMark { id: help; objectName: root.helpName; visible: !root.bare && root.helpShown
            x: Math.round((root.closable ? close.x-Theme.space.S : parent.width)-width); y: Math.round((parent.height-height)/2)
            helpKey: root.helpKey; helpPlace: "card" }
        // R632: in the middle of the row (its title's, or the taller band laid in it)
        Button { id: close; objectName: "cardClose"; x: parent.width-width+4; y: (parent.height-height)/2
            visible: root.closable; width: 20; height: 20; padding: 0; flat: true; focusPolicy: Qt.NoFocus
            tip: root.closeTip; Accessible.name: root.closeTip
            contentItem: Icon { name: "control:close"; color: Theme.colors.muted }
            background: Rectangle { radius: Theme.radius.INNER; color: close.hovered ? Theme.colors.hover : "transparent" }
            onClicked: root.closed() }
    }
    // Room between the heading and the body for a band of the user's own (R528: the docked cards' tabs).
    property real bodyTop: 0
    // R637: the same margin between the card's border and its body on the four sides, at the top from the head's row
    // (Shell/DockPanel.qml: ControlMetrics.cardMargin); unset (-1), the card's own padding (Theme.layout.PAD)
    property real bodyMargin: -1
    readonly property real _side: root.bare ? 0 : bodyMargin >= 0 ? bodyMargin : Theme.layout.PAD
    // While an edge of the workspace is dragged the body keeps the size it had (Shell/DockPanel.qml, held): the card
    // follows the pointer and clips it, and what it holds is laid out again once, at the release. Unset (-1), the body
    // follows the card. (Meridiana d338e66f, R37)
    property real bodyWidth: -1
    property real bodyHeight: -1
    Item { id: body; parent: root; x: root.flush ? 0 : root._side
        readonly property bool flushZone: root.flush
        // R704: at the sides and the foot the margin holds the card's line too; under the head's row there is no line,
        // so the margin less that line: the same air on the four sides
        y: root.flush ? seam.y + seam.height : (root.bare ? 0 : heading.height ? heading.y+heading.height+(root.bodyMargin >= 0 ? root.bodyMargin - Theme.line.HAIR : ControlMetrics.titleGap) : root._side) + root.bodyTop
        width: root.bodyWidth >= 0 ? root.bodyWidth : Math.max(0, parent.width-2*x)
        height: root.bodyHeight >= 0 ? root.bodyHeight : Math.max(0, (root.flush ? footLine.y : parent.height-root._side)-y) }

    readonly property bool working: !!job && job.id !== undefined
    property bool showJob: false
    onWorkingChanged: if (!working) showJob = false
    Timer { running: root.working; interval: Theme.motion.SIGN; onTriggered: root.showJob = root.working }
    Column { id: headerStack; parent: root
        x: ControlMetrics.cardMargin; width: Math.max(0, parent.width - 2*x)
        y: heading.height ? heading.y + heading.height + root.bodyTop + Theme.space.XXS : ControlMetrics.headPad + root.bodyTop
        spacing: Theme.space.S
        Label { visible: !root.showJob && text !== ""; text: root.subtitle; width: parent.width
            textStyle: "secondary"; color: Theme.colors.muted; elide: Text.ElideRight }
        Loader { active: root.showJob; visible: active; width: parent.width
            sourceComponent: WorkWords { row: root.job; cancelHost: toolsRow } }
        // never hidden by itself: a row hidden by its parent stays hidden for the column that lays it, so once all
        // were hidden none came back (Quotario 11/12/2026); empty, it is 0 high and the column above skips it
        Column { id: extraHead; width: parent.width; spacing: Theme.space.S }
    }
    Rectangle { id: seam; parent: root; objectName: "cardSeam"
        readonly property bool hasHead: heading.height > 0 || headerStack.implicitHeight > 0
        y: hasHead ? headerStack.y + headerStack.height + ControlMetrics.headPad : 0
        width: parent.width; height: root.flush && (hasHead || root.showJob) ? (root.showJob ? ControlMetrics.progressThread : Theme.line.HAIR) : 0
        color: Theme.colors.line
        Loader { anchors.fill: parent; active: root.showJob
            sourceComponent: ProgressBar { seam: true
                indeterminate: !root.job?.determinate; value: root.job?.fraction || 0 } }
    }
    Rectangle { id: footLine; parent: root; width: parent.width; color: Theme.colors.line
        height: foot.shown ? Theme.line.HAIR : 0
        y: foot.shown ? foot.y - ControlMetrics.headPad - height : parent.height }
    // as the head's rows: never hidden by itself, `shown` while a button in it is
    Row { id: foot; parent: root; readonly property bool shown: implicitWidth > 0; spacing: Theme.space.S
        anchors.right: parent.right; anchors.rightMargin: ControlMetrics.cardMargin
        anchors.bottom: parent.bottom; anchors.bottomMargin: ControlMetrics.headPad }
}
