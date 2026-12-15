# Casa source provenance

Source snapshot: `d9d62ec96c2f4b2008c03128fe70bc6a73e63245`.
The reference blobs and the patches for Python and resources are in `tests/casa/source-snapshot.zip`.
`kit-sources.json` records origins, fingerprints, licences and transformations.
Run the checks with `python -I tools/check_telaio.py`.

<!-- Controls/Card.qml -->
### Controls/Card.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Card.qml
+++ Controls/Card.qml
@@ -3 +3 @@
-Rectangle {
+Surface {
@@ -5,18 +5,31 @@
-    property string title: ""
-    // R528: false when something under the head says the title already (the tabs of the cards in a group)
-    property bool titleShown: true
-    property bool closable: false
-    property string closeTip: ""
-    property alias headerExtra: extras.data
-    // R597, R564: the «?» of the card stands where a section's does, at the right end of its head (before the cross):
-    // one place for every «?» of a head. `helpKey` is what it explains, `helpShown` whether the card has one now.
-    property string helpKey: ""
-    property bool helpShown: helpKey !== ""
-    property string helpName: "cardHelp"
-    readonly property Item helpAnchor: help
-    // R632: the head's row left of the «?» and the cross, where the title stands: a band laid there (the docked cards'
-    // tabs, Shell/DockPanel.qml) takes the title's place, and the row is as tall as the taller of the two
-    readonly property Item headRow: extras
-    default property alias content: body.data
-    property alias contentItem: body
-    // The frame can animate independently from a layout prepared at its destination size.
+    property alias title: face.title
+    property alias titleShown: face.titleShown
+    property alias closable: face.closable
+    property alias closeTip: face.closeTip
+    property alias headerExtra: face.headerExtra
+    property alias helpKey: face.helpKey
+    property alias helpShown: face.helpShown
+    property alias helpName: face.helpName
+    property alias helpAnchor: face.helpAnchor
+    property alias headRow: face.headRow
+    property alias bare: face.bare
+    property alias titleHeight: face.titleHeight
+    property alias titleX: face.titleX
+    property alias headTop: face.headTop
+    property alias bandHeight: face.bandHeight
+    property alias bodyTop: face.bodyTop
+    property alias bodyMargin: face.bodyMargin
+    property alias bodyWidth: face.bodyWidth
+    property alias bodyHeight: face.bodyHeight
+    property alias flush: face.flush
+    property alias subtitle: face.subtitle
+    property alias headRows: face.headRows
+    property alias footRows: face.footRows
+    property alias tools: face.tools
+    property alias job: face.job
+    property alias flushItem: face.flushItem
+    property alias seamY: face.seamY
+    default property alias content: face.content
+    contentItem: face.bodyItem
+    contentHost: face
+    readonly property Item faceItem: face
@@ -25,2 +37,0 @@
-    readonly property Item faceItem: face
-    Item { id: face; parent: root; z: 2; width: root.layoutWidth; height: root.layoutHeight }
@@ -28,2 +39 @@
-    // R518: inside an M.Dialog the window is the frame: no ground, no line, no title (the window's), no margins
-    property bool bare: false
+    keepMaskOnResize: flush
@@ -31 +40,0 @@
-    radius: Theme.radius.CARD
@@ -34,37 +43,4 @@
-    readonly property real titleHeight: Math.ceil(Theme.measureText(title, "title").height)
-    implicitHeight: bare ? body.childrenRect.height : heading.y + heading.height + body.childrenRect.height + Theme.layout.PAD + 5
-    implicitWidth: Theme.size.READING
-    // over the hit area a panel lays on its title to carry it (DockPanel's TitleDrag): what takes a click in the head
-    // (the «?» beside the title, the cross) takes it, the title's text lets it through
-    // R632: a band taller than the title (the docked cards' tabs) keeps the row's middle where the title's is, so the
-    // tabs stand as high as the Checks' own segments in their head (ChecksPage, toolsRow)
-    Item { id: heading; parent: face; x: Theme.layout.TITLE_X; y: 9-Math.ceil(Math.max(0, height-root.titleHeight)/2); width: parent.width-2*x; z: 2
-        visible: !root.bare
-        height: !root.bare && (root.title || root.closable || extras.children.length > 1) ? Math.max(root.titleHeight, extras.implicitHeight) : 0
-        Flow { id: extras; width: Math.max(0, parent.width-(root.closable ? close.width+Theme.space.S-4 : 0)
-                                           -(help.visible ? help.width+Theme.space.M : 0)); spacing: Theme.space.M
-            Label { text: root.title; textStyle: "title"; color: Theme.colors.text; width: Math.min(implicitWidth, extras.width)
-                height: root.titleHeight; elide: Text.ElideRight; visible: text !== "" && root.titleShown }
-        }
-        HelpMark { id: help; objectName: root.helpName; visible: !root.bare && root.helpShown
-            x: Math.round((root.closable ? close.x-Theme.space.S : parent.width)-width); y: Math.round((parent.height-height)/2)
-            helpKey: root.helpKey; helpPlace: "card" }
-        // R632: in the middle of the row (its title's, or the taller band laid in it)
-        Button { id: close; objectName: "cardClose"; x: parent.width-width+4; y: (parent.height-height)/2
-            visible: root.closable; width: 20; height: 20; padding: 0; flat: true; focusPolicy: Qt.NoFocus
-            tip: root.closeTip; Accessible.name: root.closeTip
-            contentItem: Icon { name: "control:close"; color: Theme.colors.muted }
-            background: Rectangle { radius: Theme.radius.INNER; color: close.hovered ? Theme.colors.hover : "transparent" }
-            onClicked: root.closed() }
-    }
-    // Room between the heading and the body for a band of the user's own (R528: the docked cards' tabs).
-    property real bodyTop: 0
-    // R637: the same margin between the card's border and its body on the four sides, at the top from the head's row
-    // (Shell/DockPanel.qml: ControlMetrics.cardMargin); unset (-1), the card's own padding (Theme.layout.PAD)
-    property real bodyMargin: -1
-    readonly property real _side: root.bare ? 0 : bodyMargin >= 0 ? bodyMargin : Theme.layout.PAD
-    Item { id: body; parent: face; x: root._side
-        // R704: at the sides and the foot the margin holds the card's line too; under the head's row there is no line,
-        // so the margin less that line: the same air on the four sides
-        y: (root.bare ? 0 : heading.height ? heading.y+heading.height+(root.bodyMargin >= 0 ? root.bodyMargin - root.border.width : 5) : root._side) + root.bodyTop
-        width: Math.max(0, parent.width-2*x); height: Math.max(0, parent.height-y-root._side) }
+    implicitWidth: face.implicitWidth
+    implicitHeight: face.implicitHeight
+    CardLayout { id: face; parent: root.clippingItem; z: 2
+        width: root.layoutWidth; height: root.layoutHeight; onClosed: root.closed() }
```

<!-- Controls/CellText.qml -->
### Controls/CellText.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/TextArea.qml
+++ Controls/CellText.qml
@@ -2 +1,0 @@
-import QtQuick.Controls as C
@@ -6,46 +5,77 @@
-// R21-F2: the field of many lines, on M.TextField's metrics (its ground, its radius, its focus and hover borders, its
-// paddings, its colours and its placeholder); `bare` draws no ground, for a long text read in a page (a manual, a
-// preview, a command to copy). It grows with its text; a page that must keep it in a given room puts it in an
-// M.ScrollPage, with `follow` so the page keeps the cursor in view while one writes.
-T.TextArea {
-    id: root
-    property alias textActions: textCommands
-    TextActions { id: textCommands; editor: root }
-    function handleTextKey(event) { if (textKeys.handle(event)) C.ContextMenu.menu.popup(root, 0, root.height) }
-    TextKeys { id: textKeys; editor: root; actions: textCommands; enabled: root.textKeysEnabled }
-    property bool textKeysEnabled: true
-    Keys.forwardTo: [textKeys]
-
-    C.ContextMenu.menu: TextMenu { actions: textCommands }
-    function openTextMenu(x, y) { const menu = C.ContextMenu.menu; if (!menu.visible) menu.popup(root, x, y) }
-    onPressAndHold: event => root.openTextMenu(event.x, event.y)
-
-    Loader { active: textCommands.pasteError !== ""
-        sourceComponent: ToolTip { parent: root; text: textCommands.pasteError; visible: root.hovered } }
-    property bool invalid: false
-    property bool bare: false
-    implicitWidth: Theme.size.READING / 2
-    implicitHeight: Math.max(bare ? 0 : Theme.size.CONTROL, contentHeight + topPadding + bottomPadding)
-    padding: Theme.space.M
-    leftPadding: bare ? 0 : padding + 2
-    rightPadding: bare ? 0 : padding + 2
-    topPadding: bare ? 0 : Theme.space.XS
-    bottomPadding: bare ? 0 : Theme.space.XS
-    font.family: Theme.fontFamily
-    font.pixelSize: Theme.text.body.size
-    color: enabled ? Theme.colors.text : Theme.disabledText
-    selectionColor: Theme.colors.select_bg
-    selectedTextColor: Theme.colors.select_fg
-    placeholderTextColor: Theme.colors.muted
-    wrapMode: TextEdit.Wrap
-    selectByMouse: true
-    selectByKeyboard: true
-    persistentSelection: textCommands.menuActive
-    hoverEnabled: true
-    renderType: TextEdit.NativeRendering
-    focusPolicy: readOnly ? Qt.ClickFocus : Qt.StrongFocus
-    Label { x: root.leftPadding; y: root.topPadding; width: root.availableWidth
-        text: root.placeholderText; color: root.placeholderTextColor; visible: !root.length && !root.preeditText; wrapMode: Text.Wrap }
-    background: Rectangle { visible: !root.bare; color: Theme.colors.field; radius: Theme.radius.CONTROL
-        border.width: Theme.focusRing(root) ? Theme.line.FOCUS : Theme.line.HAIR
-        border.color: !root.enabled ? "transparent" : (root.invalid || textCommands.pasteError !== "") ? Theme.colors.danger : Theme.focusRing(root) ? Theme.colors.focus : root.hovered ? Theme.colors.field_line : "transparent" }
+// Exactly one field over the original cell, never a popup: read-only to read and copy a cell's whole text, writable in
+// a column the host declares editable (DataTable.editable, 21/11/2026, Quotario modifying a bill): Enter commits, Esc
+// cancels, Tab commits and goes to the next editable cell; the host may refuse the value and say why (`reason`).
+Flickable {
+    id: editor
+    Component.onCompleted: ControlMetrics.watchTouchpad(this)
+    property alias text: field.text
+    property alias font: field.font
+    property alias selectedText: field.selectedText
+    property alias field: field
+    property color backgroundColor: Theme.colors.card
+    property real lead: 8
+    property bool litSide: false
+    property real litInset: 0
+    property bool editing: false
+    // the text where the cell had it (Daniel 21/11/2026: opened on a long text the words jumped: 4 px at the top, the
+    // whole text wrapped in the row's height and scrolled to the word): the cell's top, its alignment; the field as tall
+    // as its text while it is open (DataTable.openText)
+    property real textTop: 4
+    property bool alignRight: false
+    property string reason: ""
+    signal dismissed()
+    signal committed(bool onward)
+    signal focusLeft()
+    signal changed()
+    onVisibleChanged: changed()
+    onContentYChanged: changed()
+    clip: true
+    contentWidth: width
+    contentHeight: Math.max(height, field.contentHeight+2*textTop)
+    objectName: "cellText"
+    function open(position) {
+        field.forceActiveFocus()
+        field.cursorPosition = Math.min(position, field.length)
+        field.selectWord()
+        field.ensureVisible()
+    }
+    Rectangle { parent: editor; anchors.fill: parent; color: editor.backgroundColor; z: -1 }
+    T.TextArea {
+        id: field
+        objectName: "cellTextField"
+        width: editor.width; height: Math.max(editor.height, contentHeight+2*editor.textTop)
+        padding: 0; leftPadding: editor.lead; rightPadding: 8; topPadding: editor.textTop; bottomPadding: editor.textTop
+        horizontalAlignment: editor.alignRight ? TextEdit.AlignRight : TextEdit.AlignLeft
+        readOnly: !editor.editing; selectByMouse: true; persistentSelection: true
+        wrapMode: TextEdit.Wrap
+        textFormat: TextEdit.PlainText
+        color: Theme.colors.text
+        selectionColor: Theme.colors.accent
+        background: null
+        function ensureVisible() {
+            if (cursorRectangle.y < editor.contentY) editor.contentY = cursorRectangle.y
+            if (cursorRectangle.y+cursorRectangle.height > editor.contentY+editor.height)
+                editor.contentY = cursorRectangle.y+cursorRectangle.height-editor.height
+        }
+        onCursorRectangleChanged: ensureVisible()
+        onTextChanged: { editor.changed(); if (editor.editing) editor.reason = "" }
+        onSelectionStartChanged: editor.changed()
+        onSelectionEndChanged: editor.changed()
+        onActiveFocusChanged: if (!activeFocus && editor.visible) editor.focusLeft()
+        // Esc and Enter close the field here first, before the window's Esc (as ChecksPage.qml in Meridiana)
+        Keys.onShortcutOverride: event => {
+            event.accepted = event.key === Qt.Key_Escape || event.key === Qt.Key_Return || event.key === Qt.Key_Enter
+                || editor.editing && event.key === Qt.Key_Tab
+        }
+        Keys.onPressed: event => {
+            const enter = event.key === Qt.Key_Return || event.key === Qt.Key_Enter
+            if (editor.editing && (enter && !(event.modifiers & Qt.ShiftModifier) || event.key === Qt.Key_Tab)) {
+                editor.committed(event.key === Qt.Key_Tab); event.accepted = true
+            } else if (event.key === Qt.Key_Escape || !editor.editing && enter) {
+                editor.dismissed(); event.accepted = true
+            }
+        }
+    }
+    // the host's reason for refusing the value, under the field, until the text changes
+    ToolTip { parent: editor; objectName: "cellTextReason"; text: editor.reason; visible: editor.visible && editor.reason !== "" }
+    Rectangle { parent: editor; x: editor.litInset; width: 3; height: parent.height; color: Theme.colors.accent; visible: editor.litSide; z: 1 }
```

<!-- Controls/ColorSwatch.qml -->
### Controls/ColorSwatch.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ColorSwatch.qml
+++ Controls/ColorSwatch.qml
@@ -4 +4 @@
-// A string or series colour, with its border on whole device pixels.
+// A series colour, with its border on whole device pixels.
```

<!-- Controls/ComboList.qml -->
### Controls/ComboList.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ComboList.qml
+++ Controls/ComboList.qml
@@ -67,0 +68 @@
+            textElide: Text.ElideMiddle; tip: textCut ? text : ""
@@ -72,0 +74,2 @@
+
+// R658: inherits its single Surface from Popup.
```

<!-- Controls/ControlMetrics.qml -->
### Controls/ControlMetrics.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ControlMetrics.qml
+++ Controls/ControlMetrics.qml
@@ -3,0 +4 @@
+
@@ -4,0 +6,9 @@
+    // a menu of the kit about to open, with what it hangs from (Menu.qml): a note open elsewhere closes, as for a click
+    // outside, also when the menu came from the keys (Daniel 27/11/2026, NotePopup)
+    signal menuOpening(var opener)
+    readonly property real inset: Theme.space.S
+    readonly property var pageSize: ({properties: {width: 380, height: 700}})
+    readonly property real pageLeast: Theme.size.READING
+    readonly property var dialogSize: ({message: {width: 640}, compare: {width: 900, height: 660},
+        file: {shortcuts: [640, 560], update: [520, 0], report_bug: [680, 640], about: [600, 0], other: [560, 0]}})
+
@@ -16,13 +26,14 @@
-    // R502: the margin between a container's edge and what is inside it, the same on every side that has one: the
-    // phase tab around its number's disc and its name (the disc is as far from the tab's top, (32 - 20) / 2), the
-    // hover of a tab around the same, the card of the bar of the tools around its first tool and the summary at its
-    // right. The compact tracks keep their own, already the same on every side: the plan's view bar 3 (ViewBar.qml),
-    // the segments 2 (Segments.qml).
-    readonly property real inset: Theme.space.S
-    // R582 (Daniel 11/11/2026: «ci sono dei problemi nel centramento del testo in queste caselle di input… vorrei che
-    // questi elementi siano generalizzati e comuni»): the one line of text in a field (M.TextField and the controls made
-    // on it, M.NumberField and its unit, M.ComboBox, the hint of an empty field, M.OverlayField) stands with its
-    // capitals and digits on the field's middle, at every size of the text: the baseline at (height + cap height) / 2,
-    // on a whole pixel of the screen (dpr: the item's Screen.devicePixelRatio, 1 when not given). Qt's AlignVCenter centres the line's box (ascent and descent), which put the hint of an empty
-    // field 1.5 px over the text of a filled one. The text starts fieldInset from the field's left edge in all of them
-    // (the combo and the number started 2 px before the text field).
+    readonly property real viewButton: 27
+    readonly property real viewArrow: Theme.space.XL
+    // A row command and its split variant share the same leading square.
+    // In a table the compact tools leave air above and below their hit target.
+    readonly property real rowButtonMargin: Theme.space.XXS
+    readonly property real rowButtonSide: Theme.icon.CONTROL + 2 * Theme.space.XS
+    function rowButtonHeight(rowHeight) {
+        return Math.max(0, Math.min(rowButtonSide, rowHeight - 2 * rowButtonMargin))
+    }
+    function rowCommandWidth(available) {
+        return Math.max(0, Math.min(rowButtonSide, available - viewArrow))
+    }
+    function rowButtonTop(rowHeight) { return (rowHeight - rowButtonHeight(rowHeight)) / 2 }
+    readonly property real viewPlainWidth: 19 + 2 * Theme.space.S
@@ -30,4 +40,0 @@
-    // R592 (Daniel 11/11/2026, «due segni, due significati»): the full arrow of what chooses a value (M.Arrow), rows
-    // of whole pixels, arrowDepth deep, in a box 2 x arrowDepth wide: 4 keeps the box whole pixels at every quarter of
-    // scale (the triangle is 7 x 4 at 100 %); the open arrow of what opens a section (M.Chevron), the project tree's
-    // drawing on its chevronBox
@@ -34,0 +42 @@
+    readonly property real branchLine: 1.5
@@ -36,3 +44,115 @@
-    // where a drawing goes so that it starts on a whole pixel of the screen: `local` in its item, the item at `scene`
-    // in the window (mapToItem(null, 0, 0)), dpr the screen's ratio. A drawing of whole pixels started half a pixel
-    // off is either blurred or one pixel lopsided (at 125 % the full arrow's rows fell one on each side).
+    // where the open arrow's point ends below the top of its box, its round end included (controls.py draws it
+    // down to 12.5 of 20 units with a 1.5 line): a line that leaves the point starts here (DataCell's twigs)
+    readonly property real chevronTip: chevronBox * 13.25 / 20
+    readonly property var previewForm: ({formWidth: 350, previewWidth: 390, stackedBelow: 600, previewHeight: 340})
+    readonly property real previewDialogWidth: previewForm.formWidth + previewForm.previewWidth + Theme.space.S + 2 * dialogPad
+    readonly property real dialogPad: Theme.space.XL
+    readonly property real dialogGap: Theme.space.M
+    readonly property real dialogButtonGap: Theme.space.M
+    readonly property real dialogEdge: 16
+    readonly property real dialogHold: 2 * Theme.size.CONTROL
+    readonly property real dialogGrip: Theme.space.S
+    readonly property var dialogLeast: ({width: dialogWidth.narrow, body: 3 * Theme.size.CONTROL})
+    readonly property real workPhase: 200
+    readonly property real progressThread: Theme.line.FOCUS
+    readonly property real progressGap: Theme.space.XS
+    readonly property var dialogWidth: ({narrow: 420, normal: 560, wide: 720, page: 1200})
+    readonly property real scrollLane: Theme.size.SCROLLBAR
+    readonly property real scrollGap: Theme.space.XXS
+    // GTK 4 GtkScrolledWindow (surface units), GtkEventControllerScroll (velocity history).
+    readonly property bool linux: !!wheelClock && wheelClock.linux
+    readonly property bool touchpad: linux && !!wheelClock && wheelClock.touchpad
+    readonly property real touchpadScale: touchpad ? 2.5 : 1
+    readonly property int touchpadHistory: linux ? 150 : coastWithin
+    readonly property Component scrollingMaker: Component { Scrolling { } }
+    function watchTouchpad(view) {
+        if (linux) return scrollingMaker.createObject(view, {flickable: view, touchpadOnly: true})
+        return null
+    }
+    // R654, R741: how far a notch of the wheel (15 degrees) scrolls every area (Scrolling.qml): the system's lines a
+    // notch (Windows' setting, 3 by default) times wheelLine, what Qt's Flickable did over its content (measured
+    // 15/11/2026 and 22/11/2026, Qt 6.12: 72 px at 3 lines, 96 px at 4 on Daniel's PC)
+    readonly property real wheelLine: 24
+    readonly property real wheelNotch: Qt.styleHints.wheelScrollLines * wheelLine
+    // R741: the slowing down after a flick and after the touchpad's fingers leave, px/s², and the fastest flick, px/s
+    // (Qt's own, measured 22/11/2026); the fingers go on only if they moved in the last coastWithin ms at
+    // coastMinimum px/s at least (stopped, then lifted: the content stays)
+    readonly property real flickDeceleration: 1500
+    readonly property real flickMaximum: 2500
+    readonly property real coastWithin: 100
+    readonly property real coastMinimum: 100
+    // R752: the coast after the touchpad's fingers slows down as GTK's (gtkscrolledwindow.c, DECELERATION_FRICTION):
+    // the speed falls as e^(-coastFriction t), the content goes speed / coastFriction further and seems still after
+    // about 1.5 s (measured against GTK 4 on lucciola, 22/11/2026: 0.21, 0.47, 0.64, 0.84, 0.96 of the way at 57, 157,
+    // 257, 457, 785 ms; e^(-4t) gives 0.20, 0.47, 0.64, 0.84, 0.96)
+    readonly property real coastFriction: 4
+    readonly property real titleLine: Theme.space.M + Theme.line.HAIR
+    readonly property real titleGap: Theme.space.XS + Theme.line.HAIR
+    readonly property real headPad: Theme.space.M
+    readonly property real cardMargin: Theme.space.L + Theme.line.HAIR
+    // every bar's thumb (ScrollBar): at rest and under the pointer. GNOME (libadwaita 1.8) has 3 and 8 px: 4 keeps
+    // the thumb on whole pixels, the same air at its two sides, in the 10 px lane and in a card's margin (R704)
+    readonly property real marginThumb: Theme.space.XS
+    readonly property real marginThumbHover: Theme.space.M
+    readonly property real panelGap: Theme.space.S
+    readonly property real heldShare: 1 / 4
+    readonly property real menuPad: Theme.space.XS
+    readonly property real menuItemRadius: Theme.radius.INNER
+    readonly property real menuItemPadV: Theme.space.S
+    readonly property real menuInset: Theme.space.L
+    readonly property real menuItemPadH: menuInset - menuPad
+    // a row of a tree or a list (20/11/2026): a menu entry's shape, menuPad in from the sides with its radius, chosen
+    // in select_bg and lit in hover under the pointer; the tables keep their band across the columns
+    readonly property real rowInset: menuPad
+    // The edges (Daniel 21/11/2026, Quotario's Categories: «grossi problemi ad avere margini simmetrici e armonizzati...
+    // armonizziamoli e centralizziamoli»), one rule for every card, panel and page: what a body holds stands on its two
+    // lines, cardMargin in from the border: a field, a button, the lit row of a list or a tree without a frame of its
+    // own (rowGround). In a row the words and the marks start rowPad in from its ground, the figures end rowPad before
+    // it. A bar scrolls beside what it scrolls, never over it: in the card's margin for a body without a frame
+    // (ScrollBar.inMargin), in its lane (scrollLane) inside a frame, scrollBreath past the last column of a table.
+    // Every lane of a bar takes the ground of the band beside it (a table's heading, its totals): never a strip of the
+    // content's ground inside a band (tests/casa/test_lanes_ground.py).
+    readonly property real rowPad: rowInset + Theme.space.S
+    // Inner gradients for scrolling edges (EdgeFades). Level 0 keeps the base libadwaita tint and depth.
+    // Levels 1 and 2 make the gradient more visible (Daniel 21/11/2026).
+    property int shadeLevel: 1
+    // an edge of the workbench or a divider is being dragged (Shell/Workbench.qml): what costs and does not follow the
+    // width by itself (a DataTable's heights and wrapped texts) waits for the release
+    property bool resizing: false
+    readonly property real shadeStrength: [1, 1.8, 2.6][shadeLevel]
+    readonly property real shadeDepth: [4, 6, 8][shadeLevel]
+    readonly property real scrollBreath: Theme.space.S
+    function rowGround(framed) { return framed ? rowInset : 0 }
+    readonly property real rowRadius: menuItemRadius
+    function rowFill(chosen, hovered, enabled) {
+        return chosen ? Theme.colors.select_bg : hovered && enabled ? Theme.colors.hover : "transparent"
+    }
+    readonly property real menuCheck: Theme.space.L
+    readonly property real menuColumnGap: Theme.space.XXL
+    readonly property real menuWide: 620
+    readonly property real menuTall: 420
+    readonly property real reboundReach: Theme.space.L
+    readonly property int growLines: 6
+    readonly property real viewMark: 20
+    readonly property real helpMark: 20
+    readonly property real focusGrow: 6
+    readonly property real pixelEpsilon: 1 / 64
+    readonly property real helpBubble: 264
+    readonly property real helpExamples: 420
+    // a note on a thing of the window (NotePopup): a little wider than the help, for a few lines of writing
+    readonly property real noteBubble: 320
+    readonly property real helpFoot: Theme.space.XS
+    readonly property int helpLines: 8
+    readonly property real pointer: 10
+    readonly property real toolPad: Theme.space.XS + 1
+    readonly property int menuReveal: 140
+    readonly property real menuSlide: 6
+    readonly property real menuStepMax: .15
+    readonly property int tipEnter: 90
+    readonly property int tipExit: 60
+    readonly property int tipDelay: 700
+    readonly property real tipRight: 2
+    readonly property real tipBelow: 21
+    readonly property real tipAbove: 4
+    readonly property real tipEdge: Theme.space.S
+    readonly property real tipGap: Theme.space.XS
@@ -46,237 +165,0 @@
-    // R518 (Daniel 07/11/2026: «le finestre non sono congruenti… quella della stringatura in automatico non ha gli stessi
-    // margini che hanno le altre. Possibile che sia difficile centralizzare queste impostazioni?»): every window of the
-    // program is an M.Dialog, with these and no margins of its own. The same margin on the four sides of the frame (the
-    // title on the top one, the buttons on the bottom and right ones), one gap between the title, the sections and the
-    // bar of the buttons, one between the buttons; the widths a window takes, never closer than dialogEdge to the
-    // window's sides.
-    readonly property real dialogPad: Theme.space.XL
-    readonly property real dialogGap: Theme.space.M
-    readonly property real dialogButtonGap: Theme.space.M
-    readonly property real dialogEdge: 16
-    // R628 (Daniel 15/11/2026, the catalogue: «non posso ridimensionarlo, e inoltre me lo fa spostare solo all'interno
-    // di un ristrettissimo range di movimento»): a window moves anywhere over the program's window and may pass its
-    // sides, but always keeps dialogHold of its head inside it on every side (its head never above the top), so it can
-    // be taken again; its sides and corners take the pointer dialogGrip deep inside its frame (the corners twice as
-    // much), within the margin dialogPad, clear of the controls and of the body's scroll bar, centred in that margin
-    // (the bar's lane 10 in 16 leaves 3 a side, its thumb narrower: the grip of 6 touches the lane, not the thumb).
-    // Made smaller by hand it keeps its head, its foot and dialogLeast.body of its body (the body scrolls), and at least
-    // dialogLeast.width or its row of buttons
-    readonly property real dialogHold: 2 * Theme.size.CONTROL
-    readonly property real dialogGrip: Theme.space.S
-    readonly property var dialogLeast: ({width: dialogWidth.narrow, body: 3 * Theme.size.CONTROL})
-    // R607: the column of a job's phase in its row (M.WorkRow): fixed, so the bar and the percentage stay where they are
-    // when the phase changes; in the import's window (680) it leaves the bar about twice Theme.size.PROGRESS
-    readonly property real workPhase: 200
-    // R607: the thread of a job's progress (M.ProgressBar), as thick as the focus' line; the words above it (M.WorkRow)
-    // stand this far from it
-    readonly property real progressThread: Theme.line.FOCUS
-    readonly property real progressGap: Theme.space.XS
-    // R607: the parts the windows of File drew with numbers of their own, the same numbers: the IFC model's preview and
-    // a Revit file's, the label column of what was read, the canopy's form beside its preview (and the preview's sizes)
-    readonly property var dialogParts: ({ifcPreview: 220, rvtPreview: 128, factLabel: 96, sideForm: 340,
-                                         geometry: {width: 320, height: 240, least: 300}})
-    readonly property var dialogWidth: ({narrow: 420, normal: 560, wide: 720, page: 1200})
-    // R586: the windows that ask a size of their own (M.Dialog's implicitWidth and implicitHeight; a height of 0 is
-    // their content's), each under its name, the same numbers they wrote before; `file` the windows of File by kind
-    // (Dialogs/DialogWindow.qml, [width, height])
-    readonly property var dialogSize: ({dxf: {width: 600}, mapKey: {width: 480}, relayout: {width: 440},
-        placeOverlap: {width: 520}, placeCoordinates: {width: 560}, mapSources: {width: 920, height: 800},
-        pvsystReview: {width: 600}, catalog: {width: 1280, height: 820}, storage: {width: 620, height: 720},
-        sizing: {width: 420}, groups: {height: 540}, datasheet: {width: 660, height: 640}, variant: {width: 520},
-        message: {width: 640}, compare: {width: 900, height: 660}, sceneRename: {width: 360}, fileCatalog: {height: 800},
-        file: {shortcuts: [640, 560], update: [520, 0], pvsyst: [720, 0], ifc: [680, 0], template: [344, 590],
-               canopy: [760, 548], "canopy-layout": [440, 0], site: [640, 600], report_bug: [640, 640], about: [560, 0],
-               registry: [720, 640], new: [720, 640], other: [720, 0]}})
-    // R520 (Daniel 07/11/2026: «nelle tabelle e nella scelta inverter succede che la barra per lo scrolling si
-    // sovrapponga ai contenuti»): the scroll bar's lane, at the right of every list, table and page that scrolls: the
-    // content ends before it, the bar is drawn in it and never over a text or a column. Its width is the bar's room of
-    // R100 (Theme.size.SCROLLBAR), the gap between the content's end and the lane scrollGap.
-    readonly property real scrollLane: Theme.size.SCROLLBAR
-    readonly property real scrollGap: Theme.space.XXS
-    // R654: how far a notch of the wheel (15 degrees) scrolls a list when the pointer is over its scroll bar: what Qt's
-    // Flickable does over its content (measured 15/11/2026, Qt 6.12: 72 px)
-    readonly property real wheelNotch: 72
-    // R631 (Daniel 15/11/2026: «come mai i margini della scheda destra, con il posizionamento della barra di
-    // scorrimento, sono molto diversi da quella in Impianto? dove sarebbe l'armonizzazione e la centralizzazione
-    // richiesta?»): the body of every side panel is one M.PanelPage, the one scroll of the panel with its bar at the
-    // card's right, panelGap between two sections (as Properties).
-    // R637 (Daniel 15/11/2026: «non mi piace che il margine sotto e sopra, e i margini laterali non siano della stessa
-    // dimensione, preferisco l'approccio salvaspazio del margine basso. Anche nelle altre schede»): every docked card
-    // (Shell/DockPanel.qml: the side panels, Project, Checks) keeps cardMargin between its border and what it holds, on
-    // the four sides; at the top from its head's row. Until R637 the side panels had 22 at the sides, 11 under the head
-    // and 14 at the foot (8 of the card and 6 of the page's air), Project 12 / 11 / 238 rows / 6, Checks 17 / 47 / 26 /
-    // 14: the foot's 14 is no step of Theme.space, so the step under it, 12. The scroll bar of what fills a card stands
-    // in the margin at its right, as wide as the margin (where the pointer takes it), its thumb centred
-    // (M.ScrollBar.inMargin).
-    // R704 (Daniel 17/11/2026: «non era meglio ampliare l'aria di 1 px?», «pixel d'aria ok»): the card's own line takes
-    // the outermost HAIR of the margin, so the margin is Theme.space.L of air plus that line: 12 of air on the four
-    // sides, and the scroll bar's thumb (4 at rest, 6 under the pointer) centred in it at every scale (1, 1,25, 2, 2,5)
-    readonly property real cardMargin: Theme.space.L + Theme.line.HAIR
-    // R655 (Daniel 15/11/2026, the thumb in the cards' margin, variant 3 of his board: «anche la 3 è carina e il suo
-    // stesso ingrandimento è un hover»): marginThumb wide at rest, marginThumbHover under the pointer and while
-    // dragged, centred in the margin (4 and 4, then 3 and 3); the same two numbers give his variant 2 (4 always).
-    // The other bars keep Theme.size.THUMB.
-    readonly property real marginThumb: Theme.space.XS
-    readonly property real marginThumbHover: Theme.size.THUMB
-    readonly property real panelGap: Theme.space.S
-    // R633: the heads of a side panel's sections held at the top of its page while it scrolls take at most this share
-    // of the page's height, and those held at the bottom as much (HeldHeads.qml): the content always has the rest
-    readonly property real heldShare: 1 / 4
-    // R525 (Daniel 07/11/2026: «l'hover nel menu a comparsa nella stringatura automatica non è quello grigio con angoli
-    // arrotondati che c'è altrove… centralizza il centralizzabile»): every list that drops (M.Menu, M.ComboBox and the
-    // controls made on it, the catalogue's makers, Meridio's selector) has one entry, M.MenuItem: the hover's grey with
-    // menuItemRadius, menuPad from the popup's sides, the same height; the current choice of a combo is its check.
-    readonly property real menuPad: Theme.space.XS
-    readonly property real menuItemRadius: Theme.radius.INNER
-    readonly property real menuItemPadV: Theme.space.S
-    // R662 (Daniel 15/11/2026, the plan's menu: «guarda quanto spazio rimane a destra di "propose inverters...". Rimane
-    // quasi attaccato al bordo, quando a sinistra ci sono 5mm!!»): one margin from the menu's side to what an entry
-    // shows, the same at the left (to the mark, or to the text when no entry of the menu has a mark) and at the right
-    // (from the widest entry's last ink: its text, its key or its submenu's arrow). menuItemPadH is what of it lies
-    // inside the hover's grey, which stands menuPad off the sides.
-    readonly property real menuInset: Theme.space.L
-    readonly property real menuItemPadH: menuInset - menuPad
-    // R662: the column of the marks, reserved to every entry of a menu as soon as one has an icon or a check, and the
-    // room between the text and the column at the right (the keys, or the submenu's arrow)
-    readonly property real menuCheck: Theme.space.L
-    readonly property real menuColumnGap: Theme.space.XXL
-    // R21-F2: how far a drop-down list grows (M.ComboBox's popup): as wide as its longest label up to menuWide (the
-    // results' and the properties' long names, 620 as ResultChoice had), as tall as its entries up to menuTall
-    readonly property real menuWide: 620
-    readonly property real menuTall: 420
-    // the picker of 3D objects (ObjectPicker.qml): a tile of a model, its preview inside it, the picker's width
-    readonly property real modelTile: 92
-    readonly property real modelPreview: 56
-    readonly property real pickerWidth: 480
-    // R530: how far the content goes past the end of what scrolls before it comes back (Rebound.qml)
-    readonly property real reboundReach: Theme.space.L
-    // F4 (the reordering of R21, 07/11/2026: «ogni misura viene da Theme o ControlMetrics»): the measures the pages
-    // wrote as numbers, each under the name of what it is, the same numbers (nothing moves on the screen).
-    // A page's own implicit size: what a view sized to its root takes when the page is shown alone (its gallery, its
-    // tests); in the window its card sizes it. The wide pages are a laptop's 1366 x 900.
-    readonly property var pageSize: ({wide: {width: 1366, height: 900}, checks: {width: 900, height: 600},
-                                      dialogs: {width: 1000}, mapSources: {width: 800, height: 720},
-                                      tree: {width: 320, height: 500}, properties: {width: 380, height: 700},
-                                      report: {width: 1100, height: 800}})
-    // a closed list that names one choice beside others in a row (the catalogue's filters, Meridio's selector):
-    // narrower than an M.ComboBox alone (Theme.size.READING / 2); the catalogue's market and bifacial filters wider,
-    // for their longest names
-    readonly property real choiceWidth: 200
-    readonly property real catalogMarketWidth: 230
-    readonly property real catalogBifacialWidth: 210
-    // the room at a control's right for what is drawn inside it: Meridio's question before its send button, his
-    // selector before its arrow
-    readonly property real questionRoom: 30
-    // R636: the most lines a field that grows with its text (M.GrowingField) takes before its text scrolls inside it
-    readonly property int growLines: 6
-    readonly property real selectorRoom: 26
-    // the least a page's column of File and of the Settings takes when it gives Meridio his room in a narrow window
-    // (File/FilePage.qml, freeSide): a reading column (Theme.size.READING, about 70 characters at 13 px), the width of
-    // the texts of those pages; narrower, it keeps its width and he stands over its edge
-    readonly property real pageLeast: Theme.size.READING
-    // Meridio's figure, floating over the window
-    readonly property real figure: Theme.size.FIGURE        // R642: app/assistant/figure.SIZE
-    // a check's row: one line, as the row of ui/checks_page.py (the rest in the tooltip); a level's mark and its count
-    readonly property real checkRow: 34
-    readonly property real markGap: 3
-    // a check's mark on the views (the plan, the 3D view): the symbol with its thin white edge (symbols.paint_view),
-    // the symbol about 18 of it; the same in PlanSymbol and in the 3D's CheckMark (Daniel 14/11/2026: no disc round it)
-    readonly property real viewMark: 20
-    // the project tree's row: its name and its marks
-    readonly property real treeGap: 7
-    // R637: how far each level of the project tree goes in from the one before (the arrow's box; the first level at
-    // the card's margin)
-    readonly property real treeIndent: Theme.space.XL
-    // R665: the fewest characters of a name the project tree shows before its value (with the dots); fewer fit, the
-    // name goes and the value stays alone
-    readonly property int treeNameLeast: 3
-    // the one help mark (HelpMark.qml, R596): the zone that takes the click, round its disc of Theme.icon.CONTROL
-    readonly property real helpMark: 20
-    // the focus ring round a small indicator (CheckBox, RadioButton, HelpMark): its size over the indicator's. R555 (7)
-    // (Daniel 09/11/2026: «l'evidenziatura del quadratino non è centrata»): even, so that the ring stands the same whole
-    // pixels from the indicator on every side (5 left it 2.5 px away, a half pixel that fell one side or the other)
-    readonly property real focusGrow: 6
-    // a position put on a whole device pixel goes this far past it, so that no rounding of the sum drops it on the
-    // pixel before (HelpMark's disc and «?»: 1/64 of a device pixel, nothing that can be seen)
-    readonly property real pixelEpsilon: 1 / 64
-    // the help bubble (HelpBubble.qml, R597): its width, the text's lines at most (help.py: 350 characters), the
-    // pointer's side (a square turned by 45 degrees, its half out of the frame)
-    readonly property real helpBubble: 264
-    // R650: the room round the buttons at the bubble's foot («Manual», «Ask Meridio»): from the line above, the foot and
-    // the left side, the same
-    readonly property real helpFoot: Theme.space.XS
-    readonly property int helpLines: 8
-    readonly property real pointer: 10
-    // a tool button's padding around (above and below Theme.space.XXS): ToolButton.qml and the buttons drawn as one
-    // (the variants' «+» in the phase's header)
-    readonly property real toolPad: Theme.space.XS + 1
-    // the plan and the maps: a row's handle; the plan's drawn lines (as the Widgets' plan); the site's marker on the
-    // plan's map (a disc with a thick ring) and on the site's map; the map's tiles (the tile servers' 256 px); the compass
-    readonly property real planHandle: 16
-    readonly property real planStroke: Theme.annotation.STROKE
-    readonly property real planMarker: 18
-    readonly property real planMarkerRing: 4
-    readonly property real siteMarker: 14
-    // the dashes of the plan's guides (ToolOverlay, the measures)
-    readonly property var planDash: [Theme.annotation.DASH_ON / Theme.annotation.STROKE, Theme.annotation.DASH_OFF / Theme.annotation.STROKE]
-    // Shared by drawing previews and measurements, in logical screen pixels.
-    readonly property real planDrawStroke: Theme.annotation.STROKE
-    readonly property real planDrawHalo: Theme.annotation.HALO_EXTRA
-    // the measuring tool (study 46, Measure/MeasureLayer.qml): its spans as the plan's line being drawn
-    // (view_colours.WIDTHS "measure" over its "halo"); the mark of a point, a little larger than the drawing's corner
-    // square (8) so that its shape tells what it snapped to (square, triangle, hourglass, circle, rhombus)
-    readonly property real measureLine: planDrawStroke
-    readonly property real measureHalo: planDrawHalo
-    readonly property real measureMark: Theme.annotation.POINT
-    // the measures' references, never a measure (the height's source, the pointer off the axis it keeps to): a thin
-    // dotted line in the guides' colour, so that the dashed span (the measure in hand) and the solid one (made) are
-    // the only lines that measure; in strokes of planStroke, a dot and a gap two and a half times as long
-    readonly property var measureDots: planDash
-    // R609: a measure's number written along its span (Controls/SpanLabel.qml), as a dimension of a drawing: clear of
-    // the span's halo by two pixels, no more (so it reads as the span's)
-    readonly property real measureTextGap: Theme.annotation.LABEL_GAP - (Theme.annotation.LABEL_SIZE + 3) / 2
-    // R618: where the words of the measures go (Controls/LabelPlace.js, words and totals), in the screen's pixels. A
-    // word on its span keeps measureWordMargin from each end (the same air as the pills, and clear of the marks: half a
-    // mark and a hair); out of its span only on a span at least measureWordOutMin long (two marks: shorter, the marks
-    // touch and there is no line to read the word with); a word changes place measureWordHysteresis past the limit,
-    // so that it does not flicker at the limit while zooming. A hidden word leaves a stroke measureSign long across its
-    // span; the pointer within measureHover of the span (or of the path's end, for a total) shows the number.
-    readonly property real measureWordMargin: Math.max(Theme.space.S, measureMark / 2 + Theme.space.XXS)
-    readonly property real measureWordOutMin: 2 * Theme.annotation.HIT_POINT
-    readonly property real measureWordHysteresis: Theme.space.XS
-    readonly property real measureSign: Theme.space.M
-    readonly property real measureHover: Theme.space.L
-    readonly property real mapTile: 256
-    // R643: the sign of North over a view (Controls/NorthSign.qml, proposal A): the needle on a disc of northSign, and
-    // in the plan the degrees under it in a pill of northPill (Space.XS between), only while the view is turned
-    readonly property real northSign: 40
-    readonly property real northPill: 18
-    readonly property var compass: ({width: northSign, height: northSign + Theme.space.XS + northPill})
-    // the 3D view's square buttons (the view bar, the sun's bar)
-    readonly property real viewButton: 27
-    readonly property real viewArrow: Theme.space.XL
-    readonly property real viewPlainWidth: 19 + 2 * Theme.space.S
-    // the report's thin line of progress while it exports (an M.ProgressBar is Theme.space.S)
-    readonly property real progressLine: 3
-    // R476: the opening of every menu (Menu.qml): a fade with a slide of a few pixels, 140 ms with a soft end, at
-    // most a seventh of it in one frame
-    readonly property int menuReveal: 140
-    readonly property real menuSlide: 6
-    readonly property real menuStepMax: .15
-    readonly property int tipEnter: 90
-    readonly property int tipExit: 60
-    // R550 (Daniel 08/11/2026: «continua ad esserci il problema del ritardo del tooltip: sul primo elemento lo rispetta,
-    // nei successivi no»): every tooltip waits tipDelay on its control, the first and the next alike, as in Casa's
-    // own rule and no longer as QToolTip (R468 had its wake-up: the next one at once while one was shown less than 2 s
-    // before; R526 kept the list of those shown for it). Shown at once, it was also placed before the pointer had
-    // reached its control, under the control instead of at the pointer.
-    readonly property int tipDelay: 700
-    // R550 (Daniel: «compare mai vicino al cursore, ma di solito vicino all'elemento che lo ha triggerato ma allo
-    // stesso tempo a 5 millimetri da esso»): one place decides where a tooltip goes, and the plan's readout of the
-    // tool in hand with it: at the pointer where it is when the tooltip appears, a little below and right of its tip
-    // (tipBelow: under the arrow of the cursor at 100 %, tipRight from its point). Where the room ends on the right it
-    // goes left of the pointer, at the bottom above it (tipAbove); always tipEdge inside the room.
-    readonly property real tipRight: 2
-    readonly property real tipBelow: 21
-    readonly property real tipAbove: 4
-    readonly property real tipEdge: Theme.space.S
@@ -291,6 +173,0 @@
-    // R555 (Daniel 14/11/2026: «il suggerimento della voce si apre sopra il menu e ne copre il bordo»): the tooltip of a
-    // menu's entry goes outside the menu, as a submenu does: beside its frame on the right, tipGap off it, its top at
-    // the entry's top; on the left of the frame where the room ends on the right. Only the entries of a menu: at the
-    // pointer (besidePointer) it covered the menu's side and the entries below. `frameAt` is the frame's corner in
-    // the entry's coordinates, `room` roomOf(entry); the answer in the entry's coordinates.
-    readonly property real tipGap: Theme.space.XS
@@ -304,2 +180,0 @@
-    // The room `item` can show something in, in its own coordinates: its window, and with `clipped` cut by every item
-    // above it that clips (the plan's readout is drawn inside its view; a tooltip, a popup, is not cut)
@@ -318,3 +192,0 @@
-    // R468: a tooltip says something the control does not show already: a description, a key. The same words as
-    // the text the control shows add nothing, unless the text is cut. Case, spaces, the mnemonic's & and the final
-    // full stop or ellipsis do not count.
```

<!-- Controls/DataCell.qml -->
### Controls/DataCell.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Table.qml
+++ Controls/DataCell.qml
@@ -2,3 +1,0 @@
-import QtQuick.Controls as C
-import QtQuick.Shapes
-import QtQuick.Templates as T
@@ -6,80 +2,0 @@
-// r23-tabelle (F5): the one table of the Quick interface, in place of PlantTable (the strings of Impianto),
-// VirtualResultTable and CommonResultTable (the results) and the delegate of the comparison written in CommandDialogs.
-//
-// columns: [{key, title, unit, numeric, weight, minWidth, chars, wrap, sortable, sortKey}]
-//   a column is at least `minWidth` px wide (or `chars` characters of the body text, 8 when neither is given) and takes
-//   its `weight` of the room left; when the minimums do not fit, the table scrolls sideways and only the columns in
-//   view are made (the annual matrices of 366 days). A text too long ends with dots and is whole in the tooltip;
-//   `wrap: true` lets it go on more lines instead (the row grows with the cells in view).
-// model: a JS array of objects, or a live model (QAbstractListModel, ListModel: the columns' keys are its roles; it
-//   sorts itself); rows are made only while in view (ListView, reuseItems).
-// sorting: a click on a `sortable` heading sorts by it, a second click turns the order; `sortKey` reads another field
-//   (the raw number behind a formatted text).
-// selection (docs/quick/regole.md, R529): with selectionMode "multiple" a click starts again with that row, Shift+click
-//   adds, Ctrl+click toggles; "single" (the default) keeps one row; "none" none. Indices are always of the model.
-// variant: "card" (on a card) or "view" (on the ground of a view: the results).
-// The bar keeps its lane (R520, `room`), the rows dissolve under heading and total (EdgeFades), the ends rebound
-// (M.ScrollBar's Rebound).
-// framed: the table in its own outline, Theme.radius.CONTROL round, as a list (R555, Daniel 14/11/2026: «agli angoli
-//   arrotondati manca il contorno, i due in alto (l'intestazione ci dipinge sopra) e quello in basso a sinistra (le righe
-//   ci dipingono sopra)»): the outline is drawn above heading, rows, fades and total, and the square corners outside
-//   its arcs are painted in `outside`, the ground the table stands on, so nothing inside shows past the round corners
-//   whatever is chosen, hovered or scrolled under them.
-Item {
-    id: root
-    property var columns: []
-    property var model: []
-    property int currentIndex: -1
-    property var selection: []
-    property string selectionMode: "single"
-    // a row is chosen at the press (the Widgets lists); false: at the tap, when choosing reshapes what is around the
-    // table (the strings: «Stringa scelta» opens above it) and would take the drag that scrolls it away
-    property bool selectOnPress: true
-    property string variant: "card"
-    property bool framed: false
-    // the first opaque ground above the table (a card, a dialog's window, a page)
-    property color outside: _groundAbove()
-    function _groundAbove() {
-        const revision = Theme.revision
-        for (let up = root.parent; up; up = up.parent) {
-            const own = up.background !== undefined && up.background !== null ? up.background.color : undefined
-            if (own !== undefined && own.a > .99) return own
-            if (up.color !== undefined && up.color.a > .99) return up.color
-        }
-        return Theme.colors.panel
-    }
-    property int sortColumn: -1
-    property bool sortAscending: true
-    property var total: null
-    // one line under the rows in place of the totals per column (the strings: how many, the modules left out)
-    property string summary: ""
-    property real rowHeight: Theme.size.NAV
-    // the cell drawn strong (the best of a comparison): a function (row, column) -> bool
-    property var emphasis: null
-    property string emptyTitle: ""
-    property string emptyDescription: ""
-    property string emptyActionText: ""
-    // names for the tests and the tools: the view, a row (+ model index), a cell (+ row-column), heading and total
-    property string viewName: "tableView"
-    property string rowName: ""
-    property string cellName: ""
-    property string headerName: "tableHeader"
-    property string totalName: "tableTotal"
-    readonly property alias view: rows
-    // the rows made ahead of the ones in view, in the background (ListView's cacheBuffer); 0 for a table that a section
-    // makes and takes away at once (Settings > Keyboard): a row still being made when the table goes is a warning
-    property alias cacheBuffer: rows.cacheBuffer
-    readonly property int count: rows.count
-    readonly property color ground: variant === "view" ? Theme.colors.view : Theme.colors.card
-    // a heading of one line when no column has a unit (the shortcuts): the line of the units would stand empty
-    readonly property bool unitRow: columns.some(col => (col.unit || "") !== "")
-    signal rowActivated(int index)
-    signal rowDoubleClicked(int index)
-    signal emptyTriggered()
-    implicitWidth: Theme.size.READING
-    implicitHeight: Theme.size.NAV * 8
-    // R631, R601: the height that shows every row, for a table laid in a page that already scrolls (a section of a
-    // panel): it takes this and never scrolls inside it. At least a row each (the rows not made yet have no height).
-    readonly property real wholeHeight: rows.count ? header.height + Math.max(rows.contentHeight, rows.count * rowHeight) + footer.height : implicitHeight
-    activeFocusOnTab: true
-    Accessible.role: Accessible.Table
@@ -87,195 +4,92 @@
-    property alias cellCopy: cellCommands
-    property string frozenCell: ""
-    property string frozenRows: ""
-    TextActions { id: cellCommands; readOnly: true; wholeText: root.frozenCell }
-    TextActions { id: rowCommands; target: root; popup: valueMenu; readOnly: true; wholeText: root.frozenRows
-        canSelectAllOverride: root.selectionMode === "multiple" && root.count > (root.selection.length || (root.currentIndex >= 0 ? 1 : 0))
-        selectAllHandler: () => root.selection = Array.from({length:root.count}, (_,i)=>root.sourceOf(i)) }
-    function modelRow(index) {
-        return !live ? rowsOf[index] : typeof model.get === "function" ? model.get(index) : textEditing.modelRow(model, index)
-    }
-    function quoted(value) {
-        const t = String(value)
-        return /[\t\n\r"]/.test(t) ? '"' + t.replace(/"/g, '""') + '"' : t
-    }
-    function selectedText() {
-        const result = [columns.map(c => quoted((c.title || "") + (c.unit ? " (" + c.unit + ")" : ""))).join("\t")]
-        for (let display = 0; display < count; ++display) {
-            const source = sourceOf(display)
-            if (isSelected(source)) result.push(columns.map(c => quoted(cell(modelRow(source), c))).join("\t"))
-        }
-        return result.length > 1 ? result.join("\n") : ""
-    }
-    function copyRows() { frozenRows = selectedText(); rowCommands.execute("copy") }
-    function freezeCell(source, column) {
-        const col = columns[column]
-        frozenCell = col ? cell(modelRow(source), col) + (col.unit ? " " + col.unit : "") : ""
-        frozenRows = selectedText()
-    }
-    Menu {
-        id: valueMenu
-        onAboutToShow: { rowCommands.begin(); textEditing.activateMenu(rowCommands, valueMenu) }
-        onClosed: { textEditing.deactivateMenu(valueMenu); rowCommands.end() }
-        readonly property bool targetAvailable: root.visible && root.enabled
-        onTargetAvailableChanged: if (!targetAvailable) close()
-        MenuItem { text: textEditing.labels.cell; enabled: cellCommands.allowed("copy"); onTriggered: cellCommands.execute("copy") }
-        MenuItem { text: textEditing.labels.rows; enabled: rowCommands.allowed("copy"); onTriggered: rowCommands.execute("copy") }
-        MenuItem { text: textEditing.labels.selectAll; enabled: rowCommands.allowed("selectAll"); onTriggered: rowCommands.execute("selectAll") }
-    }
-
-    // ---- columns: widths, lefts, the ones in view
-    function _minWidth(col) {
-        return col.minWidth !== undefined ? col.minWidth : (col.chars || 8) * Theme.type.BODY * 0.62 + 2 * Theme.space.M
-    }
-    readonly property real available: Math.max(0, width - tableBar.room)
-    readonly property var widths: {
-        const mins = columns.map(col => _minWidth(col))
-        const least = mins.reduce((a, b) => a + b, 0)
-        const weights = columns.map(col => col.weight || 1)
-        const sum = Math.max(1e-6, weights.reduce((a, b) => a + b, 0))
-        const extra = Math.max(0, available - least)
-        return mins.map((m, i) => m + extra * weights[i] / sum)
-    }
-    readonly property var lefts: {
-        let x = 0
-        const out = []
-        for (const w of widths) { out.push(x); x += w }
-        out.push(x)
-        return out
-    }
-    readonly property real contentWidth: Math.max(available, lefts[lefts.length - 1] || 0)
-    function columnWidth(index) { return widths[index] || 0 }
-    function columnLeft(index) { return lefts[index] || 0 }
-    readonly property int firstColumn: {
-        const x = rows.contentX
-        let i = 0
-        while (i < columns.length - 1 && lefts[i + 1] <= x) i++
-        return i
-    }
-    // a fixed number of cells per row while the width stays (the Repeater is not made again at each column scrolled)
-    readonly property int columnsInView: {
-        if (!columns.length) return 0
-        const narrowest = Math.max(1, Math.min.apply(null, widths))
-        return Math.min(columns.length, Math.ceil(available / narrowest) + 1)
-    }
-    function cell(row, column) {
-        const value = row && column ? row[column.key] : undefined
-        return value === undefined || value === null ? "" : String(value)
-    }
-
-    // ---- order (sorting) and selection, in model indices
-    readonly property bool live: model !== null && model !== undefined && typeof model === "object" && model.length === undefined
-    readonly property var rowsOf: !live && model && model.length !== undefined ? model : []
-    readonly property var order: {
-        const n = rowsOf.length
-        const out = Array.from({length: n}, (_, i) => i)
-        const col = columns[sortColumn]
-        if (!col || col.sortable !== true) return out
-        const key = col.sortKey || col.key, sign = sortAscending ? 1 : -1
-        out.sort((a, b) => {
-            const x = rowsOf[a] ? rowsOf[a][key] : null, y = rowsOf[b] ? rowsOf[b][key] : null
-            if (x === y) return a - b
-            if (x === null || x === undefined) return 1
-            if (y === null || y === undefined) return -1
-            const c = typeof x === "number" && typeof y === "number" ? x - y
-                    : String(x).localeCompare(String(y), Qt.locale().name, {numeric: true})
-            return c === 0 ? a - b : sign * c
-        })
-        return out
-    }
-    function sortBy(index) {
-        if (index === sortColumn) sortAscending = !sortAscending
-        else { sortColumn = index; sortAscending = true }
-    }
-    function isSelected(index) {
-        if (index < 0) return false
-        return selectionMode === "multiple" ? selection.indexOf(index) >= 0 || (selection.length === 0 && index === currentIndex)
-                                            : selectionMode === "single" && index === currentIndex
-    }
-    function displayOf(index) { return live ? index : order.indexOf(index) }
-    function sourceOf(at) { return live ? at : order[at] }
-    function select(index, modifiers) {
-        if (index < 0 || index >= rows.count || selectionMode === "none") return
-        const mods = modifiers || Qt.NoModifier
-        if (selectionMode === "multiple" && (mods & (Qt.ControlModifier | Qt.ShiftModifier))) {
-            const next = selection.length ? selection.slice() : (currentIndex >= 0 ? [currentIndex] : [])
-            const own = next.indexOf(index)
-            if (mods & Qt.ControlModifier) { if (own >= 0) next.splice(own, 1); else next.push(index) }
-            else if (own < 0) next.push(index)
-            selection = next
-        } else {
-            selection = selectionMode === "multiple" ? [index] : []
-        }
-        currentIndex = index
-        rowActivated(index)
-    }
-    function step(delta) {
-        if (!rows.count) return
-        const here = currentIndex >= 0 ? displayOf(currentIndex) : -1
-        select(sourceOf(Math.max(0, Math.min(rows.count - 1, here + delta))))
-    }
-    onCurrentIndexChanged: if (currentIndex >= 0) {
-        const at = displayOf(currentIndex)
-        if (at >= 0) rows.positionViewAtIndex(at, ListView.Contain)
-    }
-    Keys.onShortcutOverride: event => { event.accepted = event.matches(StandardKey.Copy) || event.matches(StandardKey.SelectAll) }
-    Keys.onPressed: event => {
-        if (event.matches(StandardKey.Copy)) { copyRows(); event.accepted = true; return }
-        if (event.matches(StandardKey.SelectAll)) {
-            if (selectionMode === "multiple") selection = Array.from({length:count}, (_,i)=>sourceOf(i)); event.accepted = true; return
-        }
-        if (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier))) {
-            freezeCell(currentIndex, 0); valueMenu.popup(root, 0, header.height); event.accepted = true; return
-        }
-        if (event.key === Qt.Key_Home) { if (rows.count) select(sourceOf(0)); event.accepted = true }
-        else if (event.key === Qt.Key_End) { if (rows.count) select(sourceOf(rows.count - 1)); event.accepted = true }
-    }
-    Keys.onDownPressed: step(1)
-    Keys.onUpPressed: step(-1)
-    Keys.onReturnPressed: if (currentIndex >= 0) rowActivated(currentIndex)
-
-    // ---- one tooltip for every text cut short (a ToolTip in each cell would be a popup per cell)
-    property Item _tipCell: null
-    ToolTip { parent: root._tipCell || root; visible: root._tipCell !== null && root._tipCell.truncated === true
-        text: root._tipCell ? root._tipCell.text : "" }
-
-    Rectangle { anchors.fill: parent; color: root.ground; visible: root.variant === "view" || root.framed
-        radius: root.framed ? Theme.radius.CONTROL : 0 }
-
-    component Cell: Label {
-        id: cellText
-        required property int column
-        property bool headed: false
-        readonly property var spec: root.columns[column] || ({})
-        x: root.columnLeft(column) - (headed ? rows.contentX : 0)
-        width: root.columnWidth(column)
-        visible: column < root.columns.length
-        leftPadding: Theme.space.M
-        rightPadding: Theme.space.M
-        horizontalAlignment: spec.numeric ? Text.AlignRight : Text.AlignLeft
-        wrapMode: spec.wrap ? Text.Wrap : Text.NoWrap
-        elide: spec.wrap ? Text.ElideNone : Text.ElideRight
-        HoverHandler { onHoveredChanged: if (hovered) root._tipCell = cellText; else if (root._tipCell === cellText) root._tipCell = null }
-    }
-
-    Rectangle { id: header; objectName: root.headerName; width: parent.width
-        height: root.unitRow ? Theme.size.NAV + Theme.text.caption.size + Theme.space.XS : Theme.size.NAV
-        color: Theme.colors.field; visible: rows.count > 0; clip: true
-        readonly property real contentX: rows.contentX
-        Repeater { model: root.columnsInView
-            Item { id: heading; required property int index
-                readonly property int column: root.firstColumn + index
-                readonly property var spec: root.columns[column] || ({})
-                readonly property bool sortable: spec.sortable === true
-                readonly property bool sorted: sortable && root.sortColumn === column
-                x: root.columnLeft(column) - rows.contentX; width: root.columnWidth(column); height: header.height
-                visible: column < root.columns.length
-                Column { id: titles; y: root.unitRow ? Theme.space.S : Math.round((header.height - height) / 2); width: parent.width
-                    Cell { column: heading.column; headed: true; x: 0; text: heading.spec.title || ""; textStyle: "secondary"
-                        rightPadding: Theme.space.M + (heading.sorted ? Theme.space.L : 0) }
-                    Cell { column: heading.column; headed: true; x: 0; text: heading.spec.unit || ""; textStyle: "caption"; visible: root.unitRow }
-                }
-                Arrow { visible: heading.sorted; direction: root.sortAscending ? "up" : "down"; width: Theme.icon.CONTROL; height: Theme.icon.CONTROL     // R592
-                    anchors.right: parent.right; anchors.rightMargin: Theme.space.S; y: titles.y }
-                TapHandler { enabled: heading.sortable; onTapped: root.sortBy(heading.column) }
-                HoverHandler { enabled: heading.sortable; cursorShape: Qt.PointingHandCursor }
+// One Text per visible cell. Pointer handling and text selection live in DataTable.
+Rectangle {
+    id: cell
+    // Pooled cells still observe table properties. Defer full text until the
+    // view has assigned them a new row and column.
+    property bool pooled: false
+    TableView.onPooled: pooled = true
+    TableView.onReused: pooled = false
+    required property int row
+    required property int column
+    required property var display
+    required property int decor
+    required property var table
+    readonly property var metadata: table.columnMeta[column] || ({key:"", title:"", numeric:false, elide:"right"})
+    readonly property bool selected: table.selectedRows[row] === true
+    readonly property int depth: (decor >> 1) & 127
+    readonly property int kind: (decor >> 8) & 3
+    readonly property bool expanded: (decor & 1024) !== 0
+    readonly property real lead: table.leadOf(column, depth)
+    // a row that comes grows from nought, its content in its place, uncovered from the top; the rows below the ones
+    // that go are drawn where they were and come up (DataTable, rows that come and go)
+    readonly property bool growing: row >= table.growFirst && row <= table.growLast
+    readonly property real restHeight: growing ? table.rowHeight : height
+    clip: growing
+    transform: Translate { y: table.closeFrom >= 0 && cell.row >= table.closeFrom ? table.closeShift : 0 }
+    // The expander: what is drawn and what is clicked come from one geometry (Daniel 27/11/2026: the areas «nei posti
+    // giusti»). Its sensitive area is the arrow's box with the same margin on each side, as tall as the row; DataTable's
+    // pointer asks onExpander() for the click and the hand, and a host that draws beside the arrow stops at expanderLeft.
+    readonly property bool hasExpander: column === 0 && (kind === 1 || kind === 2)
+    readonly property real expanderMargin: 3
+    readonly property real expanderLeft: expander.x - expanderMargin
+    readonly property real expanderRight: expander.x + expander.width + expanderMargin
+    readonly property real expanderMiddle: expander.y + expander.height / 2
+    function onExpander(x) { return hasExpander && x >= expanderLeft && x < expanderRight }
+    // the tree of a row's leaves (DataTable.treeLines): asked again when rows come or go (treeRevision), as a row that comes or
+    // goes changes which leaf is the last; the row below from its cell, only for a leaf or an open row
+    readonly property var tree: {
+        table.treeRevision
+        const leaf = !pooled && column === 0 && table.treeLines && kind === 0 && depth > 0
+        const opens = !pooled && column === 0 && table.treeLines && hasExpander && expanded
+        if (!leaf && !opens) return ({leaf: false, opens: false, last: false})
+        const below = table.rowDecorOf(row + 1)
+        if (below === null) return ({leaf: leaf, last: null, opens: opens && kind === 1})
+        const belowDepth = below < 0 ? -1 : (below >> 1) & 127
+        return ({leaf: leaf, last: leaf && belowDepth < depth,
+                 opens: opens && below >= 0 && ((below >> 8) & 3) === 0 && belowDepth === depth + 1})
+    }
+    // the stem's axis: the open arrow's point, the middle of its box
+    readonly property real stemX: expander.x + expander.width / 2
+    readonly property real twigY: height / 2
+    readonly property var textItem: label
+    readonly property string contentText: {
+        if (pooled) return ""
+        const compact = String(display)
+        return table.wholeText && table.model ? table.model.fullText(table.model.rowKey(row), metadata.key) : compact
+    }
+    function renderedText() {
+        return table.wholeText || table.elideText ? label.text : table.cutText(String(display), label.width, table.font, metadata.elide)
+    }
+    objectName: "dataCell-" + row + "-" + column
+    implicitWidth: table.columnWidths[column] || 90
+    implicitHeight: table.rowHeight
+    color: table.dragKeys.length && !table.dragOutside && table.dropParentRow === row && table.dropChanges
+           ? table.selectionColor : selected ? (table.selectionActive ? table.selectionColor : table.inactiveSelectionColor)
+                    : (decor & 1) ? table.bandColor : table.fill
+    Accessible.role: Accessible.Cell
+    Accessible.name: metadata.title + ": " + String(display)
+    Accessible.selected: selected
+    Accessible.focused: table.currentRow === row && table.currentColumnIndex === column
+    Accessible.description: kind === 1 || kind === 2 ? (expanded ? "expanded" : "collapsed") : ""
+    // the lighter bar along an open row and its leaves, where the selection's bar stands (which covers it)
+    Rectangle { objectName: "treeRail"; x: table.frameThickness; width: 3; height: parent.height; color: table.treeRail
+        visible: cell.tree.leaf || cell.tree.opens }
+    Rectangle { x: table.frameThickness; width: 3; height: parent.height; color: Theme.colors.accent; visible: cell.selected && cell.column === 0 }
+    Loader {
+        active: cell.tree.opens || cell.tree.leaf
+        x: cell.stemX - table.treeLine / 2
+        y: cell.tree.opens ? expander.y + (expander.height - ControlMetrics.chevronBox) / 2
+                            + ControlMetrics.chevronTip + Theme.space.S : 0
+        // Clip the final contour during growth, like the text. Do not bend it again on every frame.
+        height: cell.restHeight - y
+        sourceComponent: TreeBranch {
+            id: contour
+            twig: cell.tree.leaf
+            // Keep the loaded contour while the neighbour is temporarily pooled. Do not fetch
+            // a second copy of every row's decoration during a layout or model reset.
+            last: false
+            Binding {
+                target: contour; property: "last"
+                when: cell.tree.last !== null
+                value: !!cell.tree.last
+                restoreMode: Binding.RestoreNone
@@ -283,14 +97,41 @@
-        }
-    }
-    ListView { id: rows; objectName: root.viewName; anchors.top: header.bottom; anchors.bottom: footer.top; width: parent.width; clip: true
-        model: root.live ? root.model : root.order.length; reuseItems: true
-        contentWidth: root.contentWidth
-        flickableDirection: Flickable.AutoFlickIfNeeded
-        boundsBehavior: Flickable.StopAtBounds
-        delegate: Rectangle { id: row; required property int index; required property var model
-            C.ContextMenu.menu: valueMenu
-            C.ContextMenu.onRequested: position => {
-                root.forceActiveFocus(Qt.PopupFocusReason)
-                let column = 0
-                while (column + 1 < root.columns.length && root.columnLeft(column + 1) <= position.x) ++column
-                root.freezeCell(row.source, column)
+            ink: table.treeInk
+        }
+    }
+    readonly property var action: {
+        if (!table.cellAction || pooled || !table.model) return null
+        // Model updates can change the key or its action while the cell stays on screen.
+        table.treeRevision
+        display
+        return table.cellAction(table.model.rowKey(row), metadata.key, selected)
+    }
+    // A status dot uses the arrow lane beside a command, even when the
+    // command lives in the view overlay. Never intercept a click on the dot.
+    property bool inlineStatus: false
+    function actionAt(x, y) {
+        return !inlineStatus && actionSlot.active && actionSlot.contains(Qt.point(x - actionSlot.x, y - actionSlot.y))
+    }
+    function triggerAction(choice) {
+        table.cellActionRequested(table.model.rowKey(row), metadata.key, choice)
+    }
+    Loader {
+        id: actionSlot
+        active: !!cell.action || cell.inlineStatus
+        readonly property real available: Math.max(0, cell.width - cell.lead)
+        readonly property real command: ControlMetrics.rowCommandWidth(available)
+        x: cell.lead + (cell.inlineStatus ? command : 0)
+        y: ControlMetrics.rowButtonTop(cell.height)
+        height: ControlMetrics.rowButtonHeight(cell.height)
+        width: cell.inlineStatus ? Math.min(ControlMetrics.viewArrow, available)
+               : cell.action?.choices ? Math.min(available, command + ControlMetrics.viewArrow)
+               : Math.min(available, ControlMetrics.rowButtonSide)
+        sourceComponent: cell.inlineStatus ? statusDot : cell.action?.choices ? splitAction : plainAction
+    }
+    Component {
+        id: statusDot
+        Item {
+            Rectangle {
+                objectName: "rowStatusMark"
+                width: Theme.space.XS; height: width; radius: width / 2
+                visible: parent.width >= width && parent.height >= height
+                anchors.centerIn: parent
+                color: Theme.colors.text
@@ -298,26 +139,13 @@
-            readonly property int source: root.live ? index : root.order[index] === undefined ? -1 : root.order[index]
-            readonly property var rowData: root.live ? model : source >= 0 ? root.rowsOf[source] : null
-            objectName: root.rowName ? root.rowName + source : ""
-            width: root.contentWidth
-            height: Math.max(root.rowHeight, cells.tallest + Theme.space.S)
-            color: root.isSelected(source) ? Theme.colors.select_bg : hover.hovered ? Theme.colors.hover : "transparent"
-            Accessible.role: Accessible.Row
-            Accessible.selected: root.isSelected(source)
-            Accessible.name: root.columns.map(col => root.cell(rowData, col)).join(", ")
-            Item { id: cells; anchors.fill: parent
-                property real tallest: 0
-                function measure() {
-                    let h = 0
-                    for (const c of children) if (c.visible && c.spec && c.spec.wrap) h = Math.max(h, c.implicitHeight)
-                    tallest = h
-                }
-                Repeater { model: root.columnsInView
-                    Cell { required property int index
-                        column: root.firstColumn + index
-                        objectName: root.cellName ? root.cellName + row.source + "-" + column : ""
-                        height: parent.height; verticalAlignment: Text.AlignVCenter
-                        text: root.cell(row.rowData, spec)
-                        textStyle: typeof root.emphasis === "function" && row.rowData && root.emphasis(row.rowData, spec) ? "strong" : "body"
-                        onImplicitHeightChanged: cells.measure()
-                    }
-                }
+        }
+    }
+    Component {
+        id: plainAction
+        Button {
+            objectName: "rowAction"
+            flat: true
+            padding: 0
+            text: cell.action?.text || ""
+            tip: text
+            contentItem: Item {
+                Icon { anchors.centerIn: parent; name: cell.action?.icon || ""; visible: name !== "" }
+                Label { anchors.centerIn: parent; text: cell.action?.glyph || ""; visible: text !== "" }
@@ -325,46 +153,51 @@
-            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: Theme.line.HAIR; color: Theme.colors.line_soft }
-            HoverHandler { id: hover }
-            TapHandler { id: tap
-                // the row is chosen at the press, as the Widgets lists do (test_fidelity), with the press's modifiers;
-                // at the tap when selectOnPress is false
-                onPressedChanged: if (pressed) {
-                    root.forceActiveFocus(Qt.MouseFocusReason)
-                    if (root.selectOnPress) root.select(row.source, tap.point.modifiers)
-                }
-                onTapped: if (!root.selectOnPress) root.select(row.source, tap.point.modifiers)
-                onDoubleTapped: root.rowDoubleClicked(row.source)
-            }
-        }
-        T.ScrollBar.vertical: ScrollBar { id: tableBar; fades: false }
-        T.ScrollBar.horizontal: ScrollBar { fades: false }
-    }
-    EdgeFades { flickable: rows; barRoom: tableBar.room }
-    Rectangle { id: footer; objectName: root.totalName; anchors.bottom: parent.bottom; width: parent.width; clip: true
-        height: (root.total || root.summary) && rows.count ? root.rowHeight : 0; visible: height > 0; color: Theme.colors.field
-        readonly property real contentX: rows.contentX
-        Label { id: summaryText; visible: root.summary !== ""; width: root.available; height: parent.height; leftPadding: Theme.space.M
-            rightPadding: Theme.space.M; verticalAlignment: Text.AlignVCenter; textStyle: "strong"; text: root.summary; elide: Text.ElideRight
-            HoverHandler { onHoveredChanged: if (hovered) root._tipCell = summaryText; else if (root._tipCell === summaryText) root._tipCell = null } }
-        Repeater { model: root.summary ? 0 : root.columnsInView
-            Cell { required property int index
-                column: root.firstColumn + index; headed: true
-                height: parent.height; verticalAlignment: Text.AlignVCenter
-                textStyle: "strong"; text: root.total ? root.cell(root.total, spec) : "" }
-        }
-    }
-    EmptyState { anchors.fill: parent; visible: rows.count === 0; title: root.emptyTitle; description: root.emptyDescription
-        actionText: root.emptyActionText; onTriggered: root.emptyTriggered() }
-    // framed: the four square corners outside the round ones, in the ground outside, then the outline over everything
-    Shape { id: corners; objectName: "tableCorners"; anchors.fill: parent; z: 20; visible: root.framed
-        preferredRendererType: Shape.CurveRenderer
-        readonly property real r: Theme.radius.CONTROL
-        ShapePath { strokeWidth: -1; fillColor: root.outside; fillRule: ShapePath.OddEvenFill
-            PathSvg { readonly property real w: root.width
-                readonly property real h: root.height
-                readonly property real r: corners.r
-                path: `M0,0 H${w} V${h} H0 Z M${r},0 H${w - r} A${r},${r} 0 0 1 ${w},${r} V${h - r} A${r},${r} 0 0 1 ${w - r},${h}`
-                      + ` H${r} A${r},${r} 0 0 1 0,${h - r} V${r} A${r},${r} 0 0 1 ${r},0 Z` }
-        }
-    }
-    Rectangle { objectName: "tableFrame"; anchors.fill: parent; z: 21; visible: root.framed; color: "transparent"
-        radius: Theme.radius.CONTROL; border.width: Theme.line.HAIR; border.color: Theme.colors.line }
+            enabled: cell.action?.enabled !== false
+            onClicked: cell.triggerAction(-1)
+        }
+    }
+    Component {
+        id: splitAction
+        SplitButton {
+            objectName: "rowSplitAction"
+            compact: true
+            iconName: cell.action?.icon || ""
+            text: cell.action?.text || ""
+            tip: text
+            mainEnabled: cell.action?.enabled !== false
+            model: cell.action?.choices || []
+            onClicked: cell.triggerAction(-1)
+            onChosen: choice => cell.triggerAction(choice)
+        }
+    }
+    Text {
+        id: label
+        visible: !cell.action && !cell.inlineStatus
+        x: cell.lead
+        y: table.wholeText ? 4 : (cell.restHeight - height)/2
+        width: Math.max(0, parent.width - x - 8 - (cell.column === 0 && (cell.kind === 1 || cell.kind === 2) ? 14 : 0))
+        height: table.wholeText ? parent.height-8 : implicitHeight
+        font: table.font
+        color: Theme.colors.text
+        textFormat: Text.PlainText
+        wrapMode: table.wholeText ? Text.Wrap : Text.NoWrap
+        horizontalAlignment: cell.metadata.numeric ? Text.AlignRight : Text.AlignLeft
+        text: table.wholeText ? cell.contentText : table.elideText
+            ? table.cutText(String(cell.display), width, font, cell.metadata.elide) : String(cell.display).replace(/\s+/g, " ").trim()
+        elide: table.wholeText || table.elideText || cell.metadata.elide === "none" ? Text.ElideNone
+               : cell.metadata.elide === "middle" ? Text.ElideMiddle : Text.ElideRight
+    }
+    Loader { id: expander; x: parent.width-20; width: 14; height: 14
+        y: table.wholeText ? label.y + (table.fontLineHeight-height)/2 : (cell.restHeight-height)/2
+        active: cell.hasExpander
+        sourceComponent: Chevron { open: cell.expanded; color: Theme.colors.text }
+    }
+    // Plain-text spans are painted behind the unchanged Text. No user data is
+    // ever interpreted as markup. Build them only while search is active.
+    Repeater {
+        model: table.highlight && label.text.toLocaleUpperCase().includes(table.highlight.toLocaleUpperCase())
+               ? table.highlightSpans(cell.renderedText(), label.width, label.font) : []
+        delegate: Rectangle {
+            required property var modelData
+            x: label.x+modelData.x; y: label.y+modelData.y; width: modelData.width; height: modelData.height
+            color: table.highlightColor; opacity: 0.25
+        }
+    }
```

<!-- Controls/DataHeader.qml -->
### Controls/DataHeader.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Table.qml
+++ Controls/DataHeader.qml
@@ -2,3 +1,0 @@
-import QtQuick.Controls as C
-import QtQuick.Shapes
-import QtQuick.Templates as T
@@ -6,80 +2,0 @@
-// r23-tabelle (F5): the one table of the Quick interface, in place of PlantTable (the strings of Impianto),
-// VirtualResultTable and CommonResultTable (the results) and the delegate of the comparison written in CommandDialogs.
-//
-// columns: [{key, title, unit, numeric, weight, minWidth, chars, wrap, sortable, sortKey}]
-//   a column is at least `minWidth` px wide (or `chars` characters of the body text, 8 when neither is given) and takes
-//   its `weight` of the room left; when the minimums do not fit, the table scrolls sideways and only the columns in
-//   view are made (the annual matrices of 366 days). A text too long ends with dots and is whole in the tooltip;
-//   `wrap: true` lets it go on more lines instead (the row grows with the cells in view).
-// model: a JS array of objects, or a live model (QAbstractListModel, ListModel: the columns' keys are its roles; it
-//   sorts itself); rows are made only while in view (ListView, reuseItems).
-// sorting: a click on a `sortable` heading sorts by it, a second click turns the order; `sortKey` reads another field
-//   (the raw number behind a formatted text).
-// selection (docs/quick/regole.md, R529): with selectionMode "multiple" a click starts again with that row, Shift+click
-//   adds, Ctrl+click toggles; "single" (the default) keeps one row; "none" none. Indices are always of the model.
-// variant: "card" (on a card) or "view" (on the ground of a view: the results).
-// The bar keeps its lane (R520, `room`), the rows dissolve under heading and total (EdgeFades), the ends rebound
-// (M.ScrollBar's Rebound).
-// framed: the table in its own outline, Theme.radius.CONTROL round, as a list (R555, Daniel 14/11/2026: «agli angoli
-//   arrotondati manca il contorno, i due in alto (l'intestazione ci dipinge sopra) e quello in basso a sinistra (le righe
-//   ci dipingono sopra)»): the outline is drawn above heading, rows, fades and total, and the square corners outside
-//   its arcs are painted in `outside`, the ground the table stands on, so nothing inside shows past the round corners
-//   whatever is chosen, hovered or scrolled under them.
-Item {
-    id: root
-    property var columns: []
-    property var model: []
-    property int currentIndex: -1
-    property var selection: []
-    property string selectionMode: "single"
-    // a row is chosen at the press (the Widgets lists); false: at the tap, when choosing reshapes what is around the
-    // table (the strings: «Stringa scelta» opens above it) and would take the drag that scrolls it away
-    property bool selectOnPress: true
-    property string variant: "card"
-    property bool framed: false
-    // the first opaque ground above the table (a card, a dialog's window, a page)
-    property color outside: _groundAbove()
-    function _groundAbove() {
-        const revision = Theme.revision
-        for (let up = root.parent; up; up = up.parent) {
-            const own = up.background !== undefined && up.background !== null ? up.background.color : undefined
-            if (own !== undefined && own.a > .99) return own
-            if (up.color !== undefined && up.color.a > .99) return up.color
-        }
-        return Theme.colors.panel
-    }
-    property int sortColumn: -1
-    property bool sortAscending: true
-    property var total: null
-    // one line under the rows in place of the totals per column (the strings: how many, the modules left out)
-    property string summary: ""
-    property real rowHeight: Theme.size.NAV
-    // the cell drawn strong (the best of a comparison): a function (row, column) -> bool
-    property var emphasis: null
-    property string emptyTitle: ""
-    property string emptyDescription: ""
-    property string emptyActionText: ""
-    // names for the tests and the tools: the view, a row (+ model index), a cell (+ row-column), heading and total
-    property string viewName: "tableView"
-    property string rowName: ""
-    property string cellName: ""
-    property string headerName: "tableHeader"
-    property string totalName: "tableTotal"
-    readonly property alias view: rows
-    // the rows made ahead of the ones in view, in the background (ListView's cacheBuffer); 0 for a table that a section
-    // makes and takes away at once (Settings > Keyboard): a row still being made when the table goes is a warning
-    property alias cacheBuffer: rows.cacheBuffer
-    readonly property int count: rows.count
-    readonly property color ground: variant === "view" ? Theme.colors.view : Theme.colors.card
-    // a heading of one line when no column has a unit (the shortcuts): the line of the units would stand empty
-    readonly property bool unitRow: columns.some(col => (col.unit || "") !== "")
-    signal rowActivated(int index)
-    signal rowDoubleClicked(int index)
-    signal emptyTriggered()
-    implicitWidth: Theme.size.READING
-    implicitHeight: Theme.size.NAV * 8
-    // R631, R601: the height that shows every row, for a table laid in a page that already scrolls (a section of a
-    // panel): it takes this and never scrolls inside it. At least a row each (the rows not made yet have no height).
-    readonly property real wholeHeight: rows.count ? header.height + Math.max(rows.contentHeight, rows.count * rowHeight) + footer.height : implicitHeight
-    activeFocusOnTab: true
-    Accessible.role: Accessible.Table
@@ -87,64 +4,27 @@
-    property alias cellCopy: cellCommands
-    property string frozenCell: ""
-    property string frozenRows: ""
-    TextActions { id: cellCommands; readOnly: true; wholeText: root.frozenCell }
-    TextActions { id: rowCommands; target: root; popup: valueMenu; readOnly: true; wholeText: root.frozenRows
-        canSelectAllOverride: root.selectionMode === "multiple" && root.count > (root.selection.length || (root.currentIndex >= 0 ? 1 : 0))
-        selectAllHandler: () => root.selection = Array.from({length:root.count}, (_,i)=>root.sourceOf(i)) }
-    function modelRow(index) {
-        return !live ? rowsOf[index] : typeof model.get === "function" ? model.get(index) : textEditing.modelRow(model, index)
-    }
-    function quoted(value) {
-        const t = String(value)
-        return /[\t\n\r"]/.test(t) ? '"' + t.replace(/"/g, '""') + '"' : t
-    }
-    function selectedText() {
-        const result = [columns.map(c => quoted((c.title || "") + (c.unit ? " (" + c.unit + ")" : ""))).join("\t")]
-        for (let display = 0; display < count; ++display) {
-            const source = sourceOf(display)
-            if (isSelected(source)) result.push(columns.map(c => quoted(cell(modelRow(source), c))).join("\t"))
-        }
-        return result.length > 1 ? result.join("\n") : ""
-    }
-    function copyRows() { frozenRows = selectedText(); rowCommands.execute("copy") }
-    function freezeCell(source, column) {
-        const col = columns[column]
-        frozenCell = col ? cell(modelRow(source), col) + (col.unit ? " " + col.unit : "") : ""
-        frozenRows = selectedText()
-    }
-    Menu {
-        id: valueMenu
-        onAboutToShow: { rowCommands.begin(); textEditing.activateMenu(rowCommands, valueMenu) }
-        onClosed: { textEditing.deactivateMenu(valueMenu); rowCommands.end() }
-        readonly property bool targetAvailable: root.visible && root.enabled
-        onTargetAvailableChanged: if (!targetAvailable) close()
-        MenuItem { text: textEditing.labels.cell; enabled: cellCommands.allowed("copy"); onTriggered: cellCommands.execute("copy") }
-        MenuItem { text: textEditing.labels.rows; enabled: rowCommands.allowed("copy"); onTriggered: rowCommands.execute("copy") }
-        MenuItem { text: textEditing.labels.selectAll; enabled: rowCommands.allowed("selectAll"); onTriggered: rowCommands.execute("selectAll") }
-    }
-
-    // ---- columns: widths, lefts, the ones in view
-    function _minWidth(col) {
-        return col.minWidth !== undefined ? col.minWidth : (col.chars || 8) * Theme.type.BODY * 0.62 + 2 * Theme.space.M
-    }
-    readonly property real available: Math.max(0, width - tableBar.room)
-    readonly property var widths: {
-        const mins = columns.map(col => _minWidth(col))
-        const least = mins.reduce((a, b) => a + b, 0)
-        const weights = columns.map(col => col.weight || 1)
-        const sum = Math.max(1e-6, weights.reduce((a, b) => a + b, 0))
-        const extra = Math.max(0, available - least)
-        return mins.map((m, i) => m + extra * weights[i] / sum)
-    }
-    readonly property var lefts: {
-        let x = 0
-        const out = []
-        for (const w of widths) { out.push(x); x += w }
-        out.push(x)
-        return out
-    }
-    readonly property real contentWidth: Math.max(available, lefts[lefts.length - 1] || 0)
-    function columnWidth(index) { return widths[index] || 0 }
-    function columnLeft(index) { return lefts[index] || 0 }
-    readonly property int firstColumn: {
-        const x = rows.contentX
+Rectangle {
+    id: header
+    required property var table
+    color: Theme.colors.panel
+    clip: true
+    objectName: "dataHeader"
+    // Moving a column by its title (Daniel 21/11/2026, "fatto semplice e visibile"): past the system's drag distance the
+    // title follows the pointer as a small label, half seen through; a sharp line in the accent shows, live, where it
+    // will land; the release moves it (ColumnsController.move, the order kept with the widths in capture()). Esc, or a
+    // release out of the table, leaves everything as it was. Near the heading's edges the table scrolls. A fixed column
+    // (Column.fixed, e.g. the first with the arrow that opens a row) does not move, and no line lands among the fixed
+    // ones at the start. The other columns do not move until the release, and nothing is animated.
+    property string dragKey: ""
+    property string dragTitle: ""
+    property int dragFrom: -1
+    property int dropAt: -1
+    property real dragX: 0
+    property real dragY: 0
+    property bool dragOutside: false
+    property bool cancelled: false
+    // the edge of the column being widened, laid once for each turn of the events
+    property Item resizingEdge: null
+    Later { id: widthLater; onTriggered: if (header.resizingEdge) header.resizingEdge.apply() }
+    readonly property real threshold: Qt.styleHints.startDragDistance
+    readonly property real scrollEdge: Theme.space.XXL
+    readonly property int firstFree: {
+        const items = table.columnItems
@@ -152 +32 @@
-        while (i < columns.length - 1 && lefts[i + 1] <= x) i++
+        while (i < items.length && items[i].fixed) i++
@@ -155,5 +35,5 @@
-    // a fixed number of cells per row while the width stays (the Repeater is not made again at each column scrolled)
-    readonly property int columnsInView: {
-        if (!columns.length) return 0
-        const narrowest = Math.max(1, Math.min.apply(null, widths))
-        return Math.min(columns.length, Math.ceil(available / narrowest) + 1)
+    readonly property bool dropChanges: dragKey !== "" && dropAt >= firstFree && dropAt !== dragFrom && dropAt !== dragFrom + 1
+    function boundary(i) {
+        let x = 0
+        for (let k = 0; k < i && k < table.columnItems.length; k++) x += table.columnItems[k].width
+        return x
@@ -161,3 +41,10 @@
-    function cell(row, column) {
-        const value = row && column ? row[column.key] : undefined
-        return value === undefined || value === null ? "" : String(value)
+    function follow(x, y) {
+        dragX = x; dragY = y
+        dragOutside = x < 0 || x > table.width || y < 0 || y > table.height
+        const content = x + table.view.contentX
+        let best = firstFree, distance = Infinity
+        for (let i = firstFree; i <= table.columnItems.length; i++) {
+            const d = Math.abs(boundary(i) - content)
+            if (d < distance) { distance = d; best = i }
+        }
+        dropAt = best
@@ -165,20 +52,4 @@
-
-    // ---- order (sorting) and selection, in model indices
-    readonly property bool live: model !== null && model !== undefined && typeof model === "object" && model.length === undefined
-    readonly property var rowsOf: !live && model && model.length !== undefined ? model : []
-    readonly property var order: {
-        const n = rowsOf.length
-        const out = Array.from({length: n}, (_, i) => i)
-        const col = columns[sortColumn]
-        if (!col || col.sortable !== true) return out
-        const key = col.sortKey || col.key, sign = sortAscending ? 1 : -1
-        out.sort((a, b) => {
-            const x = rowsOf[a] ? rowsOf[a][key] : null, y = rowsOf[b] ? rowsOf[b][key] : null
-            if (x === y) return a - b
-            if (x === null || x === undefined) return 1
-            if (y === null || y === undefined) return -1
-            const c = typeof x === "number" && typeof y === "number" ? x - y
-                    : String(x).localeCompare(String(y), Qt.locale().name, {numeric: true})
-            return c === 0 ? a - b : sign * c
-        })
-        return out
+    function cancelDrag() {
+        const had = dragKey !== ""
+        dragKey = ""; dragTitle = ""; dragFrom = -1; dropAt = -1; dragOutside = false
+        if (had) table.forceActiveFocus()
@@ -186,3 +57,6 @@
-    function sortBy(index) {
-        if (index === sortColumn) sortAscending = !sortAscending
-        else { sortColumn = index; sortAscending = true }
+    function finishDrag() {
+        if (dragKey && !dragOutside && dropChanges) {
+            const items = table.columnItems
+            table.columns.move(dragKey, dropAt < items.length ? items[dropAt].key : "")
+        }
+        cancelDrag()
@@ -190,4 +64,5 @@
-    function isSelected(index) {
-        if (index < 0) return false
-        return selectionMode === "multiple" ? selection.indexOf(index) >= 0 || (selection.length === 0 && index === currentIndex)
-                                            : selectionMode === "single" && index === currentIndex
+    Keys.onShortcutOverride: event => { event.accepted = dragKey !== "" && event.key === Qt.Key_Escape }
+    Keys.onEscapePressed: event => {
+        if (!dragKey) { event.accepted = false; return }
+        cancelled = true
+        cancelDrag()
@@ -195,13 +70,8 @@
-    function displayOf(index) { return live ? index : order.indexOf(index) }
-    function sourceOf(at) { return live ? at : order[at] }
-    function select(index, modifiers) {
-        if (index < 0 || index >= rows.count || selectionMode === "none") return
-        const mods = modifiers || Qt.NoModifier
-        if (selectionMode === "multiple" && (mods & (Qt.ControlModifier | Qt.ShiftModifier))) {
-            const next = selection.length ? selection.slice() : (currentIndex >= 0 ? [currentIndex] : [])
-            const own = next.indexOf(index)
-            if (mods & Qt.ControlModifier) { if (own >= 0) next.splice(own, 1); else next.push(index) }
-            else if (own < 0) next.push(index)
-            selection = next
-        } else {
-            selection = selectionMode === "multiple" ? [index] : []
+    Timer {
+        objectName: "columnDragScroll"; interval: 16; repeat: true
+        running: header.dragKey !== "" && (header.dragX < header.scrollEdge || header.dragX > header.width - header.scrollEdge)
+        onTriggered: {
+            const view = header.table.view
+            const step = header.dragX < header.scrollEdge ? -Theme.space.L : Theme.space.L
+            view.contentX = Math.max(0, Math.min(Math.max(0, view.contentWidth - view.width), view.contentX + step))
+            header.follow(header.dragX, header.dragY)
@@ -209,2 +78,0 @@
-        currentIndex = index
-        rowActivated(index)
@@ -212,4 +80,13 @@
-    function step(delta) {
-        if (!rows.count) return
-        const here = currentIndex >= 0 ? displayOf(currentIndex) : -1
-        select(sourceOf(Math.max(0, Math.min(rows.count - 1, here + delta))))
+    // the label at the pointer and the line where the column will land, over the whole table
+    Rectangle {
+        objectName: "columnDragLabel"; parent: header.table; z: 20
+        visible: header.dragKey !== ""
+        width: Math.min(dragText.implicitWidth + 2 * Theme.space.M, 2 * Theme.size.READING / 3)
+        height: Math.max(0, header.height - 2 * Theme.space.XS)
+        x: Math.round(header.dragX - width / 2); y: Math.round((header.height - height) / 2)
+        // the ground of a selected row and an edge in the accent: it stands out from the heading's band
+        radius: Theme.radius.CARD; color: Theme.colors.select_bg; border.width: 1; border.color: Theme.colors.accent
+        opacity: 0.85
+        Text { id: dragText; anchors.centerIn: parent; width: parent.width - 2 * Theme.space.M
+            text: header.dragTitle; textFormat: Text.PlainText; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter
+            font.family: header.table.font.family; font.pixelSize: header.table.font.pixelSize; color: Theme.colors.text }
@@ -217,3 +94,6 @@
-    onCurrentIndexChanged: if (currentIndex >= 0) {
-        const at = displayOf(currentIndex)
-        if (at >= 0) rows.positionViewAtIndex(at, ListView.Contain)
+    Rectangle {
+        objectName: "columnDropLine"; parent: header.table; z: 21; antialiasing: false
+        visible: header.dropChanges && !header.dragOutside
+        width: 2; height: header.table.height; y: 0
+        x: Math.round(Math.max(0, Math.min(header.width - width, header.boundary(header.dropAt) - header.table.view.contentX - width / 2)))
+        color: Theme.colors.accent
@@ -221,56 +101,55 @@
-    Keys.onShortcutOverride: event => { event.accepted = event.matches(StandardKey.Copy) || event.matches(StandardKey.SelectAll) }
-    Keys.onPressed: event => {
-        if (event.matches(StandardKey.Copy)) { copyRows(); event.accepted = true; return }
-        if (event.matches(StandardKey.SelectAll)) {
-            if (selectionMode === "multiple") selection = Array.from({length:count}, (_,i)=>sourceOf(i)); event.accepted = true; return
-        }
-        if (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier))) {
-            freezeCell(currentIndex, 0); valueMenu.popup(root, 0, header.height); event.accepted = true; return
-        }
-        if (event.key === Qt.Key_Home) { if (rows.count) select(sourceOf(0)); event.accepted = true }
-        else if (event.key === Qt.Key_End) { if (rows.count) select(sourceOf(rows.count - 1)); event.accepted = true }
-    }
-    Keys.onDownPressed: step(1)
-    Keys.onUpPressed: step(-1)
-    Keys.onReturnPressed: if (currentIndex >= 0) rowActivated(currentIndex)
-
-    // ---- one tooltip for every text cut short (a ToolTip in each cell would be a popup per cell)
-    property Item _tipCell: null
-    ToolTip { parent: root._tipCell || root; visible: root._tipCell !== null && root._tipCell.truncated === true
-        text: root._tipCell ? root._tipCell.text : "" }
-
-    Rectangle { anchors.fill: parent; color: root.ground; visible: root.variant === "view" || root.framed
-        radius: root.framed ? Theme.radius.CONTROL : 0 }
-
-    component Cell: Label {
-        id: cellText
-        required property int column
-        property bool headed: false
-        readonly property var spec: root.columns[column] || ({})
-        x: root.columnLeft(column) - (headed ? rows.contentX : 0)
-        width: root.columnWidth(column)
-        visible: column < root.columns.length
-        leftPadding: Theme.space.M
-        rightPadding: Theme.space.M
-        horizontalAlignment: spec.numeric ? Text.AlignRight : Text.AlignLeft
-        wrapMode: spec.wrap ? Text.Wrap : Text.NoWrap
-        elide: spec.wrap ? Text.ElideNone : Text.ElideRight
-        HoverHandler { onHoveredChanged: if (hovered) root._tipCell = cellText; else if (root._tipCell === cellText) root._tipCell = null }
-    }
-
-    Rectangle { id: header; objectName: root.headerName; width: parent.width
-        height: root.unitRow ? Theme.size.NAV + Theme.text.caption.size + Theme.space.XS : Theme.size.NAV
-        color: Theme.colors.field; visible: rows.count > 0; clip: true
-        readonly property real contentX: rows.contentX
-        Repeater { model: root.columnsInView
-            Item { id: heading; required property int index
-                readonly property int column: root.firstColumn + index
-                readonly property var spec: root.columns[column] || ({})
-                readonly property bool sortable: spec.sortable === true
-                readonly property bool sorted: sortable && root.sortColumn === column
-                x: root.columnLeft(column) - rows.contentX; width: root.columnWidth(column); height: header.height
-                visible: column < root.columns.length
-                Column { id: titles; y: root.unitRow ? Theme.space.S : Math.round((header.height - height) / 2); width: parent.width
-                    Cell { column: heading.column; headed: true; x: 0; text: heading.spec.title || ""; textStyle: "secondary"
-                        rightPadding: Theme.space.M + (heading.sorted ? Theme.space.L : 0) }
-                    Cell { column: heading.column; headed: true; x: 0; text: heading.spec.unit || ""; textStyle: "caption"; visible: root.unitRow }
+    Row {
+        id: headings
+        x: -header.table.view.contentX
+        Repeater {
+            model: header.table.columnItems.length
+            delegate: Item {
+                id: heading
+                required property int index
+                readonly property var modelData: header.table.columnItems[index]
+                width: modelData.width; height: header.height
+                // the column carried stays in its place, faded: the label at the pointer is what moves
+                opacity: header.dragKey === modelData.key ? 0.45 : 1
+                // Daniel 21/11/2026: the order shown on the column ordered, with the full arrow of the kit (up:
+                // ascending, down: descending). headerFeedback (off by default, two variants for Daniel to choose):
+                // the heading lit under the pointer, the ordered column's title in the accent
+                readonly property string order: header.table.sortKey === modelData.key ? header.table.sortOrder : "none"
+                readonly property bool lit: header.table.headerFeedback && (sortArea.containsMouse || order !== "none")
+                // the ground of a row under the pointer, under the pointer and under the ordered column (Daniel 21/11/2026:
+                // «senza il colore d'accento... un fondo leggermente più scuro, come la riga sotto il puntatore»)
+                Rectangle { anchors.fill: parent; color: Theme.colors.hover; visible: heading.lit }
+                Text { objectName: "headingText"; x: 8; anchors.verticalCenter: parent.verticalCenter
+                    width: parent.width-16-(sortArrow.visible ? sortArrow.width+Theme.space.XS : 0)
+                    text: heading.modelData.title; textFormat: Text.PlainText; elide: Text.ElideRight
+                    font.family: header.table.font.family; font.pixelSize: header.table.font.pixelSize
+                    font.weight: header.table.headerFeedback && heading.order !== "none" ? Font.DemiBold : header.table.font.weight
+                    color: Theme.colors.text }
+                Arrow { id: sortArrow; objectName: "sortArrow"; visible: heading.order !== "none"
+                    direction: heading.order === "ascending" ? "up" : "down"; active: true
+                    x: parent.width-8-width; anchors.verticalCenter: parent.verticalCenter }
+                MouseArea {
+                    id: sortArea; hoverEnabled: header.table.headerFeedback
+                    anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; preventStealing: true
+                    property real startX: 0
+                    onPressed: mouse => { startX = mouse.x; header.cancelled = false }
+                    onPositionChanged: mouse => {
+                        if (!pressed || header.cancelled || !(pressedButtons & Qt.LeftButton)) return
+                        const p = mapToItem(header, mouse.x, mouse.y)
+                        if (!header.dragKey) {
+                            if (heading.modelData.fixed || Math.abs(mouse.x - startX) < header.threshold) return
+                            header.dragKey = heading.modelData.key; header.dragTitle = heading.modelData.title
+                            header.dragFrom = heading.index; header.forceActiveFocus()
+                        }
+                        header.follow(p.x, p.y)
+                    }
+                    onReleased: mouse => {
+                        if (mouse.button === Qt.RightButton) { header.table.openColumnsMenu(); return }
+                        if (header.dragKey) {
+                            const p = mapToItem(header, mouse.x, mouse.y)
+                            header.follow(p.x, p.y)
+                            header.finishDrag()
+                        } else if (!header.cancelled && Math.abs(mouse.x - startX) < header.threshold)
+                            header.table.requestSort(heading.modelData.key)
+                        header.cancelled = false
+                    }
+                    onCanceled: header.cancelDrag()
@@ -278,4 +157,28 @@
-                Arrow { visible: heading.sorted; direction: root.sortAscending ? "up" : "down"; width: Theme.icon.CONTROL; height: Theme.icon.CONTROL     // R592
-                    anchors.right: parent.right; anchors.rightMargin: Theme.space.S; y: titles.y }
-                TapHandler { enabled: heading.sortable; onTapped: root.sortBy(heading.column) }
-                HoverHandler { enabled: heading.sortable; cursorShape: Qt.PointingHandCursor }
+                Rectangle { x: parent.width-1; width: 1; height: parent.height; color: Theme.colors.line }
+                // The edge stays under the pointer (Daniel 20/11/2026): the pointer is taken in the row of the
+                // headings, whose coordinates are the table's own and move neither with the edge nor with the
+                // horizontal scroll; the width is where the pointer is less where the column starts, less where the
+                // pointer took the edge. From the press every time, so past a limit the column stops and, coming back,
+                // starts again from the right point. One width for each turn of the events (the header's widthLater);
+                // while dragged the rows keep their heights (DataTable.resizingColumn)
+                MouseArea {
+                    id: edge
+                    objectName: "columnEdge-" + heading.modelData.key
+                    x: parent.width-5; width: 10; height: parent.height; cursorShape: Qt.SplitHCursor
+                    property real grip: 0
+                    property real wanted: 0
+                    property string columnKey: ""
+                    property bool moved: false
+                    function apply() { if (columnKey && moved) header.table.columns.resize(columnKey, wanted) }
+                    onPressed: mouse => { columnKey = heading.modelData.key; moved = false; header.table.resizingColumn = true
+                        grip = mapToItem(headings, mouse.x, 0).x - (heading.x + heading.width) }
+                    onPositionChanged: mouse => {
+                        if (!pressed) return
+                        wanted = mapToItem(headings, mouse.x, 0).x - grip - heading.x
+                        moved = true
+                        header.resizingEdge = edge; widthLater.ask()
+                    }
+                    onReleased: { apply(); columnKey = ""; header.table.resizingColumn = false }
+                    onCanceled: { columnKey = ""; header.table.resizingColumn = false }
+                    onDoubleClicked: header.table.fitColumn(heading.modelData.key)
+                }
@@ -285,86 +188 @@
-    ListView { id: rows; objectName: root.viewName; anchors.top: header.bottom; anchors.bottom: footer.top; width: parent.width; clip: true
-        model: root.live ? root.model : root.order.length; reuseItems: true
-        contentWidth: root.contentWidth
-        flickableDirection: Flickable.AutoFlickIfNeeded
-        boundsBehavior: Flickable.StopAtBounds
-        delegate: Rectangle { id: row; required property int index; required property var model
-            C.ContextMenu.menu: valueMenu
-            C.ContextMenu.onRequested: position => {
-                root.forceActiveFocus(Qt.PopupFocusReason)
-                let column = 0
-                while (column + 1 < root.columns.length && root.columnLeft(column + 1) <= position.x) ++column
-                root.freezeCell(row.source, column)
-            }
-            readonly property int source: root.live ? index : root.order[index] === undefined ? -1 : root.order[index]
-            readonly property var rowData: root.live ? model : source >= 0 ? root.rowsOf[source] : null
-            objectName: root.rowName ? root.rowName + source : ""
-            width: root.contentWidth
-            height: Math.max(root.rowHeight, cells.tallest + Theme.space.S)
-            color: root.isSelected(source) ? Theme.colors.select_bg : hover.hovered ? Theme.colors.hover : "transparent"
-            Accessible.role: Accessible.Row
-            Accessible.selected: root.isSelected(source)
-            Accessible.name: root.columns.map(col => root.cell(rowData, col)).join(", ")
-            Item { id: cells; anchors.fill: parent
-                property real tallest: 0
-                function measure() {
-                    let h = 0
-                    for (const c of children) if (c.visible && c.spec && c.spec.wrap) h = Math.max(h, c.implicitHeight)
-                    tallest = h
-                }
-                Repeater { model: root.columnsInView
-                    Cell { required property int index
-                        column: root.firstColumn + index
-                        objectName: root.cellName ? root.cellName + row.source + "-" + column : ""
-                        height: parent.height; verticalAlignment: Text.AlignVCenter
-                        text: root.cell(row.rowData, spec)
-                        textStyle: typeof root.emphasis === "function" && row.rowData && root.emphasis(row.rowData, spec) ? "strong" : "body"
-                        onImplicitHeightChanged: cells.measure()
-                    }
-                }
-            }
-            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: Theme.line.HAIR; color: Theme.colors.line_soft }
-            HoverHandler { id: hover }
-            TapHandler { id: tap
-                // the row is chosen at the press, as the Widgets lists do (test_fidelity), with the press's modifiers;
-                // at the tap when selectOnPress is false
-                onPressedChanged: if (pressed) {
-                    root.forceActiveFocus(Qt.MouseFocusReason)
-                    if (root.selectOnPress) root.select(row.source, tap.point.modifiers)
-                }
-                onTapped: if (!root.selectOnPress) root.select(row.source, tap.point.modifiers)
-                onDoubleTapped: root.rowDoubleClicked(row.source)
-            }
-        }
-        T.ScrollBar.vertical: ScrollBar { id: tableBar; fades: false }
-        T.ScrollBar.horizontal: ScrollBar { fades: false }
-    }
-    EdgeFades { flickable: rows; barRoom: tableBar.room }
-    Rectangle { id: footer; objectName: root.totalName; anchors.bottom: parent.bottom; width: parent.width; clip: true
-        height: (root.total || root.summary) && rows.count ? root.rowHeight : 0; visible: height > 0; color: Theme.colors.field
-        readonly property real contentX: rows.contentX
-        Label { id: summaryText; visible: root.summary !== ""; width: root.available; height: parent.height; leftPadding: Theme.space.M
-            rightPadding: Theme.space.M; verticalAlignment: Text.AlignVCenter; textStyle: "strong"; text: root.summary; elide: Text.ElideRight
-            HoverHandler { onHoveredChanged: if (hovered) root._tipCell = summaryText; else if (root._tipCell === summaryText) root._tipCell = null } }
-        Repeater { model: root.summary ? 0 : root.columnsInView
-            Cell { required property int index
-                column: root.firstColumn + index; headed: true
-                height: parent.height; verticalAlignment: Text.AlignVCenter
-                textStyle: "strong"; text: root.total ? root.cell(root.total, spec) : "" }
-        }
-    }
-    EmptyState { anchors.fill: parent; visible: rows.count === 0; title: root.emptyTitle; description: root.emptyDescription
-        actionText: root.emptyActionText; onTriggered: root.emptyTriggered() }
-    // framed: the four square corners outside the round ones, in the ground outside, then the outline over everything
-    Shape { id: corners; objectName: "tableCorners"; anchors.fill: parent; z: 20; visible: root.framed
-        preferredRendererType: Shape.CurveRenderer
-        readonly property real r: Theme.radius.CONTROL
-        ShapePath { strokeWidth: -1; fillColor: root.outside; fillRule: ShapePath.OddEvenFill
-            PathSvg { readonly property real w: root.width
-                readonly property real h: root.height
-                readonly property real r: corners.r
-                path: `M0,0 H${w} V${h} H0 Z M${r},0 H${w - r} A${r},${r} 0 0 1 ${w},${r} V${h - r} A${r},${r} 0 0 1 ${w - r},${h}`
-                      + ` H${r} A${r},${r} 0 0 1 0,${h - r} V${r} A${r},${r} 0 0 1 ${r},0 Z` }
-        }
-    }
-    Rectangle { objectName: "tableFrame"; anchors.fill: parent; z: 21; visible: root.framed; color: "transparent"
-        radius: Theme.radius.CONTROL; border.width: Theme.line.HAIR; border.color: Theme.colors.line }
+    Rectangle { y: parent.height-1; width: parent.width; height: 1; color: Theme.colors.line }
```

<!-- Controls/DataTable.qml -->
### Controls/DataTable.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Table.qml
+++ Controls/DataTable.qml
@@ -2,3 +2 @@
-import QtQuick.Controls as C
-import QtQuick.Shapes
-import QtQuick.Templates as T
+import QtQuick.Controls as QQC
@@ -6,23 +4,3 @@
-// r23-tabelle (F5): the one table of the Quick interface, in place of PlantTable (the strings of Impianto),
-// VirtualResultTable and CommonResultTable (the results) and the delegate of the comparison written in CommandDialogs.
-//
-// columns: [{key, title, unit, numeric, weight, minWidth, chars, wrap, sortable, sortKey}]
-//   a column is at least `minWidth` px wide (or `chars` characters of the body text, 8 when neither is given) and takes
-//   its `weight` of the room left; when the minimums do not fit, the table scrolls sideways and only the columns in
-//   view are made (the annual matrices of 366 days). A text too long ends with dots and is whole in the tooltip;
-//   `wrap: true` lets it go on more lines instead (the row grows with the cells in view).
-// model: a JS array of objects, or a live model (QAbstractListModel, ListModel: the columns' keys are its roles; it
-//   sorts itself); rows are made only while in view (ListView, reuseItems).
-// sorting: a click on a `sortable` heading sorts by it, a second click turns the order; `sortKey` reads another field
-//   (the raw number behind a formatted text).
-// selection (docs/quick/regole.md, R529): with selectionMode "multiple" a click starts again with that row, Shift+click
-//   adds, Ctrl+click toggles; "single" (the default) keeps one row; "none" none. Indices are always of the model.
-// variant: "card" (on a card) or "view" (on the ground of a view: the results).
-// The bar keeps its lane (R520, `room`), the rows dissolve under heading and total (EdgeFades), the ends rebound
-// (M.ScrollBar's Rebound).
-// framed: the table in its own outline, Theme.radius.CONTROL round, as a list (R555, Daniel 14/11/2026: «agli angoli
-//   arrotondati manca il contorno, i due in alto (l'intestazione ci dipinge sopra) e quello in basso a sinistra (le righe
-//   ci dipingono sopra)»): the outline is drawn above heading, rows, fades and total, and the square corners outside
-//   its arcs are painted in `outside`, the ground the table stands on, so nothing inside shows past the round corners
-//   whatever is chosen, hovered or scrolled under them.
-Item {
+import Casa.Tables 1.0
+
+Surface {
@@ -30,29 +8,119 @@
-    property var columns: []
-    property var model: []
-    property int currentIndex: -1
-    property var selection: []
-    property string selectionMode: "single"
-    // a row is chosen at the press (the Widgets lists); false: at the tap, when choosing reshapes what is around the
-    // table (the strings: «Stringa scelta» opens above it) and would take the drag that scrolls it away
-    property bool selectOnPress: true
-    property string variant: "card"
-    property bool framed: false
-    // the first opaque ground above the table (a card, a dialog's window, a page)
-    property color outside: _groundAbove()
-    function _groundAbove() {
-        const revision = Theme.revision
-        for (let up = root.parent; up; up = up.parent) {
-            const own = up.background !== undefined && up.background !== null ? up.background.color : undefined
-            if (own !== undefined && own.a > .99) return own
-            if (up.color !== undefined && up.color.a > .99) return up.color
-        }
-        return Theme.colors.panel
-    }
-    property int sortColumn: -1
-    property bool sortAscending: true
-    property var total: null
-    // one line under the rows in place of the totals per column (the strings: how many, the modules left out)
-    property string summary: ""
-    property real rowHeight: Theme.size.NAV
-    // the cell drawn strong (the best of a comparison): a function (row, column) -> bool
-    property var emphasis: null
+    property var model: null
+    property var columns: null
+    property var state: null
+    property bool wholeText: false
+    property bool reducedMotion: Theme.reducedMotion
+    property var measureText: null
+    property var elideText: null
+    property var fitText: null
+    // A host may supply representative longest strings for each numeric column.
+    property var numericSamples: null
+    onNumericSamplesChanged: numericLater.ask()
+    // What the table does a turn later is its own (Later), and goes with it: the numeric widths, once for all that
+    // changed in a turn; the saved row placed again once the rows are laid; a text asked on a row not yet made; the
+    // row heights finished out of a scroll
+    Later { id: numericLater; onTriggered: root.updateNumericWidths() }
+    Later { id: settleLater; onTriggered: root.settleRestore() }
+    Later { id: openLater; onTriggered: root.openPendingText() }
+    Later { id: finishLater; onTriggered: extension.finish() }
+    function updateNumericWidths() {
+        if (!columns || !numericSamples) return
+        const widths = {}
+        for (const column of columns.allColumns) {
+            if (!column.numeric) continue
+            const title = fontMetrics.advanceWidth(column.title) + 2 * Theme.space.M + Theme.icon.CONTROL + Theme.space.XS
+            const value = fontMetrics.advanceWidth(numericSamples[column.key] || "") + 2 * Theme.space.M
+            widths[column.key] = Math.ceil(Math.max(title, value))
+        }
+        columns.set_natural_widths(widths)
+    }
+    property string highlight: ""
+    property bool filterActive: false
+    property string accessibilityName: Theme.tr("Data table")
+    onFilterActiveChanged: if (state) state.set_filter_active(filterActive)
+    property var totals: ({})
+    property font font: Qt.font({family: Theme.fontFamily, pixelSize: Theme.type.BODY})
+    readonly property real fontLineHeight: fontMetrics.height
+    property real rowHeight: Math.max(28, Math.ceil(fontLineHeight)+8)
+    property real headerHeight: Math.max(32, rowHeight)
+    // the bar's lane and the air before it (the edges' rule, ControlMetrics): the last column never touches the bar
+    property real scrollbarWidth: ControlMetrics.scrollLane + ControlMetrics.scrollBreath
+    property real footerHeight: Object.keys(totals).length ? rowHeight : 0
+    property bool selectionActive: root.Window.window ? root.Window.window.active : activeFocus
+    onActiveFocusChanged: if (activeFocus && rows) rows.forceActiveFocus()
+    readonly property color accent: Theme.colors.accent
+    readonly property color foreground: Theme.colors.text
+    readonly property color selectionColor: Theme.mix(fill, accent, 0.24)
+    readonly property color inactiveSelectionColor: Theme.mix(fill, accent, 0.13)
+    readonly property color bandColor: Theme.mix(fill, foreground, 0.04)
+    property color highlightColor: "#ffe170"
+    readonly property var columnItems: columns ? columns.items : []
+    // The columns without their widths, and the widths alone: a column dragged wider changes the widths only, and a
+    // cell reads the rest from columnMeta, which stays the same object, so it is not evaluated again (Daniel
+    // 20/11/2026: «il ridimensionamento delle colonne è molto lento e scattante»: every visible cell, its text and
+    // its Python calls, ran again at each move of the mouse)
+    property var columnMeta: []
+    readonly property var columnWidths: columnItems.map(c => c.width)
+    // The columns menu likewise: its items were made again at every move (one MenuItem for each of the columns)
+    property var columnChoices: []
+    function refreshMeta() {
+        const next = columnItems.map(c => { const m = Object.assign({}, c); delete m.width; return m })
+        if (JSON.stringify(next) !== JSON.stringify(columnMeta)) columnMeta = next
+        const choices = columns ? columns.allColumns.map(c => ({key: c.key, title: c.title, visible: c.visible})) : []
+        if (JSON.stringify(choices) !== JSON.stringify(columnChoices)) columnChoices = choices
+    }
+    // While a column is dragged (DataHeader) the rows are only laid out again (the elisions are kept by width) and keep
+    // their heights; everything is measured again once, at the release
+    property bool resizingColumn: false
+    onResizingColumnChanged: if (!resizingColumn) invalidateHeights()
+    onColumnItemsChanged: {
+        // while a border is dragged only the widths change: the columns' names and kinds (a conversion from Python and
+        // two JSON comparisons at every step) wait for the release
+        if (!ControlMetrics.resizing) refreshMeta()
+        if (!extension || !rows || !textTools) return
+        if (resizingColumn || ControlMetrics.resizing) rows.forceLayout(); else invalidateHeights()
+    }
+    readonly property var view: rows
+    readonly property var header: heading
+    readonly property var extension: extension
+    readonly property real dpr: Screen.devicePixelRatio
+    onDprChanged: invalidateHeights()
+    readonly property bool editing: editor.visible
+    readonly property int currentRow: state && model ? model.rowForKey(state.currentKey) : -1
+    readonly property int currentColumnIndex: {
+        const key = state ? state.currentColumn : ""
+        const found = columnItems.findIndex(c => c.key === key)
+        return Math.max(0, found)
+    }
+    readonly property var selectedRows: {
+        const result = ({})
+        if (state && model) for (const key of state.selectedKeys) {
+            const row = model.rowForKey(key)
+            if (row >= 0) result[row] = true
+        }
+        return result
+    }
+    property string sortKey: ""
+    property string sortOrder: "none"
+    // the headings lit under the pointer and the ordered one marked in a neutral tone (DataHeader): Daniel's choice of
+    // 21/11/2026, on by default (no accent colour)
+    property bool headerFeedback: true
+    property string editKey: ""
+    property bool committing: false
+    property int editRow: -1
+    property int editColumn: -1
+    property var pendingOpen: null
+    property int polishCount: 0
+    property int liveDelegates: 0
+    property int createdDelegates: 0
+    property int destroyedDelegates: 0
+    property int doubleClicks: 0
+    property int restoreRow: -1
+    property real restoreOffset: 0
+    property bool restoring: false
+    property bool sourceSettled: true
+    property var naturalHeights: ({})
+    property var rowHeights: ({})
+    property bool changingHeights: false
+    // the empty state (docs/22, row 9): shown when no row is left, with the reason and, if any, the action that
+    // fills the table again (for a filtered one, «Remove the filters»)
@@ -62,16 +130 @@
-    // names for the tests and the tools: the view, a row (+ model index), a cell (+ row-column), heading and total
-    property string viewName: "tableView"
-    property string rowName: ""
-    property string cellName: ""
-    property string headerName: "tableHeader"
-    property string totalName: "tableTotal"
-    readonly property alias view: rows
-    // the rows made ahead of the ones in view, in the background (ListView's cacheBuffer); 0 for a table that a section
-    // makes and takes away at once (Settings > Keyboard): a row still being made when the table goes is a warning
-    property alias cacheBuffer: rows.cacheBuffer
-    readonly property int count: rows.count
-    readonly property color ground: variant === "view" ? Theme.colors.view : Theme.colors.card
-    // a heading of one line when no column has a unit (the shortcuts): the line of the units would stand empty
-    readonly property bool unitRow: columns.some(col => (col.unit || "") !== "")
-    signal rowActivated(int index)
-    signal rowDoubleClicked(int index)
+    property string emptyIcon: ""
@@ -79,5 +132,338 @@
-    implicitWidth: Theme.size.READING
-    implicitHeight: Theme.size.NAV * 8
-    // R631, R601: the height that shows every row, for a table laid in a page that already scrolls (a section of a
-    // panel): it takes this and never scrolls inside it. At least a row each (the rows not made yet have no height).
-    readonly property real wholeHeight: rows.count ? header.height + Math.max(rows.contentHeight, rows.count * rowHeight) + footer.height : implicitHeight
+    signal toggleRequested(string key)
+    signal sortRequested(string columnKey, string order)
+    signal copyRequested(var keys, var columnKeys, string mode)
+    // An optional spreadsheet host resolves row identity and owns its clipboard changes.
+    property var clipboardActions: null
+    readonly property string clipboardMode: clipboardActions && chosenKeys.length <= 1
+        && currentColumnIndex >= 0 && columnItems[currentColumnIndex]?.key !== clipboardActions.rowColumn ? "cell" : "rows"
+    function cellClipboard(action) {
+        if (!clipboardActions || !state || action !== "paste" && !state.selectable(state.currentKey)) return false
+        const column = columnItems[currentColumnIndex]?.key || ""
+        return clipboardActions[action](state.currentKey, column, clipboardMode, chosenKeys)
+    }
+    signal activateRequested(string key, int modifiers)
+    // The rows chosen (21/11/2026, Daniel on Quotario: «con tasto destro mi toglie la selezione complessiva e mi
+    // seleziona solo una voce e non mi dà grandi capacità di controllo»): the right button on a row already chosen keeps
+    // the group, on another row it chooses that row alone; Ctrl+A chooses every row shown (after the filters), Esc none.
+    // The menu of the right button ends with the host's commands for the rows chosen: `contextCommands`, Command
+    // objects of the catalogue (commands.py), each with its text for the number of rows (Command.counted, «Elimina 7
+    // voci») and, while off, its reason beside it; contextRequested(keys) comes just before the menu opens.
+    property var contextCommands: []
+    signal contextRequested(var keys)
+    readonly property var chosenKeys: state && model
+        ? state.selectedKeys.slice().sort((a, b) => model.rowForKey(a) - model.rowForKey(b)) : []
+    // Moving rows by dragging them (rowsMovable, the host's choice): past the system's drag distance the row's label (or
+    // «7 rows») follows the pointer, a sharp line in the accent shows where they will land, near the top and the foot
+    // the rows scroll, Esc or a release out of the table leave everything as it was; the release asks the host
+    // (rowsMoveRequested: the keys in their order, the row they land before, "" at the end, and its group, the
+    // nearest row above it less deep, "" at the top level). The host decides, and may ask first. The look of the
+    // columns moved by their titles (DataHeader).
+    // Optional host contracts for compact actions and the editable insertion row.
+    // cellAction(key, column, selected) returns {icon or glyph, text, enabled?, choices?}.
+    // A choices array uses SplitButton's {text, enabled?} entries. -1 is the main command.
+    property var cellAction: null
+    signal cellActionRequested(string key, string column, int choice)
+    property var isNewRow: null
+    // On the first character the host can insert a normal row and return its stable key.
+    property var materializeNewRow: null
+    property string insertionKey: ""
+    property string insertionColumn: ""
+    Connections {
+        target: editor.field
+        function onTextChanged() {
+            if (!editor.visible || !editor.editing || !editor.text || !root.insertionKey || !root.materializeNewRow) return
+            const draft = root.insertionKey, column = root.insertionColumn, value = editor.text
+            root.insertionKey = ""
+            const key = root.materializeNewRow(draft, column, value)
+            const row = key ? root.model.rowForKey(key) : -1
+            if (row >= 0) {
+                root.editKey = key
+                root.editRow = row
+                root.state.choose(key, 0)
+            }
+        }
+    }
+    property bool singleSelection: false
+    onSingleSelectionChanged: if (state) state.set_single_selection(singleSelection)
+    property bool rowsMovable: false
+    // canDrop(keys, beforeKey, parentKey) decides both feedback and delivery.
+    property var canDrop: null
+    property int dropParentRow: -1
+    readonly property string dropParentKey: dropParentRow >= 0 && model ? model.rowKey(dropParentRow) : ""
+    readonly property string dropBeforeKey: model && dropRow >= 0 && dropRow < rows.rows ? model.rowKey(dropRow) : ""
+    signal rowsMoveRequested(var keys, string beforeKey, string parentKey)
+    property var dragKeys: []
+    property int dropRow: -1
+    property real dragX: 0
+    property real dragY: 0
+    property bool dragOutside: false
+    readonly property bool dropChanges: {
+        if (!dragKeys.length || dropRow < 0 || !model) return false
+        const rowsOf = dragKeys.map(k => model.rowForKey(k)).sort((a, b) => a - b)
+        const contiguous = rowsOf[rowsOf.length - 1] - rowsOf[0] === rowsOf.length - 1
+        if (contiguous && dropRow >= rowsOf[0] && dropRow <= rowsOf[rowsOf.length - 1] + 1
+                && rowParentIndex(rowsOf[0]) === dropParentRow) return false
+        return !canDrop || canDrop(dragKeys, dropBeforeKey, dropParentKey)
+    }
+    // The indent of a cell's text, in one place (Daniel 27/11/2026: «9 + depth * 14» was written in three files): the
+    // first column steps in with the row's depth, the others keep the same margin. DataCell, measureRow and an app
+    // that indents another column (Quotario's number beside its class column) ask here.
+    function leadOf(column, depth) { return column === 0 ? 9 + depth * 14 : 8 }
+    // The tree of a row's leaves (Daniel 28/11/2026 on Quotario's measure lines, «rametti corti», the sketch
+    // bozzetto-gerarchia-misure-R02): under the open arrow a thin stem on the axis of its point, a short rounded twig to
+    // each leaf, the last one closing the stem with its curve; at the table's edge, where the selection's bar stands,
+    // a lighter bar along the open row and its leaves. Only leaves (rows with nothing to open) get twigs: a group of
+    // rows that open again keeps its arrows. DataCell draws them; `treeLines: false` leaves them out.
+    property bool treeLines: true
+    readonly property real treeLine: ControlMetrics.branchLine
+    readonly property color treeInk: Theme.mix(fill, foreground, 0.3)
+    readonly property color treeRail: Theme.mix(fill, foreground, 0.12)
+    // a row's decor (band, depth, kind, open) from its first cell, as the view has it (never a read of the model:
+    // test_reset_loads_the_view_once); -1 past the rows, null when the view has not made that row (past its edge)
+    function rowDecorOf(row) {
+        if (row < 0 || row >= rows.rows) return -1
+        const cell = rows.itemAtCell(Qt.point(0, row))
+        // A pooled or not-yet-loaded neighbour must not change the shape of the last twig.
+        return cell && !cell.pooled && cell.row === row ? cell.decor : null
+    }
+    // bumped when rows come or go and when the view lays them out, so that a leaf that becomes or stops being the last
+    // asks again
+    property int treeRevision: 0
+    // Rows that come and go move (Daniel 10/12/2026, proposals 3, 5, 6 and 9 of 09/12/2026): rows that come (an entry
+    // opened, a row added, rows pasted) grow from nought, those below coming down with them; rows that go (an entry
+    // closed, a row removed) close and fade where they were, those below coming up. Theme.motion.FAST with EASE. The
+    // model has changed already: the first frame shows the result on its way, and a press, a key or a scroll end the
+    // motion at once (finishMotion). Immediate with less motion, out of view, for more rows than the view shows, and
+    // when a frame of the heights costs more than 16 ms (RowExtension). Only rows inserted or removed move: a reset
+    // (a file opened, a filter, a sort) never does. `rowMotion: false` leaves it out.
+    property bool rowMotion: true
+    readonly property bool rowMotionOn: rowMotion && !reducedMotion
+    property int growFirst: -1
+    property int growLast: -1
+    property var growKeys: []
+    property int closeFrom: -1
+    property real closeHeight: 0
+    property real closeProgress: 1
+    readonly property real closeShift: closeHeight * (1 - closeProgress)
+    property real closingTop: 0
+    property var closingRows: []
+    function motionFits(first, last) {
+        // never under a cell's text being written: the row made by its first character is there at once
+        return rowMotionOn && root.visible && sourceSettled && restoreRow < 0 && !resizingColumn && !ControlMetrics.resizing
+            && !editor.visible
+            && rows.rows > 0 && first >= rows.topRow && first <= rows.bottomRow + 1
+            && last - first < Math.max(1, rows.bottomRow - rows.topRow + 1)
+    }
+    function growRows(first, last) {
+        if (!motionFits(first, last)) return
+        const start = Date.now(), starts = ({}), targets = ({}), keys = []
+        for (let row = first; row <= last; row++) {
+            const key = model.rowKey(row)
+            starts[key] = 0
+            targets[key] = measureRow(row)
+            keys.push(key)
+        }
+        growKeys = keys; growFirst = first; growLast = last
+        // the view lays the rows out once, for the insertion, already with their start heights: no layout of its own
+        changingHeights = true
+        extension.startTransition(starts, targets, false, Date.now() - start)
+        changingHeights = false
+        if (!extension.busy) { growFirst = -1; growLast = -1 }
+    }
+    // the rows going, as they are drawn, into closingRows: their ground and their texts close and fade over the gap
+    function closeRows(first, last) {
+        if (!motionFits(first, last) || first > rows.bottomRow) return
+        const left = Math.max(0, rows.leftColumn), ghost = []
+        let top = -1, height = 0
+        for (let row = first; row <= Math.min(last, rows.bottomRow); row++) {
+            const lead = rows.itemAtCell(Qt.point(left, row))
+            if (!lead) return
+            if (top < 0) top = lead.y
+            const cells = []
+            for (let column = left; column <= rows.rightColumn; column++) {
+                const cell = rows.itemAtCell(Qt.point(column, row))
+                if (cell && !cell.action) cells.push({x: cell.x + cell.textItem.x, y: cell.textItem.y, width: cell.textItem.width,
+                                                       text: cell.textItem.text, right: !!cell.metadata.numeric,
+                                                       elide: cell.textItem.elide})
+            }
+            ghost.push({y: lead.y - top, height: lead.height, color: lead.color, cells: cells})
+            height += lead.height
+        }
+        closingTop = top; closingRows = ghost
+        closeFrom = first; closeHeight = height
+        closing.restart()
+    }
+    function finishClosing() {
+        closing.stop()
+        closeProgress = 1; closeHeight = 0; closeFrom = -1
+        if (closingRows.length) closingRows = []
+    }
+    // every motion of the table ends here, at its last frame: a press, a key, a scroll, a new source
+    function finishMotion() {
+        if (!extension) return
+        if (extension.busy) extension.finish()
+        finishClosing()
+        dropSlide.stop(); dropLag = 0
+        landing.complete()
+        if (copyFlash.length) copyFlash = []
+    }
+    NumberAnimation { id: closing; target: root; property: "closeProgress"; from: 0; to: 1
+        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE; onFinished: root.finishClosing() }
+    // each step drawn again by the software compositor as well, which keeps the rows in a raster (Surface)
+    onCloseProgressChanged: redraw()
+    function rowParent(row) {
+        const index = rowParentIndex(row)
+        return index >= 0 ? model.rowKey(index) : ""
+    }
+    function rowParentIndex(row) {
+        if (!model || row < 0 || row >= rows.rows) return -1
+        const depth = (projection.rowDecor(row) >> 1) & 127
+        if (!depth) return -1
+        let mother = row - 1
+        while (mother >= 0 && ((projection.rowDecor(mother) >> 1) & 127) >= depth) mother--
+        return depth > 0 ? mother : -1
+    }
+    function rowTop(row) {
+        if (row <= 0) return 0
+        const cell = rows.itemAtCell(Qt.point(Math.max(0, rows.leftColumn), Math.min(row, rows.rows - 1)))
+        if (!cell) return row * rowHeight
+        return row < rows.rows ? cell.y : cell.y + cell.height
+    }
+    function followRows(x, y) {
+        // x, y in the table's coordinates
+        dragX = x; dragY = y
+        dragOutside = x < 0 || x > width || y < 0 || y > height
+        const at = y - rows.y + rows.contentY
+        const found = rows.cellAtPosition(Qt.point(rows.contentX + 1, Math.max(0, Math.min(rows.contentHeight - 1, at))), false)
+        const cell = found.y >= 0 ? rows.itemAtCell(found) : null
+        dropRow = cell ? found.y + (at > cell.y + cell.height / 2 ? 1 : 0) : at <= 0 ? 0 : rows.rows
+        dropParentRow = rowParentIndex(cell ? found.y : Math.min(dropRow, rows.rows - 1))
+        if (cell && ((cell.decor >> 8) & 3) === 2) {
+            dropParentRow = found.y
+            dropRow = found.y + 1
+        }
+        redraw()          // the label and the line drawn again by the software compositor as well
+    }
+    function cancelRowDrag() {
+        const had = dragKeys.length > 0
+        dragKeys = []; dropRow = -1; dropParentRow = -1; dragOutside = false
+        dropLineTop = -1; dropSlide.stop(); dropLag = 0
+        if (had) redraw()
+    }
+    // Daniel 10/12/2026, proposal 7: the line slides from the gap it left to the new one (the rows' top in the
+    // content, so a scroll does not slide it), and at the release the label carried comes down onto the rows landed
+    // and fades, Theme.motion.FAST with EASE. The rows are in their places at once; the label only says where.
+    property real dropLag: 0
+    property real dropLineTop: -1
+    NumberAnimation { id: dropSlide; target: root; property: "dropLag"; to: 0
+        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE }
+    onDropLagChanged: redraw()
+    onDropRowChanged: {
+        const top = dropRow >= 0 && dragKeys.length ? rowTop(dropRow) : -1
+        if (rowMotionOn && dropLineTop >= 0 && top >= 0) { dropLag += dropLineTop - top; dropSlide.restart() }
+        else { dropSlide.stop(); dropLag = 0 }
+        dropLineTop = top
+    }
+    property real landProgress: 1
+    property real landX: 0
+    property real landFrom: 0
+    property real landTo: 0
+    property string landText: ""
+    property string landKey: ""
+    NumberAnimation { id: landing; target: root; property: "landProgress"; from: 0; to: 1
+        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE }
+    onLandProgressChanged: redraw()
+    // the row landed is placed by the host, maybe a turn later: the label goes where it is once it is there
+    Later { id: landLater; onTriggered: {
+        const row = root.model ? root.model.rowForKey(root.landKey) : -1
+        const cell = landing.running && row >= 0 ? rows.itemAtCell(Qt.point(Math.max(0, rows.leftColumn), row)) : null
+        if (cell) root.landTo = rows.y + cell.y - rows.contentY + (cell.height - rowDragLabel.height) / 2
+    } }
+    function finishRowDrag() {
+        const lands = dragKeys.length > 0 && !dragOutside && dropChanges && rowMotionOn
+        if (lands) {
+            landX = rowDragLabel.x; landFrom = rowDragLabel.y; landText = rowDragText.text; landKey = dragKeys[0]
+            landTo = rowDropLine.y + rowDropLine.height / 2 - rowDragLabel.height / 2
+        }
+        if (dragKeys.length && dragOutside) dragPoint.Drag.drop()
+        else if (dropChanges) rowsMoveRequested(dragKeys.slice(), dropBeforeKey, dropParentKey)
+        cancelRowDrag()
+        if (lands) { landing.restart(); landLater.ask() }
+    }
+    // Editing in a cell (21/11/2026, Quotario's study: «DataTable.editable(row, column) e un segnale cellEdited»): the
+    // host says which cells may be written (`editable(key, column)`), may refuse a value with its reason
+    // (`commitEdit(key, column, text)` returns "" or the reason) and hears the value accepted (cellEdited). F2, a double
+    // click or the cell's menu open the field; the other columns keep the read-only field of the whole text.
+    property var editable: null
+    property var commitEdit: null
+    signal cellEdited(string key, string column, string text)
+    function cellEditable(row, column) {
+        return !!editable && row >= 0 && column >= 0 && column < columnItems.length
+            && editable(model.rowKey(row), columnItems[column].key) === true
+    }
+    // The host may reorder the model, resize the table or change focus synchronously during a commit.
+    function commitText(onward, restoreFocus = true) {
+        if (committing || !editor.visible) return
+        if (!editor.editing) { hideText(); return }
+        const key = editKey, column = insertionColumn, text = editor.text
+        committing = true
+        try {
+            const reason = commitEdit && !insertionKey ? String(commitEdit(key, column, text) || "") : ""
+            if (reason) { editor.reason = reason; editor.field.forceActiveFocus(); return }
+            const draft = !!insertionKey
+            hideText()
+            if (restoreFocus) rows.forceActiveFocus()
+            if (!draft) cellEdited(key, column, text)
+        } finally {
+            committing = false
+        }
+        if (!onward) return
+        const row = model.rowForKey(key), at = columnItems.findIndex(c => c.key === column)
+        if (row < 0 || at < 0) return
+        for (let c = at + 1; c < columnItems.length; c++) {
+            if (!cellEditable(row, c)) continue
+            rows.positionViewAtCell(Qt.point(c, row), TableView.Contain)
+            rows.forceLayout()
+            openText(row, c, 0)
+            break
+        }
+    }
+    QtObject { id: revision; signal changed() }
+    revisionSource: revision
+    property string layoutAnchor: ""
+    property real layoutOffset: 0
+
+    function rememberRowPosition(first) {
+        if (layoutAnchor || !model) return
+        if (restoreRow >= 0) {
+            layoutAnchor = model.rowKey(restoreRow)
+            layoutOffset = restoreOffset
+            return
+        }
+        if (first > rows.topRow || rows.topRow < 0 || !rows.rows) return
+        const cell = rows.itemAtCell(Qt.point(Math.max(0, rows.leftColumn), rows.topRow))
+        if (cell) {
+            layoutAnchor = model.rowKey(rows.topRow)
+            layoutOffset = rows.contentY - cell.y
+        }
+    }
+    function updateRowPositions() {
+        rows.clearRowHeights()
+        treeRevision++
+        redraw()
+        if (!layoutAnchor) return
+        let row = model.rowForKey(layoutAnchor)
+        if (row < 0 && state) row = model.rowForKey(state.anchorKey)
+        layoutAnchor = ""
+        if (row < 0) { restoreRow = -1; return }
+        if (row === rows.topRow && restoreRow < 0) return
+        restoreRow = row
+        restoreOffset = layoutOffset
+        settleLater.ask()
+    }
+    function redraw() { revision.changed() }
+    onHighlightChanged: redraw()
+    onTotalsChanged: redraw()
+    onReducedMotionChanged: if (reducedMotion) extension.finish()
+    surfaceKind: "view"
+    surfaceId: "data-table"
@@ -85,0 +472,4 @@
+    Accessible.name: root.accessibilityName
+    headerItem: heading
+    footerItem: totalRow
+    barItem: verticalBar
@@ -87,190 +477,336 @@
-    property alias cellCopy: cellCommands
-    property string frozenCell: ""
-    property string frozenRows: ""
-    TextActions { id: cellCommands; readOnly: true; wholeText: root.frozenCell }
-    TextActions { id: rowCommands; target: root; popup: valueMenu; readOnly: true; wholeText: root.frozenRows
-        canSelectAllOverride: root.selectionMode === "multiple" && root.count > (root.selection.length || (root.currentIndex >= 0 ? 1 : 0))
-        selectAllHandler: () => root.selection = Array.from({length:root.count}, (_,i)=>root.sourceOf(i)) }
-    function modelRow(index) {
-        return !live ? rowsOf[index] : typeof model.get === "function" ? model.get(index) : textEditing.modelRow(model, index)
-    }
-    function quoted(value) {
-        const t = String(value)
-        return /[\t\n\r"]/.test(t) ? '"' + t.replace(/"/g, '""') + '"' : t
-    }
-    function selectedText() {
-        const result = [columns.map(c => quoted((c.title || "") + (c.unit ? " (" + c.unit + ")" : ""))).join("\t")]
-        for (let display = 0; display < count; ++display) {
-            const source = sourceOf(display)
-            if (isSelected(source)) result.push(columns.map(c => quoted(cell(modelRow(source), c))).join("\t"))
-        }
-        return result.length > 1 ? result.join("\n") : ""
-    }
-    function copyRows() { frozenRows = selectedText(); rowCommands.execute("copy") }
-    function freezeCell(source, column) {
-        const col = columns[column]
-        frozenCell = col ? cell(modelRow(source), col) + (col.unit ? " " + col.unit : "") : ""
-        frozenRows = selectedText()
-    }
-    Menu {
-        id: valueMenu
-        onAboutToShow: { rowCommands.begin(); textEditing.activateMenu(rowCommands, valueMenu) }
-        onClosed: { textEditing.deactivateMenu(valueMenu); rowCommands.end() }
-        readonly property bool targetAvailable: root.visible && root.enabled
-        onTargetAvailableChanged: if (!targetAvailable) close()
-        MenuItem { text: textEditing.labels.cell; enabled: cellCommands.allowed("copy"); onTriggered: cellCommands.execute("copy") }
-        MenuItem { text: textEditing.labels.rows; enabled: rowCommands.allowed("copy"); onTriggered: rowCommands.execute("copy") }
-        MenuItem { text: textEditing.labels.selectAll; enabled: rowCommands.allowed("selectAll"); onTriggered: rowCommands.execute("selectAll") }
-    }
-
-    // ---- columns: widths, lefts, the ones in view
-    function _minWidth(col) {
-        return col.minWidth !== undefined ? col.minWidth : (col.chars || 8) * Theme.type.BODY * 0.62 + 2 * Theme.space.M
-    }
-    readonly property real available: Math.max(0, width - tableBar.room)
-    readonly property var widths: {
-        const mins = columns.map(col => _minWidth(col))
-        const least = mins.reduce((a, b) => a + b, 0)
-        const weights = columns.map(col => col.weight || 1)
-        const sum = Math.max(1e-6, weights.reduce((a, b) => a + b, 0))
-        const extra = Math.max(0, available - least)
-        return mins.map((m, i) => m + extra * weights[i] / sum)
-    }
-    readonly property var lefts: {
-        let x = 0
-        const out = []
-        for (const w of widths) { out.push(x); x += w }
-        out.push(x)
-        return out
-    }
-    readonly property real contentWidth: Math.max(available, lefts[lefts.length - 1] || 0)
-    function columnWidth(index) { return widths[index] || 0 }
-    function columnLeft(index) { return lefts[index] || 0 }
-    readonly property int firstColumn: {
-        const x = rows.contentX
-        let i = 0
-        while (i < columns.length - 1 && lefts[i + 1] <= x) i++
-        return i
-    }
-    // a fixed number of cells per row while the width stays (the Repeater is not made again at each column scrolled)
-    readonly property int columnsInView: {
-        if (!columns.length) return 0
-        const narrowest = Math.max(1, Math.min.apply(null, widths))
-        return Math.min(columns.length, Math.ceil(available / narrowest) + 1)
-    }
-    function cell(row, column) {
-        const value = row && column ? row[column.key] : undefined
-        return value === undefined || value === null ? "" : String(value)
-    }
-
-    // ---- order (sorting) and selection, in model indices
-    readonly property bool live: model !== null && model !== undefined && typeof model === "object" && model.length === undefined
-    readonly property var rowsOf: !live && model && model.length !== undefined ? model : []
-    readonly property var order: {
-        const n = rowsOf.length
-        const out = Array.from({length: n}, (_, i) => i)
-        const col = columns[sortColumn]
-        if (!col || col.sortable !== true) return out
-        const key = col.sortKey || col.key, sign = sortAscending ? 1 : -1
-        out.sort((a, b) => {
-            const x = rowsOf[a] ? rowsOf[a][key] : null, y = rowsOf[b] ? rowsOf[b][key] : null
-            if (x === y) return a - b
-            if (x === null || x === undefined) return 1
-            if (y === null || y === undefined) return -1
-            const c = typeof x === "number" && typeof y === "number" ? x - y
-                    : String(x).localeCompare(String(y), Qt.locale().name, {numeric: true})
-            return c === 0 ? a - b : sign * c
-        })
-        return out
-    }
-    function sortBy(index) {
-        if (index === sortColumn) sortAscending = !sortAscending
-        else { sortColumn = index; sortAscending = true }
-    }
-    function isSelected(index) {
-        if (index < 0) return false
-        return selectionMode === "multiple" ? selection.indexOf(index) >= 0 || (selection.length === 0 && index === currentIndex)
-                                            : selectionMode === "single" && index === currentIndex
-    }
-    function displayOf(index) { return live ? index : order.indexOf(index) }
-    function sourceOf(at) { return live ? at : order[at] }
-    function select(index, modifiers) {
-        if (index < 0 || index >= rows.count || selectionMode === "none") return
-        const mods = modifiers || Qt.NoModifier
-        if (selectionMode === "multiple" && (mods & (Qt.ControlModifier | Qt.ShiftModifier))) {
-            const next = selection.length ? selection.slice() : (currentIndex >= 0 ? [currentIndex] : [])
-            const own = next.indexOf(index)
-            if (mods & Qt.ControlModifier) { if (own >= 0) next.splice(own, 1); else next.push(index) }
-            else if (own < 0) next.push(index)
-            selection = next
-        } else {
-            selection = selectionMode === "multiple" ? [index] : []
-        }
-        currentIndex = index
-        rowActivated(index)
-    }
-    function step(delta) {
-        if (!rows.count) return
-        const here = currentIndex >= 0 ? displayOf(currentIndex) : -1
-        select(sourceOf(Math.max(0, Math.min(rows.count - 1, here + delta))))
-    }
-    onCurrentIndexChanged: if (currentIndex >= 0) {
-        const at = displayOf(currentIndex)
-        if (at >= 0) rows.positionViewAtIndex(at, ListView.Contain)
-    }
-    Keys.onShortcutOverride: event => { event.accepted = event.matches(StandardKey.Copy) || event.matches(StandardKey.SelectAll) }
-    Keys.onPressed: event => {
-        if (event.matches(StandardKey.Copy)) { copyRows(); event.accepted = true; return }
-        if (event.matches(StandardKey.SelectAll)) {
-            if (selectionMode === "multiple") selection = Array.from({length:count}, (_,i)=>sourceOf(i)); event.accepted = true; return
-        }
-        if (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier))) {
-            freezeCell(currentIndex, 0); valueMenu.popup(root, 0, header.height); event.accepted = true; return
-        }
-        if (event.key === Qt.Key_Home) { if (rows.count) select(sourceOf(0)); event.accepted = true }
-        else if (event.key === Qt.Key_End) { if (rows.count) select(sourceOf(rows.count - 1)); event.accepted = true }
-    }
-    Keys.onDownPressed: step(1)
-    Keys.onUpPressed: step(-1)
-    Keys.onReturnPressed: if (currentIndex >= 0) rowActivated(currentIndex)
-
-    // ---- one tooltip for every text cut short (a ToolTip in each cell would be a popup per cell)
-    property Item _tipCell: null
-    ToolTip { parent: root._tipCell || root; visible: root._tipCell !== null && root._tipCell.truncated === true
-        text: root._tipCell ? root._tipCell.text : "" }
-
-    Rectangle { anchors.fill: parent; color: root.ground; visible: root.variant === "view" || root.framed
-        radius: root.framed ? Theme.radius.CONTROL : 0 }
-
-    component Cell: Label {
-        id: cellText
-        required property int column
-        property bool headed: false
-        readonly property var spec: root.columns[column] || ({})
-        x: root.columnLeft(column) - (headed ? rows.contentX : 0)
-        width: root.columnWidth(column)
-        visible: column < root.columns.length
-        leftPadding: Theme.space.M
-        rightPadding: Theme.space.M
-        horizontalAlignment: spec.numeric ? Text.AlignRight : Text.AlignLeft
-        wrapMode: spec.wrap ? Text.Wrap : Text.NoWrap
-        elide: spec.wrap ? Text.ElideNone : Text.ElideRight
-        HoverHandler { onHoveredChanged: if (hovered) root._tipCell = cellText; else if (root._tipCell === cellText) root._tipCell = null }
-    }
-
-    Rectangle { id: header; objectName: root.headerName; width: parent.width
-        height: root.unitRow ? Theme.size.NAV + Theme.text.caption.size + Theme.space.XS : Theme.size.NAV
-        color: Theme.colors.field; visible: rows.count > 0; clip: true
-        readonly property real contentX: rows.contentX
-        Repeater { model: root.columnsInView
-            Item { id: heading; required property int index
-                readonly property int column: root.firstColumn + index
-                readonly property var spec: root.columns[column] || ({})
-                readonly property bool sortable: spec.sortable === true
-                readonly property bool sorted: sortable && root.sortColumn === column
-                x: root.columnLeft(column) - rows.contentX; width: root.columnWidth(column); height: header.height
-                visible: column < root.columns.length
-                Column { id: titles; y: root.unitRow ? Theme.space.S : Math.round((header.height - height) / 2); width: parent.width
-                    Cell { column: heading.column; headed: true; x: 0; text: heading.spec.title || ""; textStyle: "secondary"
-                        rightPadding: Theme.space.M + (heading.sorted ? Theme.space.L : 0) }
-                    Cell { column: heading.column; headed: true; x: 0; text: heading.spec.unit || ""; textStyle: "caption"; visible: root.unitRow }
+    TableProjection {
+        id: projection; sourceModel: root.model; columns: root.columns
+        viewportUpdatesOnly: true
+        firstVisibleRow: Math.max(0, rows.topRow-1)
+        lastVisibleRow: rows.bottomRow+1
+    }
+    FontMetrics { id: fontMetrics; font: root.font }
+    TableText { id: textTools }
+    RowExtension { id: extension
+        onChanged: {
+            if (root.changingHeights) { root.rowHeights = extension.heightsMap; return }
+            root.changingHeights = true
+            root.rowHeights = extension.heightsMap; rows.forceLayout()
+            root.changingHeights = false
+            root.redraw()
+        }
+        onFinished: { root.growFirst = -1; root.growLast = -1 } }
+    function cutText(text, width, font, mode) {
+        return elideText ? elideText(text, width, font, mode) : textTools.elide(text, width, font, mode)
+    }
+    function highlightSpans(text, width, font) { return textTools.spans(text, highlight, width, font, wholeText) }
+    function columnAt(x) {
+        let end = 0
+        for (let i=0; i<columnItems.length; i++) { end += columnItems[i].width; if (x < end) return i }
+        return -1
+    }
+    function updateColumns() {
+        if (columns) columns.layout(width, scrollbarWidth)
+        rows.forceLayout()
+    }
+    // while a border is dragged the columns follow at every frame and the rows keep their heights (ControlMetrics.resizing,
+    // as a column dragged: resizingColumn); the heights and the wrapped texts once at the release
+    onWidthChanged: { closeText(); if (!ControlMetrics.resizing) { extension.invalidate(); naturalHeights = ({}) } updateColumns() }
+    Connections { target: ControlMetrics; function onResizingChanged() { if (!ControlMetrics.resizing) { root.refreshMeta(); root.invalidateHeights() } } }
+    onHeightChanged: rows.forceLayout()
+    onRowHeightChanged: if (rows) rows.forceLayout()
+    onColumnsChanged: { updateColumns(); numericLater.ask() }
+    onModelChanged: {
+        restoreRow = -1; pendingOpen = null
+        finishMotion()
+        sortKey = ""; sortOrder = "none"
+        naturalHeights = ({})
+        if (extension) extension.invalidate()
+        if (editor) closeText()
+        if (tip) tip.visible = false
+        if (state) state.bind_model(model)
+    }
+    onStateChanged: if (state) { state.bind_model(model); state.set_single_selection(singleSelection); state.set_filter_active(filterActive) }
+    onFontChanged: { invalidateHeights(); numericLater.ask() }
+    function invalidateHeights() { rows.clearRowHeights(); closeText(); textTools.invalidate(); naturalHeights = ({}); extension.invalidate(); rows.forceLayout() }
+    function invalidateRows(first, last, removing) {
+        // A renumbering can affect thousands of rows with just a few known heights.
+        // During an extension also visit pending rows, whose heights are not cached yet.
+        const natural = Object.keys(naturalHeights), grown = Object.keys(rowHeights)
+        const sparse = !extension.busy && natural.length + grown.length < last - first + 1
+        const cached = sparse ? Array.from(new Set(natural.concat(grown))) : null
+        const count = sparse ? cached.length : last - first + 1
+        const keys = []
+        for (let i = 0; i < count; ++i) {
+            const key = sparse ? cached[i] : model.rowKey(first + i)
+            const row = sparse ? model.rowForKey(key) : first + i
+            if (row < first || row > last) continue
+            const oldHeight = rowHeights[key] ?? naturalHeights[key]
+            if (oldHeight === undefined && !extension.busy) continue
+            keys.push(key)
+            delete naturalHeights[key]
+            if (!removing && wholeText && row >= rows.topRow && row <= rows.bottomRow) {
+                const height = measureRow(row)
+                if (oldHeight !== height) rows.setRowHeight(row, height)
+            }
+        }
+        if (!keys.length) return
+        // Keep the shared text cache and the rest of the viewport, including an editor on another cell.
+        changingHeights = true
+        extension.discard(keys)
+        changingHeights = false
+    }
+    onWholeTextChanged: changeWholeText()
+    function measureRow(row) {
+        if (!wholeText || !model || row < 0 || row >= rows.rows) return rowHeight
+        const key = model.rowKey(row)
+        if (naturalHeights[key] !== undefined) return naturalHeights[key]
+        let height = rowHeight
+        const decor = projection.rowDecor(row), depth = (decor >> 1) & 127, kind = (decor >> 8) & 3
+        for (let i=0; i<columnItems.length; i++) {
+            const col = columnItems[i]
+            const lead = leadOf(i, depth)
+            const arrow = i === 0 && (kind === 1 || kind === 2) ? 14 : 0
+            const room = Math.max(1, col.width-lead-8-arrow)
+            const text = model.fullText(key, col.key)
+            const measured = measureText ? measureText(text, room, font, dpr)
+                                         : extension.measure(text, room, font, dpr)
+            height = Math.max(height, measured)
+        }
+        naturalHeights[key] = height
+        return height
+    }
+    function changeWholeText() {
+        if (!rows || !model) return
+        closeText()
+        const start = Date.now(), starts = ({}), targets = ({})
+        const top = Math.max(0, rows.topRow), bottom = Math.min(rows.rows-1, rows.bottomRow)
+        for (let r=top; r<=bottom; r++) {
+            const key = model.rowKey(r)
+            starts[key] = rowHeights[key] !== undefined ? rowHeights[key] : (wholeText ? rowHeight : naturalHeights[key] || rowHeight)
+            targets[key] = wholeText ? measureRow(r) : rowHeight
+        }
+        extension.startTransition(starts, targets, reducedMotion, Date.now()-start)
+        rows.forceLayout()
+    }
+    function hideText() {
+        pendingOpen = null
+        editor.visible = false; editRow = -1; editColumn = -1
+    }
+    function closeText() {
+        if (!editor.visible || committing) return
+        hideText(); rows.forceActiveFocus()
+    }
+    function openPendingText() {
+        if (!pendingOpen) return
+        const saved = pendingOpen
+        pendingOpen = null
+        if (model === saved.source && rows.activeFocus)
+            openText(model.rowForKey(saved.key), columnItems.findIndex(c=>c.key === saved.column), saved.position)
+    }
+    function openText(row, column, position) {
+        if (!model || !state || row < 0 || column < 0 || column >= columnItems.length) return
+        let cell = rows.itemAtCell(Qt.point(column, row))
+        if (!cell) {
+            rows.positionViewAtCell(Qt.point(column,row), TableView.Contain)
+            rows.forceLayout()
+            cell = rows.itemAtCell(Qt.point(column,row))
+            if (!cell) {
+                pendingOpen = ({source:model, key:model.rowKey(row), column:columnItems[column].key, position:position})
+                openLater.ask()
+                return
+            }
+        }
+        insertionKey = ""
+        editKey = model.rowKey(row); editRow = row; editColumn = column
+        const point = cell.mapToItem(root.clippingItem, 0, 0)
+        editor.x = point.x; editor.y = point.y; editor.width = cell.width; editor.height = cell.height
+        editor.textTop = wholeText ? 4 : (cell.height - fontMetrics.height) / 2
+        editor.alignRight = !!columnItems[column].numeric
+        editor.text = model.fullText(model.rowKey(row), columnItems[column].key)
+        // as tall as its whole text while it is open, down to the foot of the rows at most
+        const room = rows.y + rows.height - point.y, base = cell.height
+        editor.height = Qt.binding(() => Math.max(base, Math.min(room, editor.field.contentHeight + 2 * editor.textTop)))
+        editor.backgroundColor = cell.color
+        editor.lead = cell.lead
+        editor.litSide = column === 0 && cell.selected
+        editor.litInset = frameThickness
+        editor.editing = cellEditable(row, column); editor.reason = ""
+        insertionKey = editor.editing && materializeNewRow && isNewRow && isNewRow(editKey) ? editKey : ""
+        insertionColumn = columnItems[column].key
+        editor.visible = true; editor.open(position || 0)
+        if (editor.editing && editor.alignRight) editor.field.selectAll()
+    }
+    function requestSort(key) {
+        sortOrder = sortKey !== key ? "ascending" : sortOrder === "none" ? "ascending" : sortOrder === "ascending" ? "descending" : "none"
+        sortKey = key; sortRequested(key, sortOrder)
+    }
+    function fitColumn(key) {
+        if (!columns) return
+        columns.resize(key, fitText ? fitText(key) : key === "description" ? 260 : 90)
+    }
+    function openColumnsMenu() { columnMenu.popup() }
+    function showTooltip(row, column) {
+        if (model && columnItems[column]) {
+            tip.text = textTools.tooltip(model.fullText(model.rowKey(row), columnItems[column].key))
+            tip.shownAt = pointer.mapToItem(root.clippingItem, pointer.hoverPoint.x, pointer.hoverPoint.y)
+            tip.visible = true
+        }
+    }
+    function copy(mode) {
+        if (!model || !state || !columnItems.length) return
+        if (mode === "cell" && !state.selectable(state.currentKey)) return
+        const keys = mode === "cell" ? [state.currentKey] : state.selectedKeys.slice().sort((a,b)=>model.rowForKey(a)-model.rowForKey(b))
+        const cols = mode === "cell" ? [columnItems[currentColumnIndex].key]
+                   : mode === "description" ? ["description"] : columnItems.map(c=>c.key)
+        copyRequested(keys, cols, mode)
+        flashCopied(keys, mode === "cell" ? currentColumnIndex : -1)
+    }
+    // Daniel 10/12/2026, proposal 8: what was copied (the cell, or each run of rows in view) gets the kit's one
+    // highlight, which arrives, settles and goes: nothing stays lit. Its time: Theme.highlight.SETTLE, two
+    // Theme.motion.NORMAL still, Theme.highlight.FADE. A host that marks what waits to be pasted (Quotario's outline
+    // until Esc) draws that apart; `copyThread: false` leaves this out.
+    property bool copyThread: true
+    property var copyFlash: []
+    readonly property int copyHold: Theme.highlight.SETTLE + 2 * Theme.motion.NORMAL
+    function flashCopied(keys, column) {
+        const runs = []
+        if (copyThread && model) {
+            const shown = keys.map(k => model.rowForKey(k)).filter(r => r >= rows.topRow && r <= rows.bottomRow).sort((a, b) => a - b)
+            for (const row of shown) {
+                const last = runs[runs.length - 1]
+                if (last && last.last === row - 1) last.last = row; else runs.push({first: row, last: row})
+            }
+        }
+        const left = Math.max(0, rows.leftColumn), rowsWidth = rowsEnd + rows.contentX
+        copyFlash = runs.map(run => {
+            const top = rows.itemAtCell(Qt.point(column >= 0 ? column : left, run.first))
+            const bottom = rows.itemAtCell(Qt.point(column >= 0 ? column : left, run.last))
+            if (!top || !bottom) return null
+            const x = column >= 0 ? top.x : rows.contentX
+            return {x: x, y: top.y, height: bottom.y + bottom.height - top.y,
+                    width: column >= 0 ? top.width : Math.min(rowsWidth, rows.contentX + rows.width - scrollbarWidth) - x}
+        }).filter(run => run !== null)
+        if (copyFlash.length) copyGone.restart()
+    }
+    // over the rows, in the surface's live layer (frameLayer, where its frame is): drawing the thread makes the
+    // software compositor take no new raster of the table
+    Item {
+        parent: root.frameLayer; z: 100
+        x: rows.x; y: rows.y; width: rows.width; height: rows.height; clip: true
+        Repeater { model: root.copyFlash
+            delegate: Highlight { required property var modelData
+                objectName: "copyFlash"; inside: true; hold: root.copyHold
+                targetRect: Qt.rect(modelData.x - rows.contentX, modelData.y - rows.contentY, modelData.width, modelData.height)
+                target: modelData
+                Component.onCompleted: active = true }
+        }
+    }
+    Timer { id: copyGone; interval: root.copyHold + Theme.highlight.FADE; onTriggered: root.copyFlash = [] }
+    function captureAnchor() {
+        if (!state || !model) return
+        const row = Math.max(0, rows.topRow)
+        const cell = rows.itemAtCell(Qt.point(Math.max(0, rows.leftColumn), row))
+        state.set_anchor(model.rowKey(row), cell ? rows.contentY-cell.y : 0)
+    }
+    // After a source reset the view goes straight to the saved row and loads
+    // its visible cells once, in the same call that follows the reset. Before
+    // P1b3 the next frame drew the top of the table, then the saved row.
+    function aimRestore(count) {
+        const uniform = !wholeText && !extension.busy
+        const step = uniform || rows.rows <= 0 || rows.contentHeight <= 0 ? rowHeight : rows.contentHeight/rows.rows
+        const end = Math.max(0, count*step-rows.height)
+        const target = Math.min(end, Math.min(restoreRow, count-1)*step+(uniform ? restoreOffset : 0))
+        changingHeights = true
+        // TableView rebuilds at the viewport only after a move longer than a
+        // page: a shorter one would refill around the rows of the old source.
+        rows.contentY = rows.contentY+2*rows.height+1
+        rows.contentY = Math.max(0, target)
+        changingHeights = false
+    }
+    // True when the visible cells were rebuilt and hold the new data.
+    function settleRestore() {
+        if (restoring || restoreRow < 0) return false
+        const count = projection.countRows()
+        if (count === 0 || rows.columns === 0) { restoreRow = -1; return false }
+        // A view with no room (a page not shown, a pane folded to nothing) lays out no row, so the saved row could
+        // never be found: it stays saved, and the layout that gives the view its room asks again (onLayoutChanged).
+        // Trying here forced two layouts, each asking for this again at once, for ever (12/12/2026: in Quotario the
+        // hidden tables of the prices, reset by a drop in the bill, kept the window at 60 frames a second and a core
+        // full until it closed)
+        if (rows.width <= 0 || rows.height <= 0) return false
+        restoring = true
+        const left = Math.max(0, rows.leftColumn), wanted = Math.min(restoreRow, count-1)
+        // The projection changes rows at its tail only, so a loaded row
+        // below both counts keeps its place. When the saved row is still at
+        // the top the cells are refreshed where they are. A longer move
+        // would load the rows in between one by one: rebuild instead.
+        let cell = wanted < rows.rows ? rows.itemAtCell(Qt.point(left, wanted)) : null
+        if (cell && Math.abs(cell.y+Math.max(0, Math.min(restoreOffset, cell.height-1))-rows.contentY) > rowHeight) cell = null
+        const rebuilt = !cell
+        if (rebuilt) {
+            aimRestore(count)
+            rows.forceLayout()
+            if (rows.rows !== count) { restoring = false; return true }
+            cell = rows.itemAtCell(Qt.point(left, wanted))
+            if (!cell) {
+                rows.positionViewAtRow(wanted, TableView.AlignTop)
+                rows.forceLayout()
+                cell = rows.itemAtCell(Qt.point(left, wanted))
+            }
+        }
+        if (cell) {
+            const uniform = !wholeText && !extension.busy
+            const end = rows.rows === count ? Math.max(0, rows.contentHeight-rows.height)
+                      : uniform ? Math.max(0, count*rowHeight-rows.height) : Infinity
+            // Never past the last row: the saved row can be on the last page.
+            rows.contentY = Math.min(end, cell.y+Math.max(0, Math.min(restoreOffset, cell.height-1)))
+            restoreRow = -1
+        }
+        restoring = false
+        return rebuilt
+    }
+    Connections { target: root.state
+        function onChanged() { root.redraw() }
+        function onBeforeReset() {
+            root.captureAnchor(); root.closeText(); root.finishClosing()
+            // Do not lay out the old rows while the source is resetting. The
+            // view stays where it is until the reset has settled its row.
+            root.changingHeights = true
+            extension.invalidate()
+            root.changingHeights = false
+            root.sourceSettled = false
+        }
+        function onRestoreRequested(row, offset) {
+            root.restoreRow = row; root.restoreOffset = offset; root.naturalHeights = ({})
+            // Place the view before the next frame, or Quick first draws
+            // the top of the table and loads every visible cell twice.
+            if (root.sourceSettled) root.settleRestore()
+            settleLater.ask()
+        }
+    }
+    Connections { target: projection
+        function onRefreshed() {
+            root.sourceSettled = true
+            if (!root.settleRestore()) projection.refreshVisible()
+        }
+    }
+    Connections { target: root.model
+        function onDataChanged(first, last) { root.invalidateRows(first.row, last.row, false) }
+        function onLayoutAboutToBeChanged() { root.rememberRowPosition(0) }
+        function onRowsAboutToBeRemoved(parent, first, last) {
+            root.finishMotion(); root.closeRows(first, last)
+            root.rememberRowPosition(first); root.invalidateRows(first, last, true)
+        }
+        function onRowsAboutToBeMoved(parent, first, last, dest, row) { root.rememberRowPosition(Math.min(first, row)) }
+        function onLayoutChanged() { root.updateRowPositions() }
+        function onRowsMoved() { root.updateRowPositions() }
+        function onRowsAboutToBeInserted(parent, first, last) { root.finishMotion(); root.rememberRowPosition(first) }
+        function onRowsInserted(parent, first, last) { root.updateRowPositions(); root.growRows(first, last) }
+        function onRowsRemoved() { root.updateRowPositions() }
+    }
+    DataHeader { id: heading; table: root; width: root.width; height: root.headerHeight }
+    Item {
+        id: totalRow; y: root.height-height-(horizontalBar.visible ? horizontalBar.height : 0); height: root.footerHeight; width: root.width; clip: true
+        // the band of the totals to the table's right edge, under the bar's lane (Daniel 21/11/2026); the bar over it
+        Rectangle { anchors.fill: parent; color: Theme.colors.panel; z: -1 }
+        Row { x: -rows.contentX
+            Repeater { model: root.columnItems
+                delegate: Rectangle { required property var modelData; width: modelData.width; height: totalRow.height; color: Theme.colors.panel
+                    Text { x: 8; width: parent.width-16; text: root.totals[modelData.key] || ""; textFormat: Text.PlainText
+                        font: root.font; color: Theme.colors.text; anchors.verticalCenter: parent.verticalCenter }
@@ -278,44 +814,58 @@
-                Arrow { visible: heading.sorted; direction: root.sortAscending ? "up" : "down"; width: Theme.icon.CONTROL; height: Theme.icon.CONTROL     // R592
-                    anchors.right: parent.right; anchors.rightMargin: Theme.space.S; y: titles.y }
-                TapHandler { enabled: heading.sortable; onTapped: root.sortBy(heading.column) }
-                HoverHandler { enabled: heading.sortable; cursorShape: Qt.PointingHandCursor }
-            }
-        }
-    }
-    ListView { id: rows; objectName: root.viewName; anchors.top: header.bottom; anchors.bottom: footer.top; width: parent.width; clip: true
-        model: root.live ? root.model : root.order.length; reuseItems: true
-        contentWidth: root.contentWidth
-        flickableDirection: Flickable.AutoFlickIfNeeded
-        boundsBehavior: Flickable.StopAtBounds
-        delegate: Rectangle { id: row; required property int index; required property var model
-            C.ContextMenu.menu: valueMenu
-            C.ContextMenu.onRequested: position => {
-                root.forceActiveFocus(Qt.PopupFocusReason)
-                let column = 0
-                while (column + 1 < root.columns.length && root.columnLeft(column + 1) <= position.x) ++column
-                root.freezeCell(row.source, column)
-            }
-            readonly property int source: root.live ? index : root.order[index] === undefined ? -1 : root.order[index]
-            readonly property var rowData: root.live ? model : source >= 0 ? root.rowsOf[source] : null
-            objectName: root.rowName ? root.rowName + source : ""
-            width: root.contentWidth
-            height: Math.max(root.rowHeight, cells.tallest + Theme.space.S)
-            color: root.isSelected(source) ? Theme.colors.select_bg : hover.hovered ? Theme.colors.hover : "transparent"
-            Accessible.role: Accessible.Row
-            Accessible.selected: root.isSelected(source)
-            Accessible.name: root.columns.map(col => root.cell(rowData, col)).join(", ")
-            Item { id: cells; anchors.fill: parent
-                property real tallest: 0
-                function measure() {
-                    let h = 0
-                    for (const c of children) if (c.visible && c.spec && c.spec.wrap) h = Math.max(h, c.implicitHeight)
-                    tallest = h
-                }
-                Repeater { model: root.columnsInView
-                    Cell { required property int index
-                        column: root.firstColumn + index
-                        objectName: root.cellName ? root.cellName + row.source + "-" + column : ""
-                        height: parent.height; verticalAlignment: Text.AlignVCenter
-                        text: root.cell(row.rowData, spec)
-                        textStyle: typeof root.emphasis === "function" && row.rowData && root.emphasis(row.rowData, spec) ? "strong" : "body"
-                        onImplicitHeightChanged: cells.measure()
+            }
+        }
+    }
+    // the horizontal bar's lane takes the ground of the band beside it (the totals', the heading's), to the table's
+    // edges and into its rounded corners: no strip of the rows' ground under a band (Daniel 21/11/2026; the rule in
+    // ControlMetrics, «The edges»)
+    Rectangle {
+        objectName: "horizontalLane"; parent: root.clippingItem; z: 2
+        x: 0; y: root.height-height; width: root.width; height: horizontalBar.visible ? horizontalBar.height : 0
+        visible: horizontalBar.visible; color: Theme.colors.panel
+    }
+    TableView {
+        id: rows; objectName: "dataViewport"
+        x: 0; y: root.headerHeight; width: Math.max(0, root.width)
+        height: Math.max(0, root.height-y-root.footerHeight-(horizontalBar.visible ? horizontalBar.height : 0))
+        // The Surface carries this bar out of the view to draw it above the cells (barItem); out of its Flickable Qt
+        // no longer places an attached bar (it stayed 0 px high, Daniel 20/11/2026: «non ci sono barre di
+        // scorrimento»), so it follows the view here
+        QQC.ScrollBar.vertical: ScrollBar { id: verticalBar; objectName: "dataVerticalBar"; fades: false; detachedView: rows
+            x: rows.x+rows.width-width; y: rows.y; height: rows.height }
+        // In its Flickable Qt lays the bar over the last row (Daniel 20/11/2026, the bar covered the last visible
+        // row): out of it, at the table's foot, in the room the view and the totals leave it, as the vertical one
+        QQC.ScrollBar.horizontal: ScrollBar { id: horizontalBar; objectName: "dataHorizontalBar"; fades: false
+            parent: root.clippingItem; z: 3; x: rows.x; y: root.height-height; width: rows.width }
+        model: projection
+        clip: true; reuseItems: true; boundsBehavior: Flickable.StopAtBounds
+        animate: false
+        editTriggers: TableView.NoEditTriggers
+        pointerNavigationEnabled: false
+        keyNavigationEnabled: false
+        columnSpacing: 0; rowSpacing: 0
+        columnWidthProvider: column => root.columnItems[column] ? root.columnItems[column].width : 0
+        rowHeightProvider: row => {
+            // rows that grow: only theirs is asked, by its place among them (no call to the model for every row)
+            if (!root.wholeText && root.growFirst >= 0) {
+                if (row < root.growFirst || row > root.growLast) return root.rowHeight
+                const grown = root.rowHeights[root.growKeys[row - root.growFirst]]
+                return grown !== undefined ? grown : root.rowHeight
+            }
+            if (!root.wholeText && !extension.busy) return root.rowHeight
+            if (!root.model) return root.rowHeight
+            const key = root.model.rowKey(row)
+            return root.rowHeights[key] !== undefined ? root.rowHeights[key] : root.measureRow(row)
+        }
+        // the rows going, over the gap they leave: their ground and their texts close upwards and fade (closeRows)
+        Item {
+            objectName: "closingRows"; parent: rows.contentItem; z: 1
+            x: 0; y: root.closingTop; width: rows.contentWidth; height: root.closeShift
+            visible: root.closingRows.length > 0 && height > 0; clip: true
+            opacity: 1 - root.closeProgress
+            Repeater { model: root.closingRows
+                delegate: Rectangle { required property var modelData
+                    y: modelData.y; width: parent.width; height: modelData.height; color: modelData.color
+                    Repeater { model: modelData.cells
+                        delegate: Text { required property var modelData
+                            x: modelData.x; y: modelData.y; width: modelData.width; text: modelData.text
+                            font: root.font; color: Theme.colors.text; textFormat: Text.PlainText; elide: modelData.elide
+                            horizontalAlignment: modelData.right ? Text.AlignRight : Text.AlignLeft }
@@ -325,8 +875,82 @@
-            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: Theme.line.HAIR; color: Theme.colors.line_soft }
-            HoverHandler { id: hover }
-            TapHandler { id: tap
-                // the row is chosen at the press, as the Widgets lists do (test_fidelity), with the press's modifiers;
-                // at the tap when selectOnPress is false
-                onPressedChanged: if (pressed) {
-                    root.forceActiveFocus(Qt.MouseFocusReason)
-                    if (root.selectOnPress) root.select(row.source, tap.point.modifiers)
+        }
+        delegate: DataCell { table: root
+            Component.onCompleted: { root.liveDelegates++; root.createdDelegates++ }
+            Component.onDestruction: { root.liveDelegates--; root.destroyedDelegates++ }
+        }
+        // a layout the restore makes itself (its forceLayout) never asks for another restore: a row it could not
+        // place waits for the view's next layout (a scroll, a size, new rows), or the two would ask each other for ever
+        onLayoutChanged: { root.polishCount++; root.treeRevision++; root.redraw(); if (root.restoreRow >= 0 && !root.restoring) settleLater.ask() }
+        onContentYChanged: {
+            root.closeText(); tipTimer.stop(); tip.visible = false; pointer.overExpander = false
+            if (extension.busy && !root.changingHeights) finishLater.ask()
+            root.redraw()
+        }
+        onMovementStarted: root.finishMotion()
+        onContentXChanged: { root.closeText(); tipTimer.stop(); tip.visible = false; pointer.overExpander = false; root.redraw() }
+        Keys.onPressed: event => root.handleKey(event)
+        // the table's Esc and Ctrl+A before the window's shortcuts, while they have something to do here
+        Keys.onShortcutOverride: event => {
+            event.accepted = event.key === Qt.Key_Escape && root.state
+                && (root.dragKeys.length > 0 || root.clipboardActions?.marked() || root.state.selectedKeys.length > 0)
+                || root.clipboardActions && ((event.matches(StandardKey.Copy) && !(event.modifiers & Qt.ShiftModifier))
+                   || event.matches(StandardKey.Cut) || event.matches(StandardKey.Paste))
+                || event.key === Qt.Key_A && (event.modifiers & Qt.ControlModifier) && !(event.modifiers & Qt.ShiftModifier)
+        }
+        MouseArea {
+            id: pointer
+            objectName: "dataPointer"
+            anchors.fill: parent
+            acceptedButtons: Qt.LeftButton | Qt.RightButton
+            propagateComposedEvents: true
+            hoverEnabled: true
+            property point hoverPoint: Qt.point(0,0)
+            // the hand over the expander's arrow, exactly where a click opens or closes the row (DataCell.onExpander);
+            // not while rows are carried or a cell's text is open (Daniel 27/11/2026: over the arrow the pointer stayed
+            // an arrow). While the button is held and the view is dragged (rows that do not move: a read-only bill)
+            // the four arrows (Daniel 28/11/2026: «quella croce con 4 frecce quando sto tenendo premuto», only then);
+            // rows carried keep their label and line and the pointer as it is
+            property bool overExpander: false
+            // Phased pixel wheels can also set Flickable.dragging. Track the button passively:
+            // MouseArea.pressed is cancelled when the view takes the mouse grab.
+            PointHandler {
+                id: panButton
+                acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
+                acceptedButtons: Qt.LeftButton
+            }
+            cursorShape: panButton.active && rows.dragging && !root.dragKeys.length ? Qt.SizeAllCursor
+                       : overExpander && !root.dragKeys.length && !editor.visible ? Qt.PointingHandCursor : Qt.ArrowCursor
+            function expanderAt(x, y) {
+                const at = rows.cellAtPosition(Qt.point(x, y), false)
+                const cell = at.x === 0 && at.y >= 0 ? rows.itemAtCell(at) : null
+                return !!cell && cell.onExpander(x - cell.x)
+            }
+            onExited: { tipTimer.stop(); tip.visible = false; overExpander = false }
+            // a drag of rows is the table's, not the view's flick
+            preventStealing: root.rowsMovable
+            property point pressPoint: Qt.point(0, 0)
+            property string pressKey: ""
+            // a press on a row of a group already chosen: the group stays for a drag, the row alone at the release
+            property string deferredKey: ""
+            onPressed: mouse => {
+                root.finishMotion()
+                tipTimer.stop(); tip.visible = false; root.pendingOpen = null
+                if (editor.visible && editor.reason) return
+                root.closeText(); rows.forceActiveFocus()
+                pressKey = ""; deferredKey = ""; root.cancelRowDrag()
+                const point = Qt.point(mouse.x, mouse.y)
+                const at = rows.cellAtPosition(point, false)
+                if (at.y < 0 || at.x < 0 || !root.state || !root.model) return
+                const cell = rows.itemAtCell(at)
+                const key = root.model.rowKey(at.y), chosen = root.selectedRows[at.y] === true
+                if (cell && cell.actionAt(mouse.x - cell.x, mouse.y - cell.y)) { mouse.accepted = false; return }
+                if (mouse.button === Qt.RightButton && !root.state.selectable(key)) return
+                if (mouse.button === Qt.RightButton && chosen) root.state.set_current(key)
+                else if (root.rowsMovable && mouse.button === Qt.LeftButton && chosen && !mouse.modifiers
+                         && root.state.selectedKeys.length > 1) { deferredKey = key; root.state.set_current(key) }
+                else root.state.choose(key, mouse.modifiers)
+                root.state.set_column(root.columnItems[at.x].key)
+                if (mouse.button === Qt.RightButton) { root.contextRequested(root.chosenKeys); contextMenu.popup() }
+                else if (at.x === 0 && cell && cell.onExpander(mouse.x - cell.x))
+                    root.toggleRequested(key)
+                else if (root.isNewRow && root.isNewRow(key)) {
+                    if (root.cellEditable(at.y, at.x)) root.openText(at.y, at.x, 0)
@@ -334,37 +958,234 @@
-                onTapped: if (!root.selectOnPress) root.select(row.source, tap.point.modifiers)
-                onDoubleTapped: root.rowDoubleClicked(row.source)
-            }
-        }
-        T.ScrollBar.vertical: ScrollBar { id: tableBar; fades: false }
-        T.ScrollBar.horizontal: ScrollBar { fades: false }
-    }
-    EdgeFades { flickable: rows; barRoom: tableBar.room }
-    Rectangle { id: footer; objectName: root.totalName; anchors.bottom: parent.bottom; width: parent.width; clip: true
-        height: (root.total || root.summary) && rows.count ? root.rowHeight : 0; visible: height > 0; color: Theme.colors.field
-        readonly property real contentX: rows.contentX
-        Label { id: summaryText; visible: root.summary !== ""; width: root.available; height: parent.height; leftPadding: Theme.space.M
-            rightPadding: Theme.space.M; verticalAlignment: Text.AlignVCenter; textStyle: "strong"; text: root.summary; elide: Text.ElideRight
-            HoverHandler { onHoveredChanged: if (hovered) root._tipCell = summaryText; else if (root._tipCell === summaryText) root._tipCell = null } }
-        Repeater { model: root.summary ? 0 : root.columnsInView
-            Cell { required property int index
-                column: root.firstColumn + index; headed: true
-                height: parent.height; verticalAlignment: Text.AlignVCenter
-                textStyle: "strong"; text: root.total ? root.cell(root.total, spec) : "" }
-        }
-    }
-    EmptyState { anchors.fill: parent; visible: rows.count === 0; title: root.emptyTitle; description: root.emptyDescription
-        actionText: root.emptyActionText; onTriggered: root.emptyTriggered() }
-    // framed: the four square corners outside the round ones, in the ground outside, then the outline over everything
-    Shape { id: corners; objectName: "tableCorners"; anchors.fill: parent; z: 20; visible: root.framed
-        preferredRendererType: Shape.CurveRenderer
-        readonly property real r: Theme.radius.CONTROL
-        ShapePath { strokeWidth: -1; fillColor: root.outside; fillRule: ShapePath.OddEvenFill
-            PathSvg { readonly property real w: root.width
-                readonly property real h: root.height
-                readonly property real r: corners.r
-                path: `M0,0 H${w} V${h} H0 Z M${r},0 H${w - r} A${r},${r} 0 0 1 ${w},${r} V${h - r} A${r},${r} 0 0 1 ${w - r},${h}`
-                      + ` H${r} A${r},${r} 0 0 1 0,${h - r} V${r} A${r},${r} 0 0 1 ${r},0 Z` }
-        }
-    }
-    Rectangle { objectName: "tableFrame"; anchors.fill: parent; z: 21; visible: root.framed; color: "transparent"
-        radius: Theme.radius.CONTROL; border.width: Theme.line.HAIR; border.color: Theme.colors.line }
+                else if (root.state.selectable(key) && mouse.button === Qt.LeftButton && !mouse.modifiers) { pressKey = key; pressPoint = point }
+            }
+            onPositionChanged: mouse => {
+                hoverPoint = Qt.point(mouse.x,mouse.y)
+                if (!pressed) overExpander = expanderAt(mouse.x, mouse.y)
+                if (!pressed && !editor.visible) { tip.visible = false; tipTimer.restart() }
+                if (!pressed || !root.rowsMovable || !pressKey || !(pressedButtons & Qt.LeftButton)) return
+                const p = mapToItem(root, mouse.x, mouse.y)
+                if (!root.dragKeys.length) {
+                    if (Math.abs(mouse.y - pressPoint.y) < Qt.styleHints.startDragDistance
+                        && Math.abs(mouse.x - pressPoint.x) < Qt.styleHints.startDragDistance) return
+                    root.dragKeys = root.chosenKeys.indexOf(pressKey) >= 0 ? root.chosenKeys : [pressKey]
+                    deferredKey = ""
+                }
+                root.followRows(p.x, p.y)
+            }
+            onReleased: mouse => {
+                if (root.dragKeys.length) {
+                    const p = mapToItem(root, mouse.x, mouse.y)
+                    root.followRows(p.x, p.y)
+                    root.finishRowDrag()
+                } else if (deferredKey && root.state) root.state.choose(deferredKey, 0)
+                pressKey = ""; deferredKey = ""
+            }
+            onCanceled: { root.cancelRowDrag(); pressKey = ""; deferredKey = "" }
+            onDoubleClicked: mouse => {
+                root.doubleClicks++
+                const at = rows.cellAtPosition(Qt.point(mouse.x, mouse.y), false)
+                const cell = rows.itemAtCell(at)
+                if (!cell || !root.model) return
+                // two quick clicks on the arrow open and close the row: they never open the cell's text over it (Daniel
+                // 27/11/2026, «dopo averlo aperto chiuso un po' di volte sparisce il pallino»: the empty field covered
+                // the first cell, its arrow and the host's marks, until the next click elsewhere)
+                if (at.x === 0 && cell.onExpander(mouse.x - cell.x)) return
+                const p = cell.textItem.mapFromItem(rows.contentItem, mouse.x, mouse.y)
+                const rendered = cell.renderedText()
+                const hit = textTools.hit(rendered, cell.textItem.width, root.font, root.wholeText, p.x, p.y, cell.metadata.numeric)
+                const full = root.model.fullText(root.model.rowKey(at.y), root.columnItems[at.x].key)
+                root.openText(at.y, at.x, root.wholeText ? hit : textTools.fullPosition(full, rendered, hit))
+            }
+        }
+    }
+    // Past the last column Tab goes on to the next control of the window, before the first one
+    // Shift+Tab to the previous: the table's own parts (the rows, the header) are skipped.
+    function leaveTable(forward) {
+        const inside = item => { for (let p = item; p; p = p.parent) if (p === root) return true; return false }
+        let next = root.nextItemInFocusChain(forward)
+        for (let guard = 0; next && inside(next) && guard < 200; guard++) next = next.nextItemInFocusChain(forward)
+        if (next && !inside(next)) next.forceActiveFocus(forward ? Qt.TabFocusReason : Qt.BacktabFocusReason)
+    }
+    function handleKey(event) {
+        finishMotion()
+        if (!model || !state || !rows.rows) return
+        const control = event.modifiers & Qt.ControlModifier
+        const shift = event.modifiers & Qt.ShiftModifier
+        const hadCurrent = currentRow >= 0
+        let row = hadCurrent ? currentRow : 0
+        let col = currentColumnIndex
+        if (event.key === Qt.Key_C && control) {
+            copy(shift ? "with_headers" : clipboardMode)
+            event.accepted = true
+            return
+        }
+        if (clipboardActions && (event.matches(StandardKey.Cut) || event.matches(StandardKey.Paste))) {
+            cellClipboard(event.matches(StandardKey.Cut) ? "cut" : "paste")
+            event.accepted = true
+            return
+        }
+        if (event.key === Qt.Key_Escape) {
+            if (dragKeys.length) { cancelRowDrag(); pointer.pressKey = ""; event.accepted = true }
+            else if (clipboardActions?.clear()) event.accepted = true
+            else if (state.selectedKeys.length) { state.clear_selection(); event.accepted = true }
+            return
+        }
+        if (event.key === Qt.Key_A && control && !shift) { state.select_all(); event.accepted = true; return }
+        if (event.key === Qt.Key_F2) { openText(row, col, 0); event.accepted = true; return }
+        if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Right || event.key === Qt.Key_Left) {
+            const decor = projection.rowDecor(row)
+            const kind = (decor >> 8) & 3, expanded = (decor & 1024) !== 0
+            const depth = (decor >> 1) & 127
+            const key = model.rowKey(row)
+            if (control && (event.key === Qt.Key_Return || event.key === Qt.Key_Enter)) activateRequested(key,event.modifiers)
+            else if (event.key === Qt.Key_Left && depth > 0 && !expanded) {
+                let mother = row-1
+                while (mother >= 0 && ((projection.rowDecor(mother) >> 1) & 127) >= depth) mother--
+                if (mother >= 0) { state.choose(model.rowKey(mother), event.modifiers); rows.positionViewAtRow(mother, TableView.Contain) }
+            } else if (kind === 1 || kind === 2) {
+                if (event.key !== Qt.Key_Right && event.key !== Qt.Key_Left || event.key === Qt.Key_Right && !expanded || event.key === Qt.Key_Left && expanded) toggleRequested(key)
+            } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) activateRequested(key,event.modifiers)
+            event.accepted = true; return
+        }
+        if (event.key === Qt.Key_Up) { if (hadCurrent) row-- }
+        else if (event.key === Qt.Key_Down) { if (hadCurrent) row++ }
+        else if (event.key === Qt.Key_Home) row=0
+        else if (event.key === Qt.Key_End) row=rows.rows-1
+        else if (event.key === Qt.Key_PageUp) row-=Math.max(1, rows.bottomRow-rows.topRow)
+        else if (event.key === Qt.Key_PageDown) row+=Math.max(1, rows.bottomRow-rows.topRow)
+        else if (event.key === Qt.Key_Tab || event.key === Qt.Key_Backtab) {
+            col += shift || event.key === Qt.Key_Backtab ? -1 : 1
+            if (col < 0 || col >= columnItems.length) { leaveTable(col >= 0); event.accepted=true; return }
+        } else return
+        row=Math.max(0, Math.min(rows.rows-1,row))
+        if (!control || shift) state.choose(model.rowKey(row),event.modifiers)
+        else state.set_current(model.rowKey(row))
+        if (columnItems[col]) state.set_column(columnItems[col].key)
+        rows.positionViewAtRow(row,TableView.Contain)
+        event.accepted=true
+    }
+    // Keep the shade over the visible cells when the last column leaves spare room.
+    readonly property real rowsEnd: columnItems.reduce((sum, column) => sum+column.width, 0)-rows.contentX
+    EdgeFades { flickable: rows; spansSurface: false; contentEdge: root.rowsEnd; ground: root.fill; z: 1 }
+    // The bars' states (thin, wide with the lane, dragged) drawn again by the software compositor as well
+    Connections { target: verticalBar; function onAppearanceChanged() { root.redraw() } }
+    Connections { target: horizontalBar; function onAppearanceChanged() { root.redraw() } }
+    CellText { id: editor; visible: false; z: 10; font: root.font; onDismissed: root.closeText(); onFocusLeft: root.commitText(false, false)
+        onCommitted: onward => root.commitText(onward) }
+    CellTextGuard {
+        window: root.Window.window
+        editorItem: editor
+        enabled: editor.visible
+        onOutside: root.commitText(false, false)
+    }
+    Connections { target: editor; function onChanged() { root.redraw() } }
+    onSelectionActiveChanged: redraw()
+    onAccentChanged: redraw()
+    onForegroundChanged: redraw()
+    onFillChanged: redraw()
+    Timer { id: tipTimer; interval: ControlMetrics.tipDelay; onTriggered: {
+        const cell = rows.cellAtPosition(pointer.hoverPoint,false)
+        if (!editor.visible && pointer.containsMouse && cell.y >= 0) root.showTooltip(cell.y,cell.x)
+    } }
+    ToolTip { id: tip; visible: false; delay: 0; placed: true }
+    Menu { id: contextMenu; objectName: "dataContextMenu"
+        MenuItem { text: Theme.tr("Cell text"); onTriggered: root.openText(root.currentRow,root.currentColumnIndex,0) }
+        MenuItem { text: Theme.tr("Copy cell"); onTriggered: root.copy("cell") }
+        MenuItem { text: Theme.tr("Copy rows"); onTriggered: root.copy("rows") }
+        MenuItem { text: Theme.tr("Copy description"); onTriggered: root.copy("description") }
+        MenuItem { objectName: "contextCopyWithHeaders"; text: Theme.tr("Copy with headers")
+            onTriggered: root.copy("with_headers") }
+        // A Repeater places its delegates among Menu's static items. Insert the commands after their own rule.
+        readonly property var shownCommands: root.contextCommands.filter(command => command.shown !== false)
+        MenuItem { objectName: "contextCut"
+            text: (root.clipboardMode === "rows" ? root.clipboardActions?.cutRowsText : root.clipboardActions?.cutText) || ""
+            shown: !!root.clipboardActions
+            enabled: root.cellClipboard("canCut")
+            onTriggered: root.cellClipboard("cut") }
+        MenuItem { objectName: "contextPaste"; text: root.clipboardActions?.pasteText || ""
+            shown: !!root.clipboardActions
+            enabled: root.cellClipboard("canPaste")
+            onTriggered: root.cellClipboard("paste") }
+        MenuItem { id: commandRule; objectName: "contextCommandRule"; rule: true
+            shown: contextMenu.shownCommands.length > 0 }
+        Instantiator {
+            model: contextMenu.shownCommands
+            delegate: MenuEntry { required property var modelData
+                objectName: "contextCommand-" + modelData.id
+                entry: ({text: modelData.textFor(root.chosenKeys.length), enabled: modelData.enabled, note: modelData.note,
+                         keys: modelData.shortcut ? [modelData.shortcut] : []})
+                onTriggered: modelData.trigger()
+            }
+            onObjectAdded: (index, item) => {
+                for (let row = 0; row < contextMenu.count; ++row) {
+                    if (contextMenu.itemAt(row) === commandRule) {
+                        contextMenu.insertItem(row + 1 + index, item)
+                        return
+                    }
+                }
+                contextMenu.addItem(item)
+            }
+            onObjectRemoved: (index, item) => contextMenu.removeItem(item)
+        }
+    }
+    // the rows carried: the label at the pointer and the line where they will land, as the columns' (DataHeader)
+    Timer {
+        objectName: "rowDragScroll"; interval: 16; repeat: true
+        running: root.dragKeys.length > 0 && !root.dragOutside
+                 && (root.dragY < rows.y + Theme.space.XXL && !rows.atYBeginning
+                     || root.dragY > rows.y + rows.height - Theme.space.XXL && !rows.atYEnd)
+        onTriggered: {
+            const step = root.dragY < rows.y + Theme.space.XXL ? -Theme.space.L : Theme.space.L
+            rows.contentY = Math.max(0, Math.min(Math.max(0, rows.contentHeight - rows.height), rows.contentY + step))
+            root.followRows(root.dragX, root.dragY)
+        }
+    }
+    Item {
+        id: dragPoint
+        x: root.dragX; y: root.dragY
+        Drag.active: root.dragKeys.length > 0
+        Drag.source: root
+        Drag.keys: ["casa-table-rows"]
+    }
+    Rectangle {
+        id: rowDragLabel
+        objectName: "rowDragLabel"; z: 20
+        readonly property bool lands: landing.running
+        visible: root.dragKeys.length > 0 || lands
+        width: Math.min(rowDragText.implicitWidth + 2 * Theme.space.M, 2 * Theme.size.READING / 3)
+        height: Math.max(0, root.rowHeight - 2 * Theme.space.XS)
+        x: lands ? root.landX : Math.round(Math.max(0, Math.min(root.width - width, root.dragX + Theme.space.L)))
+        y: lands ? Math.round(root.landFrom + (root.landTo - root.landFrom) * root.landProgress) : Math.round(root.dragY - height / 2)
+        radius: Theme.radius.CARD; color: Theme.colors.select_bg; border.width: 1; border.color: Theme.colors.accent
+        opacity: 0.85 * (lands ? 1 - root.landProgress : 1)
+        Text { id: rowDragText; anchors.centerIn: parent; width: parent.width - 2 * Theme.space.M
+            text: rowDragLabel.lands ? root.landText : root.dragKeys.length === 1 && root.model && root.columnItems.length
+                ? root.model.fullText(root.dragKeys[0], root.columnItems[Math.max(0, root.columnItems.findIndex(c => c.key === "description"))].key).split("\n")[0]
+                : Theme.tr("%n row", "%n rows", root.dragKeys.length)
+            textFormat: Text.PlainText; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter
+            font.family: root.font.family; font.pixelSize: root.font.pixelSize; color: Theme.colors.text }
+    }
+    Rectangle {
+        id: rowDropLine
+        objectName: "rowDropLine"; z: 21; antialiasing: false
+        visible: root.dropChanges && !root.dragOutside
+        x: root.dropParentRow < 0 ? 0 : Math.max(0, root.leadOf(0, 1 + ((projection.rowDecor(root.dropParentRow) >> 1) & 127)) - rows.contentX)
+        width: Math.max(0, Math.min(root.width - root.scrollbarWidth, root.rowsEnd) - x); height: 2
+        y: Math.round(Math.max(rows.y, Math.min(rows.y + rows.height - height, rows.y + root.rowTop(root.dropRow) + root.dropLag - rows.contentY - height / 2)))
+        color: Theme.colors.accent
+    }
+    Menu { id: columnMenu
+        Repeater { model: root.columnChoices
+            delegate: MenuItem { required property var modelData; text: modelData.title
+                checkable: true; checked: modelData.visible
+                onTriggered: root.columns.set_visible(modelData.key, !modelData.visible)
+            }
+        }
+    }
+    EmptyState {
+        objectName: "dataEmpty"; z: 4
+        x: 0; y: root.headerHeight; width: root.width; height: Math.max(0, root.height - y - root.footerHeight)
+        visible: rows.rows === 0 && root.emptyTitle !== ""
+        title: root.emptyTitle; description: root.emptyDescription; actionText: root.emptyActionText
+        iconName: root.emptyIcon; onTriggered: root.emptyTriggered()
+    }
+    Component.onCompleted: { refreshMeta(); updateColumns(); if (state) state.bind_model(model) }
```

<!-- Controls/Dialog.qml -->
### Controls/Dialog.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Dialog.qml
+++ Controls/Dialog.qml
@@ -34,2 +34,3 @@
-    onKeyboardOverChanged: if (opened && keyboardOver !== null && !keyboardAway) Qt.callLater(takeKeyboardBack)
-    onKeyboardAwayChanged: if (opened && keyboardOver !== null && !keyboardAway) Qt.callLater(takeKeyboardBack)
+    onKeyboardOverChanged: if (opened && keyboardOver !== null && !keyboardAway) keyboardLater.ask()
+    onKeyboardAwayChanged: if (opened && keyboardOver !== null && !keyboardAway) keyboardLater.ask()
+    property Later keyboardLater: Later { onTriggered: root.takeKeyboardBack() }
@@ -43,0 +45,2 @@
+    // a job of this window (a row of `work.slots`): shown in its foot, over the buttons, while it runs (M.WorkRow)
+    property var footerJob: ({})
@@ -117 +120 @@
-    onAboutToShow: { placed = false; chosen = DialogSizes.of(sizeKey) }
+    onAboutToShow: { placed = false; chosen = DialogSizes.of(sizeKey); revealer.start() }
@@ -164,0 +168,4 @@
+    // Only the drawing fades. Qt opens the modal and gives it focus immediately.
+    Reveal { id: revealer; item: root.contentItem; duration: Theme.motion.FAST }
+    opacity: visible ? revealer.shown : 1
+    onClosed: revealer.stop()
@@ -216 +223 @@
-            C.ScrollBar.vertical: ScrollBar { fades: false; parent: bodyRoom; x: bodyRoom.width + (root.rightPadding - width) / 2; height: bodyRoom.height }
+            C.ScrollBar.vertical: ScrollBar { fades: false; parent: bodyRoom; detachedView: view; x: bodyRoom.width + (root.rightPadding - width) / 2; height: bodyRoom.height }
@@ -255,2 +262,15 @@
-    footer: Item { visible: root.hasButtons; implicitHeight: Math.max(actions.implicitHeight, others.implicitHeight) + ControlMetrics.dialogPad
-        Row { id: others; objectName: "dialogActions"; x: ControlMetrics.dialogPad; y: 0; spacing: ControlMetrics.dialogButtonGap
+    footer: Item {
+        readonly property real workHeight: jobLine.visible ? jobLine.implicitHeight + ControlMetrics.dialogGap : 0
+        visible: root.hasButtons
+        implicitHeight: workHeight + Math.max(actions.implicitHeight, others.implicitHeight) + ControlMetrics.dialogPad
+        WorkRow {
+            id: jobLine
+            objectName: "dialogWork"
+            anchors { left: parent.left; right: parent.right; top: parent.top; margins: ControlMetrics.dialogPad; topMargin: 0 }
+            ownCancel: root.rejectText === ""
+            row: root.footerJob
+        }
+        // A Row places its buttons at its next polish: a button just made (new actions of an open window) or just
+        // shown stood over the others until the next frame, and a click went to the last one (Meridiana's window test,
+        // 12/12/2026). Each row is laid out at once instead.
+        Row { id: others; objectName: "dialogActions"; x: ControlMetrics.dialogPad; y: parent.workHeight; spacing: ControlMetrics.dialogButtonGap
@@ -257,0 +278 @@
+                onItemAdded: others.forceLayout()
@@ -259,0 +281 @@
+                    onImplicitWidthChanged: others.forceLayout()
@@ -261 +283 @@
-        Row { id: actions; objectName: "dialogButtons"; anchors.right: parent.right; anchors.rightMargin: ControlMetrics.dialogPad; anchors.top: parent.top; spacing: ControlMetrics.dialogButtonGap
+        Row { id: actions; objectName: "dialogButtons"; anchors.right: parent.right; anchors.rightMargin: ControlMetrics.dialogPad; y: parent.workHeight; spacing: ControlMetrics.dialogButtonGap
@@ -263,5 +285,8 @@
-            Button { id: rejectButton; objectName: "dialogReject"; text: root.rejectText; visible: text !== ""; onClicked: root.reject() }
-            Button { id: acceptButton; objectName: "dialogAccept"; text: root.acceptText; visible: text !== ""; enabled: root.acceptEnabled; onClicked: root.tryAccept() }
-        }
-    }
-    background: Rectangle { objectName: "dialogFrame"; color: Theme.colors.window; radius: Theme.radius.CARD
+            Button { id: rejectButton; objectName: "dialogReject"; text: root.rejectText; visible: text !== ""; onClicked: root.reject()
+                onVisibleChanged: actions.forceLayout(); onImplicitWidthChanged: actions.forceLayout() }
+            Button { id: acceptButton; objectName: "dialogAccept"; text: root.acceptText; visible: text !== ""; enabled: root.acceptEnabled; onClicked: root.tryAccept()
+                onVisibleChanged: actions.forceLayout(); onImplicitWidthChanged: actions.forceLayout() }
+        }
+    }
+    background: Surface {
+        Component.onCompleted: adoptSoon(); objectName: "dialogFrame"; color: Theme.colors.window
@@ -322 +347 @@
-    T.Overlay.modal: ModalVeil { }
+    T.Overlay.modal: ModalVeil { progress: revealer.shown }
```

<!-- Controls/ListDetailDialog.qml -->
### Controls/ListDetailDialog.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Dialog.qml
+++ Controls/ListDetailDialog.qml
@@ -2,2 +2 @@
-import QtQuick.Controls as C
-import QtQuick.Templates as T
+import QtQuick.Layouts
@@ -5 +4,7 @@
-T.Dialog {
+// A window of a set of things: all of them in a list at the left, the one chosen whole at the right (Daniel
+// 27/11/2026 on Quotario's notes: «tutte le note ben intabellate», never one at a time from a drop-down, and not «tutti
+// i tasti ammucchiati in basso a sinistra»). Over the two: the search and how many there are, and a «…» menu with the
+// rare actions (`moreActions`: MenuEntry's {text, enabled, separator, danger, tip}); at the foot Close alone. The app
+// puts its list (a Table or a DataTable) in `list`, framed with round corners by the window, and its detail in
+// `detail`; when the set is empty the list's own empty state says it. Ctrl+F goes to the search. docs/31-note-e-commenti.md says when to use it.
+Dialog {
@@ -7,210 +12,47 @@
-    property string acceptText: ""
-    property string rejectText: ""
-    property bool acceptOnReturn: true
-    readonly property bool hasButtons: rejectText !== "" || acceptText !== "" || actions.length > 0
-    function contentHasFocus(item) {
-        if (item.activeFocus) return true
-        for (let child of item.children) if (contentHasFocus(child)) return true
-        return false
-    }
-    onOpened: if (!contentHasFocus(contentItem) && acceptButton.visible) acceptButton.forceActiveFocus(Qt.TabFocusReason)
-    // R628 (Daniel 15/11/2026: «non mi piace il fatto che non sia utilizzabile meridio»): what stands over the window in
-    // Qt's overlay (Meridio's bubble, Theme.stack.ASSISTANT) can hold the keyboard while the window is open. Then its
-    // keys are its own: Return does not press the window's button and Esc does not close the window (Qt takes both as
-    // the window's shortcuts before the field hears them).
-    // The child of the overlay that holds the keyboard, when it is Meridio's stage over this window (the steps from
-    // Theme.stack.ASSISTANT to POPUP; a menu or a drop-down over the window keeps the keyboard as Qt gives it)
-    readonly property Item keyboardOver: {
-        const top = T.Overlay.overlay
-        let item = bodyRoom.focused
-        if (!item || !top) return null
-        while (item.parent && item.parent !== top) item = item.parent
-        return item.parent === top && item !== bodyRoom.parent && item.z > root.z
-            && item.z >= Theme.stack.ASSISTANT && item.z < Theme.stack.POPUP ? item : null
-    }
-    // a control of his has the keyboard. When what had it is hidden (his bubble closed with Esc) Qt leaves the focus to
-    // the scope round it, an item of no size of the stage (its popup, its Loader): nobody's, and the window takes it back
-    readonly property bool keyboardAway: keyboardOver !== null && bodyRoom.focused.width > 0 && bodyRoom.focused.height > 0
-    onKeyboardOverChanged: if (opened && keyboardOver !== null && !keyboardAway) Qt.callLater(takeKeyboardBack)
-    onKeyboardAwayChanged: if (opened && keyboardOver !== null && !keyboardAway) Qt.callLater(takeKeyboardBack)
-    function takeKeyboardBack() { if (opened && keyboardOver !== null && !keyboardAway) root.forceActiveFocus(Qt.OtherFocusReason) }
-    closePolicy: keyboardAway ? T.Popup.NoAutoClose : T.Popup.CloseOnEscape
-    Shortcut { sequences: ["Return", "Enter"]; enabled: root.opened && root.enabled && root.acceptOnReturn && acceptButton.visible && root.acceptEnabled && !root.keyboardAway
-        onActivated: rejectButton.activeFocus ? root.reject() : root.tryAccept() }
-    property bool acceptEnabled: true
-    // R518: the window's other actions (copy the table, new product, remove the storage) stand on the same row of
-    // buttons, at its left, in this order: [{text, enabled}]; the window stays open. One row of buttons per window.
-    property var actions: []
-    signal actionTriggered(int index)
-    // a window that closes only when what it was given is good: false keeps it open (the value of a field)
-    property var acceptCheck: null
-    function tryAccept() { if (!acceptCheck || acceptCheck()) accept() }
-    // R403, R518: one window for the whole program, with the metrics of ControlMetrics and no margins of its own in the
-    // windows that use it: the same margin on the four sides (dialogPad), the title on the top one, the buttons on the
-    // bottom and right ones, dialogGap between the title and the content and between the content and the buttons. A
-    // content that draws a frame of its own (a Card) is told to leave it (bare): the window's frame is the only one
-    // (R458 voce 10, «come mai la finestra ha doppi bordi?»), its margins the only ones.
-    //
-    // R586 (Daniel 11/11/2026, «i contenuti della finestra sbordano dalla sua finestra... correggere per tutte le
-    // finestre»; «non si possono spostare trascinandole con il cursore»): the window places and sizes itself, and its
-    // users say only what they would like. `implicitWidth` and `implicitHeight` are what it asks (a width of
-    // ControlMetrics.dialogWidth, a height of its own or its content's); `width` and `height` are what it gets, never
-    // more than the main window leaves at dialogEdge from its sides. Its content is what is declared inside it (one item,
-    // given the window's width and at least its room's height): when it is taller than the room it scrolls in the body,
-    // with the common fades, while the title and the buttons stay. It stands in the middle of its parent (the main
-    // window, unless a view is given), moves with its title dragged, and comes back to the middle at every opening.
-    //
-    // R628 (Daniel 15/11/2026, the catalogue: «non posso ridimensionarlo, e inoltre me lo fa spostare solo all'interno di
-    // un ristrettissimo range di movimento»; «mantiene dei margini abbastanza larghi da sopra e sotto»): dragged, it goes
-    // anywhere over the main window and may pass its sides, keeping ControlMetrics.dialogHold of its head inside on every
-    // side and its head never above the top (Qt's own margins kept it whole and dialogEdge inside); when the main window
-    // gets smaller it comes back where it can be taken. Its sides and corners resize it (dialogGrip deep inside its
-    // frame), from its least (its head, its foot, dialogLeast.body of its body, its row of buttons) to the whole main
-    // window; the size chosen is kept for its kind (sizeKey, DialogSizes) and a double click on a grip forgets it.
-    default property alias content: holder.data
-    // the item the window was given (its first)
-    // false for a content that scrolls by itself and fills what it is given (a catalogue, a list, a page in an
-    // M.ScrollPage): it gets the room's height exactly, and the body does not scroll it as well
-    property bool bodyScrolls: true
-    readonly property Item body: holder.children.length > 0 ? holder.children[0] : null
-    implicitWidth: ControlMetrics.dialogWidth.normal
-    // the height of the title, the content and the buttons: a window that asks a height of its own in some cases only
-    // gives this in the others
-    readonly property real fitHeight: (root.title !== "" ? implicitHeaderHeight : 0) + implicitContentHeight + (root.hasButtons ? implicitFooterHeight : 0) + topPadding + bottomPadding
-    implicitHeight: fitHeight
-    readonly property Item room: T.Overlay.overlay
-    readonly property real roomWidth: room ? room.width : implicitWidth
-    readonly property real roomHeight: room ? room.height : implicitHeight
-    // R628: the size given by hand (0: none, the window takes what it asks), and the key it is kept under
-    property size chosen: Qt.size(0, 0)
-    property string sizeKey: objectName
-    property bool resizable: true
-    property bool resizing: false
-    // the least a window is made by hand: its row of buttons and dialogLeast.width (or what it asks, when less); its
-    // head, its foot and dialogLeast.body of its body (or all of it, when less)
-    readonly property real footWidth: others.implicitWidth + actions.implicitWidth + 2 * ControlMetrics.dialogPad
-        + (others.implicitWidth > 0 && actions.implicitWidth > 0 ? ControlMetrics.dialogButtonGap : 0)
-    readonly property real leastWidth: Math.min(roomWidth, Math.max(footWidth, Math.min(ControlMetrics.dialogLeast.width, implicitWidth)))
-    readonly property real leastHeight: Math.min(roomHeight, (root.title !== "" ? implicitHeaderHeight : 0) + (root.hasButtons ? implicitFooterHeight : 0)
-        + topPadding + bottomPadding + Math.min(ControlMetrics.dialogLeast.body, implicitContentHeight))
-    width: chosen.width > 0 ? Math.max(leastWidth, Math.min(chosen.width, roomWidth))
-                            : Math.max(0, Math.min(implicitWidth, roomWidth - 2 * ControlMetrics.dialogEdge))
-    height: chosen.height > 0 ? Math.max(leastHeight, Math.min(chosen.height, roomHeight))
-                              : Math.max(0, Math.min(implicitHeight, roomHeight - 2 * ControlMetrics.dialogEdge))
-    parent: T.Overlay.overlay
-    // where it opens (the middle of its parent, or a place of its own: the stringing beside the panel); once dragged or
-    // resized, where the hand left it (`spot`, its top left corner in its parent); kept where it can be taken
-    property real homeX: parent ? Math.round((parent.width - width) / 2) : 0
-    property real homeY: parent ? Math.round((parent.height - height) / 2) : 0
-    property bool placed: false
-    property point spot: Qt.point(0, 0)
-    readonly property point kept: reachable(placed ? spot.x : homeX, placed ? spot.y : homeY, width, height)
-    // Qt sets back at the main window's left side a popup that asks a width (its reposition, whatever its margins; Qt
-    // 6.12, measured: an M.Dialog given x -120 stood at 0, the right side and the bottom are let go). Past that side the
-    // popup stands at it and its own item is moved by the rest, a translation of its drawing and of where it takes the
-    // pointer (`kept` is where the window is seen)
-    readonly property real pastLeft: Math.min(0, roomCorner().x + kept.x)
-    x: kept.x - pastLeft
-    y: kept.y
-    property Translate pastShift: Translate { x: root.pastLeft }
-    Component.onCompleted: bodyRoom.parent.transform = [pastShift]
-    onAboutToShow: { placed = false; chosen = DialogSizes.of(sizeKey) }
-    onSizeKeyChanged: if (visible) chosen = DialogSizes.of(sizeKey)
-    // the parent's corner in the room (the overlay over the whole main window)
-    function roomCorner() { return parent && room ? parent.mapToItem(room, 0, 0) : Qt.point(0, 0) }
-    // the top left corner (in the parent) nearest to (px, py) where dialogHold of the head stays inside the room on
-    // every side and the head is not above its top
-    function reachable(px, py, w, h) {
-        if (!parent || !room) return Qt.point(px, py)
-        const at = roomCorner(), hold = Math.min(ControlMetrics.dialogHold, w), tall = Math.min(ControlMetrics.dialogHold, h)
-        const rx = Math.max(hold - w, Math.min(room.width - hold, at.x + px))
-        const ry = Math.max(0, Math.min(room.height - tall, at.y + py))
-        return Qt.point(rx - at.x, ry - at.y)
-    }
-    // carried by the head: from where it stood at the press
-    function carry(from, dx, dy) { spot = Qt.point(from.x + dx, from.y + dy); placed = true }
-    // resized by a grip: `sx`, `sy` the sides it moves (-1 the left or the top, 1 the right or the bottom, 0 neither),
-    // from the rectangle it had at the press; the sides go no further than the room's (or where they already were)
-    function resizeBy(sx, sy, from, dx, dy) {
-        const at = roomCorner()
-        let left = from.x, top = from.y, right = from.x + from.width, bottom = from.y + from.height
-        if (sx < 0) left = Math.max(Math.min(left, -at.x), Math.min(right - leastWidth, left + dx))
-        if (sx > 0) right = Math.min(Math.max(right, roomWidth - at.x), Math.max(left + leastWidth, right + dx))
-        if (sy < 0) top = Math.max(Math.min(top, -at.y), Math.min(bottom - leastHeight, top + dy))
-        if (sy > 0) bottom = Math.min(Math.max(bottom, roomHeight - at.y), Math.max(top + leastHeight, bottom + dy))
-        const w = Math.min(right - left, roomWidth), h = Math.min(bottom - top, roomHeight)
-        chosen = Qt.size(w, h)
-        // as wide (or as tall) as the room: on it, whatever side stood past its edge
-        spot = Qt.point(w >= roomWidth ? -at.x : sx < 0 ? right - w : left, h >= roomHeight ? -at.y : sy < 0 ? bottom - h : top)
-        placed = true
-    }
-    function keepSize() { DialogSizes.keep(sizeKey, width, height); spot = kept }
-    // back to the size it asks, about the same middle
-    function askedSize() {
-        const middle = Qt.point(kept.x + width / 2, kept.y + height / 2)
-        chosen = Qt.size(0, 0)
-        DialogSizes.forget(sizeKey)
-        spot = Qt.point(Math.round(middle.x - width / 2), Math.round(middle.y - height / 2))
-        placed = true
-    }
-    readonly property bool contentFramed: false
-    readonly property real frameWidth: Theme.line.HAIR
-    function bareContent() { for (const child of holder.children) if (child.bare !== undefined) child.bare = true }
-    leftPadding: ControlMetrics.dialogPad
-    rightPadding: ControlMetrics.dialogPad
-    topPadding: root.title !== "" ? ControlMetrics.dialogGap : ControlMetrics.dialogPad
-    bottomPadding: root.hasButtons ? ControlMetrics.dialogGap : ControlMetrics.dialogPad
-    modal: true
-    popupType: T.Popup.Item
-    // R628: the windows' step in Qt's overlay, under Meridio and under the menus and tooltips (design.Stack)
-    z: Theme.stack.WINDOW
-    focus: true
-    font.family: Theme.fontFamily
-    font.pixelSize: Theme.text.body.size
-    // R607 (Daniel 14/11/2026, «lavoriamo sulla centralizzazione della finestra fatta bene e replicabile»): the head is
-    // the title and, when the window names one thing (the file it reads), a subtitle of one line: cut at its end when it
-    // is long, whole in its tooltip (`subtitleTip`, the file's whole path: the window shows names, never paths)
-    property string subtitle: ""
-    property string subtitleTip: ""
-    header: Item { objectName: "dialogHead"; visible: root.title !== ""
-        implicitWidth: head.implicitWidth + 2 * ControlMetrics.dialogPad
-        implicitHeight: head.implicitHeight + ControlMetrics.dialogPad
-        Column { id: head; x: ControlMetrics.dialogPad; y: ControlMetrics.dialogPad; width: parent.width - 2 * ControlMetrics.dialogPad
-            spacing: Theme.space.XXS
-            Label { objectName: "dialogTitle"; width: parent.width; text: root.title; textStyle: "heading"; elide: Text.ElideRight }
-            Label { id: subtitleLine; objectName: "dialogSubtitle"; width: parent.width; text: root.subtitle; visible: text !== ""
-                textStyle: "secondary"; elide: Text.ElideRight; wrapMode: Text.NoWrap; maximumLineCount: 1
-                HoverHandler { id: subtitleHover }
-                ToolTip { parent: subtitleLine; text: root.subtitleTip || subtitleLine.text
-                    visible: subtitleHover.hovered && (subtitleLine.truncated || (root.subtitleTip !== "" && root.subtitleTip !== subtitleLine.text)) } } }
-        // R586 (b): the head carries the window (the points in the window's own frame, which the head moves with); R607:
-        // the pointer over it is the one of everything that moves, four arrows, as on the panels' titles (DockPanel)
-        MouseArea { objectName: "dialogCarry"; anchors.fill: parent; acceptedButtons: Qt.LeftButton; cursorShape: Qt.SizeAllCursor
-            property point from: Qt.point(0, 0)
-            property point pressed: Qt.point(0, 0)
-            onPressed: mouse => { from = root.kept; pressed = mapToItem(null, mouse.x, mouse.y) }
-            onPositionChanged: mouse => {
-                const at = mapToItem(null, mouse.x, mouse.y)
-                root.carry(from, at.x - pressed.x, at.y - pressed.y) }
-            // R628: where it was left, as it is seen (a drag past the limit does not leave it waiting out there)
-            onReleased: root.spot = root.kept } }
-    // the body: what the window was given, in a view that scrolls it when it is taller than the room
-    contentItem: Item {
-        id: bodyRoom
-        objectName: "dialogBody"
-        // R607 (Daniel 14/11/2026, «poi compaiono due "Annulla"»): one command stops the job a window shows. The
-        // window's own «Cancel» (rejectText) stops it and closes the window (its users wire the rejection to the job's
-        // cancel, as DialogWindow does through dialogs.cancel); an M.WorkRow in the body reads this and draws no Cancel
-        readonly property bool stopsJobs: root.rejectText !== ""
-        implicitWidth: holder.implicitWidth
-        implicitHeight: holder.implicitHeight
-        Flickable {
-            id: view
-            objectName: "dialogView"
-            anchors.fill: parent
-            clip: true
-            contentWidth: width
-            contentHeight: holder.height
-            interactive: contentHeight > height + .5
-            boundsBehavior: Flickable.StopAtBounds
-            C.ScrollBar.vertical: ScrollBar { fades: false; parent: bodyRoom; x: bodyRoom.width + (root.rightPadding - width) / 2; height: bodyRoom.height }
+    objectName: "listDetailDialog"
+    property alias searchText: search.text
+    property string searchPlaceholder: ""
+    property string countText: ""
+    property string moreTip: ""
+    property var moreActions: []
+    signal searchEdited(string text)
+    signal moreTriggered(int index)
+    property alias list: listSlot.data
+    property alias detail: detailSlot.data
+    readonly property alias searchField: search
+    // the part of the width the list takes
+    property real listShare: 0.55
+    implicitWidth: ControlMetrics.dialogSize.compare.width
+    implicitHeight: ControlMetrics.dialogSize.compare.height
+    bodyScrolls: false
+    acceptOnReturn: false
+    Shortcut { sequences: [StandardKey.Find]; enabled: root.opened; onActivated: search.forceActiveFocus() }
+    ColumnLayout {
+        spacing: Theme.space.M
+        RowLayout {
+            Layout.fillWidth: true
+            spacing: Theme.space.S
+            TextField {
+                id: search
+                objectName: "listDetailSearch"
+                Layout.fillWidth: true
+                placeholderText: root.searchPlaceholder
+                onTextEdited: root.searchEdited(text)
+            }
+            ReadableText { objectName: "listDetailCount"; text: root.countText; textStyle: "secondary"
+                visible: text !== "" }
+            ToolButton {
+                id: more
+                objectName: "listDetailMore"
+                compact: true
+                iconName: "ellipsis"
+                tip: root.moreTip
+                visible: root.moreActions.length > 0
+                Accessible.name: root.moreTip
+                onClicked: moreMenu.popup(more, 0, more.height)
+            }
+        }
+        RowLayout {
+            Layout.fillWidth: true
+            Layout.fillHeight: true
+            spacing: Theme.space.L
@@ -218,6 +60,7 @@
-                id: holder
-                width: view.width
-                height: root.bodyScrolls ? Math.max(view.height, implicitHeight) : view.height
-                implicitWidth: { let w = 0; for (const child of children) w = Math.max(w, child.implicitWidth); return w }
-                implicitHeight: { let h = 0; for (const child of children) if (child.visible) h = Math.max(h, child.implicitHeight); return h }
-                // each item of the content takes the window's width and the body's height
+                id: listSlot
+                objectName: "listDetailList"
+                Layout.fillHeight: true
+                Layout.preferredWidth: root.listShare * 1000
+                Layout.fillWidth: true
+                // the one child fills the slot, in its own round outline (Daniel 27/11/2026: «i suoi vertici devono essere
+                // arrotondati»): a Table or a List framed, its shades inside the curve (Table.qml, R555)
@@ -226,3 +69,2 @@
-                        child.x = 0; child.y = 0
-                        child.width = Qt.binding(() => holder.width)
-                        child.height = Qt.binding(() => holder.height)
+                        child.anchors.fill = listSlot
+                        if (child.framed !== undefined) child.framed = true
@@ -230 +71,0 @@
-                    root.bareContent()
@@ -233,17 +74,7 @@
-        }
-        EdgeFades { flickable: view }
-        // the field with the keyboard's focus is kept in view (a Tab to a field under the edge scrolls to it)
-        readonly property Item focused: Window.activeFocusItem
-        // R601 (Daniel 14/11/2026: «se mi trovo in basso, dopo un po' totalmente a caso mi riporta su da solo»): only a
-        // move of the keyboard's (Tab, Shift+Tab, a shortcut) scrolls; the focus that comes back by itself (the window
-        // active again after another program, a control made again under the focus) leaves the body where it is
-        onFocusedChanged: {
-            if (!focused || !view.interactive) return
-            const reason = focused.focusReason
-            if (reason !== Qt.TabFocusReason && reason !== Qt.BacktabFocusReason && reason !== Qt.ShortcutFocusReason) return
-            for (let up = focused; up; up = up.parent) {
-                if (up !== holder) continue
-                const top = focused.mapToItem(holder, 0, 0).y, bottom = top + focused.height
-                if (top < view.contentY) view.contentY = Math.max(0, top)
-                else if (bottom > view.contentY + view.height) view.contentY = Math.min(view.contentHeight - view.height, bottom - view.height)
-                return
+            Item {
+                id: detailSlot
+                objectName: "listDetailDetail"
+                Layout.fillHeight: true
+                Layout.preferredWidth: (1 - root.listShare) * 1000
+                Layout.fillWidth: true
+                onChildrenChanged: { for (const child of children) child.anchors.fill = detailSlot }
@@ -253,12 +84,14 @@
-    // the foot: the other actions at the left, «Cancel» and the acceptance at the right, one row, as tall as its tallest
-    // side (a window with only actions at the left keeps them inside its frame)
-    footer: Item { visible: root.hasButtons; implicitHeight: Math.max(actions.implicitHeight, others.implicitHeight) + ControlMetrics.dialogPad
-        Row { id: others; objectName: "dialogActions"; x: ControlMetrics.dialogPad; y: 0; spacing: ControlMetrics.dialogButtonGap
-            Repeater { model: root.actions
-                Button { required property var modelData; required property int index
-                    text: modelData.text; enabled: modelData.enabled !== false; visible: modelData.visible !== false
-                    onClicked: root.actionTriggered(index) } } }
-        Row { id: actions; objectName: "dialogButtons"; anchors.right: parent.right; anchors.rightMargin: ControlMetrics.dialogPad; anchors.top: parent.top; spacing: ControlMetrics.dialogButtonGap
-            layoutDirection: Qt.platform.os === "windows" ? Qt.RightToLeft : Qt.LeftToRight
-            Button { id: rejectButton; objectName: "dialogReject"; text: root.rejectText; visible: text !== ""; onClicked: root.reject() }
-            Button { id: acceptButton; objectName: "dialogAccept"; text: root.acceptText; visible: text !== ""; enabled: root.acceptEnabled; onClicked: root.tryAccept() }
+    Menu {
+        id: moreMenu
+        objectName: "listDetailMoreMenu"
+        Instantiator {
+            model: root.moreActions
+            delegate: MenuEntry {
+                required property var modelData
+                required property int index
+                objectName: "listDetailMore-" + index
+                entry: modelData
+                onTriggered: root.moreTriggered(index)
+            }
+            onObjectAdded: (index, item) => moreMenu.insertItem(index, item)
+            onObjectRemoved: (index, item) => moreMenu.removeItem(item)
@@ -267,56 +99,0 @@
-    background: Rectangle { objectName: "dialogFrame"; color: Theme.colors.window; radius: Theme.radius.CARD
-        border.color: Theme.colors.line; border.width: root.frameWidth }
-    // R628: the grips, over the head, the body and the foot, on the frame's four sides and four corners, inside it (in
-    // the margin, where there is no control), with nothing drawn: the pointer says what they do. Not in the content's
-    // list (an item declared in the window is its body): held by a property, given to the window's own item.
-    property Item grips: Item {
-        id: grips
-        objectName: "dialogGrips"
-        parent: bodyRoom.parent
-        anchors.fill: parent
-        z: 1                        // over the head (its carrying area), the body and the foot, in the window's own item
-        visible: root.resizable
-        Repeater {
-            // [side along x, side along y]: the four sides, then the four corners (over the sides at their ends)
-            model: [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1]]
-            MouseArea {
-                required property var modelData
-                readonly property int sx: modelData[0]
-                readonly property int sy: modelData[1]
-                readonly property real deep: ControlMetrics.dialogGrip
-                readonly property real corner: 2 * ControlMetrics.dialogGrip
-                objectName: "dialogGrip" + (sy < 0 ? "Top" : sy > 0 ? "Bottom" : "") + (sx < 0 ? "Left" : sx > 0 ? "Right" : "")
-                x: sx < 0 ? 0 : sx > 0 ? grips.width - width : corner
-                y: sy < 0 ? 0 : sy > 0 ? grips.height - height : corner
-                width: sx === 0 ? grips.width - 2 * corner : sy === 0 ? deep : corner
-                height: sy === 0 ? grips.height - 2 * corner : sx === 0 ? deep : corner
-                acceptedButtons: Qt.LeftButton
-                hoverEnabled: true
-                preventStealing: true
-                cursorShape: sx !== 0 && sy !== 0 ? (sx === sy ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor)
-                                                  : sx !== 0 ? Qt.SizeHorCursor : Qt.SizeVerCursor
-                property rect from: Qt.rect(0, 0, 0, 0)
-                property point pressAt: Qt.point(0, 0)
-                property bool moved: false
-                onPressed: mouse => {
-                    from = Qt.rect(root.kept.x, root.kept.y, root.width, root.height)
-                    pressAt = mapToItem(null, mouse.x, mouse.y)
-                    moved = false
-                    root.resizing = true
-                }
-                onPositionChanged: mouse => {
-                    if (!root.resizing) return
-                    const at = mapToItem(null, mouse.x, mouse.y)
-                    if (at.x === pressAt.x && at.y === pressAt.y) return
-                    moved = true
-                    root.resizeBy(sx, sy, from, at.x - pressAt.x, at.y - pressAt.y)
-                }
-                // kept only when it changed (a click, the first of a double click, keeps nothing)
-                onReleased: { if (root.resizing && moved) root.keepSize(); root.resizing = false }
-                onCanceled: root.resizing = false
-                // the size the window asks, again (the double click's second press has started a resize of nothing)
-                onDoubleClicked: { root.resizing = false; root.askedSize() }
-            }
-        }
-    }
-    T.Overlay.modal: ModalVeil { }
```

<!-- Controls/EdgeFades.qml -->
### Controls/EdgeFades.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/EdgeFades.qml
+++ Controls/EdgeFades.qml
@@ -1,0 +2 @@
+import QtQuick.Shapes
@@ -14,2 +15,2 @@
-// The dissolve is a layer of the flickable with a small shader, on only while the content goes beyond the area. Qt's
-// software renderer (off screen, the tests) draws no shader: there the content stays whole, without dissolve.
+// When the backing colour is opaque and uniform, painting that colour with the inverse curve is
+// equivalent to dissolving the content over it. Other backings still use the original layer.
@@ -21,0 +23,14 @@
+    property color ground: "transparent"
+    // Daniel 21/11/2026, the final choice: the shadow only where the sides are closed (a table, a list or a tree in its
+    // frame: spansSurface false); everywhere else (pages, Settings, panels, columns in the middle) the dissolve. One
+    // rule each area that scrolls applies by its nature; the shadow's level stays ControlMetrics.shadeLevel.
+    // edgeFades "dissolve" in the appearance makes every area dissolve.
+    readonly property bool undershoot: Theme.options.edgeFades === "shadow" && (!spansSurface || edgeToEdge)
+    property bool spansSurface: true
+    readonly property bool edgeToEdge: surface?.edgeToEdge === true
+    property Rectangle shadowFrame: null
+    readonly property Rectangle shadeFrame: edgeToEdge ? null : shadowFrame
+    // An inset view uses its own content edge. Surface clips the shade with the rest of the viewport.
+    property real contentEdge: width - barRoom
+    readonly property color tone: Theme.colors.undershoot
+    readonly property color shade: Qt.rgba(tone.r, tone.g, tone.b, Math.min(1, tone.a * ControlMetrics.shadeStrength))
@@ -25,0 +41,6 @@
+    // Surface keeps only its corner mask. Meridiana's shader owns the dissolve.
+    readonly property var surface: {
+        for (let up=parent; up; up=up.parent) if (up.surfaceKind !== undefined && up.clippingItem !== undefined) return up
+        return null
+    }
+    Binding { target: root.surface; property: "fade"; value: root; when: root.surface !== null }
@@ -36 +56,0 @@
-    // the content goes beyond the area: the layer is on only then (one surface the size of the area)
@@ -37,0 +58 @@
+    readonly property bool compact: active && !undershoot && ground.a === 1 && held === null
@@ -39 +60,84 @@
-    Binding { target: root.flickable; property: "layer.enabled"; value: root.active; when: root.flickable !== null }
+    Binding { target: root.flickable; property: "layer.enabled"; value: root.active && !root.undershoot && !root.compact; when: root.flickable !== null }
+    Loader {
+        active: root.compact
+        sourceComponent: Item {
+            Rectangle { id: backing; width: 1; height: 1; color: root.ground }
+            ShaderEffectSource {
+                id: groundTexture
+                sourceItem: backing; hideSource: true; visible: false
+                textureSize: Qt.size(1, 1)
+            }
+            component DissolveBand: ShaderEffect {
+                required property bool atTop
+                property var source: groundTexture
+                readonly property size area: Qt.size(width, height)
+                readonly property real topBand: atTop ? 0 : height
+                readonly property real bottomBand: atTop ? height : 0
+                readonly property real topInset: 0
+                readonly property real bottomInset: 0
+                readonly property real room: 0
+                width: Math.max(0, root.width - root.barRoom)
+                height: atTop ? root.topBand : root.bottomBand
+                y: atTop ? 0 : root.height - height
+                visible: width > 0 && height > 0
+                fragmentShader: "edgefade.frag.qsb"
+            }
+            DissolveBand { objectName: "topDissolveBand"; atTop: true }
+            DissolveBand { objectName: "bottomDissolveBand"; atTop: false }
+        }
+    }
+    readonly property rect shadowBounds: {
+        if (!shadeFrame || !flickable)
+            return Qt.rect(0, 0, Math.max(0, Math.min(width - barRoom, contentEdge)), height)
+        // The frame and viewport can be siblings (List) or the viewport can fill the frame (ScrollView).
+        const inset = shadeFrame.border.width
+        shadeFrame.x; shadeFrame.y; x; y; flickable.x; flickable.y
+        const p = shadeFrame.mapToItem(root, inset, inset)
+        return Qt.rect(p.x, p.y, Math.max(0, shadeFrame.width - 2 * inset), Math.max(0, shadeFrame.height - 2 * inset))
+    }
+    readonly property bool shadeScroll: undershoot && flickable !== null && flickable.contentHeight > flickable.height
+    component Undershoot: Item {
+        id: shadow
+        required property bool atTop
+        readonly property real depth: ControlMetrics.shadeDepth
+        readonly property rect inner: root.shadowBounds
+        readonly property real room: root.held === null ? root.height : atTop ? root.held.topRoom : root.held.bottomRoom
+        readonly property real topEdge: Math.max(root.topInset, inner.y)
+        readonly property real bottomEdge: Math.min(root.height - root.bottomInset, inner.y + inner.height)
+        x: Math.max(0, inner.x)
+        width: Math.max(0, Math.min(root.width - root.barRoom, root.contentEdge, inner.x + inner.width) - x)
+        height: Math.max(0, Math.min(depth, (bottomEdge - topEdge) / 2, room))
+        y: atTop ? topEdge : bottomEdge - height
+        readonly property real fraction: height > 0 ? Math.max(0, Math.min(1, (atTop ? root.above : root.below) / height)) : 0
+        opacity: root.shadeScroll ? (root.shadeFrame ? fraction : fraction * fraction * (3 - 2 * fraction)) : 0
+        // A wheel frame or a touchpad update can cross the entire band at once.
+        Behavior on opacity {
+            enabled: root.shadeFrame !== null && root.shadeScroll && !Theme.reducedMotion
+            NumberAnimation { duration: Theme.motion.FAST }
+        }
+        visible: opacity > 0
+        clip: true
+        Shape {
+            x: shadow.inner.x - shadow.x
+            y: shadow.inner.y - shadow.y
+            width: shadow.inner.width
+            height: shadow.inner.height
+            ShapePath {
+                strokeWidth: -1
+                fillGradient: LinearGradient {
+                    x1: 0; x2: 0
+                    y1: (shadow.atTop ? shadow.topEdge : shadow.bottomEdge) - shadow.inner.y
+                    y2: y1 + (shadow.atTop ? shadow.depth : -shadow.depth)
+                    GradientStop { position: 0; color: root.shade }
+                    GradientStop { position: 1; color: Qt.alpha(root.shade, 0) }
+                }
+                PathRectangle {
+                    width: shadow.inner.width
+                    height: shadow.inner.height
+                    radius: root.shadeFrame ? Math.max(0, root.shadeFrame.radius - root.shadeFrame.border.width) : 0
+                }
+            }
+        }
+    }
+    Undershoot { objectName: "topUndershoot"; atTop: true }
+    Undershoot { objectName: "bottomUndershoot"; atTop: false }
```

<!-- Controls/HelpBubble.qml -->
### Controls/HelpBubble.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/HelpBubble.qml
+++ Controls/HelpBubble.qml
@@ -14,0 +15 @@
+    readonly property bool examplesShown: !!entry.groups && entry.groups.length > 0
@@ -15,0 +17,3 @@
+    readonly property bool examplesBelowField: examplesShown && helpPlace === "field"
+    readonly property Item overlay: T.Overlay.overlay
+    signal exampleSelected(string example)
@@ -29,2 +33,2 @@
-    side: placing.side
-    align: placing.align
+    side: examplesBelowField ? "below" : placing.side
+    align: examplesBelowField ? "center" : placing.align
@@ -35,0 +40 @@
+    focus: examplesShown
@@ -39 +44,5 @@
-        implicitWidth: ControlMetrics.helpBubble - root.leftPadding - root.rightPadding
+        implicitWidth: {
+            const preferred = root.examplesShown ? ControlMetrics.helpExamples : ControlMetrics.helpBubble
+            const width = root.overlay ? Math.min(preferred, root.overlay.width - 2 * root.margins) : preferred
+            return Math.max(0, width - root.leftPadding - root.rightPadding)
+        }
@@ -46 +55,99 @@
-                wrapMode: Text.Wrap }
+                visible: text !== ""; wrapMode: Text.Wrap }
+            Loader {
+                width: parent.width
+                active: root.examplesShown
+                visible: active
+                sourceComponent: Flickable {
+                    id: examplesView
+                    implicitHeight: Math.min(contentHeight, root.overlay
+                        ? Math.max(0, root.overlay.height - 2 * root.margins - root.topPadding
+                            - root.bottomPadding - (foot.visible ? foot.height + column.spacing : 0))
+                        : contentHeight)
+                    contentWidth: width
+                    contentHeight: groups.implicitHeight
+                    interactive: contentHeight > height
+                    flickableDirection: Flickable.VerticalFlick
+                    boundsBehavior: Flickable.StopAtBounds
+                    clip: interactive
+                    T.ScrollBar.vertical: ScrollBar { id: scrollbar; fades: false }
+                    Column {
+                        id: groups
+                        width: parent.width - (examplesView.interactive ? scrollbar.implicitWidth : 0)
+                        spacing: Theme.space.M
+                        Repeater {
+                            model: root.entry.groups
+                            delegate: Column {
+                                required property int index
+                                required property var modelData
+                                width: parent.width
+                                spacing: Theme.space.XS
+                                Rectangle {
+                                    width: parent.width; height: Theme.line.HAIR
+                                    color: Theme.colors.line_soft
+                                    visible: parent.index > 0
+                                }
+                                Label {
+                                    width: parent.width
+                                    text: parent.modelData.title || ""
+                                    textStyle: "caption"
+                                    wrapMode: Text.Wrap
+                                    visible: text !== ""
+                                }
+                                Repeater {
+                                    model: parent.modelData.examples
+                                    delegate: Button {
+                                        id: example
+                                        required property var modelData
+                                        objectName: "helpExample"
+                                        width: parent.width
+                                        implicitHeight: implicitContentHeight + topPadding + bottomPadding
+                                        text: modelData.example
+                                        flat: true
+                                        padding: 0
+                                        topPadding: Theme.space.XXS
+                                        bottomPadding: topPadding
+                                        Accessible.description: modelData.meaning
+                                        contentItem: Row {
+                                            spacing: Theme.space.M
+                                            Label {
+                                                id: query
+                                                width: Math.round((parent.width - parent.spacing) * 0.43)
+                                                text: example.text
+                                                textStyle: "secondary"
+                                                color: Theme.colors.text
+                                                font.family: Theme.monoFontFamily
+                                                wrapMode: Text.Wrap
+                                            }
+                                            Label {
+                                                width: parent.width - parent.spacing - query.width
+                                                text: example.modelData.meaning
+                                                textStyle: "secondary"
+                                                wrapMode: Text.Wrap
+                                            }
+                                        }
+                                        onClicked: {
+                                            root.close()
+                                            root.exampleSelected(text)
+                                        }
+                                        onActiveFocusChanged: {
+                                            if (!activeFocus || !examplesView.interactive) return
+                                            const y = mapToItem(groups, 0, 0).y
+                                            if (y < examplesView.contentY) examplesView.contentY = y
+                                            else if (y + height > examplesView.contentY + examplesView.height)
+                                                examplesView.contentY = y + height - examplesView.height
+                                        }
+                                    }
+                                }
+                            }
+                        }
+                        Label {
+                            objectName: "helpExampleNote"
+                            width: parent.width
+                            text: root.entry.exampleNote || ""
+                            textStyle: "caption"
+                            wrapMode: Text.Wrap
+                            visible: text !== ""
+                        }
+                    }
+                }
+            }
@@ -63 +170 @@
-                        iconName: "book-open"; text: helpBook.labels.manual
+                        iconName: "book-open"; text: root.manualShown && typeof helpBook !== "undefined" && helpBook ? helpBook.labels.manual : ""
@@ -66 +173 @@
-                        iconName: "message-circle"; text: helpBook.labels.ask
+                        iconName: "message-circle"; text: root.askShown ? helpBook.labels.ask : ""
```

<!-- Controls/NotePopup.qml -->
### Controls/NotePopup.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/HelpBubble.qml
+++ Controls/NotePopup.qml
@@ -4,6 +4,14 @@
-// R597 (Daniel 13/11/2026, study 47, variant 3 without the title): the help of a «?», a bubble anchored to it. It is a
-// Popup (the menus' frame, shadow and opening) with the pointer turned to its mark: the key's text, the source's line
-// when there is one, and a foot under a hair line with «Open in the manual» (only once the manual can be opened:
-// help_part.MANUAL_PAGE) and «Ask Meridio» (only while Meridio is on). Made and closed only by Help.qml (Help.show), one
-// at a time; it closes with Esc, a click outside, a second click on its mark, the scroll of what holds the mark and the
-// change of phase. Where it opens comes from its mark's `helpPlace` (Help.placeOf).
+// A note on a thing of the window (Daniel 27/11/2026 on Quotario's revision note: the pointer on the note's sign, the
+// parts «armonizzati», Esc that always closes, saved by itself, Ctrl+Z and Ctrl+Y; then «spostiamo questi due simboli
+// là in alto senza descrizione», «lo stile delle note il più compatto possibile»): a Popup with the help bubble's frame
+// and pointer (HelpBubble.qml), hung from the item it is about. One row with the small title and the app's few actions
+// as icons alone (`actions`: their text is the tooltip and the accessible name), then the text, one line at first, that
+// grows with what is written up to a cap and then scrolls (GrowingField). Inside margins the kit's least (Theme.space.S),
+// as wide as the text needs up to ControlMetrics.noteBubble.
+// - It opens on an item (openOn) with the text it has; the pointer turns to that item.
+// - Its text is kept, never thrown away: whatever closes it (Esc, Ctrl+Return, a click elsewhere, the keyboard taken
+//   to another place of the window, a menu or a modal window that comes, the scroll of what holds the item) tells `committed`
+//   with the text before and after, once, when it changed. An empty text is the app's to read: a note taken away.
+// - Return breaks the line; Ctrl+Z and Ctrl+Y (also Ctrl+Shift+Z) undo and redo the typing while the text is open.
+// What the app does with the text (where it is saved, its history of changes, a window of all the notes) is the
+// app's. docs/31-note-e-commenti.md says when to use it.
@@ -12,7 +20,8 @@
-    objectName: "helpBubble"
-    property var entry: ({})
-    property string helpPlace: "panel"
-    readonly property var placing: Help.placeOf(helpPlace, parent)
-    readonly property bool manualShown: !!entry.manual
-    readonly property bool askShown: typeof helpBook !== "undefined" && !!helpBook && helpBook.canAsk
-    // what holds the mark and scrolls (Help.show): the bubble goes at the first scroll (a light dismiss)
+    objectName: "notePopup"
+    property string title: ""
+    property string placeholderText: ""
+    // the foot's actions: [{text, iconName}]; actionTriggered(index) closes the note first (its text kept)
+    property var actions: []
+    signal actionTriggered(int index)
+    signal committed(string before, string after)
+    // what holds the item and scrolls (a table's view): the note closes at the first move, its text kept
@@ -19,0 +29,47 @@
+    readonly property alias field: field
+    readonly property string text: field.text
+    property string _before: ""
+    property bool _keepFocusAway: false
+    function openOn(item, text) {
+        if (opened && parent === item) return
+        if (opened) close()
+        parent = item
+        _before = text
+        field.text = text
+        open()
+    }
+    // the keyboard went to the window (checked again a turn later: a focus that only passed through stays)
+    function closeAway() {
+        const item = contentItem ? contentItem.Window.activeFocusItem : null
+        if (!opened || !item) return
+        for (let p = item; p; p = p.parent) if (p === overlayLayer) return
+        // nobody's (the window's root, after the text's own menu closed): the keyboard back to the text
+        if (!item.parent) { field.area.forceActiveFocus(); return }
+        close()
+    }
+    function commit() {
+        const after = field.text
+        if (after === _before) return
+        const before = _before
+        _before = after
+        committed(before, after)
+    }
+    pointer: true
+    align: "center"
+    gap: Theme.space.XXS
+    padding: Theme.space.S
+    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent
+    onOpened: { _keepFocusAway = false; field.area.forceActiveFocus(); field.area.cursorPosition = field.area.length }
+    onClosed: commit()
+    // a menu of the window that opens, also from the keys (Alt, Shift+F10): the note closes, its text kept; the text's
+    // own menu (it hangs from the field) does not count
+    property Connections menus: Connections {
+        target: root.opened ? ControlMetrics : null
+        function onMenuOpening(opener) {
+            for (let p = opener; p; p = p.parent) if (p === root.contentItem) return
+            root.closeLater.ask()
+        }
+    }
+    // the closings a turn later, out of the signal that asked them: the note's own (Later), they go with it
+    property Later closeLater: Later { onTriggered: root.close() }
+    property Later awayLater: Later { onTriggered: root.closeAway() }
@@ -25,2 +81,2 @@
-            function onContentYChanged() { root.close() }
-            function onContentXChanged() { root.close() }
+            function onContentYChanged() { root.closeLater.ask() }
+            function onContentXChanged() { root.closeLater.ask() }
@@ -29,9 +85,8 @@
-    side: placing.side
-    align: placing.align
-    pointer: placing.pointer
-    sideOf: placing.sideOf
-    gap: Theme.space.XXS
-    // Esc is the window's (Workbench: Help.close() first), so that the keyboard can stay in the field the help key asked from
-    closePolicy: T.Popup.CloseOnPressOutsideParent
-    padding: Theme.space.L
-    bottomPadding: foot.visible ? 0 : Theme.space.L
+    // as wide as the longest line of the text or the title's row, between the room of the title's row and the cap
+    FontMetrics { id: textMetrics; font: field.area.font }
+    readonly property real textWidth: {
+        let widest = 0
+        for (const line of (field.text || root.placeholderText).split("\n"))
+            widest = Math.max(widest, textMetrics.advanceWidth(line))
+        return Math.ceil(widest) + field.area.leftPadding + field.area.rightPadding + 2
+    }
@@ -39 +94,3 @@
-        implicitWidth: ControlMetrics.helpBubble - root.leftPadding - root.rightPadding
+        id: body
+        implicitWidth: Math.min(ControlMetrics.noteBubble - root.leftPadding - root.rightPadding,
+                                Math.max(titleText.implicitWidth + Theme.space.XXS + actionRow.implicitWidth, root.textWidth))
@@ -40,0 +98,14 @@
+        Accessible.role: Accessible.Dialog
+        Accessible.name: root.title
+        // the keyboard taken to the window (a row chosen in a table, Tab out): the note closes, its text kept; a menu or
+        // a tooltip of Qt's overlay (the text's own menu) is not the window
+        Connections {
+            target: root.opened ? body.Window.window : null
+            function onActiveFocusItemChanged() {
+                const item = body.Window.activeFocusItem
+                if (!item) return
+                const layer = root.overlayLayer
+                for (let p = item; p; p = p.parent) if (p === layer) return
+                root.awayLater.ask()
+            }
+        }
@@ -44,14 +115,9 @@
-            spacing: Theme.space.S
-            ReadableText { objectName: "helpBubbleText"; width: parent.width; text: root.entry.text || ""
-                wrapMode: Text.Wrap }
-            ReadableText { objectName: "helpBubbleSource"; width: parent.width; visible: text !== ""; text: root.entry.source || ""
-                textStyle: "caption"; wrapMode: Text.Wrap }
-            Item {
-                id: foot
-                objectName: "helpBubbleFoot"
-                visible: root.manualShown || root.askShown
-                // R650 (Daniel 15/11/2026: «questa riga in basso dei popup di help deve avere un pochino di spazio in più
-                // così da dare all'hover di ask meridio un po' di margine sopra e sotto»): the buttons' hover stands
-                // ControlMetrics.helpFoot from the line above, from the bubble's foot and from its left side
-                width: parent.width; height: Theme.line.HAIR + ControlMetrics.helpFoot + actions.height + ControlMetrics.helpFoot
-                Rectangle { x: -root.leftPadding; width: root.width; height: Theme.line.HAIR; color: Theme.colors.line_soft }
+            spacing: Theme.space.XS
+            Row {
+                id: head
+                objectName: "notePopupHead"
+                width: parent.width
+                spacing: Theme.space.XXS
+                Label { id: titleText; objectName: "notePopupTitle"; text: root.title; textStyle: "caption"; color: Theme.colors[spec.tone]
+                    width: parent.width - actionRow.width - (actionRow.width > 0 ? parent.spacing : 0)
+                    anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight }
@@ -59,9 +125,34 @@
-                    id: actions
-                    x: ControlMetrics.helpFoot - root.leftPadding
-                    y: Theme.line.HAIR + ControlMetrics.helpFoot
-                    ToolButton { objectName: "helpBubbleManual"; mode: "beside"; visible: root.manualShown
-                        iconName: "book-open"; text: helpBook.labels.manual
-                        onClicked: { helpBook.openManual(root.entry.manual); root.close() } }
-                    ToolButton { objectName: "helpBubbleAsk"; mode: "beside"; visible: root.askShown
-                        iconName: "message-circle"; text: helpBook.labels.ask
-                        onClicked: { helpBook.ask(root.entry.key); root.close() } }
+                    id: actionRow
+                    objectName: "notePopupActions"
+                    anchors.verticalCenter: parent.verticalCenter
+                    Repeater {
+                        model: root.actions
+                        ToolButton {
+                            required property var modelData
+                            required property int index
+                            objectName: "notePopupAction-" + index
+                            compact: true
+                            iconName: modelData.iconName || ""
+                            tip: modelData.text
+                            Accessible.name: modelData.text
+                            onClicked: { root.close(); root.actionTriggered(index) }
+                        }
+                    }
+                }
+            }
+            GrowingField {
+                id: field
+                objectName: "notePopupText"
+                width: parent.width
+                maxLines: ControlMetrics.growLines + 2
+                placeholderText: root.placeholderText
+                Accessible.name: root.title
+                onKeyPressed: event => {
+                    const control = event.modifiers & Qt.ControlModifier
+                    if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter) && control) {
+                        root.close(); event.accepted = true
+                    } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
+                        field.insertLineBreak(); event.accepted = true
+                    } else if (event.key === Qt.Key_Y && control) {
+                        field.area.redo(); event.accepted = true
+                    }
```

<!-- Controls/InfoGroup.qml -->
### Controls/InfoGroup.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/InfoGroup.qml
+++ Controls/InfoGroup.qml
@@ -10 +10 @@
-Rectangle {
+Surface {
@@ -15 +15 @@
-    radius: Theme.radius.CARD
+    borderWidth: 0
```

<!-- Controls/List.qml -->
### Controls/List.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/List.qml
+++ Controls/List.qml
@@ -4 +4 @@
-Item {
+Surface {
@@ -7 +7,2 @@
-    property real rowHeight: Math.ceil(Theme.measureText("Ag", "body").height)
+    // 20/11/2026: the rows of the tree (Tree.qml): the density chosen in the appearance settings, the inset shape
+    property real rowHeight: Math.ceil(Theme.measureText("Ag", "body").height) + Theme.rowAir
@@ -26,3 +27,6 @@
-    Rectangle { anchors.fill: parent; visible: root.framed; color: Theme.colors.card; radius: Theme.radius.CONTROL; border.width: 1; border.color: Theme.colors.card_line }
-    ListView { id: view; anchors.fill: parent; anchors.margins: root.framed ? 1 : 0
-        anchors.rightMargin: (root.framed ? 1 : 0) + Theme.size.SCROLLBAR; clip: true; currentIndex: -1; boundsBehavior: Flickable.StopAtBounds
+    surfaceKind: "control"
+    fill: framed ? Theme.colors.card : "transparent"
+    borderWidth: framed ? Theme.line.HAIR : 0
+    rounded: framed
+    ListView { id: view; objectName: "surfaceScroll"; anchors.fill: parent; anchors.margins: root.frameThickness
+        anchors.rightMargin: root.innerLane ? root.frameThickness + Theme.size.SCROLLBAR : 0; clip: true; currentIndex: -1; boundsBehavior: Flickable.StopAtBounds
@@ -32 +36,4 @@
-            width: view.width; height: root.rowHeight; leftPadding: Theme.space.XXS; rightPadding: Theme.space.XXS; topPadding: 0; bottomPadding: 0
+            width: view.width; height: root.rowHeight; topPadding: 0; bottomPadding: 0
+            // the edges' rule (ControlMetrics): the ground on the body's lines without a frame, the words rowPad in
+            leftPadding: ControlMetrics.rowGround(root.frameThickness > 0) + ControlMetrics.rowPad
+            rightPadding: ControlMetrics.rowGround(root.frameThickness > 0) + ControlMetrics.rowPad
@@ -37 +44,2 @@
-            background: Rectangle { color: parent.highlighted ? Theme.colors.select_bg : "transparent" }
+            background: Rectangle { x: ControlMetrics.rowGround(root.frameThickness > 0); width: parent.width - 2 * x; radius: ControlMetrics.rowRadius
+                color: ControlMetrics.rowFill(parent.highlighted, parent.hovered, root.enabled) }
@@ -44,2 +52,3 @@
-        T.ScrollBar.vertical: ScrollBar { fades: false; parent: root; flickable: view; x: root.width-width-(root.framed ? 1 : 0)
-            y: root.framed ? 1 : 0; height: root.height-2*y }
+        T.ScrollBar.vertical: ScrollBar { fades: false; parent: root; flickable: view; inMargin: !root.innerLane
+            x: root.innerLane ? root.width-width-root.frameThickness : root.width
+            y: root.frameThickness; height: root.height-2*y }
@@ -47 +56 @@
-    EdgeFades { flickable: view }
+    EdgeFades { flickable: view; ground: root.fill; spansSurface: !root.framed }
```

<!-- Controls/Menu.qml -->
### Controls/Menu.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Menu.qml
+++ Controls/Menu.qml
@@ -42,0 +43 @@
+        ControlMetrics.menuOpening(root.parent)
@@ -61 +61,0 @@
-        transform: Translate { y: revealer.slide }
@@ -63 +63,2 @@
-    background: Rectangle { color: Theme.colors.card; radius: Theme.radius.CARD
+    background: Surface { id: popupSurface
+        Component.onCompleted: adoptSoon(); color: Theme.colors.card
@@ -66 +67,2 @@
-        RectangularShadow { anchors.fill: parent; z: -1; radius: parent.radius; blur: 16; spread: 0; offset: Qt.vector2d(0, 3); color: Theme.colors.popup_shadow }
+        property Item shadow: RectangularShadow { parent: popupSurface; anchors.fill: parent; z: -1
+            radius: popupSurface.radius; blur: 16; spread: 0; offset: Qt.vector2d(0, 3); color: Theme.colors.popup_shadow }
@@ -68 +70 @@
-        PointerShield { radius: Theme.radius.CARD }
+        PointerShield { radius: popupSurface.radius }
@@ -69,0 +72,16 @@
+    // Daniel 27/11/2026 (Quotario: a revision note open, the export's error window came under it and the note covered
+    // its title, while the veil darkened only the table): what is not modal never stands over a modal window. When a
+    // modal window comes after it (its veil, ModalVeil, enters Qt's overlay) it closes; what opens over a window already
+    // there stays with it. Popup.qml, Menu.qml and ToolTip.qml keep the same rule.
+    readonly property Item overlayLayer: T.Overlay.overlay
+    property int veilsAtOpen: 0
+    function closeUnderVeil() { if (root.visible && !root.modal && root.veilCount() > root.veilsAtOpen) root.close() }
+    function veilCount() { return overlayLayer ? overlayLayer.children.filter(c => c.objectName === "modalVeil").length : 0 }
+    property Connections veilCounter: Connections { target: root; function onAboutToShow() { root.veilsAtOpen = root.veilCount() } }
+    property Connections modalWatch: Connections {
+        target: root.visible && !root.modal ? root.overlayLayer : null
+        // a turn later: never while Qt is still laying the window into its overlay
+        function onChildrenChanged() { if (root.veilLater) root.veilLater.ask() }
+    }
+    // the overlay's children change also when this one leaves: the turn later is its own (Later), and goes with it
+    property Later veilLater: Later { onTriggered: root.closeUnderVeil() }
```

<!-- Controls/MenuEntry.qml -->
### Controls/MenuEntry.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/MenuEntry.qml
+++ Controls/MenuEntry.qml
@@ -4,2 +4,3 @@
-// tree's: `entry` is {text, enabled, separator, header, icon, keys, note, tip, danger}; a separator without a header is
-// a rule, with one a title (R533); `note` says why the entry is off, in the column of the keys. What it looks like is
+// tree's: `entry` is {text, enabled, separator, header, icon, keys, note, tip, danger, checked}; a separator without a
+// header is a rule, with one a title (R533); `note` says why the entry is off, in the column of the keys; `checked`
+// marks a command with two states that is on (not checkable: the command's state says it). What it looks like is
@@ -16,0 +18 @@
+    checked: !rule && !heading && !!entry.checked
```

<!-- Controls/NumberField.qml -->
### Controls/NumberField.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/NumberField.qml
+++ Controls/NumberField.qml
@@ -12 +12 @@
-    // As QSpinBox.specialValueText: said in place of the minimum, which then means «chosen by Casa» («proposto»).
+    // As QSpinBox.specialValueText: said in place of the minimum, which then means «chosen by Meridiana» («proposto»).
@@ -13,0 +14 @@
+    property bool emptyMeansMinimum: false
@@ -19 +20,2 @@
-    readonly property real currentValue: showsSpecial ? minimum : acceptableInput ? Number.fromLocaleString(numbers, text) : value
+    readonly property bool emptyIsMinimum: emptyMeansMinimum && text === ""
+    readonly property real currentValue: showsSpecial || emptyIsMinimum ? minimum : acceptableInput ? Number.fromLocaleString(numbers, text) : value
@@ -24 +26,3 @@
-    horizontalAlignment: TextInput.AlignLeft
+    // Daniel 21/11/2026 («le caselle con dentro dei numeri... non sarebbe più corretto a destra?»): a number stands at
+    // the right, the unit after it, before the steps (docs/27); a text stays at the left
+    horizontalAlignment: TextInput.AlignRight
@@ -26 +30 @@
-    invalid: !acceptableInput && !showsSpecial
+    invalid: !acceptableInput && !showsSpecial && !emptyIsMinimum
@@ -28 +32,7 @@
-    onActiveFocusChanged: if (!activeFocus && !textActions.menuActive && (showsSpecial || text === "") && specialValueText !== "") text = shown(value)
+    onActiveFocusChanged: {
+        if (activeFocus && emptyMeansMinimum && showsSpecial) selectAll()
+        if (!activeFocus && !textActions.menuActive && (showsSpecial || text === "") && specialValueText !== "") {
+            if (emptyIsMinimum) commit()
+            else text = shown(value)
+        }
+    }
@@ -31,2 +41,2 @@
-        if (acceptableInput) {
-            const next = Number.fromLocaleString(numbers, text)
+        if (emptyIsMinimum || acceptableInput) {
+            const next = currentValue
@@ -56 +66,2 @@
-    Label { id: suffix; text: root.unit; enabled: root.enabled; x: Math.min(root.leftPadding + root.contentWidth + 3, root.width-root.rightPadding)
+    // a blank that means the minimum shows its word alone, without the unit
+    Label { id: suffix; objectName: "numberUnit"; text: root.emptyMeansMinimum && root.showsSpecial ? "" : root.unit; enabled: root.enabled; x: root.width - root.rightPadding + 3
```

<!-- Controls/PanelPage.qml -->
### Controls/PanelPage.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/PanelPage.qml
+++ Controls/PanelPage.qml
@@ -1,0 +2 @@
+import Casa.Theme
@@ -14,0 +16,2 @@
+    id: root
+    property string contextTitle: ""
@@ -20,0 +24 @@
+    bar.panelRebound: true
@@ -22,0 +27,14 @@
+
+    Loader {
+        width: parent.width
+        active: root.contextTitle !== ""
+        visible: active
+        sourceComponent: Label {
+            objectName: "panelContextTitle"
+            text: root.contextTitle
+            textStyle: "strong"
+            wrapMode: Text.Wrap
+            leftPadding: Theme.line.TEXT_INSET
+            rightPadding: leftPadding
+        }
+    }
@@ -23,0 +42,2 @@
+
+// R658: inherits its single Surface from ScrollPage.
```

<!-- Controls/Pill.qml -->
### Controls/Pill.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Pill.qml
+++ Controls/Pill.qml
@@ -9 +9 @@
-//    (checkable unless said otherwise), the paint of themeTokens.countPill (R485: minText keeps it as wide as "99");
+//    (checkable unless said otherwise), the paint of _casa_tokens.countPill (R485: minText keeps it as wide as "99");
@@ -24 +24 @@
-    property alias focusPolicy: button.focusPolicy
+    focusPolicy: Qt.TabFocus
@@ -37,2 +37,2 @@
-    readonly property var paint: { const revision = Theme.revision; return counting ? themeTokens.countPill(level, text) : null }
-    readonly property real minWidth: { const revision = Theme.revision; return counting && minText ? themeTokens.countPill(level, minText).width : 0 }
+    readonly property var paint: { const revision = Theme.revision; return counting ? _casa_tokens.countPill(level, text) : null }
+    readonly property real minWidth: { const revision = Theme.revision; return counting && minText ? _casa_tokens.countPill(level, minText).width : 0 }
@@ -76 +76 @@
-        focusPolicy: Qt.TabFocus
+        focusPolicy: root.focusPolicy
```

<!-- Controls/Popup.qml -->
### Controls/Popup.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Popup.qml
+++ Controls/Popup.qml
@@ -50 +50 @@
-    opacity: revealer.shown
+    opacity: visible ? revealer.shown : 1
@@ -106 +106,3 @@
-    function slideContent() { if (contentItem && contentItem.transform.indexOf(slide) < 0) contentItem.transform = [slide].concat(contentItem.transform) }
+    function slideContent() {
+        if (background && background.adoptSoon) background.adoptSoon()
+    }
@@ -109,2 +111,4 @@
-    background: Rectangle { visible: root.framed; color: root.ground; radius: Theme.radius.CARD
-        border.width: Theme.line.HAIR; border.color: Theme.colors.line
+    background: Surface { id: popupSurface
+        Component.onCompleted: adoptSoon(); color: root.framed ? root.ground : "transparent"
+        rounded: root.framed
+        border.width: root.framed ? Theme.line.HAIR : 0; border.color: Theme.colors.line
@@ -112 +116,2 @@
-        RectangularShadow { anchors.fill: parent; z: -1; radius: parent.radius; blur: 16; spread: 0; offset: Qt.vector2d(0, 3); color: Theme.colors.popup_shadow }
+        property Item shadow: RectangularShadow { parent: popupSurface; anchors.fill: parent; z: -1
+            radius: popupSurface.radius; blur: 16; spread: 0; offset: Qt.vector2d(0, 3); color: Theme.colors.popup_shadow }
@@ -114 +119 @@
-        PointerShield { radius: Theme.radius.CARD }
+        PointerShield { radius: popupSurface.radius; visible: root.framed }
@@ -117,0 +123 @@
+            parent: popupSurface.frameLayer
@@ -119,0 +126 @@
+                z: 1000001
@@ -132 +139,17 @@
-    T.Overlay.modal: ModalVeil { }
+    T.Overlay.modal: ModalVeil { progress: revealer.shown }
+    // Daniel 27/11/2026 (Quotario: a revision note open, the export's error window came under it and the note covered
+    // its title, while the veil darkened only the table): what is not modal never stands over a modal window. When a
+    // modal window comes after it (its veil, ModalVeil, enters Qt's overlay) it closes; what opens over a window already
+    // there stays with it. Popup.qml, Menu.qml and ToolTip.qml keep the same rule.
+    readonly property Item overlayLayer: T.Overlay.overlay
+    property int veilsAtOpen: 0
+    function closeUnderVeil() { if (root.visible && !root.modal && root.veilCount() > root.veilsAtOpen) root.close() }
+    function veilCount() { return overlayLayer ? overlayLayer.children.filter(c => c.objectName === "modalVeil").length : 0 }
+    property Connections veilCounter: Connections { target: root; function onAboutToShow() { root.veilsAtOpen = root.veilCount() } }
+    property Connections modalWatch: Connections {
+        target: root.visible && !root.modal ? root.overlayLayer : null
+        // a turn later: never while Qt is still laying the window into its overlay
+        function onChildrenChanged() { if (root.veilLater) root.veilLater.ask() }
+    }
+    // the overlay's children change also when this one leaves: the turn later is its own (Later), and goes with it
+    property Later veilLater: Later { onTriggered: root.closeUnderVeil() }
```

<!-- Controls/ScrollBar.qml -->
### Controls/ScrollBar.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ScrollBar.qml
+++ Controls/ScrollBar.qml
@@ -11,0 +12,5 @@
+    readonly property bool edgeToEdge: {
+        for (let up = parent; up; up = up.parent)
+            if (up.edgeToEdge !== undefined) return up.edgeToEdge
+        return false
+    }
@@ -23,2 +28,2 @@
-    // between the content and that line, on the device's pixels (Daniel 17/11/2026: «la barra di scorrimento non è
-    // perfettamente centrata nel suo spazio»: 5 pixels of air on the content's side, 3 on the border's, at scale 2)
+    // between the content and that line, on the device's pixels (Daniel 17/11/2026: Â«la barra di scorrimento non Ã¨
+    // perfettamente centrata nel suo spazioÂ»: 5 pixels of air on the content's side, 3 on the border's, at scale 2)
@@ -27 +32 @@
-        : Math.round((width - (inMargin ? Theme.line.HAIR : 0) - _thumb) / 2 * _ratio) / _ratio
+        : Math.round((width - (inMargin || edgeToEdge ? Theme.line.HAIR : 0) - _thumb) / 2 * _ratio) / _ratio
@@ -40 +44,0 @@
-    // the list sits in a frame of its own (closed sides): the shadow at its ends instead of the dissolve (EdgeFades)
@@ -42,0 +47 @@
+    property bool panelRebound: false
@@ -48,3 +53,2 @@
-        if (fadesOf) _fades = fadeMaker.createObject(fadesOf, {flickable: fadesOf, spansSurface: !root.framed,
-                                                               shadowFrame: Qt.binding(() => root.shadowFrame),
-                                                               barRoom: parent === fadesOf ? Theme.size.SCROLLBAR : 0})
+        if (fadesOf) _fades = fadeMaker.createObject(fadesOf, {flickable: fadesOf, spansSurface: Qt.binding(() => !root.framed),
+                                                   shadowFrame: Qt.binding(() => root.shadowFrame), barRoom: parent === fadesOf ? Theme.size.SCROLLBAR : 0})
@@ -56,0 +61,2 @@
+    // A reparented bar can lose the implicit link. Leave native wheel handling on those views.
+    property Flickable detachedView: null
@@ -64 +70,4 @@
-            scrolling = scrollingMaker.createObject(flickable, {flickable: flickable})
+            scrolling = ControlMetrics.scrollingMaker.createObject(flickable, {flickable: flickable,
+                panelRebound: Qt.binding(() => root.panelRebound)})
+        else if (detachedView)
+            scrolling = ControlMetrics.watchTouchpad(detachedView)
@@ -67 +76 @@
-    Component { id: scrollingMaker; Scrolling { } }
+    onDetachedViewChanged: if (_made) _scroll()
@@ -79 +88,3 @@
-        enabled: root.scrolling !== null && root.orientation === Qt.Vertical
+        enabled: root.scrolling !== null && root.scrolling.enabled && root.orientation === Qt.Vertical
+        orientation: root.scrolling ? root.scrolling.orientation : Qt.Vertical
+        onActiveChanged: if (!active && root.scrolling && root.scrolling.implicitEnd) root.scrolling.finishStream()
```

<!-- Controls/ScrollPage.qml -->
### Controls/ScrollPage.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ScrollPage.qml
+++ Controls/ScrollPage.qml
@@ -11 +11 @@
-Item {
+Surface {
@@ -30 +30,5 @@
-    readonly property Item contentItem: view
+    contentItem: view
+    surfaceKind: "view"
+    shareMask: true
+    fill: "transparent"
+    borderWidth: 0
@@ -40,0 +45,4 @@
+    // Keep the content centred when the bar uses an internal lane, even while the bar is hidden.
+    property bool balanceLane: false
+    readonly property bool usesMargin: barInMargin && !edgeToEdge
+    readonly property real lane: usesMargin ? 0 : Theme.size.SCROLLBAR
@@ -55,0 +64 @@
+        objectName: "surfaceScroll"
@@ -57 +66 @@
-        width: Math.max(0, root.width - (root.barInMargin ? 0 : Theme.size.SCROLLBAR))
+        width: Math.max(0, root.width - root.lane)
@@ -64 +73 @@
-            inMargin: root.barInMargin; x: view.width; height: root.height }
+            inMargin: root.usesMargin; x: view.width; height: root.height }
@@ -67,2 +76,2 @@
-            x: root.leftMargin
-            width: Math.max(0, view.width - root.leftMargin - root.rightMargin)
+            x: root.leftMargin + (root.balanceLane ? root.lane : 0)
+            width: Math.max(0, view.width - x - root.rightMargin)
```

<!-- Controls/SplitCards.qml -->
### Controls/SplitCards.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/SplitHandle.qml
+++ Controls/SplitCards.qml
@@ -2 +1,0 @@
-import QtQuick.Templates as T
@@ -4 +3,9 @@
-Rectangle {
+// A page made of two or more cards, one above the other (or side by side with orientation Qt.Horizontal), and between
+// two of them a divider that the pointer and the keys move (Daniel 21/11/2026, Quotario's price list: two tables with a
+// fixed line between them, «avrebbe senso renderle due schede separate»). The cards are its children; each keeps at
+// least `least`; the shares are kept with the window's arrangement under `memoryKey` (M.DialogSizes, «split:» and the
+// key: one for each page that gives one). The divider is the gap between the panels of the workbench (Theme.layout.GAP),
+// drawn as SplitHandle, with the accent line of the workbench's handles while it is held. Up and Down (Left and Right)
+// on a divider with the focus move it by a step; a double click shares the room out evenly again.
+Item {
+    id: root
@@ -6,4 +13,116 @@
-    implicitWidth: Theme.space.M
-    implicitHeight: Theme.space.M
-    color: "transparent"
-    HoverHandler { cursorShape: parent.orientation === Qt.Vertical ? Qt.SplitHCursor : Qt.SplitVCursor }
+    property string memoryKey: ""
+    property real least: Theme.size.PANEL_MIN
+    readonly property real step: Theme.space.XL
+    default property alias cards: holder.data
+    // Qt propagates an ancestor's visibility one child at a time. Keep the last
+    // complete split until all cards have their own visibility back.
+    readonly property var shown: holder.cardsInUse
+    readonly property bool across: orientation === Qt.Horizontal
+    readonly property real span: Math.max(0, across ? width : height)
+    readonly property int dividerCount: Math.max(0, shown.length - 1)
+    readonly property real gap: dividerCount ? Math.min(Theme.layout.GAP, span / dividerCount) : Theme.layout.GAP
+    readonly property real room: Math.max(0, span - gap * dividerCount)
+    readonly property real minimum: shown.length ? Math.min(Math.max(0, least), room / shown.length) : 0
+    property var shares: []
+    readonly property string sizeKey: memoryKey ? "split:" + memoryKey : ""
+    function weights() {
+        const kept = DialogSizes.sizes[sizeKey]
+        const list = shares.length === shown.length ? shares : kept && kept.length === shown.length ? kept : []
+        return list.length ? list : shown.map(() => 1)
+    }
+    readonly property var layout: {
+        const w = weights(), sum = w.reduce((a, b) => a + b, 0) || 1
+        let remaining = room
+        let at = 0
+        // Leave enough room for the following cards. The last one takes the exact remainder.
+        return w.map((weight, index) => {
+            const after = w.length - index - 1
+            const size = after ? Math.max(minimum, Math.min(remaining - after * minimum, Math.round(room * weight / sum)))
+                               : Math.max(0, remaining)
+            const slot = {start: at, size}
+            remaining -= size
+            at += size + gap
+            return slot
+        })
+    }
+    function extents() { return layout.map(slot => slot.size) }
+    // a divider moved: the two cards it parts share their room, each never under `least`
+    function move(index, by) {
+        const sizes = extents(), pair = sizes[index] + sizes[index + 1]
+        const first = Math.max(minimum, Math.min(pair - minimum, sizes[index] + by))
+        const next = sizes.slice(); next[index] = first; next[index + 1] = pair - first
+        shares = next
+    }
+    function keep() {
+        if (!sizeKey || room <= 0) return
+        const next = Object.assign({}, DialogSizes.sizes); next[sizeKey] = extents(); DialogSizes.sizes = next
+    }
+    function even() { shares = shown.map(() => 1); keep() }
+    Item {
+        id: holder
+        anchors.fill: parent
+        property var cardsInUse: []
+        property bool watching: false
+        function updateCards() {
+            if (!visible || !watching) return
+            const list = []
+            for (const card of children) if (card.visible) list.push(card)
+            if (list.length !== cardsInUse.length || list.some((card, i) => card !== cardsInUse[i]))
+                cardsInUse = list
+        }
+        onVisibleChildrenChanged: updateCards()
+        onVisibleChanged: { watching = visible; updateCards() }
+        Component.onCompleted: { watching = visible; updateCards() }
+    }
+    Repeater {
+        model: root.shown.length
+        Item {
+            id: geometry
+            required property int index
+            readonly property Item card: root.shown[index] ?? null
+            readonly property var slot: root.layout[index]
+            Binding { target: geometry.card; property: "x"; value: root.across ? geometry.slot?.start ?? 0 : 0 }
+            Binding { target: geometry.card; property: "y"; value: root.across ? 0 : geometry.slot?.start ?? 0 }
+            Binding { target: geometry.card; property: "width"; value: root.across ? geometry.slot?.size ?? 0 : root.width }
+            Binding { target: geometry.card; property: "height"; value: root.across ? root.height : geometry.slot?.size ?? 0 }
+        }
+    }
+    Repeater {
+        model: root.dividerCount
+        SplitHandle {
+            id: divider
+            required property int index
+            objectName: "splitDivider" + index
+            orientation: root.across ? Qt.Vertical : Qt.Horizontal
+            readonly property real at: root.layout[index + 1] ? root.layout[index + 1].start - root.gap : 0
+            x: root.across ? at : 0
+            y: root.across ? 0 : at
+            width: root.across ? root.gap : root.width
+            height: root.across ? root.height : root.gap
+            activeFocusOnTab: true
+            Accessible.role: Accessible.Separator
+            Keys.onUpPressed: { root.move(index, -root.step); root.keep() }
+            Keys.onLeftPressed: { root.move(index, -root.step); root.keep() }
+            Keys.onDownPressed: { root.move(index, root.step); root.keep() }
+            Keys.onRightPressed: { root.move(index, root.step); root.keep() }
+            Rectangle { objectName: "splitDividerLine"; anchors.centerIn: parent; color: Theme.colors.accent
+                width: root.across ? Theme.line.HAIR : parent.width; height: root.across ? parent.height : Theme.line.HAIR
+                visible: drag.pressed || Theme.focusRing(divider) }
+            MouseArea {
+                id: drag
+                anchors.fill: parent
+                cursorShape: root.across ? Qt.SplitHCursor : Qt.SplitVCursor
+                property real start
+                property real first
+                onPressed: mouse => { const p = mapToItem(root, mouse.x, mouse.y); start = root.across ? p.x : p.y
+                    first = root.extents()[divider.index]; divider.forceActiveFocus(Qt.MouseFocusReason) }
+                onPositionChanged: mouse => {
+                    if (!pressed) return
+                    const p = mapToItem(root, mouse.x, mouse.y)
+                    root.move(divider.index, first + (root.across ? p.x : p.y) - start - root.extents()[divider.index])
+                }
+                onReleased: root.keep()
+                onDoubleClicked: root.even()
+            }
+        }
+    }
```

<!-- Controls/TextField.qml -->
### Controls/TextField.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/TextField.qml
+++ Controls/TextField.qml
@@ -31,0 +32,13 @@
+    // the field's «?» at its right end (Daniel 21/11/2026, the help of a search, as Meridiana's): the help of `helpKey`
+    // (Help.show, services['help'] or the host's helpBook) in its bubble beside the field
+    property string helpKey: ""
+    HelpMark { id: fieldHelp; objectName: "fieldHelp"; helpKey: root.helpKey; helpPlace: "field"; visible: root.helpKey !== ""
+        anchors.right: parent.right; anchors.rightMargin: Theme.space.XS; anchors.verticalCenter: parent.verticalCenter
+        onExampleSelected: example => {
+            if (root.readOnly) return
+            root.text = example
+            root.cursorPosition = root.length
+            root.forceActiveFocus(Qt.OtherFocusReason)
+            root.textEdited()
+        }
+    }
@@ -37 +50 @@
-    rightPadding: ControlMetrics.fieldInset
+    rightPadding: ControlMetrics.fieldInset + (fieldHelp.visible ? fieldHelp.width : 0)
@@ -49 +62,2 @@
-    Label { x: root.leftPadding; anchors.baseline: parent.baseline; width: root.availableWidth; verticalAlignment: Text.AlignTop
+    Label { x: root.leftPadding; anchors.baseline: parent.baseline
+        width: Math.max(0, root.width - root.leftPadding - root.rightPadding); verticalAlignment: Text.AlignTop
```

<!-- Shell/CloseDialog.qml -->
### Shell/CloseDialog.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/CloseDialog.qml
+++ Shell/CloseDialog.qml
@@ -14 +14,3 @@
-        function onChanged() { if (closingBackend.asking) dialog.open(); else if (dialog.opened) dialog.close() }
+        // the backend's signal is stateChanged (scaffold.Closing): with onChanged the question never came, and a window
+        // with changes did not close (21/11/2026, Quotario modifying a bill)
+        function onStateChanged() { if (closingBackend.asking) dialog.open(); else if (dialog.opened) dialog.close() }
```

<!-- Controls/PhaseFade.qml -->
### Controls/PhaseFade.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/PhaseFade.qml
+++ Controls/PhaseFade.qml
@@ -17 +17 @@
-    Binding { target: root.target; property: "enabled"; value: root.current }
+    Binding { target: root.target; property: "enabled"; value: root.current || !(root.leaving || root.retained || Theme.phaseMotion) }
@@ -21 +21,3 @@
-        if (Theme.reducedMotion || !animated || suppressed || (!current && !leaving)) target.opacity = current && !suppressed ? 1 : 0
+        // the change of phase animated only when chosen (Theme.phaseMotion, Daniel 21/11/2026): else the first frame
+        // of the new phase is the final one
+        if (!Theme.phaseMotion || !animated || suppressed || (!current && !leaving)) target.opacity = current && !suppressed ? 1 : 0
@@ -30 +32,11 @@
-    onCurrentChanged: update()
+    onCurrentChanged: {
+        // Hiding excludes pointer input but Qt can still send keys to an invisible focus item.
+        // Leave the enabled state of the entire subtree alone on an instant switch.
+        if (!current && target) {
+            const focused = target.Window.window?.activeFocusItem
+            for (let item = focused; item; item = item.parent) {
+                if (item === target) { focused.focus = false; break }
+            }
+        }
+        update()
+    }
@@ -34 +46 @@
-    Connections { target: Theme; function onReducedMotionChanged() { if (Theme.reducedMotion) root.update() } }
+    Connections { target: Theme; function onPhaseMotionChanged() { if (!Theme.phaseMotion) root.update() } }
```

<!-- Controls/EmptyState.qml -->
### Controls/EmptyState.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/EmptyState.qml
+++ Controls/EmptyState.qml
@@ -8,0 +9,5 @@
+    // Meridiana R731 (form B): the row of the job its action started (a row of work.slots, `({})` when none): the action
+    // says it is in progress (`busyText`) and cannot start it twice, and the job's row shows under it
+    property var job: ({})
+    property string busyText: ""
+    readonly property bool busy: !!job && job.id !== undefined
@@ -16 +21,3 @@
-        Button { text: root.actionText; visible: text !== ""; anchors.horizontalCenter: parent.horizontalCenter; onClicked: root.triggered() }
+        Button { objectName: "emptyStateAction"; text: root.busy && root.busyText ? root.busyText : root.actionText
+            visible: root.actionText !== ""; enabled: !root.busy; anchors.horizontalCenter: parent.horizontalCenter; onClicked: root.triggered() }
+        WorkRow { objectName: "emptyStateJob"; width: parent.width; row: root.busy ? root.job : ({}); visible: root.busy }
```

<!-- Controls/Surface.qml -->
### Controls/Surface.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/EdgeFades.qml
+++ Controls/Surface.qml
@@ -3,13 +3,3 @@
-// The soft ends of every area that scrolls (R624, Daniel 15/11/2026: «la sfumatura deve essere una trasparenza
-// gradiente del contenuto», «mantenerla ben centralizzata»): near an edge with more content beyond it, what scrolls
-// becomes transparent and what lies under the area shows through. One rule for any content: the rows on their card,
-// the white sheet of the report in the dark theme, a page of text. Until R624 a band of one colour (the ground
-// guessed above the area) was painted over the content: a darker strip over the Checks' rows on the card colour and a
-// dark band on the report's sheet, cut by the edge in between (edgefade.frag has the curve: smoothstep, no kink).
-// Placed by M.ScrollPage, M.List, M.Tree, M.Table, M.Dialog and every vertical M.ScrollBar; never by hand
-// (tests/quick/sistema/test_sfumature_r624.py).
-// History kept: R161 never over a card's border or bar (the dissolve is inside the viewport, the bar's lane `barRoom`
-// left whole), R177 nothing whole at the edge, R192 short, R590 as tall as what has gone past the edge, whole at the
-// edge from the first pixel.
-// The dissolve is a layer of the flickable with a small shader, on only while the content goes beyond the area. Qt's
-// software renderer (off screen, the tests) draws no shader: there the content stays whole, without dissolve.
+import Casa.Raster
+
+// R658: the only owner of content masking and R624's transparency compositor.
@@ -18,33 +8,18 @@
-    objectName: "edgeFades"
-    property Flickable flickable
-    // the bar's lane inside the flickable, at its right: left whole
-    property real barRoom: 0
-    // R633: the heads held at the edges of the area (HeldHeads.qml, M.ScrollPage of a panel): the content under them is
-    // not drawn, and it dissolves from their edge (topInset, bottomInset), no taller than they allow (topRoom,
-    // bottomRoom: the content gone under them, never over a head in its place)
-    property Item held: null
-    anchors.fill: flickable
-    readonly property real band: flickable !== null ? Math.max(0, Math.min(Theme.size.FADE, Math.floor(flickable.height / 5))) : 0
-    readonly property real above: flickable !== null ? flickable.contentY - flickable.originY : 0
-    readonly property real below: flickable !== null ? flickable.originY + flickable.contentHeight - flickable.contentY - flickable.height : 0
-    readonly property real topInset: held !== null ? held.topInset : 0
-    readonly property real bottomInset: held !== null ? held.bottomInset : 0
-    // the heights of the two dissolves: as tall as the content gone past the edge, up to the band
-    readonly property real topBand: Math.max(0, Math.min(band, above, held !== null ? held.topRoom : band))
-    readonly property real bottomBand: Math.max(0, Math.min(band, below, held !== null ? held.bottomRoom : band))
-    readonly property bool drawn: GraphicsInfo.api !== GraphicsInfo.Software && GraphicsInfo.api !== GraphicsInfo.Unknown
-    // the content goes beyond the area: the layer is on only then (one surface the size of the area)
-    readonly property bool active: drawn && flickable !== null && band > 0 && (above > 0 || below > 0)
-    Binding { target: root.flickable; property: "layer.effect"; value: dissolve; when: root.flickable !== null }
-    Binding { target: root.flickable; property: "layer.enabled"; value: root.active; when: root.flickable !== null }
-    Component {
-        id: dissolve
-        ShaderEffect {
-            objectName: "edgeDissolve"
-            readonly property size area: Qt.size(width, height)
-            readonly property real topBand: root.topBand
-            readonly property real bottomBand: root.bottomBand
-            readonly property real room: root.barRoom
-            readonly property real topInset: root.topInset
-            readonly property real bottomInset: root.bottomInset
-            fragmentShader: "edgefade.frag.qsb"
+    property string surfaceKind: "card"
+    property string surfaceId: ""
+    property color fill: Theme.colors.card
+    property alias color: root.fill
+    property color borderColor: Theme.colors.line
+    property real borderWidth: Theme.line.HAIR
+    property alias border: frame.border
+    readonly property color frameInk: frame.border.color
+    // A view whose frame met the card keeps its scrollbar inside the card.
+    readonly property bool innerLane: edgeToEdge || frameThickness > 0
+    readonly property real frameThickness: frame.border.width
+    property bool frameVisible: true
+    property bool maskContent: true
+    property bool keepMaskOnResize: false
+    readonly property bool edgeToEdge: {
+        for (let up = parent; up; up = up.parent) {
+            if (up.flushZone !== undefined) return up.flushZone
+            if (up.surfaceKind !== undefined) break
@@ -51,0 +27,119 @@
+        return false
+    }
+    readonly property bool needsMask: maskContent && !edgeToEdge && !sharesSurface
+    property bool rounded: true
+    readonly property real radius: !rounded || edgeToEdge ? 0 : surfaceKind === "card" ? Theme.radius.CARD
+                                  : surfaceKind === "view" ? Theme.radius.CONTROL : Theme.radius.CONTROL
+    default property alias surfaceData: contents.data
+    property Item contentItem: contents
+    // A card can prepare its body at the destination size inside this mask.
+    property Item contentHost: contents
+    property Item headerItem: null
+    property Item footerItem: null
+    property Item barItem: null
+    readonly property Item clippingItem: contents
+    property var fade: null
+    // The viewport owns Meridiana's unchanged dissolve shader. The outer mask
+    // must not dissolve it a second time; software keeps the content whole.
+    readonly property real topBand: 0
+    readonly property real bottomBand: 0
+    readonly property real topInset: 0
+    readonly property real bottomInset: 0
+    readonly property rect fadeRect: {
+        if (!fade || !fade.flickable) return Qt.rect(0, 0, 0, 0)
+        const f = fade.flickable, p = f.mapToItem(contents, 0, 0)
+        return Qt.rect(p.x, p.y, f.width, f.height)
+    }
+    readonly property bool software: GraphicsInfo.api === GraphicsInfo.Software
+    readonly property var ancestorSurface: {
+        // deckOwner: out of a popup's frame, the deck still belongs to its surface (adoptSiblings)
+        for (let up = parent; up; up = up.deckOwner || up.parent)
+            if (up.clippingItem !== undefined && up.surfaceKind !== undefined) return up
+        return null
+    }
+    // Only a sole page in a card shares its compositor. Sibling viewports must
+    // keep independent fade parameters, even when their background is clear.
+    property bool shareMask: false
+    readonly property bool sharesSurface: shareMask && fill.a === 0 && frame.border.width === 0
+        && ancestorSurface !== null && ancestorSurface.contentItem !== null
+        && ancestorSurface.contentItem.children.length === 1 && ancestorSurface.contentItem.children[0] === root
+    readonly property int rasterRevision: raster ? raster.revision : 0
+    readonly property bool rasterReady: !software || !needsMask || (raster !== null && raster.settled)
+    property Item nativeOwner: null
+    // Virtualized views can publish one explicit changed() signal instead of
+    // observing every transient cell property. Composition stays identical.
+    property QtObject revisionSource: null
+    function placeSlot(item, level) { if (item) { item.parent = item === contentItem ? contentHost : contents; item.z = level } }
+    // A popup's own items (a menu's list, a dialog's body, its grips) are drawn in this surface's mask. The deck that
+    // holds them stands beside the popup's frame, at z 0, never inside the frame nor at its z (-1): there Qt Quick
+    // Controls delivers no press and no wheel (21/11/2026: no entry of a menu answered a click, no list in a dialog
+    // scrolled, since 16/11 and 61113f9; tests/casa/test_menu_clicks.py)
+    readonly property Item frameLayer: deck
+    function adoptSiblings(owner) {
+        if (!owner) return
+        nativeOwner = owner
+        if (deck.parent !== owner) {
+            const moves = []
+            for (let i = 0; i < root.transform.length; i++) moves.push(root.transform[i])
+            deck.parent = owner
+            deck.transform = moves
+        }
+        const siblings = Array.from(owner.children)
+        for (const item of siblings) if (item !== root && item !== deck) item.parent = contents
+    }
+    // A popup's frame (Popup, Menu, Dialog) adopts its popup's items a turn later, when the popup has made them
+    // (adoptSoon), and again whenever they change. A later adoption must not reach a surface already destroyed when its
+    // popup goes at once (Quotario 21/11/2026: TypeError in the logs): the turn later is the surface's own (Later), and
+    // goes with it
+    function adoptSoon() { adoptLater.ask() }
+    Later { id: adoptLater; onTriggered: root.adoptSiblings(root.nativeOwner || root.parent) }
+    Connections { target: root.nativeOwner
+        function onChildrenChanged() { adoptLater.ask() }
+    }
+    onContentItemChanged: if (contentItem !== contents) placeSlot(contentItem, 0)
+    onContentHostChanged: if (contentItem !== contents) placeSlot(contentItem, 0)
+    onHeaderItemChanged: placeSlot(headerItem, 2)
+    onFooterItemChanged: placeSlot(footerItem, 2)
+    onBarItemChanged: placeSlot(barItem, 3)
+    Rectangle { anchors.fill: parent; color: root.fill; radius: root.radius }
+    Item {
+        id: deck
+        objectName: "surfaceDeck"
+        readonly property Item deckOwner: root
+        readonly property bool adopted: parent !== root
+        x: adopted ? root.x : 0; y: adopted ? root.y : 0
+        width: root.width; height: root.height; visible: root.visible
+        // what the raster compositor reads from its parent (surface.py), the surface's own
+        readonly property real radius: root.radius
+        readonly property var fade: root.fade
+        readonly property rect fadeRect: root.fadeRect
+        readonly property real topBand: root.topBand
+        readonly property real bottomBand: root.bottomBand
+        readonly property real topInset: root.topInset
+        readonly property real bottomInset: root.bottomInset
+        readonly property QtObject revisionSource: root.revisionSource
+        Item {
+            id: contents
+            clip: !root.needsMask
+            anchors.fill: parent
+            opacity: root.software && root.needsMask ? 0 : 1
+            // Flush content meets the corners throughout a drag. Inset cards can defer their texture until release.
+            layer.enabled: !root.software && root.needsMask && (root.keepMaskOnResize || !ControlMetrics.resizing)
+            layer.effect: ShaderEffect {
+                readonly property size area: Qt.size(width, height)
+                readonly property real radius: root.radius
+                readonly property rect fadeRect: root.fadeRect
+                readonly property real topBand: root.topBand
+                readonly property real bottomBand: root.bottomBand
+                readonly property real topInset: root.topInset
+                readonly property real bottomInset: root.bottomInset
+                readonly property real room: root.fade ? root.fade.barRoom : 0
+                fragmentShader: "surface.frag.qsb"
+            }
+        }
+        // Keep ownership of the source while hidden; the raster itself only captures when visible.
+        RasterSurface { id: raster; anchors.fill: parent
+            source: root.software && root.needsMask ? contents : null; visible: source !== null }
+        // The frame is a sibling above the entire content, including opaque slots.
+        Rectangle { id: frame; anchors.fill: parent; color: "transparent"; radius: root.radius; visible: root.frameVisible
+            border.color: root.borderColor; border.width: root.edgeToEdge ? 0 : root.borderWidth; z: 1000000 }
```

<!-- Controls/Table.qml -->
### Controls/Table.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Table.qml
+++ Controls/Table.qml
@@ -3 +2,0 @@
-import QtQuick.Shapes
@@ -11 +10,2 @@
-//   its `weight` of the room left; when the minimums do not fit, the table scrolls sideways and only the columns in
+//   its `weight` of the room left (1 when not given; 0: only its least width, a short number as the notes' N., Daniel
+//   27/11/2026); when the minimums do not fit, the table scrolls sideways and only the columns in
@@ -21,2 +21 @@
-// The bar keeps its lane (R520, `room`), the rows dissolve under heading and total (EdgeFades), the ends rebound
-// (M.ScrollBar's Rebound).
+// The bar keeps its lane (R520, `room`), the rows dissolve under heading and total (EdgeFades).
@@ -28 +27 @@
-Item {
+Surface {
@@ -61,0 +61 @@
+    property string emptyIcon: ""
@@ -118 +118,2 @@
-        onClosed: { textEditing.deactivateMenu(valueMenu); rowCommands.end() }
+        onClosed: { textEditing.deactivateMenu(valueMenu); rowCommands.end(); endLater.ask() }
+        property Later endLater: Later { onTriggered: rowCommands.finishEnd() }
@@ -134 +135 @@
-        const weights = columns.map(col => col.weight || 1)
+        const weights = columns.map(col => col.weight ?? 1)
@@ -147,2 +148,3 @@
-    function columnWidth(index) { return widths[index] || 0 }
-    function columnLeft(index) { return lefts[index] || 0 }
+    // A delegate can still evaluate its geometry while a dialog unloads the table.
+    function columnWidth(index) { return widths?.[index] ?? 0 }
+    function columnLeft(index) { return lefts?.[index] ?? 0 }
@@ -242,2 +244,4 @@
-    Rectangle { anchors.fill: parent; color: root.ground; visible: root.variant === "view" || root.framed
-        radius: root.framed ? Theme.radius.CONTROL : 0 }
+    surfaceKind: "view"
+    fill: variant === "view" || framed ? ground : "transparent"
+    borderWidth: framed ? Theme.line.HAIR : 0
+    rounded: framed
@@ -303 +307 @@
-            color: root.isSelected(source) ? Theme.colors.select_bg : hover.hovered ? Theme.colors.hover : "transparent"
+            color: ControlMetrics.rowFill(root.isSelected(source), hover.hovered, true)
@@ -318 +322 @@
-                        height: parent.height; verticalAlignment: Text.AlignVCenter
+                        height: parent ? parent.height : 0; verticalAlignment: Text.AlignVCenter     // no parent yet while it is made
@@ -339,3 +343,9 @@
-        T.ScrollBar.horizontal: ScrollBar { fades: false }
-    }
-    EdgeFades { flickable: rows; barRoom: tableBar.room }
+        T.ScrollBar.horizontal: ScrollBar { id: wideBar; objectName: "tableHorizontalBar"; fades: false; z: 3 }
+        // the horizontal bar's lane takes the ground of the band beside it (the totals', the heading's), as in the
+        // DataTable (ControlMetrics, «The edges»); the last row scrolls up out of it
+        bottomMargin: wideBar.visible ? wideBar.height : 0
+        Rectangle { objectName: "tableHorizontalLane"; parent: rows; z: 2; x: 0; width: rows.width
+            height: wideBar.visible ? wideBar.height : 0; y: rows.height - height; visible: wideBar.visible
+            color: Theme.colors.field }
+    }
+    EdgeFades { flickable: rows; spansSurface: false; barRoom: tableBar.room; ground: root.fill }
@@ -351 +361 @@
-                height: parent.height; verticalAlignment: Text.AlignVCenter
+                height: parent ? parent.height : 0; verticalAlignment: Text.AlignVCenter     // no parent yet while it is made
@@ -356,15 +366 @@
-        actionText: root.emptyActionText; onTriggered: root.emptyTriggered() }
-    // framed: the four square corners outside the round ones, in the ground outside, then the outline over everything
-    Shape { id: corners; objectName: "tableCorners"; anchors.fill: parent; z: 20; visible: root.framed
-        preferredRendererType: Shape.CurveRenderer
-        readonly property real r: Theme.radius.CONTROL
-        ShapePath { strokeWidth: -1; fillColor: root.outside; fillRule: ShapePath.OddEvenFill
-            PathSvg { readonly property real w: root.width
-                readonly property real h: root.height
-                readonly property real r: corners.r
-                path: `M0,0 H${w} V${h} H0 Z M${r},0 H${w - r} A${r},${r} 0 0 1 ${w},${r} V${h - r} A${r},${r} 0 0 1 ${w - r},${h}`
-                      + ` H${r} A${r},${r} 0 0 1 0,${h - r} V${r} A${r},${r} 0 0 1 ${r},0 Z` }
-        }
-    }
-    Rectangle { objectName: "tableFrame"; anchors.fill: parent; z: 21; visible: root.framed; color: "transparent"
-        radius: Theme.radius.CONTROL; border.width: Theme.line.HAIR; border.color: Theme.colors.line }
+        actionText: root.emptyActionText; iconName: root.emptyIcon; onTriggered: root.emptyTriggered() }
```

<!-- Controls/ToolTip.qml -->
### Controls/ToolTip.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ToolTip.qml
+++ Controls/ToolTip.qml
@@ -45 +45,3 @@
-    readonly property bool reachable: !parent || parent.enabled
+    // A control off by itself in a place that is on (a command off in the bar) stays reachable: its tooltip is where
+    // the reason is read (the showcase, 20/11/2026: it closed at once). Off because its place is off (R659), it is not
+    readonly property bool reachable: !parent || parent.enabled || !parent.parent || parent.parent.enabled
@@ -60,0 +63,16 @@
+    // Daniel 27/11/2026 (Quotario: a revision note open, the export's error window came under it and the note covered
+    // its title, while the veil darkened only the table): what is not modal never stands over a modal window. When a
+    // modal window comes after it (its veil, ModalVeil, enters Qt's overlay) it closes; what opens over a window already
+    // there stays with it. Popup.qml, Menu.qml and ToolTip.qml keep the same rule.
+    readonly property Item overlayLayer: T.Overlay.overlay
+    property int veilsAtOpen: 0
+    function closeUnderVeil() { if (root.visible && !root.modal && root.veilCount() > root.veilsAtOpen) root.close() }
+    function veilCount() { return overlayLayer ? overlayLayer.children.filter(c => c.objectName === "modalVeil").length : 0 }
+    property Connections veilCounter: Connections { target: root; function onAboutToShow() { root.veilsAtOpen = root.veilCount() } }
+    property Connections modalWatch: Connections {
+        target: root.visible && !root.modal ? root.overlayLayer : null
+        // a turn later: never while Qt is still laying the window into its overlay
+        function onChildrenChanged() { if (root.veilLater) root.veilLater.ask() }
+    }
+    // the overlay's children change also when this one leaves: the turn later is its own (Later), and goes with it
+    property Later veilLater: Later { onTriggered: root.closeUnderVeil() }
```

<!-- Controls/Tree.qml -->
### Controls/Tree.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Tree.qml
+++ Controls/Tree.qml
@@ -2 +1,0 @@
-import QtQuick.Shapes
@@ -6 +5 @@
-Item {
+Surface {
@@ -10 +9,24 @@
-    property real rowHeight: Math.ceil(Theme.measureText("Ag", "body").height) + 4
+    // Daniel 20/11/2026 (variant E of the sketches, F at hand): denser than Meridiana's tree.
+    // `rowShape`: "inset" is the rows' shape of the kit's lists (ControlMetrics.rowInset, rowRadius, rowFill: a menu
+    // entry's, lit under the pointer); "band" is Meridiana's band from side to side, the selection only.
+    property string rowShape: "inset"
+    // the text in the bar's condensed Plex
+    property bool condensed: true
+    // Allow long labels to use the row width at their own indentation.
+    property bool wrapLabels: false
+    property bool treeLines: true
+    readonly property color treePaper: Theme.colors.card
+    // how far each level goes in (Meridiana: 20)
+    property real indentStep: Theme.space.L
+    // the air above and below the text of a row: the density chosen in the appearance settings (design.Rows)
+    property real rowAir: Theme.rowAir
+    // a single root (a total over everything) shown as a first row at the level of its children, without an arrow,
+    // its children always shown
+    property bool rootAsRow: false
+    // a node's `amountRole` shown in a column at the right, in tabular figures, instead of inside its text
+    property bool amountsRight: false
+    property string amountRole: "amount"
+    // A changed total need not replace the flattened model and all its delegates.
+    property var amountsById: null
+    readonly property bool inset: rowShape === "inset"
+    property real rowHeight: Math.ceil(Theme.measureText("Ag", "body", condensed).height) + rowAir
@@ -13 +35,3 @@
-    property int currentIndex: -1
+    property var selectedId: undefined
+    property var cursorId: undefined
+    readonly property int currentIndex: flattened.findIndex(row => row.node.id === cursorId)
@@ -15 +39,3 @@
-    readonly property var flattened: flatten(model, 0)
+    readonly property bool leadRow: rootAsRow && model.length === 1 && !!model[0].children && model[0].children.length > 0
+    readonly property var flattened: leadRow ? [{node: model[0], depth: 0, lead: true}].concat(flatten(model[0].children, 0))
+                                             : flatten(model, 0)
@@ -19,0 +46,13 @@
+    // The host owns the node names and decides which table rows a node accepts.
+    property var canRename: null
+    property var canDrop: null
+    property var editingId: undefined
+    signal renameRequested(var node, string text)
+    signal rowsDropped(var keys, var node)
+    function beginRename(id) {
+        const row = flattened.find(entry => entry.node.id === id)
+        if (!row || !canRename || !canRename(row.node)) return false
+        cursorId = id
+        editingId = id
+        return true
+    }
@@ -30 +69 @@
-    function flatten(nodes, depth) {
+    function flatten(nodes, depth, stems = []) {
@@ -32,3 +71,10 @@
-        for (let node of nodes) {
-            rows.push({node: node, depth: depth})
-            if (node.children && expandedIds.indexOf(node.id) >= 0) rows = rows.concat(flatten(node.children, depth+1))
+        for (let i = 0; i < nodes.length; ++i) {
+            const node = nodes[i], last = i === nodes.length - 1
+            const open = node.children && node.children.length && expandedIds.indexOf(node.id) >= 0
+            // Carry through only the ancestor stems that still have a sibling below this subtree.
+            const axes = treeLines ? stems.slice() : []
+            if (treeLines && depth) axes.push(depth - 1)
+            if (treeLines && open) axes.push(depth)
+            rows.push({node: node, depth: depth, last: last, axes: axes})
+            if (open) rows = rows.concat(flatten(node.children, depth + 1,
+                    treeLines && depth && !last ? stems.concat(depth - 1) : stems))
@@ -41 +87,3 @@
-        if (!node.children || !node.children.length) return
+        if (flattened[index].lead || !node.children || !node.children.length) return
+        finishMotion()
+        const before = count
@@ -46 +94,49 @@
-        if (currentIndex >= count) currentIndex = count - 1
+        if (currentIndex < 0) cursorId = node.id
+        unfoldBranch(index, count - before)
+    }
+    // Daniel 10/12/2026, proposal 4 of 09/12/2026: the children of a branch opened grow from nought under it, the rows
+    // below coming down with them; closing, the rows below come up over the gap. Theme.motion.FAST with EASE. The
+    // rows are the new ones at once; a press or a key end the motion (finishMotion). Immediate with less motion and
+    // for more rows than the view shows. `rowMotion: false` leaves it out.
+    property bool rowMotion: true
+    property real unfold: 1
+    property int arriveFirst: -1
+    property int arriveLast: -1
+    property int liftFrom: -1
+    property real liftHeight: 0
+    function unfoldBranch(index, change) {
+        const shown = Math.max(1, Math.ceil(view.height / rowHeight))
+        if (!rowMotion || Theme.reducedMotion || !root.visible || !change || Math.abs(change) > shown) return
+        if (change > 0) { arriveFirst = index + 1; arriveLast = index + change }
+        else { liftFrom = index + 1; liftHeight = -change * rowHeight }
+        unfolding.restart()
+    }
+    function finishMotion() {
+        if (arriveFirst < 0 && liftFrom < 0) return
+        unfolding.stop()
+        unfold = 1; arriveFirst = -1; arriveLast = -1; liftFrom = -1; liftHeight = 0
+        // the rows in their places now, not at the next frame: the press that ended the motion is released on them
+        view.forceLayout()
+    }
+    NumberAnimation { id: unfolding; target: root; property: "unfold"; from: 0; to: 1
+        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE; onFinished: root.finishMotion() }
+    // A click on the arrow, or a double click on the row, opens or closes a turn later: opening rebuilds the rows, and
+    // the area that took the click would be destroyed while it is still handling it (the process fell on Linux,
+    // 27/11/2026). The turn later is the tree's own (Later), which stays; the branch is remembered by its node, not by
+    // its row.
+    property var toggleAsked: undefined
+    property Later toggleLater: Later {
+        onTriggered: {
+            const at = root.flattened.findIndex(row => row.node.id === root.toggleAsked)
+            root.toggleAsked = undefined
+            root.toggle(at)
+        }
+    }
+    function toggleSoon(index) {
+        if (index < 0 || index >= count) return
+        toggleAsked = flattened[index].node.id
+        toggleLater.ask()
+    }
+    function pointAtRow(index) {
+        finishMotion()
+        if (index >= 0 && index < count) cursorId = flattened[index].node.id
@@ -48,0 +145 @@
+        finishMotion()
@@ -50,3 +147,5 @@
-            currentIndex = index
-            if (multiSelect) pick(flattened[index].node.id, false, false)
-            activated(flattened[index].node)
+            const node = flattened[index].node
+            cursorId = node.id
+            if (multiSelect) pick(node.id, false, false)
+            else selectedId = node.id
+            activated(node)
@@ -68 +167 @@
-            for (let i=currentIndex-1; i>=0; i--) if (flattened[i].depth < depth) { select(i); break }
+            for (let i=currentIndex-1; i>=0; i--) if (flattened[i].depth < depth) { pointAtRow(i); break }
@@ -72 +171,3 @@
-        if (event.key === Qt.Key_Home) { select(0); event.accepted = true }
+        finishMotion()
+        if (event.key === Qt.Key_F2) event.accepted = beginRename(cursorId)
+        else if (event.key === Qt.Key_Home) { select(0); event.accepted = true }
@@ -75,4 +176,8 @@
-    Keys.onReturnPressed: if (currentIndex >= 0) activated(flattened[currentIndex].node)
-    Rectangle { anchors.fill: parent; visible: root.framed; color: Theme.colors.card; radius: Theme.radius.CONTROL; border.width: 1; border.color: Theme.colors.card_line }
-    ListView { id: view; anchors.fill: parent; anchors.margins: root.framed ? 1 : 0
-        anchors.rightMargin: (root.framed ? 1 : 0) + Theme.size.SCROLLBAR; clip: true; model: root.flattened; currentIndex: root.currentIndex
+    Keys.onReturnPressed: select(currentIndex)
+    surfaceKind: "control"
+    fill: framed ? Theme.colors.card : "transparent"
+    borderWidth: framed ? Theme.line.HAIR : 0
+    rounded: framed
+    ListView { id: view; objectName: "surfaceScroll"; anchors.fill: parent; anchors.margins: root.frameThickness
+        onMovementStarted: root.finishMotion()
+        anchors.rightMargin: root.innerLane ? root.frameThickness + Theme.size.SCROLLBAR : 0; clip: true; model: root.count; currentIndex: root.currentIndex
@@ -80,3 +185,24 @@
-        delegate: MenuItem { required property var modelData; required property int index
-            width: ListView.view.width; height: root.rowHeight; leftPadding: modelData.depth * 20; rightPadding: Theme.space.XXS; topPadding: 0; bottomPadding: 0
-            highlighted: root.multiSelect ? root.selectedIds.indexOf(modelData.node.id) >= 0 : root.currentIndex === index
+        delegate: MenuItem { id: treeRow; required property int index
+            // Keep the visual slots on reorder. A retiring slot can briefly outlive its row.
+            readonly property var modelData: root.flattened[index] ?? ({node: {text: ""}, depth: 0})
+            readonly property bool opens: !modelData.lead && !!modelData.node.children && modelData.node.children.length > 0
+            readonly property var amount: !root.amountsRight ? undefined
+                : root.amountsById?.[modelData.node.id] ?? modelData.node[root.amountRole]
+            // the edges' rule (ControlMetrics): the ground on the body's lines, the figures rowPad before its end
+            width: ListView.view.width
+            readonly property real restHeight: root.wrapLabels && titleLabel.lineCount > 1
+                    ? Math.max(root.rowHeight, Math.ceil(titleLabel.contentHeight) + root.rowAir)
+                    : root.rowHeight
+            readonly property bool arriving: index >= root.arriveFirst && index <= root.arriveLast
+            height: arriving ? restHeight * root.unfold : restHeight
+            clip: arriving
+            // a property of the row, so that the software compositor sees it change and draws the step (Surface)
+            readonly property real lift: root.liftFrom >= 0 && index >= root.liftFrom ? root.liftHeight * (1 - root.unfold) : 0
+            transform: Translate { y: treeRow.lift }
+            leftPadding: modelData.depth * root.indentStep + (root.inset ? ControlMetrics.rowGround(root.frameThickness > 0) : 0)
+            rightPadding: root.inset ? ControlMetrics.rowGround(root.frameThickness > 0) + ControlMetrics.rowPad : Theme.space.XXS
+            // a row that grows keeps its content where it rests, uncovered from the top (the foot's padding below
+            // nought, so the content keeps the whole row's height inside the clip)
+            topPadding: 0; bottomPadding: arriving ? height - restHeight : 0
+            highlighted: root.multiSelect ? root.selectedIds.indexOf(modelData.node.id) >= 0
+                                         : root.selectedId === modelData.node.id
@@ -84,0 +211,2 @@
+            Accessible.selected: highlighted
+            Accessible.focused: root.activeFocus && root.currentIndex === index
@@ -86 +214,5 @@
-                color: parent.highlighted ? Theme.colors.select_bg : "transparent"
+                x: root.inset ? ControlMetrics.rowGround(root.frameThickness > 0) : 0; width: parent.width - 2 * x
+                radius: root.inset ? ControlMetrics.rowRadius : 0
+                color: ControlMetrics.rowFill(parent.highlighted || targetArea.containsDrag, root.inset && parent.hovered, root.enabled)
+                border.width: Theme.focusRing(root) && root.currentIndex === index && !parent.highlighted ? Theme.line.FOCUS : 0
+                border.color: Theme.colors.focus
@@ -93,3 +225,18 @@
-            contentItem: Row { spacing: Theme.space.XXS
-                Item { width: 20; height: parent.height
-                    opacity: !!modelData.node.children && modelData.node.children.length > 0 ? 1 : 0; anchors.verticalCenter: parent.verticalCenter
+            Repeater {
+                model: treeRow.modelData.axes || []
+                delegate: TreeBranch {
+                    required property int modelData
+                    twig: modelData === treeRow.modelData.depth - 1
+                    last: treeRow.modelData.last
+                    x: treeRow.contentItem.x + (modelData - treeRow.modelData.depth) * root.indentStep
+                       + arrowBox.width / 2 - ControlMetrics.branchLine / 2
+                    y: modelData === treeRow.modelData.depth
+                       ? arrowBox.y + treeRow.contentItem.y + (arrowBox.height - ControlMetrics.chevronBox) / 2
+                         + ControlMetrics.chevronTip + Theme.space.S : 0
+                    height: Math.max(0, treeRow.restHeight - y)
+                    ink: Theme.mix(root.treePaper, titleLabel.color, 0.3)
+                }
+            }
+            contentItem: Row { id: line; spacing: Theme.space.XXS
+                Item { id: arrowBox; width: ControlMetrics.chevronBox; height: Math.min(parent.height, root.rowHeight)
+                    opacity: line.parent.opens ? 1 : 0; anchors.top: parent.top
@@ -97,5 +244,57 @@
-                    TapHandler { onTapped: root.toggle(index) } }
-                Label { text: modelData.node.text; enabled: root.enabled; anchors.verticalCenter: parent.verticalCenter
-                    width: Math.max(0, view.width - modelData.depth * 20 - 20 - Theme.space.XXS * 2); elide: Text.ElideRight }
-            }
-            onPressed: root.currentIndex = index
+                    MouseArea {
+                        anchors.fill: parent; enabled: line.parent.opens
+                        onClicked: {
+                            root.forceActiveFocus(Qt.MouseFocusReason)
+                            root.pointAtRow(index)
+                            root.toggleSoon(index)
+                        }
+                    }
+                    // the hand where a click opens or closes (Daniel 27/11/2026, as the tables' arrow); the row's
+                    // MouseArea below lies over it and gives the window its shape, so it follows this one
+                    HoverHandler { id: opener; enabled: line.parent.opens; cursorShape: Qt.PointingHandCursor } }
+                Label { id: titleLabel; text: modelData.node.text; enabled: root.enabled
+                    anchors.verticalCenter: parent.verticalCenter
+                    condensed: root.condensed
+                    width: Math.max(0, line.width - 20 - Theme.space.XXS - (figures.visible ? figures.implicitWidth + Theme.space.M : 0))
+                    wrapMode: root.wrapLabels ? Text.Wrap : Text.NoWrap
+                    elide: root.wrapLabels ? Text.ElideNone : Text.ElideRight }
+                Label { id: figures; visible: line.parent.amount !== undefined && line.parent.amount !== ""
+                    text: visible ? line.parent.amount : ""; enabled: root.enabled; anchors.verticalCenter: parent.verticalCenter
+                    condensed: root.condensed; font.features: {"tnum": 1}
+                    width: visible ? implicitWidth : 0; horizontalAlignment: Text.AlignRight }
+            }
+            DropArea {
+                id: targetArea
+                anchors.fill: parent
+                keys: ["casa-table-rows"]
+                enabled: !!root.canDrop
+                onEntered: drag => { drag.accepted = !!drag.source && root.canDrop(drag.source.dragKeys, modelData.node) }
+                onDropped: drop => {
+                    drop.accepted = !!drop.source && root.canDrop(drop.source.dragKeys, modelData.node)
+                    if (drop.accepted) root.rowsDropped(drop.source.dragKeys.slice(), modelData.node)
+                }
+            }
+            Loader {
+                active: root.editingId !== undefined && root.editingId === modelData.node.id
+                x: line.x + titleLabel.x; y: 0; width: titleLabel.width; height: parent.height
+                z: 2
+                sourceComponent: TextField {
+                    objectName: "treeNameEditor"
+                    Component.onCompleted: {
+                        text = modelData.node.text
+                        forceActiveFocus()
+                        selectAll()
+                    }
+                    function finish(save) {
+                        if (root.editingId !== modelData.node.id) return
+                        const node = modelData.node, value = text.trim()
+                        root.editingId = undefined
+                        root.forceActiveFocus()
+                        if (save && value && value !== node.text) root.renameRequested(node, value)
+                    }
+                    onAccepted: finish(true)
+                    Keys.onEscapePressed: finish(false)
+                    onActiveFocusChanged: if (!activeFocus && root.editingId === modelData.node.id) root.editingId = undefined
+                }
+            }
+            onPressed: root.pointAtRow(index)
@@ -104 +303 @@
-            onDoubleClicked: root.toggle(index)
+            onDoubleClicked: root.toggleSoon(index)
@@ -105,0 +305 @@
+                cursorShape: opener.hovered ? Qt.PointingHandCursor : Qt.ArrowCursor
@@ -109 +309 @@
-                        root.forceActiveFocus(Qt.MouseFocusReason); root.currentIndex = index
+                        root.forceActiveFocus(Qt.MouseFocusReason); root.pointAtRow(index)
@@ -114,4 +314,6 @@
-        T.ScrollBar.vertical: ScrollBar { fades: false; parent: root; flickable: view; x: root.width-width-(root.framed ? 1 : 0)
-            y: root.framed ? 1 : 0; height: root.height-2*y }
-    }
-    EdgeFades { flickable: view }
+        // without a frame the bar scrolls in the card's margin beside the rows (the edges' rule, ControlMetrics)
+        T.ScrollBar.vertical: ScrollBar { fades: false; parent: root; flickable: view; inMargin: !root.innerLane
+            x: root.innerLane ? root.width-width-root.frameThickness : root.width
+            y: root.frameThickness; height: root.height-2*y }
+    }
+    EdgeFades { flickable: view; spansSurface: !root.framed }
```

<!-- Controls/WorkRow.qml -->
### Controls/WorkRow.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/WorkRow.qml
+++ Controls/WorkRow.qml
@@ -5,14 +4,0 @@
-// R598 (study 48, chapter 4): the one row of a heavy job, the same in the status bar (Shell/WorkBar.qml), in its list
-// and in a page or a dialog that shows its own job (`M.WorkRow { row: work.slots.ifc_read }`). The row comes worded
-// from gui/backend/work.py: what the job is (title), the phase in hand (phase, "" when none), the bar (running
-// without an end when the job has no total), the percentage, the time left once it is known, Cancel. Without a row
-// (the job not there) it is hidden.
-//
-// R607 (Daniel 14/11/2026, «durante il caricamento gli elementi sono sballati»; among the sketches «il filo grigio (A)
-// ma con le parole sopra e la barra sotto (tipo in C)»): the words above, the thread (M.ProgressBar) under them, as wide
-// as the row. At the left what the job is doing: the title, then the phase, which takes the room left and is cut with
-// the dots (whole in its tooltip); at the right, small, the percentage and the time left, each as wide as its widest
-// words («100 %», work.texts.leftWidest) so that nothing moves while they change; the texts on one baseline. `inline`
-// is the status bar's form, one line high (sketch C, first column): title, phase in a column of its own
-// (ControlMetrics.workPhase), the thread taking the room left, percentage and time, Cancel. Inside a window whose own
-// «Cancel» stops the job (M.Dialog's body, stopsJobs) the row draws no Cancel: one command stops a job.
@@ -20,36 +6,7 @@
-    id: line
-    property var row: ({})
-    // `named` gives the status bar's first row the names the tests and the guides look for
-    property bool named: false
-    // the status bar's form: one line, the thread between the words
-    property bool inline: false
-    readonly property var job: row || ({})
-    // the jobs' bridge (`work`, backend/work.py) is in every window; the gallery has none and words Cancel itself
-    readonly property bool jobs: typeof work !== "undefined" && work !== null
-    property string cancelText: jobs ? work.texts.cancel : ""
-    // the widest time left, in the words of the bridge (the gallery and the tests give their own)
-    property string leftWidest: jobs ? work.texts.leftWidest || "" : ""
-    // false inside a window that stops the job with its own «Cancel» (found by itself, see Component.onCompleted)
-    property bool ownCancel: true
-    Component.onCompleted: {
-        for (let up = parent; up; up = up.parent) {
-            if (up.stopsJobs === undefined) continue
-            const body = up
-            ownCancel = Qt.binding(() => !body.stopsJobs)
-            return
-        }
-    }
-    // the job that has shown a phase: in the status bar its column stays for the rest of the job
-    property var phasedJob: undefined
-    onJobChanged: if (job.phase) phasedJob = job.id
-    readonly property bool phased: !!job.phase || (job.id !== undefined && phasedJob === job.id)
-    // the widest the percentage can be: its number at a hundred, in the row's own words
-    readonly property string widestPercent: (job.percent || "").replace(/\d+/, "100")
-    readonly property string barName: named ? "statusProgressBar" : "workBar"
-    // a column as wide as its widest words (TextMetrics: a measure that follows the font once it is in place; a
-    // FontMetrics call was read once, before, and gave a pixel more until the text changed): the font's measure and the text's own differ by a fraction at some scales,
-    // so the measure is rounded up with a hair to spare; only words wider still (more than 99 minutes) widen it
-    function column(own, widest) {
-        const room = Math.ceil(widest) + Theme.line.HAIR
-        return own > room ? Math.ceil(own) : room
-    }
+    property alias row: words.row
+    property alias named: words.named
+    property alias inline: words.inline
+    property alias job: words.job
+    property alias ownCancel: words.ownCancel
+    property alias cancelText: words.cancelText
+    property alias leftWidest: words.leftWidest
@@ -58,41 +15,4 @@
-    RowLayout {
-        objectName: "workWords"
-        Layout.fillWidth: true
-        spacing: Theme.space.S
-        CopyLabel { objectName: line.named ? "statusProgressText" : "workText"; text: line.job.title || ""
-            textStyle: "secondary"; Layout.alignment: Qt.AlignBaseline }
-        CopyLabel { id: phase; objectName: line.named ? "statusProgressPhase" : "workPhase"; text: line.job.phase || ""
-            visible: line.inline ? line.phased : true; textStyle: "caption"; elide: Text.ElideRight
-            Layout.fillWidth: true; Layout.minimumWidth: 0
-            Layout.preferredWidth: line.inline ? ControlMetrics.workPhase : implicitWidth
-            Layout.maximumWidth: line.inline ? ControlMetrics.workPhase : Number.POSITIVE_INFINITY
-            Layout.alignment: Qt.AlignBaseline
-            HoverHandler { id: phaseHover }
-            ToolTip { visible: phaseHover.hovered && phase.truncated; text: phase.text } }
-        ProgressBar { objectName: line.inline ? line.barName : ""; visible: line.inline
-            Layout.fillWidth: true; Layout.minimumWidth: Theme.size.PROGRESS; Layout.preferredWidth: Theme.size.PROGRESS
-            Layout.alignment: Qt.AlignVCenter
-            indeterminate: !line.job.determinate; value: line.job.fraction || 0 }
-        CopyLabel { id: percent; objectName: line.named ? "statusProgressPercent" : "workPercent"; visible: !!line.job.determinate
-            text: line.job.percent || ""; textStyle: "caption"; horizontalAlignment: Text.AlignRight
-            readonly property real column: line.column(implicitWidth, widest.advanceWidth)
-            Layout.preferredWidth: column; Layout.minimumWidth: column; Layout.maximumWidth: column
-            Layout.alignment: Qt.AlignBaseline
-            TextMetrics { id: widest; font: percent.font; text: line.widestPercent } }
-        CopyLabel { id: leftText; objectName: line.named ? "statusProgressLeft" : "workLeft"
-            // kept for a job with a total (the only one that gets a time left): the estimate that comes moves nothing;
-            // at the left of its column, next to the percentage
-            visible: text !== "" || !!line.job.determinate
-            text: line.job.left ? "· " + line.job.left : ""; textStyle: "caption"; horizontalAlignment: Text.AlignLeft
-            readonly property real column: line.column(implicitWidth, line.leftWidest ? leftMetrics.advanceWidth : 0)
-            Layout.preferredWidth: column; Layout.minimumWidth: column; Layout.maximumWidth: column
-            Layout.alignment: Qt.AlignBaseline
-            TextMetrics { id: leftMetrics; font: leftText.font; text: "· " + line.leftWidest } }
-        Button { objectName: line.named ? "statusProgressCancel" : "workCancel"; flat: true
-            text: line.cancelText
-            visible: line.ownCancel && !!line.job.cancellable && text !== ""; padding: Theme.space.S; Layout.alignment: Qt.AlignVCenter
-            onClicked: if (line.jobs) work.cancel(line.job.id) }
-    }
-    // the thread under the words, as wide as the row
-    ProgressBar { objectName: line.inline ? "" : line.barName; visible: !line.inline; Layout.fillWidth: true
-        indeterminate: !line.job.determinate; value: line.job.fraction || 0 }
+    baselineOffset: words.y + words.baselineOffset
+    WorkWords { id: words; objectName: "workWords"; Layout.fillWidth: true }
+    ProgressBar { objectName: words.inline ? "" : words.barName; visible: !words.inline; Layout.fillWidth: true
+        indeterminate: !words.job.determinate; value: words.job.fraction || 0 }
```

<!-- Dialogs/DialogLayer.qml -->
### Dialogs/DialogLayer.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Dialogs/DialogLayer.qml
+++ Dialogs/DialogLayer.qml
@@ -2,4 +1,0 @@
-import QtQuick.Layouts
-import Casa.Controls as M
-import Casa.Catalog
-import QtQuick.Dialogs
@@ -7 +3,2 @@
-
+// The generic DialogWindow block of Meridiana's DialogLayer; photovoltaic
+// catalogues, logos and export pickers are supplied by their owning apps.
@@ -10,31 +7,2 @@
-    anchors.fill: parent
-    z: Theme.stack.DIALOG          // R616: over the views (design.Stack); its windows stand in Qt's overlay (R628)
-    property var dialogsBackend: filesDialogsBackend
-    M.Dialog {
-        objectName: "fileCatalogDialog"
-        implicitWidth: M.ControlMetrics.dialogWidth.page; implicitHeight: M.ControlMetrics.dialogSize.fileCatalog.height
-        bodyScrolls: false
-        title: fileCatalogBackend.texts.title || ""
-        visible: filePart.catalogVisible
-        rejectText: filesDialogsBackend.labels.cancel
-        onClosed: filePart.closeCatalog()
-        Loader {
-            active: filePart.catalogVisible
-            sourceComponent: CatalogPage {
-                backend: fileCatalogBackend
-                // R23 F6: «Choose» hidden here, in QML (the backend looked it up by name and hid it)
-                Component.onCompleted: {
-                    const pending = [this]
-                    while (pending.length) {
-                        const item = pending.pop()
-                        if (item.objectName === "catalogChoose") { item.visible = false; return }
-                        const kids = item.children || []
-                        for (let i = kids.length - 1; i >= 0; i--) pending.push(kids[i])
-                    }
-                }
-            }
-        }
-    }
-    Connections { target: fileCatalogBackend; function onImportRequested(kind) { productFile.nameFilters = kind === 'modules' ? ['PVsyst (*.pan *.PAN)'] : ['PVsyst (*.ond *.OND)']; productFile.open() } }
-    FileDialog { id: productFile; onAccepted: fileCatalogBackend.readProduct(selectedFile.toString()) }
-    // R586: the file's windows are the common window (DialogWindow, M.Dialog), centred and modal
+    required property var controller
+    property var dialogsBackend: controller.scaffold.tasks
@@ -45,2 +13,5 @@
-        visible: filePart.dialogVisible
-        onClosed: if (filePart.dialogVisible) { dialogsBackend.cancel(); filePart.dismissDialog() }
+        Connections { target: root.dialogsBackend; function onChanged() {
+            if (root.dialogsBackend.source.toString() !== "" && controller.dialogController.current) dialog.open()
+            else if (dialog.opened) dialog.close()
+        } }
+        onClosed: if (controller.dialogController.current) dialogsBackend.cancel()
@@ -48,53 +19,2 @@
-    Connections {
-        target: filePart
-        function onLogoRequested() { logoFile.open() }
-        function onExportRequested() { exportReport.open() }
-    }
-    Connections {
-        target: filesActions
-        function onExportIfcRequested() { exportIfc.open() }
-        function onExportDxfRequested() { exportDxf.open() }
-    }
-    FileDialog {
-        id: exportIfc; title: filesActions.labels.exporting; fileMode: FileDialog.SaveFile
-        // R513: the plan as a DXF beside the two IFC
-        // r22-ifc: the plant added to the architect's own IFC, fourth
-        nameFilters: [filesActions.labels.ifcAll, filesActions.labels.ifcPlant, filesActions.labels.dxfPlan, filesActions.labels.ifcOriginal]; defaultSuffix: "ifc"
-        onAccepted: selectedNameFilter.index === 2
-            ? dxfOptions.show(selectedFile.toString(), filesActions.dxfFrames(), filesActions.dxfParts, filesActions.labels)
-            : filesActions.exportIfc(selectedFile.toString(), ["all", "plant", "", "original"][selectedNameFilter.index])
-    }
-    FileDialog {
-        id: exportDxf; title: filesActions.labels.dxfTitle; fileMode: FileDialog.SaveFile
-        nameFilters: [filesActions.labels.dxfPlan]; defaultSuffix: "dxf"
-        onAccepted: dxfOptions.show(selectedFile.toString(), filesActions.dxfFrames(), filesActions.dxfParts, filesActions.labels)
-    }
-    DxfOptions {
-        id: dxfOptions
-        onChosen: (url, frame, parts) => filesActions.exportDxf(url, frame, parts)
-    }
-    Rectangle {
-        visible: filesActions.status !== "" && dialogsBackend.kind !== "report_bug"
-        anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 40
-        width: Math.min(parent.width - 40, exportRow.implicitWidth + 24); height: exportRow.implicitHeight + 16
-        color: Theme.colors.panel; border.color: Theme.colors.line; radius: Theme.radius.CARD
-        RowLayout {
-            id: exportRow; anchors.fill: parent; anchors.margins: Theme.space.M
-            M.ReadableText { Layout.fillWidth: true; text: filesActions.status; wrapMode: Text.Wrap }
-            M.Button { visible: filesActions.busy; text: filesActions.labels.cancel; onClicked: filesActions.cancelExport() }
-        }
-    }
-    FileDialog {
-        id: logoFile; title: filesSettingsBackend.text.logo
-        nameFilters: [filesSettingsBackend.text.logoFilter]
-        onAccepted: filePart.putReportLogo(selectedFile.toString())
-    }
-    FileDialog {
-        id: exportReport
-        title: reportBackend.labels.export
-        fileMode: FileDialog.SaveFile
-        // R460: the PDF, or the same report editable as ODT (LibreOffice) or DOCX (Word)
-        nameFilters: [reportBackend.labels.pdfFilter, reportBackend.labels.odtFilter, reportBackend.labels.docxFilter]
-        defaultSuffix: ["pdf", "odt", "docx"][Math.max(0, selectedNameFilter.index)]
-        onAccepted: reportBackend.exportReport(selectedFile.toString(), selectedNameFilter.index)
-    }
+    // the assistant's request (Meridiana's mcpReview), when the host has a link (gui/casa/mcp_link.py)
+    McpReview { review: root.controller.assistantReview }
```

<!-- Dialogs/DialogWindow.qml -->
### Dialogs/DialogWindow.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Dialogs/DialogWindow.qml
+++ Dialogs/DialogWindow.qml
@@ -25,3 +25 @@
-    acceptText: !backend || kind === "new" || ["registry", "update", "about", "report_bug"].includes(kind) ? ""
-        : ["template", "canopy"].includes(kind) ? backend.labels.place : kind === "ifc" ? backend.labels.addModel
-        : kind === "pvsyst" ? backend.labels.importProject : backend.labels.accept
+    acceptText: !backend || kind === "about" ? "" : backend.labels.accept
@@ -35 +33 @@
-    rejectText: !backend || kind === "new" ? "" : kind === "update" ? backend.labels.later : kind === "about" ? backend.labels.close : backend.labels.cancel
+    rejectText: !backend ? "" : kind === "about" ? backend.labels.close : backend.labels.cancel
@@ -40,16 +38,5 @@
-    actions: !backend ? []
-        : kind === "update" ? (given.releaseUrl ? [{text: given.hasInstaller ? backend.labels.download : backend.labels.release, enabled: !backend.busy}]
-                                                : [{text: backend.labels.search, enabled: !backend.busy}])
-        : kind === "ifc" ? [{text: given.rvtInfo ? backend.labels.chooseIfc : backend.labels.chooseFile, enabled: !backend.busy, visible: !given.ifcRead}]
-        : kind === "pvsyst" ? [{text: backend.labels.chooseFile, enabled: !backend.busy}].concat(
-                                  (given.variants || []).length ? [{text: backend.labels.read, enabled: !backend.busy}] : [])
-        : []
-    onActionTriggered: index => {
-        if (kind === "update") {
-            if (!given.releaseUrl) backend.checkUpdate()
-            else if (given.hasInstaller) backend.downloadUpdate()
-            else { Qt.openUrlExternally(given.releaseUrl); backend.cancel() }
-        } else if (kind === "pvsyst" && index === 1) backend.readVariants()
-        else page.pickFile()
-    }
-    DialogsPage { id: page; backend: root.backend }
+    actions: []
+    Loader { objectName: "dialogContent"; width: parent.width; height: root.bodyScrolls ? implicitHeight : parent.height
+        property url hostSource: root.backend ? root.backend.source : ""
+        onHostSourceChanged: if (hostSource.toString() !== "") setSource(hostSource, root.kind === "shortcuts" || root.given.usesBackend ? {backend: root.backend} : {})
+        onLoaded: if (item && "backend" in item) item.backend=root.backend }
```

<!-- File/FilePage.qml -->
### File/FilePage.qml

```diff
--- src/meridiana/gui/qml/Meridiana/File/FilePage.qml
+++ File/FilePage.qml
@@ -3 +2,0 @@
-import QtQuick.Dialogs
@@ -6,0 +6 @@
+import Casa.Dialogs as D
@@ -23 +23 @@
-    readonly property var settingsKeys: ["appearance", "navigation", "keyboard", "assistant", "report", "maps", "performance", "privacy"]
+    readonly property var settingsKeys: ["appearance", "keyboard"].concat(settingsBackend ? settingsBackend.sections.map(s=>s.id) : [])
@@ -69 +69 @@
-        else Qt.callLater(root.compileDialogs)
+        else compileLater.ask()
@@ -83,0 +84 @@
+        // `start`, a path: the folder to begin in; for a save the file proposed, in the folder to begin in
@@ -85,7 +86,3 @@
-            nativePicker.active = true
-            nativePicker.item.operation = kind
-            nativePicker.item.title = title
-            nativePicker.item.nameFilters = filters
-            nativePicker.item.fileMode = kind === "save" ? FileDialog.SaveFile : FileDialog.OpenFile
-            nativePicker.item.selectedFile = "file:///" + start.replace(/\\/g, "/")
-            nativePicker.item.open()
+            const place = picker.fileUrl(start)
+            picker.ask({purpose: kind, kind: kind, title: title, filters: filters,
+                        folder: kind === "save" ? "" : place, name: kind === "save" ? place : ""})
@@ -103,3 +100,4 @@
-            Qt.callLater(root.compileDialogs)        // a turn of its own, not with the pages started above
-        }
-    }
+            compileLater.ask()        // a turn of its own, not with the pages started above
+        }
+    }
+    M.Later { id: compileLater; onTriggered: root.compileDialogs() }
@@ -119,2 +117,2 @@
-                model: [["back", "rule1", "new", "open", "save", "registry", "rule2", "export", "rule3", "catalogues", "preferences", "help", "stretch", "quit"],
-                        ["back", "settingsBack", "appearance", "navigation", "keyboard", "assistant", "report", "maps", "performance", "privacy"]]
+                model: [["back", "rule1", "new", "open", "save", "rule2", "export", "rule3", "preferences", "help", "stretch", "quit"],
+                        ["back", "settingsBack"].concat(root.settingsKeys)]
@@ -130,0 +129 @@
+                            id: navEntry
@@ -150,6 +149,6 @@
-                            contentItem: Item {
-                                visible: !parent.separator && !parent.spacer
-                                implicitHeight: Theme.icon.LIST
-                                M.Icon { id: navIcon; name: parent.parent.iconName; width: Theme.icon.LIST; height: width; anchors.verticalCenter: parent.verticalCenter }
-                                M.CopyLabel { anchors.left: navIcon.right; anchors.leftMargin: Theme.space.M + Theme.space.XXS; anchors.verticalCenter: parent.verticalCenter; text: parent.parent.text }
-                                M.CopyLabel { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; text: parent.parent.keyHint; textStyle: "secondary" }
+                            textCut: contentItem.truncated
+                            tip: textCut ? [text, keyHint].filter(Boolean).join("  ") : ""
+                            contentItem: M.ListRowContent {
+                                visible: !navEntry.separator && !navEntry.spacer
+                                title: navEntry.text; detail: navEntry.keyHint; iconName: navEntry.iconName
+                                trailingDetail: true
@@ -190 +189 @@
-        readonly property real meridioRoom: M.ControlMetrics.figure + 2 * Theme.space.L
+        readonly property real meridioRoom: 0
@@ -250,0 +250 @@
+                            hostSource: root.settingsBackend.sourceFor(section)
@@ -289,9 +289,4 @@
-    Loader {
-        id: nativePicker; active: false
-        sourceComponent: Component {
-            FileDialog {
-                property string operation: "open"
-                onAccepted: root.backend.fileChosen(operation, selectedFile.toString())
-                onRejected: root.backend.cancelFileDialog()
-            }
-        }
+    D.SystemFileDialog {
+        id: picker
+        onAccepted: (kind, chosen) => root.backend.fileChosen(kind, chosen.toString())
+        onRejected: root.backend.cancelFileDialog()
```

<!-- File/FileSection.qml -->
### File/FileSection.qml

```diff
--- src/meridiana/gui/qml/Meridiana/File/FileSection.qml
+++ File/FileSection.qml
@@ -76 +76,7 @@
-            M.CopyLabel { text: root.backend.words.noRecent; visible: root.backend.recent.length === 0; textStyle: "description" }
+            // no recent file: the empty state, the reason and the way to fill it (docs/22, row 9)
+            M.EmptyState {
+                objectName: "fileRecentEmpty"; width: parent.width
+                visible: root.backend.recent.length === 0; iconName: "file-text"
+                title: root.backend.words.noRecent; description: root.backend.words.noRecentWhy
+                actionText: root.backend.canOpen ? root.backend.words.open : ""; onTriggered: root.backend.request("open")
+            }
@@ -85,4 +91,3 @@
-                    contentItem: Row {
-                        spacing: Theme.space.L
-                        M.CopyLabel { text: modelData.name; textStyle: "body" }
-                        M.CopyLabel { copyText: modelData.path; text: modelData.folder; textStyle: "secondary" }
+                    enabled: root.backend.canOpen
+                    contentItem: M.ListRowContent {
+                        title: modelData.name; detail: modelData.folder; detailCopyText: modelData.path
```

<!-- File/FileTile.qml -->
### File/FileTile.qml

```diff
--- src/meridiana/gui/qml/Meridiana/File/FileTile.qml
+++ File/FileTile.qml
@@ -53,0 +54 @@
+        enabled: root.tile.enabled !== false
```

<!-- Properties/PropertyEditor.qml -->
### Properties/PropertyEditor.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Properties/PropertyEditor.qml
+++ Properties/PropertyEditor.qml
@@ -26 +26,2 @@
-    GridLayout {
+    // the kit's one row of a label and its field (M.FormRow): the label on the line of the field's words
+    M.FormRow {
@@ -29,18 +30,6 @@
-        columns: root.inlineField ? 2 : 1
-        columnSpacing: Theme.space.S
-        rowSpacing: Theme.space.S
-        Item {
-            visible: root.hasLabel
-            implicitHeight: label.implicitHeight
-            Layout.preferredWidth: root.inlineField ? root.labelWidth : -1
-            Layout.maximumWidth: root.inlineField ? root.width - root.fieldMinimum - Theme.space.S : root.width
-            Layout.fillWidth: !root.inlineField
-            M.Label {
-                id: label
-                text: root.spec.label
-                width: Math.min(parent.width, root.labelHint.width || parent.width)
-                wrapMode: Text.Wrap
-                // Centre the painted letters, including descenders, rather than the font's line box.
-                y: parent.height / 2 - M.ControlMetrics.textMiddleOffset(label)
-            }
-        }
+        label: root.hasLabel ? root.spec.label : ""
+        labelWidth: root.labelWidth
+        wrapWidth: root.labelHint.width || 0
+        fieldMinimum: root.fieldMinimum
+        stacked: root.hasLabel && !root.inlineField
+        stackGap: Theme.space.S
@@ -48 +37 @@
-            Layout.fillWidth: true
+            width: parent.width
@@ -55 +44 @@
-                root.spec.kind === "product" ? productComponent : root.spec.kind === "choice" ? choiceComponent : root.spec.kind === "check" ? checkComponent :
+                root.spec.kind === "choice" ? choiceComponent : root.spec.kind === "check" ? checkComponent :
@@ -90 +79 @@
-            textActions.numericPolicy: root.spec.kind === "number" ? ({unit: root.spec.unit || "", kind: root.spec.unit === "m" ? "length" : root.spec.unit === "\u00b0" ? "angle" : "", minimum: root.spec.minimum, maximum: root.spec.maximum, decimals: root.spec.decimals, locale: Qt.locale()}) : null
+            textActions.numericPolicy: root.spec.kind === "number" ? ({unit: root.spec.unit || "", kind: "", minimum: root.spec.minimum, maximum: root.spec.maximum, decimals: root.spec.decimals, locale: Qt.locale()}) : null
@@ -120 +109,7 @@
-            rightPadding: root.spec.kind === "number" ? 22 : Theme.space.M
+            // a number at the right with its unit after it, before the steps, as M.NumberField (docs/27); a text at the left
+            readonly property bool number: root.spec.kind === "number"
+            horizontalAlignment: number ? TextInput.AlignRight : TextInput.AlignLeft
+            rightPadding: number ? 22 + (unitLabel.text !== "" ? unitLabel.implicitWidth + 3 : 0) : Theme.space.M
+            M.Label { id: unitLabel; objectName: "propertyUnit"; visible: input.number && text !== ""
+                text: input.number ? root.spec.unit || "" : ""; enabled: input.enabled
+                x: input.width - input.rightPadding + 3; anchors.baseline: parent.baseline }
@@ -165,16 +159,0 @@
-        }
-    }
-    Component {
-        id: productComponent
-        M.ProductField {
-            source: typeof productsBackend !== "undefined" ? productsBackend : null
-            kind: "modules"; accessibleName: root.spec.label
-            text: root.spec.display
-            asProject: ({name: source ? source.rows.modules : "", checked: root.spec.follows && !root.spec.mixed})
-            entries: source ? source.modules.map(e => Object.assign({}, e, {
-                checked: !root.spec.follows && !root.spec.mixed && e.key === root.spec.value
-            })) : []
-            onPicked: key => root.backend.commitProduct(key, {})
-            onTaken: record => root.backend.commitProduct("", record)
-            onCatalogueAsked: source.askCatalogue(kind, root.backend.moduleTargets)
-            onNewAsked: addingModel => source.askNew(kind, root.backend.moduleTargets, addingModel)
```

<!-- Settings/AppearancePreview.qml -->
### Settings/AppearancePreview.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Settings/AppearancePreview.qml
+++ Settings/AppearancePreview.qml
@@ -39,17 +39,8 @@
-                Rectangle {
-                    width: parent.width; height: 76; radius: Theme.radius.CONTROL
-                    color: Theme.colors.card; border.color: Theme.colors.line
-                    Column {
-                        x: 3; y: 2; width: parent.width - 6
-                        Repeater {
-                            model: [root.backend.text.building, root.backend.text.south, root.backend.text.east]
-                            delegate: Rectangle {
-                                required property string modelData
-                                required property int index
-                                width: parent.width; height: label.implicitHeight
-                                objectName: index === 1 ? "settingsPreviewSelection" : ""
-                                color: index === 1 ? Theme.colors.select_bg : "transparent"
-                                M.Label { id: label; x: 1; text: modelData }
-                            }
-                        }
-                    }
+                // the kit's own list, with its rows' shape and the density chosen (the showcase, 20/11/2026: a list
+                // drawn here in full bands showed a shape the window no longer has)
+                M.List {
+                    objectName: "settingsPreviewList"
+                    width: parent.width; height: 3 * rowHeight + 2 * Theme.line.HAIR
+                    view.interactive: false
+                    model: [root.backend.text.building, root.backend.text.south, root.backend.text.east]
+                    currentIndex: 1
```

<!-- Settings/SettingsPage.qml -->
### Settings/SettingsPage.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Settings/SettingsPage.qml
+++ Settings/SettingsPage.qml
@@ -16,0 +17 @@
+    readonly property var iconKeys: ["iconStroke", "iconInk", "iconDuo"]
@@ -20,0 +22 @@
+    property url hostSource: ""
@@ -39,0 +42 @@
+                Loader { width: parent.width; source: root.hostSource }
@@ -46 +49 @@
-                    model: root.fields.filter(f => !["report", "maps"].includes(root.section) && (root.section !== "assistant" || ["assistant", "assistant_docked", "assistant_animated", "assistant_prepare_on_start"].includes(f.key)) && (root.section !== "appearance" || ["theme", "accent", "backgrounds", "text_size", "font", "toolbar", "toolbar_place"].includes(f.key)))
+                    model: root.fields.filter(f => root.section !== "appearance" || ["theme", "accent", "backgrounds", "text_size", "font", "density", "toolbar", "toolbar_place"].includes(f.key))
@@ -68,6 +71 @@
-                Loader {
-                    width: parent.width
-                    active: root.backend && root.section === "privacy"
-                    visible: active
-                    sourceComponent: privacy
-                }
+
@@ -80,12 +78,2 @@
-                Loader {
-                    width: parent.width
-                    active: root.backend && (root.section === "report" || root.section === "maps")
-                    visible: active
-                    sourceComponent: root.section === "maps" ? maps : records
-                }
-                Loader {
-                    width: parent.width
-                    active: root.backend && root.section === "assistant"
-                    visible: active
-                    sourceComponent: assistant
-                }
+
+
@@ -142,0 +131,20 @@
+                    // the icons' group (docs/30-icone.md): six icons drawn as the window draws them, so a choice shows
+                    // at once, and the icons' fields
+                    M.Section {
+                        objectName: root.shown ? "settingsIcons" : ""
+                        width: parent.width
+                        title: root.backend ? root.backend.text.icons : ""
+                        Row {
+                            objectName: root.shown ? "settingsIconsPreview" : ""
+                            spacing: Theme.space.L
+                            Repeater {
+                                model: ["folder-open", "save", "search", "settings", "trash", "printer"]
+                                M.Icon { required property string modelData; name: modelData; width: Theme.icon.BAR; height: width }
+                            }
+                        }
+                        Repeater {
+                            model: root.fields.filter(f => root.iconKeys.includes(f.key))
+                            delegate: SettingField { required property var modelData; width: parent.width; backend: root.backend; field: modelData
+                                                     section: root.section; values: root.values; labelWidth: root.labelWidth }
+                        }
+                    }
@@ -153 +161,2 @@
-                            model: root.fields.filter(f => !["theme", "accent", "backgrounds", "text_size", "font", "toolbar", "toolbar_place"].includes(f.key))
+                            model: root.fields.filter(f => !["theme", "accent", "backgrounds", "text_size", "font", "density", "toolbar", "toolbar_place"].includes(f.key)
+                                                      && !root.iconKeys.includes(f.key))
@@ -183,8 +192 @@
-    Component {
-        id: privacy
-                Column {
-                    spacing: Theme.space.S
-                    M.ReadableText { width: parent.width; text: root.backend ? root.backend.text.privacyChannel : ""; wrapMode: Text.WordWrap }
-                    M.ReadableText { width: parent.width; text: root.backend ? root.backend.text.privacyRecovery : ""; wrapMode: Text.WordWrap }
-                }
-    }
+
@@ -195,144 +197,3 @@
-    Component {
-        id: maps
-        SettingsMaps { backend: root.backend; fields: root.fields; values: root.values }
-    }
-    Component {
-        id: records
-        Column {
-            spacing: Theme.space.L
-            SettingsRecords { width: parent.width; backend: root.backend; maps: root.section === "maps" }
-            Repeater {
-                model: root.section === "report" ? root.fields : []
-                SettingField { required property var modelData; width: parent.width; backend: root.backend; field: modelData
-                               section: root.section; values: root.values; labelWidth: root.labelWidth }
-            }
-            M.Section {
-                width: parent.width
-                title: root.backend.text.builtin
-                visible: root.section === "maps"
-                Repeater {
-                    model: root.backend.builtinSources
-                    delegate: Column {
-                        required property var modelData
-                        width: parent.width
-                        M.ReadableText { width: parent.width; text: modelData.name; textStyle: "strong"; wrapMode: Text.WordWrap }
-                        M.ReadableText { width: parent.width; text: modelData.licence + " · " + modelData.attribution; textStyle: "description"; wrapMode: Text.WordWrap }
-                    }
-                }
-            }
-        }
-    }
-    Component {
-        id: assistant
-        Column {
-            spacing: Theme.space.S
-            // the local models looked for when the section is shown, not when its page is made ahead (R630)
-            function look() { if (root.shown && !root.backend.services.localBusy && !root.backend.services.localStatus) root.backend.services.searchLocal() }
-            Component.onCompleted: look()
-            Connections { target: root; function onShownChanged() { look() } }
-            Repeater {
-                model: root.fields.filter(f => ["assistant_provider"].includes(f.key))
-                SettingField { required property var modelData; width: parent.width; backend: root.backend; field: modelData
-                               section: root.section; values: root.values; labelWidth: root.labelWidth }
-            }
-            M.Section {
-                width: parent.width
-                title: root.backend.text.localModels
-                M.ReadableText { width: parent.width; text: root.backend.services.localStatus; wrapMode: Text.WordWrap }
-                Column {
-                    width: parent.width; spacing: Theme.space.XS
-                    visible: !!root.backend.services.localGuide.title
-                    M.ReadableText { width: parent.width; text: root.backend.services.localGuide.machine || ""; wrapMode: Text.WordWrap }
-                    M.ReadableText { width: parent.width; text: root.backend.services.localGuide.title || ""; wrapMode: Text.WordWrap; textFormat: Text.RichText }
-                    M.ReadableText { width: parent.width; text: root.backend.services.localGuide.licence || ""; wrapMode: Text.WordWrap }
-                    M.Button { text: root.backend.services.localGuide.card || ""; onClicked: Qt.openUrlExternally(root.backend.services.localGuide.url) }
-                    Repeater {
-                        model: root.backend.services.localGuide.steps || []
-                        Column {
-                            required property var modelData; required property int index
-                            width: parent.width; spacing: Theme.space.XS
-                            M.ReadableText { width: parent.width; text: (index + 1) + ". " + modelData.text; wrapMode: Text.WordWrap }
-                            RowLayout {
-                                width: parent.width; visible: !!modelData.command
-                                M.TextField { Layout.fillWidth: true; text: modelData.command; readOnly: true }
-                                M.Button { iconName: "clipboard-copy"; flat: true; onClicked: root.backend.services.copyCommand(modelData.command) }
-                            }
-                        }
-                    }
-                }
-                Flow {
-                    width: parent.width; spacing: Theme.space.S
-                    M.Button { objectName: "settingsSearchLocal"; text: root.backend.text.searchLocal; enabled: !root.backend.services.localBusy; onClicked: root.backend.services.searchLocal() }
-                    M.Button { text: root.backend.text.testLocal; enabled: !root.backend.services.testBusy; onClicked: root.backend.services.testLocal() }
-                    M.Button { text: root.backend.text.stop; visible: root.backend.services.testBusy; onClicked: root.backend.services.cancelTest() }
-                }
-                M.ReadableText { width: parent.width; text: root.backend.services.testStatus; wrapMode: Text.WordWrap }
-                Repeater {
-                    model: root.backend.services.localModels
-                    delegate: Column {
-                        required property var modelData
-                        required property int index
-                        width: parent.width
-                        M.ReadableText { width: parent.width; text: modelData.runtime + ": " + modelData.name; wrapMode: Text.WordWrap }
-                        M.ReadableText { width: parent.width; text: modelData.note; wrapMode: Text.WordWrap; visible: text.length > 0 }
-                        M.Button { text: root.backend.text.useLocal; enabled: modelData.usable; onClicked: root.backend.services.useLocal(index) }
-                    }
-                }
-            }
-            Repeater {
-                model: root.fields.filter(f => ["assistant_local_url", "assistant_local_runtime", "assistant_local_model"].includes(f.key))
-                SettingField { required property var modelData; width: parent.width; backend: root.backend; field: modelData
-                               section: root.section; values: root.values; labelWidth: root.labelWidth }
-            }
-            M.CopyLabel { text: root.backend.text.cloud; textStyle: "label" }
-            M.ReadableText { width: parent.width; text: root.backend.text.keyNote; wrapMode: Text.WordWrap }
-            M.ReadableText { width: parent.width; text: root.backend.text.cloudNote; wrapMode: Text.WordWrap }
-            M.Button { text: root.backend.text.consent; onClicked: root.backend.setValue("assistant_consent", ({})) }
-            Repeater {
-                model: root.backend.cloudProfiles
-                delegate: Column {
-                    required property var modelData
-                    property bool expanded: false
-                    width: parent.width
-                    spacing: Theme.space.S
-                    M.Button { text: modelData.label; onClicked: parent.expanded = !parent.expanded }
-                    Column {
-                        width: parent.width
-                        visible: parent.expanded
-                        spacing: Theme.space.S
-                        M.TextField { id: model; width: parent.width; text: modelData.model; placeholderText: root.backend.text.model }
-                        M.TextField { id: endpoint; width: parent.width; text: modelData.endpoint; placeholderText: root.backend.text.endpoint }
-                        M.Button { text: root.backend.text.save; onClicked: root.backend.setCloudProfile(modelData.key, model.text, endpoint.text) }
-                        M.TextField { id: secret; width: parent.width; echoMode: TextInput.Password; placeholderText: root.backend.text.key }
-                        Flow {
-                            width: parent.width
-                            spacing: Theme.space.S
-                            M.Button { text: root.backend.text.key; onClicked: { root.backend.setSecret(modelData.key, secret.text, "casa-assistant"); secret.clear() } }
-                            M.Button { text: root.backend.text.forget; onClicked: root.backend.setSecret(modelData.key, "", "casa-assistant") }
-                        }
-                    }
-                }
-            }
-            Repeater {
-                model: root.fields.filter(f => ["assistant_voice", "assistant_voice_engine", "assistant_voice_name", "assistant_kokoro_dir", "assistant_kokoro_python"].includes(f.key))
-                SettingField { required property var modelData; width: parent.width; backend: root.backend; field: modelData
-                               section: root.section; values: root.values; labelWidth: root.labelWidth }
-            }
-            M.ReadableText { width: parent.width; text: root.backend.text.downloadNote; wrapMode: Text.WordWrap }
-            Flow {
-                width: parent.width
-                spacing: Theme.space.S
-                M.Button { text: root.backend.text.downloadVoice; enabled: !root.backend.services.downloadBusy; onClicked: root.backend.services.downloadVoice() }
-                M.Button { text: root.backend.text.stop; visible: root.backend.services.downloadBusy; onClicked: root.backend.services.cancelDownload() }
-            }
-            M.ReadableText { width: parent.width; text: root.backend.services.downloadStatus; wrapMode: Text.WordWrap }
-            M.Section {
-                width: parent.width; title: root.backend.text.additional; _open: false
-                Repeater {
-                    model: root.fields.filter(f => ["assistant_width", "assistant_height", "assistant_cloud_model"].includes(f.key))
-                    SettingField { required property var modelData; width: parent.width; backend: root.backend; field: modelData
-                                   section: root.section; values: root.values; labelWidth: root.labelWidth }
-                }
-            }
-        }
-    }
+
+
+
```

<!-- Shell/AppearancePanel.qml -->
### Shell/AppearancePanel.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/AppearancePanel.qml
+++ Shell/AppearancePanel.qml
@@ -12 +12 @@
-            M.Button { text: L.appearance; checked: true; flat: true; Layout.fillWidth: true }
+            M.Button { text: shell.words.appearance; checked: true; flat: true; Layout.fillWidth: true }
@@ -18 +18 @@
-            M.Label { text: L.appearance; textStyle: "heading" }
+            M.Label { text: shell.words.appearance; textStyle: "heading" }
@@ -21,2 +21,2 @@
-                M.Label { text: L.theme }
-                M.Segments { id: themeChoice; objectName: "themeChoice"; model: [{text:L.light},{text:L.dark},{text:L.system}]
+                M.Label { text: shell.words.theme }
+                M.Segments { id: themeChoice; objectName: "themeChoice"; model: [{text:shell.words.light},{text:shell.words.dark},{text:shell.words.system}]
@@ -25 +25 @@
-                M.Label { text: L.backgrounds }
+                M.Label { text: shell.words.backgrounds }
@@ -29 +29 @@
-                M.Label { text: L.accent }
+                M.Label { text: shell.words.accent }
@@ -33 +33 @@
-                M.Label { text: L.font }
+                M.Label { text: shell.words.font }
@@ -38,2 +38,2 @@
-                M.Label { text: L.textSize }
-                M.Segments { objectName: "sizeChoice"; model: [{text:L.small},{text:L.medium},{text:L.large}]
+                M.Label { text: shell.words.textSize }
+                M.Segments { objectName: "sizeChoice"; model: [{text:shell.words.small},{text:shell.words.medium},{text:shell.words.large}]
@@ -42 +42,5 @@
-                M.Label { text: L.reducedMotion }
+                M.Label { text: shell.words.density }
+                M.Segments { objectName: "densityChoice"; model: [{text:shell.words.normal},{text:shell.words.compact}]
+                    currentIndex: ["normal","compact"].indexOf(Theme.density)
+                    onActivated: index => Theme.configure({density:["normal","compact"][index]}) }
+                M.Label { text: shell.words.reducedMotion }
```

<!-- Shell/CommandDialogs.qml -->
### Shell/CommandDialogs.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/CommandDialogs.qml
+++ Shell/CommandDialogs.qml
@@ -8 +7,0 @@
-
@@ -10,0 +10,2 @@
+    required property var controller
+    property var shellTasks: shell.tasks
@@ -12,35 +13,3 @@
-    Connections {
-        target: shellTasks
-        function onShowDialog(kind) { dialog.kind=kind; dialog.open() }
-        function onExportRequested(kind) { chooser.kind=kind; chooser.open() }
-        function onVariantDialog(action, name) { variant.action=action; variantName.text=name; variant.open() }
-    }
-    M.Dialog {
-        id: variant; objectName: "variantDialog"
-        property string action: "new"
-        property var others: shell.variants.filter(v=>v.id!==shell.currentVariant)
-        implicitWidth: M.ControlMetrics.dialogSize.variant.width
-        title: root.words[action+"Variant"]
-        acceptText: root.words.apply; rejectText: root.words.cancel
-        onAccepted: shellTasks.commitVariant(action,action==="delete" ? others[variantChoice.currentIndex].id : variantName.text)
-        Column { width: parent.width; spacing: Theme.space.M
-            M.ReadableText { width: parent.width; text: variant.action==="delete" ? root.words.chooseVariant : root.words.name; wrapMode: Text.Wrap }
-            M.TextField { id: variantName; objectName: "variantName"; visible: variant.action!=="delete"; width: parent.width
-                onAccepted: variant.accept() }
-            M.ComboBox { id: variantChoice; visible: variant.action==="delete"; width: parent.width; model: variant.others; textRole: "text" }
-        }
-        onOpened: if(action!=="delete") { variantName.forceActiveFocus(); variantName.selectAll() }
-    }
-    FileDialog {
-        id: chooser; property string kind: "csv"
-        fileMode: FileDialog.SaveFile
-        title: kind==="dxf" ? root.words.dxfTitle : root.words[kind]
-        nameFilters: kind==="csv" ? ["CSV (*.csv)"] : kind==="dxf" ? [root.words.dxfPlan]
-                     : [root.words.ifcAll, root.words.ifcPlant, root.words.dxfPlan, root.words.ifcOriginal]  // R513, r22-ifc
-        onAccepted: (kind==="dxf" || kind==="ifc" && selectedNameFilter.index===2)
-            ? dxfChoice.show(selectedFile.toString(), shellTasks.dxfFrames(), shellTasks.dxfParts, root.words)
-            : shellTasks.exportTo(kind, selectedFile, kind!=="ifc" ? "all" : ["all", "plant", "", "original"][selectedNameFilter.index])
-    }
-    D.DxfOptions {
-        id: dxfChoice
-        onChosen: (url, frame, parts) => shellTasks.exportDxf(url, frame, parts)
+    Connections { target: shellTasks
+        function onShowDialog(kind) { if (shellTasks.source.toString() === "") { dialog.kind=kind; dialog.open() } }
+        function onChanged() { if (!controller.dialogController.current && dialog.opened) dialog.close() }
@@ -53,2 +22,2 @@
-        implicitHeight: kind==="about" || kind==="message" ? fitHeight : M.ControlMetrics.dialogSize.compare.height
-        title: root.words[kind] || L.title
+        implicitHeight: kind==="shortcuts" ? 560 : kind==="about" || kind==="message" ? fitHeight : M.ControlMetrics.dialogSize.compare.height
+        title: controller.dialogController.content.title || root.words[kind] || shell.words.title
@@ -58 +27,2 @@
-        actions: kind==="compare" ? [{text: root.words.copy, enabled: !shellTasks.busy}]
+        actions: kind==="message" ? shellTasks.messageActions
+            : kind==="compare" ? [{text: root.words.copy, enabled: !shellTasks.busy}]
@@ -60,2 +30,3 @@
-                                   {text: root.words.openDraft, enabled: summary.text.trim().length>0 && description.text.trim().length>0}] : []
-        onActionTriggered: index => kind==="compare" ? shellTasks.copyComparison()
+                                   {text: root.words.openDraft, enabled: shellTasks.canShare && summary.text.trim().length>0 && description.text.trim().length>0}] : []
+        onActionTriggered: index => kind==="message" ? shellTasks.runAction(index)
+            : kind==="compare" ? shellTasks.copyComparison()
@@ -63 +34,3 @@
-        onClosed: if(kind==="compare") shellTasks.cancel()
+        onClosed: controller.dialogController.dismiss()
+        bodyScrolls: kind !== "shortcuts"
+        onRejected: controller.dialogController.dismiss()
@@ -64,0 +38 @@
+            visible: shellTasks.source.toString() === ""
```

<!-- Shell/DockPanel.qml -->
### Shell/DockPanel.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/DockPanel.qml
+++ Shell/DockPanel.qml
@@ -18 +18,7 @@
-    readonly property rect placed: moving ? frozen : floating || !workspace ? Qt.rect(floatX,floatY,floatWidth,floatHeight) : workspace.place(panel)
+    // A card of another page keeps its last size instead of reflowing its entire body
+    // for the intermediate and final layouts of the visible page.
+    property rect lastPlacement
+    readonly property bool followsLayout: !workspace || (opened && phaseAllowed && !workspace.placingPage)
+    readonly property rect placed: moving ? frozen : !followsLayout ? lastPlacement
+        : floating || !workspace ? Qt.rect(floatX,floatY,floatWidth,floatHeight) : workspace.place(panel)
+    onPlacedChanged: if (followsLayout && !moving) lastPlacement = placed
@@ -27,0 +34,8 @@
+    // R37 (Meridiana d338e66f; Daniel 21/11/2026: «il ridimensionamento delle schede è molto scattante in qualsiasi
+    // fase»): while an edge of the workspace is dragged what the card holds keeps its size, laid out again once at the
+    // release. The card itself, its head and its cross follow the pointer.
+    property size held
+    readonly property bool holding: !!workspace && workspace.resizing && workspace.holdContent
+    onHoldingChanged: if (holding) held=Qt.size(contentItem.width, contentItem.height)
+    bodyWidth: holding ? held.width : -1
+    bodyHeight: holding ? held.height : -1
@@ -29 +43 @@
-    closeTip: L.closeCard
+    closeTip: shell.words.closeCard
@@ -36,2 +50,2 @@
-        animated: panel.workspace && panel.workspace.phaseTransition
-        suppressed: panel.moving && (panel.workspace.ghostReady || panel.workspace.landing)
+        animated: !!(panel.workspace && panel.workspace.phaseTransition)
+        suppressed: !!(panel.moving && panel.workspace && (panel.workspace.ghostReady || panel.workspace.landing))
@@ -49,0 +64 @@
+    flush: workspace?.panelFlush?.(panelId) === true
@@ -66,27 +81,30 @@
-    readonly property real headLead: groupTabs.visible ? groupTabs.width : Theme.measureText(title, "title").width
-    M.Segments {
-        id: groupTabs; parent: panel.headRow; objectName: panel.panelId+"GroupTabs"
-        visible: panel.members.length>1 && !panel.floating
-        width: Math.min(implicitWidth, panel.headRow.width)
-        model: visible ? panel.members.map(p=>({text:p.title,tip:p.title})) : []
-        currentIndex: panel.members.findIndex(p=>p.panelId===panel.panelId)
-        onActivated: index => panel.workspace.selectPanel(panel.members[index].panelId)
-        function indexAt(x) { for(let i=0;i<panel.members.length;i++) if(x-leftPadding<segmentX(i)+segmentWidth(i)) return i; return panel.members.length-1 }
-        // Over the segments, leaving them the hover (their tooltip): a click chooses the segment under it, a press
-        // carried past the title's distance carries that segment's card (its picture, even if it is behind the
-        // one shown, which stays). A DragHandler here took the click of the segment for a drag.
-        MouseArea {
-            objectName: panel.panelId+"GroupTabsGrip"
-            anchors.fill: parent; z: 1
-            acceptedButtons: Qt.LeftButton
-            property point start
-            property string carried: ""
-            property real pressX
-            onPressed: mouse => { start=mapToItem(panel.workspace,mouse.x,mouse.y); pressX=mouse.x; carried="" }
-            onPositionChanged: mouse => {
-                if(!pressed) return
-                const pos=mapToItem(panel.workspace,mouse.x,mouse.y)
-                if(!carried && Math.abs(pos.x-start.x)+Math.abs(pos.y-start.y)>Theme.space.M) {
-                    const card=panel.members[groupTabs.indexAt(pressX)]
-                    if(!card) return
-                    carried=card.panelId; panel.workspace.beginDrag(card,start)
+    readonly property real headLead: groupTabs.visible ? groupTabs.x + groupTabs.width : Theme.measureText(title, "title").width
+    Item {
+        id: tabLane
+        parent: panel.headRow
+        visible: !panel.stacked && panel.members.length > 1 && !panel.floating
+        width: panel.headRow.width
+        height: groupTabs.implicitHeight
+        M.Segments {
+            id: groupTabs
+            objectName: panel.panelId + "GroupTabs"
+            readonly property real inset: panel.headRow.parent.x
+            width: Math.min(implicitWidth, Math.max(0, 2 * (tabLane.width + inset) - panel.width))
+            x: Math.max(0, (panel.width - width) / 2 - inset)
+            model: visible ? panel.members.map(p=>({text:p.title,tip:p.title})) : []
+            currentIndex: panel.members.findIndex(p=>p.panelId===panel.panelId)
+            onActivated: index => panel.workspace.selectPanel(panel.members[index].panelId)
+            function indexAt(x) { for(let i=0;i<panel.members.length;i++) if(x-leftPadding<segmentX(i)+segmentWidth(i)) return i; return panel.members.length-1 }
+            // Over the segments, leaving them the hover (their tooltip): a click chooses the segment under it, a press
+            // carried past the title's distance carries that segment's card (its picture, even if it is behind the
+            // one shown, which stays). A DragHandler here took the click of the segment for a drag.
+            MouseArea {
+                objectName: panel.panelId+"GroupTabsGrip"
+                anchors.fill: parent; z: 1
+                acceptedButtons: Qt.LeftButton | Qt.RightButton
+                property point start
+                property string carried: ""
+                property real pressX
+                onPressed: mouse => {
+                    start=mapToItem(panel.workspace,mouse.x,mouse.y); pressX=mouse.x; carried=""
+                    if(mouse.button===Qt.RightButton) panel.workspace.titleMenuAt(start.x,start.y)
@@ -94 +112,15 @@
-                if(carried) panel.workspace.moveDrag(pos)
+                onPositionChanged: mouse => {
+                    if(!(mouse.buttons & Qt.LeftButton)) return
+                    const pos=mapToItem(panel.workspace,mouse.x,mouse.y)
+                    if(!carried && Math.abs(pos.x-start.x)+Math.abs(pos.y-start.y)>Theme.space.M) {
+                        const card=panel.members[groupTabs.indexAt(pressX)]
+                        if(!card) return
+                        carried=card.panelId; panel.workspace.beginDrag(card,start)
+                    }
+                    if(carried) panel.workspace.moveDrag(pos)
+                }
+                onReleased: mouse => {
+                    if(mouse.button!==Qt.LeftButton) return
+                    if(carried) { carried=""; panel.workspace.finishDrag() } else groupTabs.choose(groupTabs.indexAt(mouse.x))
+                }
+                onCanceled: if(carried) { carried=""; panel.workspace.cancelDrag() }
@@ -96,2 +127,0 @@
-            onReleased: mouse => { if(carried) { carried=""; panel.workspace.finishDrag() } else groupTabs.choose(groupTabs.indexAt(mouse.x)) }
-            onCanceled: if(carried) { carried=""; panel.workspace.cancelDrag() }
@@ -106 +136,2 @@
-        x: Theme.layout.TITLE_X; y: Theme.space.XS
+        visible: !groupTabs.visible
+        x: panel.titleX; y: Theme.space.XS
```

<!-- Shell/FallbackFile.qml -->
### Shell/FallbackFile.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/FallbackFile.qml
+++ Shell/FallbackFile.qml
@@ -5 +5 @@
-    title: L.settings
+    title: shell.words.settings
```

<!-- Shell/PhaseHeader.qml -->
### Shell/PhaseHeader.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/PhaseHeader.qml
+++ Shell/PhaseHeader.qml
@@ -14 +14,7 @@
-    property string barMode: "under"
+    property string preferredMode: "under"
+    readonly property string barMode: modeFor(phase)
+    // Fit each toolbar to its own groups, regardless of which tab Qt notifies first.
+    function modeFor(key) {
+        const mode = preferredMode
+        return mode !== "small" && layoutNeeds[mode]?.[key] > width - 2*pad ? "small" : mode
+    }
@@ -18,0 +25,5 @@
+    function rowFor(key) {
+        const index = controller.pages.findIndex(page => page.id === key)
+        return index >= 0 ? phaseRows.itemAt(index) : null
+    }
+    function barFor(key) { return rowFor(key)?.bar }
@@ -23 +34 @@
-    property real tailWidth: variants.width + Theme.space.XL
+    property real tailWidth: Theme.space.XL
@@ -41,2 +52,14 @@
-    property var widths: phases.map(p => 2*pad + metrics.badge + nameGap(p) + Math.ceil(Theme.measureText(phaseTitle(p), "strong", false).width))
-    property bool compact: width < fileWidth + widths.reduce((a,b) => a+b, 0) + tailWidth
+    // A page without a number (Page.numbered false) has no disc: its tab is its name between the two margins
+    function fullWidth(p) {
+        return 2*pad + (p.numbered ? metrics.badge + nameGap(p) : 0)
+            + Math.ceil(Theme.measureText(phaseTitle(p), "strong", false).width)
+    }
+    readonly property var widths: {
+        const measured = Object.create(null)
+        for (const page of controller.pages) measured[page.id] = fullWidth(page)
+        return measured
+    }
+    // Decide compactness once for all registered tabs. Adding an optional
+    // tail must not collapse the labels already on screen.
+    readonly property real tabsWidth: Object.values(widths).reduce((a,b) => a+b, 0)
+    property bool compact: width < fileWidth + tabsWidth + tailWidth
@@ -44 +67,5 @@
-    function tabWidth(i) { return compact && i !== currentIndex ? metrics.badge + 2*pad+(stalePhases.includes(phases[i].id) ? Theme.space.M+dotWidth : 0) : widths[i] }
+    function tabWidth(i) { return compact && i !== currentIndex ? (phases[i].number !== "" ? metrics.badge : dotWidth) + 2*pad+(stalePhases.includes(phases[i].id) ? Theme.space.M+dotWidth : 0) : widths[phases[i].id] }
+    // services['page_tabs'] 'several': with one page the row shows File alone and the bar is a plain card
+    readonly property bool tabsShown: shell.pageTabs
+    // A page off (Page.enabled false) does not open: the wheel passes over it
+    function usable(i) { return phases[i].enabled !== false }
@@ -56,0 +84 @@
+        if(mode==="small") return smallSize
@@ -60,0 +89,54 @@
+    // The same slots decide where each button is drawn and when its entire group fits.
+    function planGroup(group, mode) {
+        const compact = mode === "small", spec = compact ? (group.small || {}) : {}
+        const labels = spec.labels || [], families = spec.families || []
+        const columns = [], slots = [], familyWidths = []
+        let column = null
+        for (const tool of group.tools) {
+            // Command.large: the large button with the icon alone in every form (the Edit switch); the small form makes it
+            // for a group of one command and for the group's `span`
+            const tall = !!tool.large || (compact && (group.tools.length === 1 || tool.command === spec.span))
+            const family = families.findIndex(ids => ids.includes(tool.command))
+            const alias = (spec.names || {})[tool.command] || ""
+            const named = !tool.large && (labels.includes(tool.command) || alias !== "")
+            const faceMode = tall ? "icons" : mode
+            let width = commandWidth(tool, faceMode)
+            if (named) {
+                const icon = tall ? Theme.bar.ICON.icons : Theme.icon.CONTROL
+                const word = Math.max(...faceWords(tool).map((name, i) => i === 0 && alias ? alias : name).map(w => Math.ceil(Theme.measureText(w, "secondary", true).width)))
+                width = Math.max(width, icon + Theme.bar.WORD_GAP + word + 2 * Theme.space.XS)
+            }
+            if (!compact || !column || column.closed || tall || column.family !== family) {
+                column = {family, slots: [], face: 0, strip: 0, closed: false}
+                columns.push(column)
+            }
+            const slot = {y: column.slots.length * (smallSize + Theme.bar.GAP), tall, named, alias, mode: faceMode}
+            slots.push(slot)
+            column.slots.push(slot)
+            column.face = Math.max(column.face, width)
+            column.strip = Math.max(column.strip, tool.more.length ? Theme.bar.STRIP : 0)
+            column.closed = tall || column.slots.length === 2
+            if (family >= 0) familyWidths[family] = Math.max(familyWidths[family] || 0, width)
+        }
+        let width = 0
+        for (const col of columns) {
+            if (width) width += Theme.bar.GAP
+            const face = col.family < 0 ? col.face : familyWidths[col.family]
+            for (const slot of col.slots) { slot.x = width; slot.face = face }
+            width += face + col.strip
+        }
+        return {width, slots}
+    }
+    readonly property var barPlans: {
+        const plans = {}
+        for (const mode of ["under", "beside", "icons", "small"]) {
+            plans[mode] = {}
+            for (const phase of phases) plans[mode][phase.id] = phase.groups.map(g => planGroup(g, mode))
+        }
+        return plans
+    }
+    readonly property real naturalGroupWidth: {
+        const plans = barPlans[barMode]?.[phases[currentIndex]?.id] || []
+        return plans.reduce((sum, p) => sum + p.width, 0) + Math.max(0, plans.length - 1) * separatorWidth
+    }
+    readonly property real separatorWidth: Theme.line.HAIR + 2 * Theme.bar.GROUP_AIR
@@ -62,13 +144,31 @@
-        const result={}
-        for(const mode of ["under","beside","icons"]) {
-            result[mode]={}
-            for(const phase of phases) {
-                let width=2*Theme.space.XS+Math.max(0,phase.groups.length-1)*(Theme.line.HAIR+2*Theme.bar.GROUP_AIR)
-                for(const group of phase.groups) {
-                    const row=group.tools.reduce((sum,t)=>sum+commandWidth(t,mode)+(t.more.length ? Theme.bar.STRIP : 0),0)+Math.max(0,group.tools.length-1)*Theme.bar.GAP
-                    width+=mode==="beside" ? row : Math.max(row,Theme.measureText(group.title,"group",true).width)
-                }
-                result[mode][phase.id]=width
-            }
-        }
-        return result
+        const needs = {}
+        for (const mode of Object.keys(barPlans)) {
+            needs[mode] = {}
+            for (const phase of phases) {
+                const groups = barPlans[mode][phase.id]
+                needs[mode][phase.id] = 2 * Theme.space.XS + Math.max(0, groups.length - 1) * separatorWidth
+                    + groups.reduce((sum, group) => sum + group.width, 0)
+            }
+        }
+        return needs
+    }
+    readonly property real moreWidth: Math.ceil(Math.max(Theme.bar.WORD_MIN,Theme.measureText(shell.words.more || "","secondary",true).width+Theme.bar.PAD)
+                                                /Theme.bar.STEP.under)*Theme.bar.STEP.under
+    // a group with a large command (Command.large) never goes to «More»: its room is kept first
+    function pinnedGroup(group) { return !!group && group.tools.some(t => !!t.large) }
+    // how many groups of the open page stand on the bar of small buttons, the pinned ones apart; the others are in «More»
+    readonly property int smallShown: shownGroups(phase, barMode, phases[currentIndex]?.groups ?? [])
+    function shownGroups(key, mode, groups) {
+        if (mode !== "small") return groups.length
+        const plans = barPlans.small[key] || []
+        const total = plans.reduce((sum, p) => sum + p.width, 0) + Math.max(0, plans.length - 1) * separatorWidth
+        if (total <= toolbar.width) return plans.length
+        let used = moreWidth
+        for (let i = 0; i < plans.length; ++i)
+            if (pinnedGroup(groups[i])) used += separatorWidth + plans[i].width
+        for (let i = 0; i < plans.length; ++i) {
+            if (pinnedGroup(groups[i])) continue
+            used += separatorWidth + plans[i].width
+            if (used > toolbar.width) return i
+        }
+        return plans.length
@@ -80,8 +180,12 @@
-    function staleMark(button, command) {
-        if (typeof plantBackend === "undefined" || !plantBackend || (command !== "compute" && command !== "tool_subfield")) return
-        const mark = Qt.createComponent("../Plant/StaleMark.qml")
-        if (mark.status === Component.Ready) mark.createObject(button, {backend: plantBackend, command: command})
-        else console.warn(mark.errorString())
-    }
-    property real buttonHeight: barMode === "under" ? Theme.bar.ICON.under + Math.round(Theme.measureText("Ag", "strong", true).height) + 2*Theme.space.XS + Theme.space.XXS : Theme.bar.HEIGHT
-    property real groupHeight: buttonHeight + (barMode === "beside" ? 0 : Theme.space.XS + Math.round(Theme.measureText("Ag", "group", true).height))
+    function staleMark(button, command) {}
+    // the commands of a group: one row of buttons, or two rows of small ones. The two rows stand in the height of the
+    // word under the icon (Daniel 22/11/2026: the bar does not grow when it becomes small, and the forms of one row do
+    // not grow either): the small square is half of it, never under Theme.bar.ICON.under (24, WCAG 2.2, 2.5.8)
+    readonly property real wordHeight: Theme.bar.ICON.under + Math.round(Theme.measureText("Ag", "strong", true).height) + 2*Theme.space.XS + Theme.space.XXS
+    readonly property real smallSize: Math.max(Theme.bar.ICON.under, Math.floor((wordHeight - Theme.bar.GAP)/2))
+    function heightFor(mode) {
+        return mode === "under" ? wordHeight
+            : mode === "small" ? Math.max(wordHeight, 2*smallSize + Theme.bar.GAP) : Theme.bar.HEIGHT
+    }
+    readonly property real toolsHeight: heightFor(barMode)
+    property real groupHeight: toolsHeight + (barMode === "beside" ? 0 : Theme.space.XS + Math.round(Theme.measureText("Ag", "group", true).height))
@@ -93 +197 @@
-        visible: !header.fileOpen && !header.barVisible
+        visible: !header.fileOpen && !header.barVisible && header.tabsShown
@@ -104 +208 @@
-        visible: header.barVisible
+        visible: header.barVisible && header.tabsShown
@@ -111,2 +215,3 @@
-        Behavior on tx { NumberAnimation { duration: Theme.motion.FAST; easing.type: Theme.motion.EASE } }
-        Behavior on tw { NumberAnimation { duration: Theme.motion.FAST; easing.type: Theme.motion.EASE } }
+        // the outline slides to the new tab only when the change of phase is animated (Theme.phaseMotion)
+        Behavior on tx { NumberAnimation { duration: Theme.phaseMotion ? Theme.motion.FAST : 0; easing.type: Theme.motion.EASE } }
+        Behavior on tw { NumberAnimation { duration: Theme.phaseMotion ? Theme.motion.FAST : 0; easing.type: Theme.motion.EASE } }
@@ -135,0 +241,7 @@
+    // Without the row of the tabs: the same card, the outline's colours and corners, without the open tab
+    Rectangle {
+        objectName: "phaseCard"
+        visible: header.barVisible && !header.tabsShown
+        x: 0.5; y: header.rowHeight + 0.5; width: header.width - 1; height: header.height - header.rowHeight - 1
+        radius: Theme.radius.CARD; color: Theme.colors.panel; border.color: Theme.colors.card_line; border.width: Theme.line.HAIR
+    }
@@ -148,2 +260,2 @@
-        text: L.file; iconName: "folder-open"; flat: true; onClicked: header.fileRequested()
-        tip: header.dirty ? L.unsaved : ""
+        text: shell.words.file; iconName: "folder-open"; flat: true; onClicked: header.fileRequested()
+        tip: header.dirty ? shell.words.unsaved : ""
@@ -158 +270 @@
-            M.Label { text: L.file; textStyle: "strong"; anchors.verticalCenter: parent.verticalCenter }
+            M.Label { text: shell.words.file; textStyle: "strong"; anchors.verticalCenter: parent.verticalCenter }
@@ -174 +286,6 @@
-        const to = Math.max(0, Math.min(phases.length - 1, currentIndex - steps))
+        let to = currentIndex
+        for (let left = Math.abs(steps), i = currentIndex; left > 0; ) {
+            i -= Math.sign(steps)
+            if (i < 0 || i >= phases.length) break
+            if (usable(i)) { to = i; left-- }
+        }
@@ -178,0 +296 @@
+        enabled: header.tabsShown
@@ -192,0 +311,2 @@
+            readonly property bool usable: modelData.enabled !== false
+            visible: header.tabsShown
@@ -211 +331 @@
-                visible: header.fileOpen || header.currentIndex !== phaseTab.index
+                visible: (header.fileOpen || header.currentIndex !== phaseTab.index) && phaseTab.usable
@@ -216 +336 @@
-                Behavior on x { NumberAnimation { duration: Theme.reducedMotion ? 0 : Theme.motion.FAST; easing.type: Theme.motion.EASE } }
+                Behavior on x { NumberAnimation { duration: Theme.phaseMotion ? Theme.motion.FAST : 0; easing.type: Theme.motion.EASE } }
@@ -218,0 +339 @@
+                    visible: phaseTab.modelData.number !== ""
@@ -230,2 +351,2 @@
-                    color: header.currentIndex === phaseTab.index && !header.fileOpen || tabMouse.containsMouse ? Theme.colors.text : Theme.colors.text2
-                    visible: !header.compact || header.currentIndex === phaseTab.index || header.stalePhases.includes(phaseTab.modelData.id) }
+                    color: !phaseTab.usable ? Theme.disabledText : header.currentIndex === phaseTab.index && !header.fileOpen || tabMouse.containsMouse ? Theme.colors.text : Theme.colors.text2
+                    visible: !header.compact || header.currentIndex === phaseTab.index || header.stalePhases.includes(phaseTab.modelData.id) || phaseTab.modelData.number === "" }
@@ -234,3 +355,5 @@
-                onClicked: header.phaseChosen(phaseTab.modelData.id) }
-            M.ToolTip { pressed: tabMouse.pressed; visible: tabMouse.containsMouse && (header.compact || header.stalePhases.includes(phaseTab.modelData.id))
-                text: (header.compact ? phaseTab.modelData.title : "")+(header.stalePhases.includes(phaseTab.modelData.id) ? (header.compact ? "\n" : "")+shell.staleTip : "") }
+                onClicked: if (phaseTab.usable) header.phaseChosen(phaseTab.modelData.id) }
+            // A page off says why in its tooltip (Page.reason)
+            readonly property string reason: usable ? "" : modelData.reason || ""
+            M.ToolTip { pressed: tabMouse.pressed; visible: tabMouse.containsMouse && (header.compact || header.stalePhases.includes(phaseTab.modelData.id) || phaseTab.reason !== "")
+                text: [header.compact ? phaseTab.modelData.title : "", header.stalePhases.includes(phaseTab.modelData.id) ? shell.staleTip : "", phaseTab.reason].filter(t => t !== "").join("\n") }
@@ -238,0 +362 @@
+            Accessible.description: reason
@@ -240,29 +363,0 @@
-        }
-    }
-    Row {
-        id: variants
-        property var shown: shell.variants.length<=4 ? shell.variants : shell.variants.filter(v=>v.id===shell.currentVariant || shell.variants.filter(o=>o.id!==shell.currentVariant).slice(0,3).some(o=>o.id===v.id))
-        anchors.right: parent.right; y: (header.rowHeight-height-Theme.space.XS)/2
-        spacing: Theme.space.XXS
-        M.Segments { objectName: "variantBar"; model: variants.shown
-            currentIndex: variants.shown.findIndex(v => v.id === shell.currentVariant)
-            onActivated: index => shell.chooseVariant(variants.shown[index].id) }
-        M.Button { visible: shell.variants.length>4; text: "…"; flat: true; onClicked: otherVariants.open()
-            M.Menu { id: otherVariants; y: parent.height
-                Repeater { model: shell.variants.filter(v=>!variants.shown.some(s=>s.id===v.id))
-                    M.MenuItem { required property var modelData; text: modelData.text; onTriggered: shell.chooseVariant(modelData.id) }
-                }
-            }
-        }
-        M.Button { objectName: "variantAdd"; iconName: "plus"; flat: true; tip: L.newVariant
-            padding: M.ControlMetrics.toolPad
-            width: Theme.size.CHIP; height: Theme.size.CHIP; anchors.verticalCenter: parent.verticalCenter
-            contentItem: M.Icon { iconName: "plus"; width: Theme.icon.CONTROL-2; height: width }
-            onClicked: shell.trigger("new_variant") }
-        TapHandler { acceptedButtons: Qt.RightButton; onTapped: variantMenu.open() }
-        M.Menu { id: variantMenu; y: variants.height
-            M.MenuItem { text: shellTasks.labels.newVariant; onTriggered: shell.trigger("new_variant") }
-            M.MenuItem { text: shellTasks.labels.renameVariant; onTriggered: shell.variantRequested("rename") }
-            M.MenuItem { text: shellTasks.labels.deleteVariant; onTriggered: shell.variantRequested("delete") }
-            M.MenuSeparator { }
-            M.MenuItem { text: shellTasks.labels.compare; onTriggered: shell.trigger("compare_variants") }
@@ -285 +380 @@
-        readonly property real room: toolbar.parent.width - 2 * toolbar.x - groups.width - Theme.space.XL
+        readonly property real room: toolbar.parent.width - 2 * toolbar.x - header.naturalGroupWidth - Theme.space.XL
@@ -293,0 +389 @@
+        Component.onCompleted: M.ControlMetrics.watchTouchpad(this)
@@ -302 +398 @@
-            width: { const row=phaseRows.itemAt(header.currentIndex); return row ? row.implicitWidth : 0 }
+            width: { const row=header.rowFor(header.phase); return row ? row.implicitWidth : 0 }
@@ -308 +404,2 @@
-                model: header.phases
+                // Showing a conditional tab must not discard the tools on every other page.
+                model: controller.pages
@@ -312,2 +408,0 @@
-                    required property int index
-                    readonly property var phaseGroupsList: modelData.groups
@@ -315 +410,33 @@
-                    M.PhaseFade { current: phaseGroups.index === header.currentIndex; leaving: phaseGroups.modelData.id === header.leavingPhase }
+                    readonly property var groups: header.phases.find(p => p.id === phaseId)?.groups ?? []
+                    property var phaseGroupsList: []
+                    onGroupsChanged: {
+                        // Only the catalogue can change the definitions. State comes from each command.
+                        if (JSON.stringify(groups) !== JSON.stringify(phaseGroupsList)) phaseGroupsList = groups
+                    }
+                    // Keep the bar on first use or after the window has prepared this page at idle.
+                    readonly property alias bar: groupLoader
+                    readonly property bool shownNow: phaseId === header.phase
+                    // A long toolbar can need compact buttons while the next one has ample space.
+                    // Keep the last layout of each hidden toolbar, including its grouped buttons.
+                    property string mode: "under"
+                    Binding on mode {
+                        when: phaseGroups.shownNow || !phaseGroups.built
+                        value: header.modeFor(phaseGroups.phaseId)
+                        restoreMode: Binding.RestoreNone
+                    }
+                    readonly property int fitted: header.shownGroups(phaseId, mode, phaseGroupsList)
+                    readonly property real toolHeight: header.heightFor(mode)
+                    readonly property real buttonHeight: mode === "small" ? header.smallSize : toolHeight
+                    property bool built: false
+                    Component.onCompleted: if (shownNow) built = true
+                    onShownNowChanged: if (shownNow) built = true
+                    M.PhaseFade { current: phaseGroups.shownNow; leaving: phaseGroups.modelData.id === header.leavingPhase }
+                    spacing: Theme.bar.GROUP_AIR
+            Loader {
+                id: groupLoader
+                objectName: "phaseBar_" + phaseGroups.phaseId
+                property bool preparing: false
+                asynchronous: preparing && !phaseGroups.shownNow
+                active: phaseGroups.built || preparing
+                onLoaded: phaseGroups.built = true
+                sourceComponent: Row {
@@ -319,0 +447 @@
+                    id: groupRow
@@ -321,0 +450,5 @@
+                    // A page taken away: barPlans loses its phase before the Repeater lets this row go.
+                    readonly property var plan: header.barPlans[phaseGroups.mode][phaseGroups.phaseId]?.[index]
+                        ?? header.planGroup(modelData, phaseGroups.mode)
+                    visible: phaseGroups.mode !== "small" || index < phaseGroups.fitted
+                             || header.pinnedGroup(modelData)
@@ -325,2 +458,2 @@
-                        Row {
-                            spacing: Theme.bar.GAP
+                        Item {
+                            width: groupRow.plan.width; height: phaseGroups.toolHeight
@@ -330,0 +464 @@
+                                    required property int index
@@ -331,0 +466,2 @@
+                                    readonly property var slot: groupRow.plan.slots[index]
+                                    x: slot.x; y: slot.y
@@ -332,0 +469,7 @@
+                                    // Do not disable and repaint a hidden copy of the same command on every page.
+                                    property bool commandEnabled: true
+                                    Binding on commandEnabled {
+                                        when: phaseGroups.shownNow
+                                        value: commandStates[toolLoader.face.command]?.enabled !== false
+                                        restoreMode: Binding.RestoreNone
+                                    }
@@ -333,0 +477,4 @@
+                                    // R731: the face's command whose job runs (work.busyCommands): one reading for the plain and the split
+                                    // button
+                                    readonly property string busyTip: typeof work !== "undefined" && work !== null
+                                        ? work.busyCommands[face.command] || "" : ""
@@ -338,0 +486,3 @@
+                                            tipHost: toolLoader
+                                            disabledReason: commandStates[toolLoader.face.command]?.note || ""
+                                            Accessible.name: toolLoader.face.title
@@ -340,5 +490,8 @@
-                                            text: toolLoader.face.label; iconName: toolLoader.face.icon
-                                            tip: toolLoader.face.tip; mode: header.barMode
-                                            height: header.buttonHeight
-                                            width: header.commandWidth(toolLoader.modelData)
-                                            enabled: toolLoader.modelData.enabled && shell.commandEnabled[toolLoader.modelData.command]!==false
+                                            large: !!toolLoader.modelData.large
+                                            text: toolLoader.slot.alias && toolLoader.face.command === toolLoader.modelData.command ? toolLoader.slot.alias : toolLoader.face.label; iconName: commandStates[toolLoader.face.command]?.currentIcon || toolLoader.face.icon
+                                            faceTip: toolLoader.face.tip; mode: toolLoader.slot.mode
+                                            inlineLabel: toolLoader.slot.named
+                                            busyTip: toolLoader.busyTip
+                                            height: toolLoader.slot.tall ? phaseGroups.toolHeight : phaseGroups.buttonHeight
+                                            width: toolLoader.slot.face
+                                            enabled: !busy && toolLoader.modelData.enabled && toolLoader.commandEnabled
@@ -345,0 +499,3 @@
+                                                || commandStates[toolLoader.modelData.command]?.checked===true
+                                            Accessible.checkable: commandStates[toolLoader.modelData.command]?.checked!==undefined
+                                            Accessible.checked: commandStates[toolLoader.modelData.command]?.checked===true
@@ -355,4 +511,9 @@
-                                            text: toolLoader.face.label; iconName: toolLoader.face.icon
-                                            tip: toolLoader.face.faceTip; stripTip: toolLoader.modelData.stripTip; mode: header.barMode
-                                            height: header.buttonHeight
-                                            width: header.commandWidth(toolLoader.modelData)+Theme.bar.STRIP
+                                            tipHost: toolLoader
+                                            disabledReason: commandStates[toolLoader.face.command]?.note || ""
+                                            fullName: toolLoader.face.title
+                                            text: toolLoader.slot.alias && toolLoader.face.command === toolLoader.modelData.command ? toolLoader.slot.alias : toolLoader.face.label; iconName: commandStates[toolLoader.face.command]?.currentIcon || toolLoader.face.icon
+                                            tip: toolLoader.face.faceTip; stripTip: toolLoader.modelData.stripTip; mode: toolLoader.slot.mode
+                                            busyTip: toolLoader.busyTip
+                                            inlineLabel: toolLoader.slot.named
+                                            height: toolLoader.slot.tall ? phaseGroups.toolHeight : phaseGroups.buttonHeight
+                                            width: toolLoader.slot.face+Theme.bar.STRIP
@@ -360,3 +521,3 @@
-                                            mainEnabled: toolLoader.face.enabled && shell.commandEnabled[toolLoader.face.command]!==false
-                                            active: header.toolMatches(toolLoader.face.command)
-                                            stripActive: toolLoader.family.some(t=>t.command!==toolLoader.face.command && header.toolMatches(t.command))
+                                            mainEnabled: !busyTip && toolLoader.face.enabled && toolLoader.commandEnabled
+                                            active: header.toolMatches(toolLoader.face.command) || commandStates[toolLoader.face.command]?.checked===true
+                                            stripActive: toolLoader.family.some(t=>t.command!==toolLoader.face.command && (header.toolMatches(t.command) || commandStates[t.command]?.checked===true))
@@ -363,0 +525 @@
+                                            large: !!toolLoader.modelData.large
@@ -372,2 +534,15 @@
-                        M.Label { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.title
-                            textStyle: "group"; condensed: true; visible: header.barMode !== "beside" }
+                        M.Label {
+                            id: caption
+                            objectName: "phaseTitle_" + (groupRow.modelData.tools[0]?.command || "")
+                            width: groupRow.plan.width
+                            textStyle: "group"; condensed: true; visible: phaseGroups.mode !== "beside"
+                            horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
+                            readonly property string fullName: groupRow.modelData.title
+                            text: fullMetrics.advanceWidth > width && groupRow.modelData.shortTitle
+                                  && shortMetrics.advanceWidth <= width ? groupRow.modelData.shortTitle : fullName
+                            Accessible.name: fullName
+                            TextMetrics { id: fullMetrics; font: caption.font; text: caption.fullName }
+                            TextMetrics { id: shortMetrics; font: caption.font; text: groupRow.modelData.shortTitle || "" }
+                            HoverHandler { id: titleHover }
+                            M.ToolTip { text: caption.fullName; visible: titleHover.hovered && (caption.truncated || caption.text !== caption.fullName) }
+                        }
@@ -376 +551 @@
-                        width: Theme.line.HAIR; height: header.buttonHeight; color: Theme.colors.line_soft }
+                        width: Theme.line.HAIR; height: phaseGroups.toolHeight; color: Theme.colors.line_soft }
@@ -380,0 +556,9 @@
+                    PhaseMore {
+                        visible: phaseGroups.mode === "small" && phaseGroups.shownNow
+                                 && phaseGroups.phaseGroupsList.slice(phaseGroups.fitted).some(g => !header.pinnedGroup(g))
+                        width: header.moreWidth; height: phaseGroups.toolHeight
+                        label: shell.words.more || ""
+                        groups: visible ? phaseGroups.phaseGroupsList.slice(phaseGroups.fitted).filter(g => !header.pinnedGroup(g)) : []
+                    }
+                }
+            }
```

<!-- Shell/PhaseSplitButton.qml -->
### Shell/PhaseSplitButton.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/PhaseSplitButton.qml
+++ Shell/PhaseSplitButton.qml
@@ -12 +12,4 @@
-    property alias tip: main.tip
+    property string fullName: text
+    // the command's own tooltip: the face shows the job's instead while it runs (PhaseToolButton.busyTip, R731)
+    property alias tip: main.faceTip
+    property alias busyTip: main.busyTip
@@ -14,0 +18,2 @@
+    property alias inlineLabel: main.inlineLabel
+    property alias large: main.large
@@ -15,0 +21,2 @@
+    property alias tipHost: main.tipHost
+    property alias disabledReason: main.disabledReason
@@ -21,3 +28,15 @@
-    property alias menu: popup
-    readonly property bool menuOpened: popup.visible
-    function dismissMenu() { popup.close() }
+    // The menu is made the first time it is wanted: the arrow under the pointer, its press, a key or the right button
+    // (27/11/2026: made with every button it was three quarters of a split button's cost, 7.6 of 10.1 ms on the laptop).
+    // Its entries read the commands' state when they are made, so a menu never opened is never stale.
+    property bool menuMade: false
+    readonly property var popup: menuMaker.item ? menuMaker.item.menu : null
+    readonly property var menu: popup
+    readonly property bool menuOpened: !!popup && popup.visible
+    function busyReason(entry) {
+        return typeof work !== "undefined" && work ? work.busyCommands[entry.command] || "" : ""
+    }
+    function entryEnabled(entry) {
+        return !!entry.enabled && commandStates[entry.command]?.enabled !== false && !busyReason(entry)
+    }
+    onVisibleChanged: if (!visible && menuOpened) dismissMenu()
+    function dismissMenu() { if (popup) popup.close() }
@@ -29,0 +49,3 @@
+        id: ground
+        entries: root.model
+        entryEnabled: root.entryEnabled
@@ -33 +55 @@
-        arrowHovered: arrow.hovered; arrowDown: arrow.down; menuOpen: popup.visible
+        arrowHovered: arrow.hovered; arrowDown: arrow.down; menuOpen: root.menuOpened
@@ -35 +57 @@
-    TapHandler { acceptedButtons: Qt.RightButton; onTapped: arrow.openMenu() }
+    TapHandler { enabled: arrow.enabled; acceptedButtons: Qt.RightButton; onTapped: arrow.openMenu() }
@@ -38 +60,3 @@
-        id: main; width: parent.width-arrow.width; height: parent.height; focusPolicy: Qt.NoFocus
+        id: main; Accessible.name: root.fullName; width: parent.width-arrow.width; height: parent.height; focusPolicy: Qt.NoFocus
+        objectName: root.objectName+"Face"
+        tipMenuShown: root.menuOpened
@@ -44 +68,4 @@
-        padding: 0; flat: true; focusPolicy: Qt.NoFocus; tip: root.stripTip; Accessible.name: tip
+        enabled: ground.menuAvailable
+        hoverEnabled: enabled
+        onEnabledChanged: if (!enabled && root.menuOpened) root.dismissMenu()
+        padding: 0; flat: true; focusPolicy: Qt.NoFocus; tip: enabled ? root.stripTip : ""; Accessible.name: tip
@@ -46 +73 @@
-        contentItem: Item { M.Arrow { anchors.fill: parent; active: arrow.hovered || arrow.down || popup.visible } }     // R592
+        contentItem: Item { M.Arrow { anchors.fill: parent; active: arrow.hovered || arrow.down || root.menuOpened } }     // R592
@@ -50 +77,3 @@
-        menu: popup; menuBelow: false; menuOnPress: true
+        menu: root.popup; menuBelow: false; menuOnPress: true
+        onHoveredChanged: if (hovered) root.menuMade = true
+        onMenuWanted: root.menuMade = true
@@ -52,0 +82,2 @@
+    Loader { id: menuMaker; active: root.menuMade
+        sourceComponent: Item { readonly property alias menu: popup
@@ -62,3 +93,6 @@
-                entry: ({text: modelData.title, icon: modelData.icon, keys: modelData.keys, tip: modelData.tip,
-                         danger: modelData.danger, note: shell.commandNote[modelData.command] || "",
-                         enabled: modelData.enabled && shell.commandEnabled[modelData.command]!==false})
+                // R731: a command whose job runs says how to stop it and is not started again
+                readonly property string busyTip: root.busyReason(modelData)
+                entry: ({text: modelData.title, icon: commandStates[modelData.command]?.currentIcon || modelData.icon, keys: modelData.keys, tip: modelData.tip,
+                         danger: modelData.danger, note: busyTip || commandStates[modelData.command]?.note || "",
+                         checked: commandStates[modelData.command]?.checked === true,
+                         enabled: root.entryEnabled(modelData)})
@@ -70,2 +104,2 @@
-    }
-    Keys.onDownPressed: arrow.openMenu()
+    } } }
+    Keys.onDownPressed: event => { event.accepted = arrow.enabled; if (arrow.enabled) arrow.openMenu() }
```

<!-- Shell/PropertiesPanel.qml -->
### Shell/PropertiesPanel.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/PropertiesPanel.qml
+++ Shell/PropertiesPanel.qml
@@ -2,2 +2,2 @@
-import QtQuick.Layouts
-import QtQuick.Controls as T
+import Casa.Controls as M
+import Casa.Properties
@@ -5,55 +5,9 @@
-import Casa.Controls as M
-
-// R631: the body of every side panel (M.PanelPage)
-M.PanelPage {
-    id: inspector
-    ColumnLayout {
-        width: inspector.availableWidth; spacing: Theme.space.M
-        M.CopyLabel { Layout.fillWidth: true; text: backend.selection.kind === "site" ? L.site : backend.selection.name
-            textStyle: "strong" }
-        GridLayout {
-            columns: 2; Layout.fillWidth: true; columnSpacing: Theme.space.M; rowSpacing: Theme.space.S
-            M.CopyLabel { text: L.name }
-            M.TextField {
-                textActions.identity: backend.selection.oid
-                id: nameField; objectName: "nameField"; Layout.fillWidth: true
-                property string draftId: ""
-                text: backend.selection.name || ""; enabled: backend.selection.editable
-                onActiveFocusChanged: if(activeFocus) draftId=backend.selection.oid
-                onCommitRequested: if(draftId===backend.selection.oid) backend.rename(text)
-                Connections { target: backend; function onSelectionChanged() {
-                    nameField.text=backend.selection.name || ""; nameField.draftId=backend.selection.oid
-                } }
-                Accessible.name: L.name
-            }
-            M.CopyLabel { text: L.height; visible: backend.selection.kind === "building" }
-            M.TextField {
-                textActions.identity: backend.selection.oid
-                textActions.numericPolicy: ({unit:"m", kind:"length", minimum:0.01, maximum:500, decimals:2, locale:Qt.locale()})
-                id: heightField; objectName: "heightField"; Layout.fillWidth: true
-                property string draftId: ""
-                visible: backend.selection.kind === "building"
-                text: Number(backend.selection.height || 0).toLocaleString(Qt.locale(),'f',2)
-                validator: DoubleValidator { bottom: 0.01; top: 500; locale: Qt.locale().name }
-                invalid: !acceptableInput
-                rightPadding: Theme.space.XXL
-                M.CopyLabel { anchors.right: parent.right; anchors.rightMargin: Theme.space.S; anchors.verticalCenter: parent.verticalCenter
-                    text: "m"; textStyle: "secondary" }
-                onActiveFocusChanged: if(activeFocus) draftId=backend.selection.oid
-                onCommitRequested: if(acceptableInput && draftId===backend.selection.oid)
-                    backend.setHeight(Number.fromLocaleString(Qt.locale(),text))
-                Connections { target: backend; function onSelectionChanged() {
-                    heightField.text=Number(backend.selection.height || 0).toLocaleString(Qt.locale(),'f',2)
-                    heightField.draftId=backend.selection.oid
-                } }
-                Accessible.name: L.height
-            }
-            Repeater {
-                model: backend.selection.kind === "site" ? [L.latitude,shell.site.latitude,L.longitude,shell.site.longitude,L.address,shell.site.address] : []
-                M.CopyLabel { required property string modelData; required property int index
-                    text: modelData; Layout.fillWidth: index%2===1; elide: Text.ElideRight }
-            }
-        }
-        M.ReadableText { Layout.fillWidth: true; text: backend.error; visible: text.length>0
-            color: Theme.colors.danger; wrapMode: Text.WordWrap }
-        Item { Layout.fillHeight: true }
+// nothing selected (no section): the empty state the host words (docs/22, row 9)
+Rectangle {
+    readonly property bool nothing: propertiesBackend.sections.length === 0
+    anchors.fill: parent; color: Theme.colors.panel
+    PropertiesPage { anchors.fill: parent; backend: propertiesBackend; visible: !parent.nothing }
+    M.EmptyState {
+        objectName: "propertiesEmpty"; anchors.fill: parent; visible: parent.nothing
+        iconName: "mouse-pointer-2"; title: (propertiesBackend.empty || {}).title || ""
+        description: (propertiesBackend.empty || {}).description || ""
```

<!-- Shell/TitleBar.qml -->
### Shell/TitleBar.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/Workbench.qml
+++ Shell/TitleBar.qml
@@ -2 +1,0 @@
-import QtQuick.Controls as T
@@ -4,2 +3 @@
-import QtQuick.Shapes
-import QtQml.Models
+import Casa.Controls as C
@@ -7,4 +5 @@
-import Casa.Controls as M
-import "../../.." as Prototype
-
-T.ApplicationWindow {
+RowLayout {
@@ -12,147 +7,9 @@
-    objectName: "quickWindow"
-    width: 1600; height: 960; minimumWidth: 800; minimumHeight: 560
-    visible: false; title: L.title; color: Theme.colors.window
-    // with unsaved changes the closing waits for the answer to «Save the changes?» (backend/closing_part.py)
-    onClosing: (close) => {
-        if (typeof closingBackend !== "undefined" && closingBackend && !closingBackend.mayClose()) { close.accepted = false; return }
-        shell.closeRequested()
-    }
-    font.family: Theme.fontFamily; font.pixelSize: Theme.type.BODY
-    property string phase: "model"
-    property string leavingPhase: ""
-    property string displayedPhase: "model"
-    function phaseChanging() {
-        phaseExit.stop()
-        const ids = shell.phases.map(p => p.id)
-        leavingPhase = !Theme.reducedMotion && !fileShown && ids.includes(phase) && ids.includes(displayedPhase) && phase !== displayedPhase ? displayedPhase : ""
-        displayedPhase = phase
-        if (leavingPhase) phaseExit.start()
-    }
-    SequentialAnimation {
-        id: phaseExit
-        PauseAnimation { duration: Theme.motion.FAST }
-        ScriptAction { script: root.leavingPhase = "" }
-    }
-    Connections { target: Theme; function onReducedMotionChanged() { if (Theme.reducedMotion) { phaseExit.stop(); root.leavingPhase = "" } } }
-    property var visitedPhases: ["model"]
-    // The pages of the other phases are made a little at a time once the window is up, so that the first time a phase
-    // is entered does not stop everything for a second or two; entered before, the Loader finishes at once.
-    property bool pagesWarm: false
-    Timer { id: warmWait; interval: 1200; running: root.visible && !root.pagesWarm && !!root.partSources.plan; onTriggered: root.warmPages() }
-    // Not while the models under them are still changing: a list reset during the incubation is lost work and a warning.
-    Connections { target: backend; enabled: !root.pagesWarm; function onSceneChanged() { if(warmWait.running) warmWait.restart() } }
-    function warmPages() {
-        pagesWarm=true
-        // Not the report: its lists change under the incubator (Qt: «destroyed during incubation»), it is made on entry.
-        for(const p of shell.phases) if(p.id!=="report" && !visitedPhases.includes(p.id)) { visitedPhases=visitedPhases.concat([p.id]); inspectorPhases.append({phaseId:p.id}) }
-    }
-    ListModel { id: inspectorPhases; ListElement { phaseId: "model" } }
-    signal phaseSelected(string phase)
-    // Plant opens on the plan alone, as in the Widgets; its 3D and split are chosen there (R402) and kept for the phase.
-    property var viewOfPhase: ({plant:"plan"})
-    property string viewPhase: "model"
-    function followView() {
-        if(!["model","plant"].includes(phase) || phase===viewPhase) return
-        viewOfPhase[viewPhase]=viewMode; viewPhase=phase
-        viewMode=viewOfPhase[phase] || "both"
-    }
-    onPhaseChanged: { phaseChanging(); M.Help.close(); followView(); if(!visitedPhases.includes(phase)) { visitedPhases=visitedPhases.concat([phase]); inspectorPhases.append({phaseId:phase}) }; workspace.arrangementChanged(); arrangeTimer.restart(); phaseSelected(phase) }
-    property bool fileOpen: false
-    property bool fileShown: false
-    // R537: something to save (the « *» of the title, app.py _retitle, measured once per change): the dot on File
-    property bool projectDirty: shell.projectDirty
-    // R549: a size changed while File was open is arranged once it closes (arrange waits for it)
-    onFileOpenChanged: { M.Help.close(); shell.fileRequested(fileOpen); if(!fileOpen) arrangeTimer.restart() }
-    property real fileMotionTop: menus.height+phaseHeader.rowHeight
-    property real fileMotionBottom: footer.height
-    // R483: the old page as a still picture over the window (backend/shell_motion.FileMotion.cover), faded out once the
-    // new page under it has been drawn (the first frame after the change), then frame by frame (at most 12 % in one, so a
-    // slow frame slows it and does not skip it), Theme.motion.FAST with a soft end. R521 (Daniel 07/11/2026: «nello
-    // spostamento tra le fasi, l'animazione non deve fare quel fastidioso spostamento da destra a sinistra»): a fade
-    // alone, nothing slides, forwards or back, to File or from it
-    // r24-fasi (studio 41, S1): no picture of the old page any more. It was Item.grabToImage of the whole window
-    // (3200 x 1920 on the Dell, read back from the card and uploaded again), 40-105 ms more to every change; a picture
-    // drawn on the card (ShaderEffectSource, tried in this branch, docs/quick/stato/r24-fasi.md) still cost two frames
-    // of waiting and the window drawn twice, and gained 0-25 ms. Now the new page comes at once and fades in from the
-    // window's ground (fileVeil, a plain veil of the ground's colour fading out over it): a fade alone, nothing slides
-    // (R483, R521). Never the synchronous grabWindow() (R21 F6c: it blocked for ever on lucciola leaving Relazione).
-    function captureFileMotion(serial, direction) {
-        // r23-unita: a window not yet laid out (as a test's hidden window): the change goes on unveiled
-        if (root.contentItem.parent.width < 1 || root.contentItem.parent.height < 1) { motion.covered(serial, false); return }
-        fileVeil.direction = direction || 1
-        motion.covered(serial, true)
-    }
-    function beginVeil() { fileVeil.t=0; fileVeil.waitFrames=1; fileVeil.running=true; root.requestUpdate() }
-    function applyPhase(value) {
-        if(fileOpen || fileShown) displayedPhase=value
-        workspace.rememberPhase()
-        fileOpen=false; fileShown=false; phase=value
-    }
-    function applyFile(opened) { fileShown=opened }
-    function playFileMotion(_after, _entering) { }
-    function stopFileMotion() { fileVeil.running=false }
-    // R23 F6 (docs/studio/39-contratto-backend-qml.md): the backend's requests to the window, answered here; the items
-    // are visited by name in QML (findNamed, in order, as AssistantHost.find), never from Python
-    function findNamed(name) {
-        let top = root.contentItem
-        while (top.parent) top = top.parent
-        const pending = [top]
-        while (pending.length) {
-            const item = pending.pop()
-            if (item.objectName === name) return item
-            const kids = item.children || []
-            for (let i = kids.length - 1; i >= 0; i--) pending.push(kids[i])
-        }
-        return null
-    }
-    Connections {
-        target: shell
-        function onViewModeRequested(mode) { root.viewMode = mode }
-        function onFileOpenRequested(opened) { root.fileOpen = opened }
-        function onPanelRequested(id) {
-            const p = workspace.panels.find(p => p.panelId === id)
-            if (!p) return
-            p.opened = true
-            workspace.selectPanel(id)
-        }
-        function onFocusRequested(name) { const item = root.findNamed(name); if (item) item.forceActiveFocus(Qt.ShortcutFocusReason) }
-        function onToolbarModeRequested(mode) { root.toolbarMode = mode }
-        function onToolbarPositionRequested(place) { root.toolbarPosition = place }
-        function onMenuBarRequested(open, always) { if (always !== null && always !== undefined) root.menuAlways = always; root.menuOpen = open }
-    }
-    Binding { target: shell; property: "planStatus"; value: root.planItem && root.planItem.statusText !== undefined ? root.planItem.statusText : "" }
-    Binding { target: root.planItem; property: "viewMode"; value: root.viewMode; when: !!root.planItem && root.planItem.viewMode !== undefined }
-    property bool menuOpen: false
-    property bool menuAlways: false
-    property var barMenu: null          // the menu of the bar now open (R475)
-    property bool altArmed: false
-    // R317, R527: Alt held while a card is carried makes the middle of the card under the pointer a tab. Told by the
-    // window's filter (backend/window_frame.AltTap.held), down and up, so the target answers with the mouse still.
-    property bool altHeld: false
-    function setAltHeld(down) { if(altHeld===!!down) return; altHeld=!!down; workspace.retarget() }
-    function altPressed(event) {
-        if(event.key===Qt.Key_Alt) setAltHeld(true)
-        if(event.key===Qt.Key_Alt && !(event.modifiers & Qt.ControlModifier) && !workspace.draggedPanel) { altArmed=true; event.accepted=true }
-        else altArmed=false
-    }
-    function altReleased(event) {
-        // with the window's filter (backend/window_frame.AltTap, R481) the tap comes to altTapped and its release
-        // never gets here; this is for a workbench made without it
-        if(event.key===Qt.Key_Alt) setAltHeld(false)
-        if(event.key===Qt.Key_Alt && altArmed && !workspace.draggedPanel) { altArmed=false; event.accepted=true; altTapped() }
-    }
-    // R481: Alt alone, wherever the focus is. Hidden: the bar shows with the focus on its first title. Shown: it hides
-    // (a menu of it closed first) and the focus goes back where it was. Always shown (menuAlways): the focus goes to
-    // it and back.
-    property var focusBeforeMenu: null
-    readonly property bool menuFocused: { const f=root.activeFocusItem; let n=f; while(n) { if(n===menus) return true; n=n.parent } return false }
-    function altTapped() {
-        const showing = menuAlways ? !menuFocused && !(barMenu && barMenu.visible) : !menuOpen
-        if(showing) {
-            focusBeforeMenu = root.activeFocusItem
-            menuOpen = true
-            focusMenu(0)
-        } else {
-            if(barMenu && barMenu.visible) barMenu.close()
-            menuOpen = menuAlways
-            returnFocus()
+    property var controller: null
+    spacing: Theme.space.S
+    Item {
+        Layout.fillWidth: true; implicitHeight: 36
+        C.Label { anchors.centerIn: parent; text: root.Window.window ? root.Window.window.title : "" }
+        MouseArea {
+            anchors.fill: parent
+            onPressed: { if (root.controller) root.controller.frameController.start_move() }
+            onDoubleClicked: { if (root.controller) root.controller.frameController.maximize() }
@@ -161,187 +17,0 @@
-    function returnFocus() {
-        const back = focusBeforeMenu
-        focusBeforeMenu = null
-        if(back && back.visible && back.enabled !== false) back.forceActiveFocus()
-        else workspace.forceActiveFocus()
-    }
-    // a click outside the bar hides it, as Esc does (the click takes the focus where it lands)
-    function pointerPressedAt(x, y) {
-        if(!menuOpen || menuAlways || (barMenu && barMenu.visible)) return
-        const p = menus.mapFromItem(null, x, y)
-        if(p.x < 0 || p.y < 0 || p.x > menus.width || p.y > menus.height) { menuOpen = false; focusBeforeMenu = null }
-    }
-    function focusMenu(index) {
-        const button=menuEntries.itemAt((index+menuEntries.count)%menuEntries.count)
-        if(button) button.forceActiveFocus(Qt.MenuBarFocusReason)
-    }
-    // R597: the phase shown, for the help of the card's «?» (help_part.HelpBook.cardKey)
-    Binding { target: typeof helpBook !== "undefined" ? helpBook : null; property: "phase"; value: root.phase; when: target !== null }
-    property bool helpOpen: false
-    property point mascotHome: Qt.point(0,0)
-    property bool helpMoving: false
-    onHelpOpenChanged: {
-        helpMoving=true
-        if(helpOpen) {
-            mascotHome=Qt.point(meridio.x,meridio.y)
-            meridio.x=Math.max(Theme.space.L,workspace.slot("right").x-meridio.width)
-            meridio.y=Math.max(header.height+Theme.space.L,root.height/3)
-        } else { meridio.x=mascotHome.x; meridio.y=mascotHome.y }
-        helpMoveTimer.restart()
-    }
-    Timer { id: helpMoveTimer; interval: Theme.motion.SLOW; onTriggered: root.helpMoving=false }
-    property bool transitions: true
-    property string viewMode: "both"
-    property alias leftWidth: workspace.leftExtent
-    property alias rightWidth: workspace.rightExtent
-    readonly property real panelMinimum: (phase === "plant" ? 237 : 284) * Theme.type.BODY / 13
-    property int checkCount: backend.checkRows.length
-    property var partSources: ({})
-    property url planSource: partSources.plan || ""
-    property url view3dSource: partSources.view3d || ""
-    property var planItem: planLoader.item
-    property var chartItem: chart
-    property var workspaceItem: workspace
-    property var sceneItem: sceneLoader.item     // the 3D view and the central panel, for Meridio's home (AssistantHost)
-    property var centralItem: central
-    property string toolbarMode: "auto"
-    property string toolbarPosition: "top"
-    property bool cleanScreen: false
-    property var cleanLayout: null
-    property var arrangementInfo: ({})
-    property var shapeLayouts: ({})
-    // R628: with the sizes given by hand to the windows, by their kind (M.DialogSizes)
-    function savedLayout() { return {layout: cleanScreen && cleanLayout ? cleanLayout : workspace.snapshot(), shapes: shapeLayouts, dialogs: M.DialogSizes.sizes} }
-    // R549: the saved state comes with Project and Properties shown on their sides (shell_state.at_start); Checks as
-    // the window's height wants it, as at the first start
-    function restoreLayout(state) { arrange(); shapeLayouts=state.shapes; workspace.put(state.layout,false); checks.opened=arrangementInfo.checks_open
-        M.DialogSizes.sizes = state.dialogs || ({}) }
-    property string viewsArrangement: arrangementInfo.views || "side"
-    onWidthChanged: arrangeTimer.restart()
-    onHeightChanged: arrangeTimer.restart()
-    onToolbarModeChanged: arrangeTimer.restart()
-    Timer { id: arrangeTimer; interval: Theme.motion.NORMAL; onTriggered: root.arrange() }
-    // ui/window.py _arrange: what the window should be for its size; said, with its Undo for a few seconds, when the
-    // program moved something (Daniel: nothing changes by surprise). D23.
-    property var shapePins: ({})
-    property var arrangeUndo: null
-    Timer { id: arrangeUndoTimer; interval: 15000; onTriggered: root.arrangeUndo=null }
-    function arrange() {
-        if(fileOpen || cleanScreen) return
-        const was=arrangementInfo, before=was.shape ? workspace.snapshot() : null
-        const next=shell.layoutFor(width,height,phase,{previous:was,toolbar:toolbarMode==="icons" ? "icons" : "text",needs:phaseHeader.layoutNeeds,columns:[workspace.leftExtent,workspace.rightExtent],checks:workspace.bottomExtent,pins:shapePins[was.shape || ""] || {}})
-        let remembered=false
-        if(next.shape!==was.shape) {
-            if(was.shape) shapeLayouts[was.shape]=before
-            if(shapeLayouts[next.shape]) { workspace.put(shapeLayouts[next.shape]); remembered=true; sideProject(next.panels,false) }
-            else {
-                sideProject(next.panels,true)
-                checks.opened=next.checks_open
-                workspace.selectPanel("properties")
-            }
-        } else {
-            if(next.checks_open!==was.checks_open) checks.opened=next.checks_open
-            if(next.panels!==was.panels) sideProject(next.panels,true)
-        }
-        arrangementInfo=next
-        workspace.arrangementChanged()
-        if(was.shape) {
-            const said=shell.arrangedSay(was,next,remembered)
-            if(said.fields.length || remembered) { arrangeUndo={before:before,was:was,fields:said.fields}; arrangeUndoTimer.restart() }
-        }
-    }
-    // R549: the side of Project follows the room. A window too narrow for two columns has it as a tab beside Properties
-    // on the right; once there is room again it goes back to the left (`back`), also within one shape: «medium» goes
-    // from 800 px to well past NARROW, and Niri opens a window at half the laptop's screen (800 x 828) and widens it
-    // there, where the side was set only when the shape changed and Project stayed behind Properties. A card on the
-    // bottom or floating is the user's and stays.
-    function sideProject(panels, back) {
-        if(panels==="together" && project.zone==="left") project.zone="right"
-        else if(back && panels==="apart" && project.zone==="right") project.zone="left"
-        workspace.arrangementChanged()
-    }
-    function undoArrange() {
-        if(!arrangeUndo) return
-        const undo=arrangeUndo
-        arrangeUndo=null; arrangeUndoTimer.stop()
-        const pins=Object.assign({},shapePins)
-        pins[arrangementInfo.shape]=shell.arrangePinned(pins[arrangementInfo.shape] || {},undo.was,undo.fields)
-        shapePins=pins
-        workspace.put(undo.before)
-        arrangementInfo=Object.assign({},undo.was,{shape:arrangementInfo.shape})
-        arrange()
-        arrangeUndo=null
-        shell.arrangeBack()
-    }
-    property string inspectorTitle: phase==="plant" ? L.plant : phase==="report" ? L.deliverables : ["production","consumption","economics"].includes(phase) ? L.data : L.properties
-    function showPhase(value) { if(typeof motion!=="undefined" && motion) motion.phase(value, phase, fileOpen); else { fileOpen=false; phase=value } }
-    function openObjects() { if (objectPicker.visible) objectPicker.close(); else objectPicker.openFrom(phaseHeader.objectTool) }
-    function pickHelp() { helpPicker.visible=true }
-    function helpAt(x,y) {
-        let p=workspace.mapFromItem(helpPicker,x,y), node=workspace, hit=workspace.childAt(p.x,p.y)
-        while(hit) { p=hit.mapFromItem(node,p.x,p.y); node=hit; hit=node.childAt(p.x,p.y) }
-        helpFrom(node, workspace)
-    }
-    // R597: the help key, the help of what has the keyboard (a field's own, else its section's), in its bubble; nothing with a
-    // help under the focus: the phase's, on the card's «?» (or the status bar's «Aiuto» when the card is closed)
-    function contextHelp() { helpFrom(activeFocusItem, null) }
-    function helpFrom(node, stop) {
-        for (; node && node!==stop; node=node.parent) {
-            const key=typeof node.helpId==="string" ? node.helpId : ""
-            if(key) { M.Help.show(key, node.helpAnchor || node); return }
-        }
-        const mark=properties.helpAnchor
-        const card=mark.visible ? mark : statusHelpButton
-        M.Help.show(card===mark ? mark.helpKey : "phase."+root.phase, card)
-    }
-    function northUp() { if(planItem && planItem.northUp) planItem.northUp() }
-    property bool toolsShown: true
-    M.Menu {
-        id: titleMenu; objectName: "cardTitleMenu"
-        Repeater { model: workspace.panels
-            M.MenuItem { required property var modelData; text: modelData.title; checkable: true
-                checked: modelData.opened && modelData.phaseAllowed; enabled: modelData.phaseAllowed
-                onTriggered: { modelData.opened=!modelData.opened; if(modelData.opened) workspace.selectPanel(modelData.panelId); else workspace.arrangementChanged() } }
-        }
-        M.MenuItem { text: L.tools; checkable: true; checked: root.toolsShown; onTriggered: root.toolsShown=!root.toolsShown }
-    }
-    // R375: the picker of 3D objects hangs from its tool button (PhaseHeader.objectTool); the command toggles it
-    ObjectPicker { id: objectPicker; objectName: "objectPicker"; parent: phaseHeader }
-    function cyclePhase(delta) {
-        const ids=shell.phases.map(p => p.id)
-        showPhase(ids[(ids.indexOf(phase)+delta+ids.length)%ids.length])
-    }
-    function runCommand(command) {
-        if(command==="tool_select") planItem.tool="select"
-        else if(command==="tool_building" || command==="rectangle") planItem.tool="rectangle"
-        // R538: on the view that has the focus, the plan or the 3D view, never on both
-        else if(command==="fit" || command==="zoom_in" || command==="zoom_out") {
-            const scene=sceneLoader.item && sceneLoader.item.visible && sceneLoader.item.activeFocus ? sceneLoader.item : null
-            if(command==="fit") { if(scene) scene.frameSelection(); else planItem.fit() }
-            else if(scene) scene.zoomBy(command==="zoom_in" ? 1 : -1)
-            else planItem.zoom*=command==="zoom_in" ? 1.2 : 1/1.2
-        }
-        else if(command==="view_plan") viewMode=viewMode==="plan" ? "both" : "plan"
-        else if(command==="view_3d") viewMode=viewMode==="3d" ? "both" : "3d"
-        else if(command==="view_both") viewMode="both"
-        else if(command==="panel_help") helpOpen=!helpOpen
-        else if(command==="side_left") workspace.toggleEdge("left")         // R549: Ctrl+B, the left side as in VS Code
-        else if(command.startsWith("panel_")) workspace.togglePanel(command.substring(6))
-        else if(command==="default_layout") workspace.restore()
-        else if(command==="clean_screen") {
-            if(!cleanScreen) { cleanLayout=workspace.snapshot(); workspace.panels.forEach(p=>p.opened=false); cleanScreen=true }
-            else { cleanScreen=false; workspace.put(cleanLayout); arrangeTimer.restart() }
-            workspace.arrangementChanged()
-        }
-        else if(command==="next_phase") cyclePhase(1)
-        else if(command==="previous_phase") cyclePhase(-1)
-        else if(command==="preferences") fileOpen=true
-        else if(command==="toolbar_text") toolbarMode=toolbarMode==="icons" ? "auto" : "icons"
-        else if(command==="focus_checks") { checks.opened=true; workspace.selectPanel("checks") }
-          else if(command==="focus_properties") { properties.opened=true; workspace.selectPanel("properties"); properties.forceActiveFocus() }
-        else if(command==="assistant") helpOpen=!helpOpen
-        else if(command==="context_help") contextHelp()
-        else if(command==="menu_bar") menuOpen=!menuOpen
-    }
-    // A little window of a page that stays open beside the work takes Esc for itself.
-    property bool escTaken: false
-    Shortcut { sequence: "Esc"; enabled: !root.escTaken; onActivated: { if(M.Help.close()) return; if(root.fileOpen) root.fileOpen=false; else if(root.menuOpen && !root.menuAlways) { root.menuOpen=false; root.returnFocus() } else { root.helpOpen=false; workspace.cancelDrag(); shell.escape() } } }
@@ -349,7 +19,12 @@
-        model: shell.keyCommands
-        delegate: Item {
-            required property var modelData
-            Shortcut {
-                sequences: modelData.keys
-                enabled: !modelData.keys.some(k => k.length===1) || !root.activeFocusItem || root.activeFocusItem.cursorPosition===undefined
-                onActivated: shell.trigger(modelData.id)
+        model: ["minimize", "maximize", "close"]
+        C.Button {
+            required property string modelData
+            objectName: "frame_" + modelData
+            readonly property string accessibleName: Theme.tr(modelData === "minimize" ? "Minimize" : modelData === "maximize" ? "Maximize or restore" : "Close")
+            text: accessibleName
+            Accessible.name: accessibleName
+            onClicked: {
+                if (!root.controller) return
+                if (modelData === "close") root.controller.request_close()
+                else if (modelData === "minimize") root.controller.frameController.minimize()
+                else root.controller.frameController.maximize()
@@ -359,842 +33,0 @@
-    header: Column {
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        spacing: 0
-        Row {
-            id: menus; objectName: "altMenuBar"
-            height: root.menuOpen ? Theme.size.CONTROL : 0
-            visible: height>0; clip: true
-            Behavior on height { NumberAnimation { duration: Theme.motion.NORMAL; easing.type: Theme.motion.EASE } }
-            x: Theme.layout.EDGE
-            Repeater {
-                id: menuEntries
-                model: shell.menus
-                M.Button {
-                    id: menuButton
-                    required property var modelData
-                    required property int index
-                    objectName: "mainMenu_"+index
-                    readonly property bool menuOpened: menuPopup.visible
-                    text: modelData.title; flat: true
-                    active: activeFocus || menuPopup.visible
-                    Keys.onRightPressed: root.focusMenu(index+1)
-                    Keys.onLeftPressed: root.focusMenu(index-1)
-                    Keys.onDownPressed: menuPopup.open()
-                    Keys.onReturnPressed: menuPopup.open()
-                    Keys.onEnterPressed: menuPopup.open()
-                    // R475: a second click on the same title closes its menu; passing over the next title while a
-                    // menu is open opens that one, as in a menu bar.
-                    onClicked: menuPopup.visible ? menuPopup.close() : menuPopup.open()
-                    onHoveredChanged: if (hovered && root.barMenu && root.barMenu !== menuPopup && root.barMenu.visible) menuPopup.open()
-                    Shortcut { sequence: "Alt+"+menuButton.modelData.mnemonic
-                        onActivated: { root.menuOpen=true; menuPopup.open() }
-                        // Two menus with one letter (Varianti, Aiuto): each press goes to the next, as in a menu bar.
-                        onActivatedAmbiguously: { root.menuOpen=true; menuPopup.open() } }
-                    M.Menu {
-                        id: menuPopup; y: menuButton.height
-                        objectName: "mainMenuPopup_" + menuButton.index
-                        // a press on its own title is the title's: it closes the menu by the click above
-                        closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent
-                        onAboutToShow: { if (root.barMenu && root.barMenu !== menuPopup) root.barMenu.close(); root.barMenu = menuPopup }
-                        onClosed: if (root.barMenu === menuPopup) root.barMenu = null
-                        Repeater {
-                            model: menuButton.modelData.commands
-                            M.MenuItem { required property var modelData
-                                text: modelData.text; shortcutText: modelData.keys.join(", "); tip: modelData.tip; enabled: modelData.enabled && shell.commandEnabled[modelData.id]!==false
-                                // R646: Full screen says it is on with the check of the menus
-                                // (not checkable: a click would break the binding; the window's state says it)
-                                checked: modelData.id==="fullscreen" && root.visibility===Window.FullScreen
-                                onTriggered: { shell.trigger(modelData.id); root.menuOpen=root.menuAlways } }
-                        }
-                        Instantiator {
-                            model: menuButton.modelData.submenus
-                            delegate: M.Menu {
-                                required property var modelData
-                                title: modelData.title
-                                Repeater { model: modelData.commands
-                                    M.MenuItem { required property var modelData
-                                        text: modelData.text; shortcutText: modelData.keys.join(", "); tip: modelData.tip; enabled: modelData.enabled && shell.commandEnabled[modelData.id]!==false
-                                        onTriggered: { shell.trigger(modelData.id); root.menuOpen=root.menuAlways } }
-                                }
-                            }
-                            onObjectAdded: (index, object) => menuPopup.insertMenu(index+3,object)
-                            onObjectRemoved: (index, object) => menuPopup.removeMenu(object)
-                        }
-                    }
-                }
-            }
-        }
-        PhaseHeader {
-            id: phaseHeader; objectName: "phaseBar"
-            width: root.width-2*Theme.layout.EDGE; x: Theme.layout.EDGE
-            phase: root.phase; fileOpen: root.fileShown; dirty: root.projectDirty
-            leavingPhase: root.leavingPhase
-            trailingSource: root.partSources[root.phase+"Trailing"] || ""
-            trailingCanMove: views.shown         // R553: above the views when the bar has no room; no views, it stays
-            onLayoutNeedsChanged: arrangeTimer.restart()
-            selectedTool: root.planItem ? root.planItem.tool : ""
-            barVisible: !root.fileShown && !root.cleanScreen && root.toolbarPosition==="top" && root.toolsShown
-            barMode: root.toolbarMode==="auto" ? (root.arrangementInfo.bar || (root.height < shell.metrics.lowWindow ? "beside" : "under")) : root.toolbarMode
-            onPhaseChosen: phase => root.showPhase(phase)
-            onFileRequested: root.fileOpen=!root.fileOpen
-        }
-    }
-    Item {
-        id: sideTools; visible: root.toolbarPosition==="left" && !root.fileShown && !root.cleanScreen && root.toolsShown
-        // Native QToolBar: 33 px buttons and 2 px padding, no surrounding card.
-        property real buttonExtent: Theme.icon.BAR+2*Theme.space.XS+3
-        x: 0; y: 0; width: buttonExtent+2*Theme.space.XXS
-        height: parent.height
-        Flickable { anchors.fill: parent; anchors.margins: Theme.space.XXS; contentHeight: sideColumn.height; clip: true
-            Column { id: sideColumn; spacing: Theme.space.XXS
-                // Built only while the tools stand on the left (06/11/2026): hidden, they were rebuilt at every phase.
-                Repeater { model: sideTools.visible ? shell.phases.find(p=>p.id===root.phase).groups : []
-                    Column { required property var modelData; spacing: Theme.space.XXS
-                        Repeater { model: modelData.tools
-                            Loader {
-                                id: sideLoader
-                                required property var modelData
-                                property var family: [modelData].concat(modelData.more)
-                                property var face: !modelData.fixed ? (family.find(t=>phaseHeader.toolMatches(t.command)) || modelData) : modelData
-                                sourceComponent: modelData.more.length ? sideSplit : sidePlain
-                                Component {
-                                    id: sidePlain
-                                    PhaseToolButton {
-                                        objectName: "sideTool_"+sideLoader.modelData.command
-                                        mode: "icons"; width: sideTools.buttonExtent; height: width
-                                        text: sideLoader.face.label
-                                        iconName: sideLoader.face.icon; tip: sideLoader.face.tip
-                                        enabled: sideLoader.face.enabled && shell.commandEnabled[sideLoader.face.command]!==false
-                                        active: phaseHeader.toolMatches(sideLoader.face.command)
-                                        onClicked: shell.trigger(sideLoader.face.command)
-                                    }
-                                }
-                                Component {
-                                    id: sideSplit
-                                    PhaseSplitButton {
-                                        objectName: "sideTool_"+sideLoader.modelData.command
-                                        mode: "icons"; width: sideTools.buttonExtent; height: width; stripWidth: Theme.space.M
-                                        text: sideLoader.face.label
-                                        iconName: sideLoader.face.icon; tip: sideLoader.face.faceTip
-                                        stripTip: sideLoader.modelData.stripTip
-                                        enabled: sideLoader.family.some(t=>t.enabled)
-                                        mainEnabled: sideLoader.face.enabled && shell.commandEnabled[sideLoader.face.command]!==false
-                                        active: phaseHeader.toolMatches(sideLoader.face.command)
-                                        stripActive: sideLoader.family.some(t=>t.command!==sideLoader.face.command && phaseHeader.toolMatches(t.command))
-                                        model: sideLoader.family
-                                        onClicked: shell.trigger(sideLoader.face.command)
-                                        onChosen: index=>shell.trigger(sideLoader.family[index].command)
-                                    }
-                                }
-                            }
-                        }
-                        Item { width: sideTools.buttonExtent; height: Theme.space.S
-                            Rectangle { anchors.centerIn: parent; width: parent.width-2*Theme.space.XS; height: Theme.line.HAIR; color: Theme.colors.line_soft }
-                        }
-                    }
-                }
-            }
-        }
-    }
-    Item {
-        id: workspace
-        objectName: "workspace"
-        anchors.fill: parent; anchors.leftMargin: Theme.layout.EDGE+(sideTools.visible ? sideTools.width : 0); anchors.rightMargin: Theme.layout.EDGE
-        // R645: no gap at the foot: the bar under the cards keeps its words and signs as far from the cards above as
-        // from the window's foot (its own half height)
-        anchors.topMargin: Theme.layout.GAP; anchors.bottomMargin: 0
-        visible: !root.fileShown
-        focus: true
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        property real leftExtent: shell.metrics.leftWidth
-        property real rightExtent: shell.metrics.rightWidth
-        property real bottomExtent: shell.metrics.checksHeight
-        property int revision: 0
-        readonly property bool phaseTransition: root.leavingPhase!==""
-        property var phaseSlots: ({})
-        property var phaseCards: ({})
-        function rememberPhase() {
-            // Snapshot before changing the phase: retiring a card must not slide its neighbours under it.
-            const slots={}, cards={}
-            for(const zone of ["left","right","bottom","center"]) slots[zone]=slot(zone)
-            if(!has("left")) delete slots.left
-            for(const card of panels) if(card.visible) cards[card.panelId]=true
-            phaseSlots=slots; phaseCards=cards
-        }
-        property bool settling: false
-        property var panels: [project, properties, checks]
-        property var selected: ({left:"project",right:"properties",bottom:"checks"})
-        property string draggedPanel: ""
-        property point dragStart
-        property point dragOrigin
-        property string candidate: ""
-        property string targetZone: ""
-        property bool grouping: false
-        // Each zone is a line of slices: "*" the cards in tabs, any other a card with a slice of its own (ui/dock_motion.py).
-        property var stacks: ({left:[],right:[],bottom:[]})
-        property var weights: ({})
-        property var dragTarget: null
-        function stackedHere(panel) { return (stacks[panel.zone] || []).includes(panel.panelId) }
-        function tabMembers(zone) { const r=revision; return members(zone).filter(p=>!(stacks[zone] || []).includes(p.panelId)) }
-        // A tab joins the shared group, replacing a standalone slice if necessary.
-        // The preview and the committed topology use exactly the same operation.
-        function tabLine(line, anchor) {
-            return line.includes("*") ? line.filter(id=>id!==anchor) : line.map(id=>id===anchor ? "*" : id)
-        }
-        function sliceList(zone, target=dragTarget) {
-            const r=revision
-            const here=panels.filter(p=>p && p.opened && p.phaseAllowed && p.zone===zone && (!target || p.panelId!==draggedPanel))
-            const ids=here.map(p=>p.panelId), own=(stacks[zone] || []).filter(id=>ids.includes(id))
-            let line=(stacks[zone] || []).filter(id=>id==="*" || ids.includes(id))
-            const tabs=ids.filter(id=>!own.includes(id))
-            if(!line.includes("*") && tabs.length) line=["*"].concat(line)
-            if(line.includes("*") && !tabs.length) line=line.filter(id=>id!=="*")
-            if(target && target.zone===zone && target.where==="tab") line=tabLine(line,target.anchor)
-            if(target && target.zone===zone && target.where!=="tab") {
-                let at=line.length
-                if(target.anchor) { const key=line.includes(target.anchor) ? target.anchor : "*"; const i=line.indexOf(key); if(i>=0) at=target.where==="before" ? i : i+1 }
-                line=line.slice(0,at).concat([draggedPanel]).concat(line.slice(at))
-            }
-            return line
-        }
-        function sliceRect(zone, key, target=dragTarget) {
-            const line=sliceList(zone,target), whole=slot(zone,target), i=line.indexOf(key)
-            if(i<0) return whole
-            const across=zone==="bottom", gap=Theme.layout.GAP
-            const room=(across ? whole.width : whole.height)-gap*(line.length-1)
-            const sum=line.reduce((n,id)=>n+(weights[id] || 1),0)
-            let at=0
-            for(let k=0;k<i;k++) at+=Math.round(room*(weights[line[k]] || 1)/sum)+gap
-            const size=i===line.length-1 ? room+gap*(line.length-1)-at : Math.round(room*(weights[key] || 1)/sum)
-            return across ? Qt.rect(whole.x+at,whole.y,size,whole.height) : Qt.rect(whole.x,whole.y+at,whole.width,size)
-        }
-        function place(panel) { return sliceRect(panel.zone,stackedHere(panel) ? panel.panelId : "*") }
-        function snapshot() { return {stacks:JSON.parse(JSON.stringify(stacks)),weights:Object.assign({},weights),left:leftExtent,right:rightExtent,bottom:bottomExtent,selected:Object.assign({},selected),view:root.viewMode,
-            panels:panels.map(p=>({id:p.panelId,zone:p.zone,opened:p.opened,x:p.floatX,y:p.floatY,width:p.floatWidth,height:p.floatHeight}))} }
-        function put(state, animate=true) { if(!state) return; settling=animate; stacks=state.stacks || {left:[],right:[],bottom:[]}; weights=state.weights || {}; leftExtent=state.left;rightExtent=state.right;bottomExtent=state.bottom;selected=state.selected;root.viewMode=state.view
-            state.panels.forEach(s=>{ const p=panels.find(p=>p.panelId===s.id);if(!p) return;p.zone=s.zone;p.opened=s.opened;p.floatX=s.x;p.floatY=s.y;p.floatWidth=s.width;p.floatHeight=s.height })
-            arrangementChanged(); if(animate) settleTimer.restart(); else settleTimer.stop() }
-        signal arrangementChanged()
-        onArrangementChanged: revision++
-        function members(zone) { const r=revision; return panels.filter(p => p && p.opened && p.phaseAllowed && p.zone===zone) }
-        function has(zone, target=dragTarget) { return sliceList(zone,target).length>0 }
-        function activePanel(zone) { const list=tabMembers(zone); return list.some(p => p.panelId===selected[zone]) ? selected[zone] : list.length ? list[0].panelId : "" }
-        function slot(zone, target=dragTarget) {
-            if(phaseTransition && phaseSlots[zone]) return phaseSlots[zone]
-            // Whole pixels: the 3D renders to a texture, and a texture at a fraction is resampled and blurred.
-            const l=has("left",target) ? Math.round(Math.min(leftExtent,width*0.32)) : 0
-            const r=has("right",target) ? Math.round(Math.max(root.panelMinimum,Math.min(rightExtent,width*0.34))) : 0
-            const b=has("bottom",target) ? Math.round(Math.min(bottomExtent,height*0.48)) : 0
-            const lg=l>0 ? Theme.layout.GAP : 0, rg=r>0 ? Theme.layout.GAP : 0, bg=b>0 ? Theme.layout.GAP : 0
-            if(zone==="left") return Qt.rect(0,0,l,height-b-bg)
-            if(zone==="right") return Qt.rect(width-r,0,r,height)
-            if(zone==="bottom") return Qt.rect(0,height-b,width-r-rg,b)
-            return Qt.rect(l+lg,0,width-l-lg-r-rg,height-b-bg)
-        }
-        function selectPanel(id) { const p=panels.find(p => p.panelId===id); const next=Object.assign({},selected); next[p.zone]=id; selected=next; arrangementChanged() }
-        function togglePanel(id) { const p=panels.find(p => p.panelId===id); if(p) { if(p.opened && !p.selected) selectPanel(id); else p.opened=!p.opened; if(p.opened) selectPanel(id); arrangementChanged() } }
-        // R549 (Daniel 08/11/2026, as VS Code): each button of the status bar is a side, the left, the bottom, the right,
-        // whatever cards stand there; its picture always says the truth. Shown, it hides all the cards of its side,
-        // a group of tabs as a whole (the tab in front is kept in `selected`); the side empty, it brings back the
-        // cards it hid last, there, and when it never hid any the card of that side at the first start. One card
-        // alone is closed by its X or from the Panels menu, by its name. Before, the bottom button took the cards of
-        // the right side too, and Project moved to the right answered to the left one.
-        property var collapsedEdges: ({})
-        readonly property var homeCards: ({left:"project",bottom:"checks",right:"properties"})
-        function toggleEdge(zone) {
-            const here=panels.filter(p=>p.opened && p.phaseAllowed && !p.floating && p.zone===zone)
-            if(here.length) { collapsedEdges[zone]=here.map(p=>p.panelId); here.forEach(p=>p.opened=false) }
-            else {
-                // hidden by this button and not opened elsewhere since; when none is left, the side's own card
-                let back=(collapsedEdges[zone] || []).map(id=>panels.find(p=>p.panelId===id)).filter(p=>p && !p.opened)
-                if(!back.length) back=panels.filter(p=>p.panelId===homeCards[zone])
-                back.forEach(p=>{ if(p.zone!==zone) { unstack(p.panelId); p.zone=zone; settling=true; settleTimer.restart() } p.opened=true })
-                if(back.length===1) selectPanel(back[0].panelId)
-            }
-            arrangementChanged()
-        }
-        function unstack(id) {
-            const next=Object.assign({},stacks)
-            for(const zone of Object.keys(next)) next[zone]=(next[zone] || []).filter(x=>x!==id)
-            stacks=next
-        }
-        // What a side's button says: the cards there now, or the ones it would bring back
-        function edgeCards(zone) {
-            const r=revision, shown=panels.filter(p=>p.opened && p.phaseAllowed && !p.floating && p.zone===zone)
-            if(shown.length) return {shown:true,titles:shown.map(p=>p.title)}
-            let back=(collapsedEdges[zone] || []).map(id=>panels.find(p=>p.panelId===id)).filter(p=>p && !p.opened)
-            if(!back.length) back=panels.filter(p=>p.panelId===homeCards[zone])
-            return {shown:false,titles:back.map(p=>p.title)}
-        }
-        function restore() {
-            if(layoutUndo.running && previousLayout) { layoutUndo.stop(); put(previousLayout); previousLayout=null; shell.layoutRestored(true); return }
-            previousLayout=snapshot(); layoutUndo.restart(); cancelDrag()
-            root.cleanScreen=false; root.shapeLayouts={}; root.shapePins={}; stacks={left:[],right:[],bottom:[]}; weights={}
-            settling=true; project.zone="left"; properties.zone="right"; checks.zone="bottom"
-            panels.forEach(p => p.opened=true)
-            leftExtent=shell.metrics.leftWidth; rightExtent=shell.metrics.rightWidth; bottomExtent=shell.metrics.checksHeight
-            selected={left:"project",right:"properties",bottom:"checks"}; arrangementChanged(); settleTimer.restart()
-            shell.layoutRestored(false)
-        }
-        property var previousLayout: null
-        Timer { id: layoutUndo; interval: 15000; onTriggered: workspace.previousLayout=null }
-        function floatPanel(id) { const p=panels.find(p => p.panelId===id); p.floatX=p.x; p.floatY=p.y; p.floatWidth=p.width; p.floatHeight=p.height; p.zone="floating"; arrangementChanged() }
-        function beginDrag(panel, pos) {
-            if(landing) completeLanding()
-            settling=false; dragTarget=null; ghostReady=false; panel.frozen=Qt.rect(panel.x,panel.y,panel.width,panel.height)
-            // Hit targets stay where they were when picked up; reflow must not retarget the same pointer.
-            const areas={}
-            for(const card of panels) areas[card.panelId]=Qt.rect(card.x,card.y,card.width,card.height)
-            dragAreas=areas
-            draggedPanel=panel.panelId; dragStart=pos; dragOrigin=Qt.point(panel.x,panel.y)
-            ghost.opacity=0.94
-            ghost.x=panel.x; ghost.y=panel.y; ghost.width=panel.width; ghost.height=panel.height; ghost.title=panel.title
-            ghostPicture.sourceItem=panel.faceItem; ghostPicture.scheduleUpdate()
-            candidate=""; targetZone=""
-        }
-        // R504, the zones (docs/studio/36-aggancio-schede.md). A band `band` wide along the workspace's left, right
-        // and bottom sides: inside it the nearest side wins, whatever the half of the window (Daniel: «nell'ultimo
-        // centimetro in basso deve preferire la parte bassa»); a card of that side lying under the point takes the
-        // new one beside itself, by the half of the point along the side. Elsewhere, a card under the point takes it
-        // in its own column or row, before or after itself by the half of the point; a tab behind it never by
-        // default (R317, R527: Daniel, «mi propone di sovrapporre le schede tra di loro anche se non premo la
-        // scorciatoia»): only with Alt held, and then the middle third is the tab, the first and last thirds before
-        // and after it. Over the centre: nothing, it floats.
-        readonly property real band: Theme.space.XXXL
-        readonly property real inertia: Theme.space.M
-        property var dragAreas: ({})
-        function hitRect(panel) { return draggedPanel && dragAreas[panel.panelId] ? dragAreas[panel.panelId] : Qt.rect(panel.x,panel.y,panel.width,panel.height) }
-        function panelAt(pos, zone) {
-            return panels.find(p => {
-                if(p.panelId===draggedPanel || !p.visible || p.floating || (zone && p.zone!==zone)) return false
-                const r=hitRect(p)
-                return zone==="bottom" ? pos.x>=r.x && pos.x<=r.x+r.width
-                    : zone ? pos.y>=r.y && pos.y<=r.y+r.height
-                    : pos.x>=r.x && pos.x<=r.x+r.width && pos.y>=r.y && pos.y<=r.y+r.height
-            })
-        }
-        function targetAt(pos) {
-            const sides=[[pos.x,"left"],[width-pos.x,"right"],[height-pos.y,"bottom"]].sort((a,b)=>a[0]-b[0])
-            if(sides[0][0]<band) {
-                const zone=sides[0][1], there=panelAt(pos,zone)
-                if(!there) return {zone:zone,anchor:"",where:"after"}
-                const r=hitRect(there), share=zone==="bottom" ? (pos.x-r.x)/Math.max(1,r.width) : (pos.y-r.y)/Math.max(1,r.height)
-                return {zone:zone,anchor:there.panelId,where:share<0.5 ? "before" : "after"}
-            }
-            const hit=panelAt(pos,"")
-            if(hit) {
-                const r=hitRect(hit), share=hit.zone==="bottom" ? (pos.x-r.x)/Math.max(1,r.width) : (pos.y-r.y)/Math.max(1,r.height)
-                if(!root.altHeld) return {zone:hit.zone,anchor:hit.panelId,where:share<0.5 ? "before" : "after",card:true}
-                return {zone:hit.zone,anchor:hit.panelId,where:share<1/3 ? "before" : share>2/3 ? "after" : "tab",card:true}
-            }
-            return {zone:"floating",anchor:"",where:"after"}
-        }
-        function sameTarget(a, b) { return !!a && !!b && a.zone===b.zone && a.anchor===b.anchor && a.where===b.where }
-        // Inertia (R317 of the Widgets): the zone the pointer is in holds until the pointer is `inertia` inside the
-        // next one, so the answer does not hop at a boundary.
-        function settledTarget(pos) {
-            const wanted=targetAt(pos), here=pendingTarget
-            if(!here || sameTarget(wanted,here) || pos.x<0 || pos.y<0 || pos.x>width || pos.y>height) return wanted
-            for(const d of [[inertia,0],[-inertia,0],[0,inertia],[0,-inertia],
-                            [inertia,inertia],[inertia,-inertia],[-inertia,inertia],[-inertia,-inertia]]) {
-                const probe=Qt.point(Math.max(0,Math.min(width,pos.x+d[0])),Math.max(0,Math.min(height,pos.y+d[1])))
-                if(sameTarget(targetAt(probe),here)) return here
-            }
-            return wanted
-        }
-        property point dragAt
-        function moveDrag(pos) {
-            // The carried card is at the pointer at once; the zones answer after the dwell, nothing else is laid out.
-            ghost.x=Math.max(0,Math.min(width-Theme.size.PANEL_MIN,dragOrigin.x+pos.x-dragStart.x))
-            ghost.y=Math.max(0,Math.min(height-Theme.size.CONTROL,dragOrigin.y+pos.y-dragStart.y))
-            dragAt=pos
-            aim(settledTarget(pos))
-        }
-        // Alt down or up with the mouse still: the target where the pointer is, at once (no inertia: the key is
-        // a choice, not a boundary crossed by the hand).
-        function retarget() { if(draggedPanel) aim(targetAt(dragAt)) }
-        function aim(target) {
-            const name=target.zone+"|"+target.anchor+"|"+target.where
-            if(candidate!==name) {
-                candidate=name; pendingTarget=target
-                // The outline answers at once; the dwell brings the drop zone and the room made by the others.
-                if(target.zone==="floating") hint.hide(); else hint.show(previewRect(target))
-                if(Theme.reducedMotion) acceptTarget(); else dwell.restart()
-            }
-        }
-        property var pendingTarget: null
-        // Both signals promise the exact projected layout, including the space freed at the origin.
-        function previewRect(target) {
-            if(target.where==="tab") return sliceRect(target.zone,"*",target)
-            return sliceRect(target.zone,draggedPanel,target)
-        }
-        function titleMenuAt(x,y) { titleMenu.popup(workspace,x,y) }
-        function finishDrag() {
-            if(!draggedPanel || landing) return
-            // Commit the target belonging to the single displayed promise, never a fresh pointer hit.
-            const p=panels.find(p => p.panelId===draggedPanel), target=hint.shown ? pendingTarget : dragTarget || pendingTarget
-            settling=true; landing=true; p.floatX=ghost.x; p.floatY=ghost.y; p.floatWidth=ghost.width; p.floatHeight=ghost.height
-            const next=Object.assign({},stacks)
-            for(const zone of Object.keys(next)) next[zone]=(next[zone] || []).filter(id=>id!==p.panelId)
-            if(target && target.zone!=="floating") {
-                const zone=target.zone
-                if(target.where==="tab") {
-                    next[zone]=tabLine(next[zone] || [],target.anchor)
-                    const chosen=Object.assign({},selected); chosen[zone]=p.panelId; selected=chosen
-                }
-                else {
-                    let line=sliceList(zone).filter(id=>id!==p.panelId)
-                    let at=line.length
-                    if(target.anchor) { const key=line.includes(target.anchor) ? target.anchor : "*"; const i=line.indexOf(key); if(i>=0) at=target.where==="before" ? i : i+1 }
-                    next[zone]=line.slice(0,at).concat([p.panelId]).concat(line.slice(at))
-                }
-                p.zone=zone
-            } else p.zone="floating"
-            stacks=next
-            // Commit the topology under the carried picture; show the real card only at arrival.
-            dragTarget=null; pendingTarget=null; dwell.stop(); hint.hide()
-            arrangementChanged()
-            landingRect=p.floating ? Qt.rect(p.floatX,p.floatY,p.floatWidth,p.floatHeight) : place(p)
-            if(Theme.reducedMotion) completeLanding(); else landingFlight.start()
-            settleTimer.restart()
-        }
-        property bool landing: false
-        property rect landingRect
-        function completeLanding() {
-            if(!landing) return
-            landingFlight.stop()
-            const p=panels.find(p=>p.panelId===draggedPanel)
-            p.frozen=landingRect
-            landing=false
-            cancelDrag()
-        }
-        SequentialAnimation {
-            id: landingFlight
-            ParallelAnimation {
-                NumberAnimation { target: ghost; property: "x"; to: workspace.landingRect.x; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-                NumberAnimation { target: ghost; property: "y"; to: workspace.landingRect.y; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-                NumberAnimation { target: ghost; property: "width"; to: workspace.landingRect.width; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-                NumberAnimation { target: ghost; property: "height"; to: workspace.landingRect.height; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-                NumberAnimation { target: ghost; property: "opacity"; to: 1; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-            }
-            ScriptAction { script: workspace.completeLanding() }
-        }
-        Connections { target: Theme; function onReducedMotionChanged() { if(Theme.reducedMotion) workspace.completeLanding() } }
-        function cancelDrag() { if(landing) { completeLanding(); return }; draggedPanel=""; candidate=""; targetZone=""; grouping=false; dragTarget=null; pendingTarget=null; ghostReady=false; dwell.stop(); hint.hide() }
-        property bool ghostReady: false
-        function acceptTarget() {
-            if(!pendingTarget || landing) return
-            if(!dragTarget || dragTarget.zone==="floating") dropZone.jumpTo(hint.shown ? Qt.rect(hint.x,hint.y,hint.width,hint.height) : Qt.rect(ghost.x,ghost.y,ghost.width,ghost.height))
-            hint.hide()
-            settling=true; dragTarget=pendingTarget; targetZone=pendingTarget.zone; grouping=pendingTarget.where==="tab"
-        }
-        Timer { id: dwell; interval: Theme.motion.DWELL; onTriggered: workspace.acceptTarget() }
-        Timer { id: settleTimer; interval: Theme.motion.CAREFUL; onTriggered: workspace.settling=false }
-        DockPanel { id: project; objectName: "leftPanel"; panelId: "project"; zone: "left"; title: L.project; workspace: root.workspaceItem
-            phaseAllowed: root.phase==="model" || root.phase==="plant"
-            phaseLeaving: root.leavingPhase!=="" && !!workspace.phaseCards.project && !phaseAllowed
-            Loader { objectName: "projectPartLoader"; anchors.fill: parent; source: root.partSources.project || "ProjectPanel.qml" } }
-        DockPanel { id: properties; objectName: "rightPanel"; panelId: "properties"; zone: "right"; title: root.inspectorTitle; workspace: root.workspaceItem
-            // R597, R564: the card's own «?», at the right end of its head as the sections' (Card.qml)
-            helpName: "propertiesHelp"; helpShown: root.phase !== "model" || typeof inspectors === "undefined"
-            helpKey: typeof helpBook !== "undefined" && helpBook ? helpBook.cardKey : ""
-            // R625: made again whole if Qt threw the warmed one away half made (M.WholeLoader)
-            Repeater { model: inspectorPhases
-                M.PhaseLoader { objectName: "propertiesPartLoader"; required property string phaseId
-                    anchors.fill: parent
-                    M.PhaseFade { current: root.phase===phaseId; leaving: root.leavingPhase===phaseId; animateEntry: root.leavingPhase!=="" }
-                    shown: root.phase===phaseId
-                    source: root.partSources[phaseId+"_properties"] || root.partSources[phaseId+"Inspector"] || (phaseId==="plant" ? root.partSources.plant : "") || root.partSources.properties || "PropertiesPanel.qml"
-                }
-            } }
-        DockPanel { id: checks; objectName: "checksPanel"; panelId: "checks"; zone: "bottom"; title: checksLoader.item && checksLoader.item.panelTitle!==undefined ? checksLoader.item.panelTitle : L.checks; workspace: root.workspaceItem
-            Loader { id: checksLoader; objectName: "checksPartLoader"; anchors.fill: parent; source: root.partSources.checks || "ChecksPanel.qml"
-                onLoaded: if(!root.partSources.checks) item.phase=Qt.binding(()=>root.phase) } }
-        Rectangle {
-            id: central; objectName: "centralPanel"
-            DockMotion on x { settling: workspace.settling }
-            DockMotion on y { settling: workspace.settling }
-            DockMotion on width { settling: workspace.settling }
-            DockMotion on height { settling: workspace.settling }
-            x: workspace.slot("center").x; y: 0; width: workspace.slot("center").width; height: workspace.slot("center").height
-            radius: Theme.radius.CARD; color: Theme.colors.panel; border.color: Theme.colors.line; clip: true
-            Loader {
-                id: viewsTop
-                objectName: "viewsTrailing"
-                readonly property url part: root.partSources[root.phase+"Trailing"] || ""
-                // R449: a url is never === "" (the band of 56 px stood empty above the views once the bar had no room)
-                active: part.toString() !== "" && views.shown && !phaseHeader.trailingShown && !root.cleanScreen
-                source: active ? part : ""
-                x: Theme.layout.PAD; y: Theme.layout.PAD; width: parent.width - 2 * x
-                // R553: the part's own height when it asks more (the shadows of Production one above the other)
-                height: active ? Math.max(3 * Math.ceil(Theme.measureText("Hg", "secondary").height) + 2 * Theme.space.XS,
-                                          item ? item.implicitHeight : 0) : 0
-            }
-            // A visual helper inside SplitView becomes a pane, even at zero width, with its own handle.
-            M.PhaseFade {
-                target: views
-                current: views.shown
-                leaving: ["model","plant"].includes(root.leavingPhase)
-                retained: true
-            }
-            T.SplitView {
-                id: views; anchors.fill: parent; anchors.margins: Theme.layout.PAD
-                anchors.topMargin: Theme.layout.PAD + (viewsTop.active ? viewsTop.height + Theme.space.S : 0)
-                orientation: root.viewsArrangement==="stacked" ? Qt.Vertical : Qt.Horizontal
-                // r24-fasi (studio 41, S5): the plan and the 3D stay up in the phases that do not show them, under
-                // the page of the phase, not drawn (opacity 0: the scene graph skips them, the 3D does not render) and
-                // out of reach (enabled): made visible again they were laid out, sized and rendered anew, 55 ms of
-                // Modellazione (the 3D's targets at 3200 x 1920 with MSAA)
-                readonly property bool shown: root.phase==="model" || root.phase==="plant"
-                handle: Rectangle { implicitWidth: Theme.space.S; implicitHeight: Theme.space.S; color: Theme.colors.panel }
-                Item {
-                    visible: root.viewMode!=="3d"; T.SplitView.fillWidth: true; T.SplitView.fillHeight: true; T.SplitView.minimumWidth: Theme.size.PANEL_MIN; T.SplitView.minimumHeight: Theme.size.PANEL_MIN
-                    clip: true
-                    // R504: while a card is carried the views keep their size (the room made by the cards clips
-                    // them at natural size): the 3D's buffers are not rebuilt at every target, and they take their place once, at the drop.
-                    DockView { id: planLoader; frozen: workspace.draggedPanel!==""; anchors.fill: !frozen ? parent : null
-                        source: root.planSource.toString() ? root.planSource : "../../../Plan.qml" }
-                    Row {
-                        visible: !root.planSource.toString()
-                        x: Theme.space.M; y: Theme.space.M; spacing: Theme.space.XXS
-                        M.ToolButton { iconName: "plan"; mode: "icons"; tip: L.plan; onClicked: root.viewMode="plan" }
-                        M.ToolButton { iconName: "3d"; mode: "icons"; tip: L.view3d; onClicked: root.viewMode="3d" }
-                        M.ToolButton { iconName: "both"; mode: "icons"; tip: L.both; onClicked: root.viewMode="both" }
-                        M.ToolButton { iconName: "fit"; mode: "icons"; tip: L.fit; onClicked: root.planItem.fit() }
-                    }
-                }
-                Rectangle {
-                    objectName: "view3dHost"; visible: root.viewMode!=="plan" && (root.viewsArrangement!=="one" || root.viewMode==="3d")
-                    T.SplitView.preferredWidth: Math.round(views.width*0.45); T.SplitView.minimumWidth: Theme.size.PANEL_MIN
-                    T.SplitView.preferredHeight: Math.round(views.height/2); T.SplitView.minimumHeight: Theme.size.PANEL_MIN
-                    color: Theme.colors.d3.sky_bottom; radius: Theme.radius.VIEW; clip: true
-                    // r24-fasi: hidden (the plan alone), the 3D keeps its size, so its buffers are not made again
-                    DockView { id: sceneLoader; frozen: workspace.draggedPanel!==""; anchors.fill: !frozen && parent.visible ? parent : null; source: root.view3dSource }
-                    // R598: the views of a phase that does not show them are only transparent: the 3D is told
-                    Binding { target: sceneLoader.item; property: "onShow"; value: views.shown; when: !!sceneLoader.item && sceneLoader.item.onShow !== undefined }
-                    Column { anchors.centerIn: parent; spacing: Theme.space.M; visible: !root.view3dSource.toString()
-                        M.Icon { anchors.horizontalCenter: parent.horizontalCenter; iconName: "3d"; width: Theme.icon.TILE; height: width }
-                        M.CopyLabel { text: L.view3d; textStyle: "title"; anchors.horizontalCenter: parent.horizontalCenter }
-                        M.CopyLabel { text: L.placeholder; textStyle: "description" }
-                    }
-                    M.ToolButton { visible: !root.view3dSource.toString(); x: Theme.space.M; y: Theme.space.M; iconName: "both"; mode: "icons"; tip: L.both; onClicked: root.viewMode="both" }
-                }
-            }
-            // R437: the state of the numbers, the same on every page that shows them. The old ones stay, marked.
-            Rectangle {
-                id: yearBanner; objectName: "yearBanner"; z: 2
-                readonly property var year: shell.yearState
-                M.PhaseFade {
-                    current: ["production","consumption","economics","report"].includes(root.phase) && yearBanner.year.state==="stale"
-                    leaving: ["production","consumption","economics","report"].includes(root.leavingPhase) && yearBanner.year.state==="stale"
-                }
-                x: Theme.layout.PAD; y: Theme.layout.PAD; width: parent.width-2*Theme.layout.PAD
-                height: visible ? Theme.size.CONTROL+2*Theme.space.XS : 0
-                radius: Theme.radius.INNER; color: Theme.colors.select_bg
-                M.CopyLabel { objectName: "yearBannerText"; x: Theme.space.M; width: parent.width-x-yearCompute.width-2*Theme.space.M; anchors.verticalCenter: parent.verticalCenter
-                    text: backend.computing===true ? shell.yearComputing : yearBanner.year.text; elide: Text.ElideRight
-                    M.ToolTip { text: yearBanner.year.text; visible: bannerHover.hovered }
-                    HoverHandler { id: bannerHover } }
-                M.Button { id: yearCompute; objectName: "yearBannerCompute"; text: L.calculate; flat: true; enabled: backend.computing!==true
-                    anchors.right: parent.right; anchors.rightMargin: Theme.space.XS; anchors.verticalCenter: parent.verticalCenter
-                    onClicked: shell.trigger("compute") }
-            }
-            // R625 (the Balance page left empty): a page warmed while hidden and thrown away half made by Qt is made
-            // again, whole, when its phase is shown (M.WholeLoader)
-            Repeater { model: ["production","consumption","economics","report"]
-                M.PhaseLoader { required property string modelData
-                    objectName: "phasePageLoader-" + modelData
-                    anchors.fill: parent; anchors.margins: Theme.layout.PAD
-                    anchors.topMargin: Theme.layout.PAD+(yearBanner.visible ? yearBanner.height+Theme.space.S : 0)
-                    property bool visited: false
-                    M.PhaseFade { current: root.phase===modelData; leaving: root.leavingPhase===modelData }
-                    shown: root.phase===modelData
-                    onShownChanged: if(shown) visited=true
-                    wanted: visited || shown || (root.pagesWarm && modelData!=="report")
-                    source: root.partSources[modelData] || ""
-                }
-            }
-            Prototype.YearChart { id: chart; anchors.fill: parent; anchors.margins: Theme.layout.PAD
-                M.PhaseFade { current: root.phase==="production" && !root.partSources.production; leaving: root.leavingPhase==="production" && !root.partSources.production } }
-            M.CopyLabel { anchors.centerIn: parent; text: L.placeholder; textStyle: "description"
-                visible: !["model","plant","production"].includes(root.phase) && !root.partSources[root.phase] }
-        }
-        Repeater {
-            model: ["left","right","bottom"]
-            MouseArea {
-                required property string modelData
-                objectName: modelData+"ResizeHandle"
-                visible: workspace.has(modelData)
-                property bool vertical: modelData==="bottom"
-                x: vertical ? 0 : modelData==="left" ? workspace.slot("left").width : workspace.slot("right").x-Theme.layout.GAP
-                y: vertical ? workspace.slot("bottom").y-Theme.layout.GAP : 0
-                width: vertical ? workspace.slot("bottom").width : Theme.layout.GAP
-                // A side handle ends with its own slot, above any card below it.
-                height: vertical ? Theme.layout.GAP : workspace.slot(modelData).height
-                cursorShape: vertical ? Qt.SplitVCursor : Qt.SplitHCursor
-                hoverEnabled: true
-                property point start
-                property real extent
-                onPressed: mouse => { workspace.settling=false; start=mapToItem(workspace,mouse.x,mouse.y)
-                    extent=modelData==="left" ? workspace.leftExtent : modelData==="right" ? workspace.rightExtent : workspace.bottomExtent }
-                onPositionChanged: mouse => {
-                    if(!pressed) return
-                    const p=mapToItem(workspace,mouse.x,mouse.y)
-                    if(modelData==="left") workspace.leftExtent=Math.max(Theme.size.PANEL_MIN,extent+p.x-start.x)
-                    else if(modelData==="right") workspace.rightExtent=Math.max(root.panelMinimum,extent-p.x+start.x)
-                    else workspace.bottomExtent=Math.max(Theme.size.PANEL_MIN,extent-p.y+start.y)
-                }
-                Rectangle { anchors.centerIn: parent; width: parent.vertical ? parent.width : Theme.line.HAIR
-                    height: parent.vertical ? Theme.line.HAIR : parent.height; color: Theme.colors.accent; visible: parent.pressed }
-            }
-        }
-        M.DropOutline { id: hint; z: 49 }
-        // R527: over a card, without Alt, a word on the key that makes it a tab, low in the card, out of the way of
-        // the outline's halves' meeting line; gone with Alt held (the whole card outlined says it).
-        Rectangle {
-            id: tabHint; objectName: "tabHint"; z: 51
-            readonly property var target: workspace.pendingTarget
-            readonly property var card: target && target.card ? workspace.panels.find(p=>p.panelId===target.anchor) : null
-            readonly property bool shown: workspace.draggedPanel!=="" && !!card && !root.altHeld
-            property rect place
-            onCardChanged: if(card) place=Qt.rect(card.x,card.y,card.width,card.height)
-            x: Math.round(place.x+(place.width-width)/2); y: Math.round(place.y+place.height-height-M.ControlMetrics.inset-Theme.layout.PAD)
-            width: hintText.implicitWidth+2*Theme.space.S; height: hintText.implicitHeight+2*Theme.space.XXS
-            radius: Theme.radius.CONTROL; color: Theme.colors.panel
-            border.color: Theme.colors.line; border.width: Theme.line.HAIR
-            visible: opacity>0
-            opacity: shown ? 1 : 0
-            Behavior on opacity { NumberAnimation { duration: Theme.reducedMotion ? 0 : Theme.motion.FAST } }
-            M.CopyLabel { id: hintText; anchors.centerIn: parent; text: L.altTabs; textStyle: "secondary"; color: Theme.colors.text2 }
-        }
-        Item {
-            // ui/dock_motion.py Reflow.paintEvent: where the card will fall, dashed, with its name.
-            id: dropZone; objectName: "dropZone"; z: 50
-            readonly property var target: workspace.dragTarget
-            readonly property bool shown: workspace.draggedPanel!=="" && target!==null && target.zone!=="floating" && !hint.shown && !workspace.landing
-            // The promise stands at its exact final rectangle; only the surrounding cards animate.
-            property rect lastArea
-            property bool animated: true
-            function jumpTo(r) { animated=false; lastArea=r; animated=true }
-            readonly property rect area: {
-                if(!shown) return lastArea
-                return workspace.previewRect(target)
-            }
-            onAreaChanged: if(shown) lastArea=area
-            visible: shown && opacity>0
-            opacity: shown ? 1 : 0
-            Behavior on opacity { NumberAnimation { duration: Theme.reducedMotion ? 0 : Theme.motion.FAST } }
-            x: area.x; y: area.y; width: area.width; height: area.height
-            Shape {
-                anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
-                ShapePath {
-                    // The neutral ground and border shared with the immediate outline: one place says «here».
-                    id: dropPath
-                    strokeColor: Theme.colors.card_line; strokeWidth: Theme.line.HAIR; strokeStyle: ShapePath.DashLine
-                    fillColor: Theme.colors.hover
-                    PathRectangle {
-                        x: dropPath.strokeWidth/2; y: x
-                        width: Math.max(0,dropZone.width-dropPath.strokeWidth)
-                        height: Math.max(0,dropZone.height-dropPath.strokeWidth)
-                        radius: Math.max(0,Theme.radius.CARD-dropPath.strokeWidth/2)
-                    }
-                }
-            }
-            M.CopyLabel { anchors.centerIn: parent; text: ghost.title; color: Theme.colors.text2 }
-        }
-        Repeater {
-            // Between two slices of a zone, the line that shares them out.
-            model: { const r=workspace.revision, list=[]; for(const zone of ["left","right","bottom"]) { const line=workspace.sliceList(zone); for(let i=0;i+1<line.length;i++) list.push({zone:zone,first:line[i],second:line[i+1]}) } return list }
-            MouseArea {
-                required property var modelData
-                objectName: "sliceHandle"
-                readonly property bool across: modelData.zone==="bottom"
-                readonly property rect one: workspace.sliceRect(modelData.zone,modelData.first)
-                x: across ? one.x+one.width : one.x; y: across ? one.y : one.y+one.height
-                width: across ? Theme.layout.GAP : one.width; height: across ? one.height : Theme.layout.GAP
-                cursorShape: across ? Qt.SplitHCursor : Qt.SplitVCursor; hoverEnabled: true; z: 40
-                property real start
-                property real a
-                property real b
-                onPressed: mouse => { workspace.settling=false; const p=mapToItem(workspace,mouse.x,mouse.y); start=across ? p.x : p.y; a=workspace.weights[modelData.first] || 1; b=workspace.weights[modelData.second] || 1 }
-                onPositionChanged: mouse => {
-                    if(!pressed) return
-                    const p=mapToItem(workspace,mouse.x,mouse.y), whole=workspace.slot(modelData.zone), line=workspace.sliceList(modelData.zone)
-                    const room=across ? whole.width : whole.height, sum=line.reduce((n,id)=>n+(workspace.weights[id] || 1),0)
-                    const moved=((across ? p.x : p.y)-start)*sum/Math.max(1,room), least=Theme.size.PANEL_MIN*sum/Math.max(1,room)
-                    const first=Math.max(least,Math.min(a+b-least,a+moved))
-                    const next=Object.assign({},workspace.weights); next[modelData.first]=first; next[modelData.second]=a+b-first; workspace.weights=next
-                }
-            }
-        }
-        M.Card { id: ghost; objectName: "cardLift"; property string sourceId: workspace.draggedPanel; titleShown: false
-            // The frame changes size; its content picture stays at natural size and is clipped.
-            visible: sourceId!==""; opacity: 0.94; clip: true; z: 51; color: Theme.colors.panel; border.color: Theme.colors.line
-            ShaderEffectSource { id: ghostPicture; parent: ghost; live: false; recursive: false
-                width: sourceItem ? sourceItem.width : 0
-                height: sourceItem ? sourceItem.height : 0
-                onScheduledUpdateCompleted: workspace.ghostReady=true }
-        }
-    }
-    Item {
-        id: filePage
-        objectName: "filePage"; visible: root.fileShown
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        anchors.fill: parent; anchors.leftMargin: Theme.layout.EDGE; anchors.rightMargin: Theme.layout.EDGE
-        anchors.topMargin: Theme.layout.GAP; anchors.bottomMargin: 0       // R645, as the cards
-        Loader { objectName: "filePartLoader"; anchors.fill: parent; source: root.partSources.file || "FallbackFile.qml" }
-    }
-    // R536 (Daniel: «le schede che si spostano devono superare le scritte al fondo»): the bar at the foot under the
-    // window's content, so a card carried, floating or docked low is drawn over its words, never under them (the
-    // window has no background item: below the content there is only its colour).
-    footer: RowLayout {
-        z: -1
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        // R645 (Daniel 15/11/2026: «il testo e i simboli fuori scheda vorrei che avessero margine sopra quanto ne hanno
-        // sotto»): a control's height and Theme.space.XS above and under it, and no gap over it (the cards end at its
-        // top): its signs 10 from the cards and 10 from the window's foot (until R645 19 and 10)
-        height: Theme.size.CONTROL+2*Theme.space.XS; spacing: Theme.space.XXS
-        // R486: as far from the window's side as the panels above and the bar's right end (Theme.layout.EDGE)
-        // R537 (study 38): a save told as Office and Blender do, in this bar: the tick of the checks when done, their
-        // stop sign for an error (in red, until its cross); the sentence of a save fades at its end (noticeFading).
-        readonly property string noticeKind: backend.error ? "" : shell.noticeKind
-        M.Icon { id: statusNoticeIcon; objectName: "statusNoticeIcon"; Layout.leftMargin: Theme.layout.EDGE; Layout.alignment: Qt.AlignVCenter
-            visible: parent.noticeKind==="done" || parent.noticeKind.startsWith("error")
-            name: parent.noticeKind.startsWith("error") ? "symbol:fail" : "symbol:ok"; dimDisabled: false
-            width: Theme.icon.CONTROL-2; height: width; opacity: statusHint.opacity }
-        M.CopyLabel { id: statusHint; objectName: "statusHint"; Layout.leftMargin: statusNoticeIcon.visible ? Theme.space.XS : Theme.layout.EDGE; Layout.alignment: Qt.AlignVCenter; text: backend.error || shell.notice || (["model","plant"].includes(root.phase) && !root.fileOpen ? (root.planItem && root.planItem.statusText!==undefined ? root.planItem.statusText : root.planItem && root.planItem.tool==="rectangle" ? L.drawHint : L.selectHint) : root.fileOpen ? "" : (backend.yearNote || ""))
-            textStyle: "secondary"; Layout.fillWidth: true; elide: Text.ElideRight
-            color: parent.noticeKind.startsWith("error") ? Theme.colors.danger : Theme.colors[spec.tone]
-            opacity: parent.noticeKind==="done" && shell.noticeFading ? 0 : 1
-            Behavior on opacity { NumberAnimation { duration: Theme.reducedMotion ? 0 : Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
-            // a sentence cut by a narrow window, whole under the pointer
-            HoverHandler { id: statusHintHover }
-            M.ToolTip { visible: statusHintHover.hovered && statusHint.truncated; text: statusHint.text } }
-        M.ProgressBar { objectName: "statusSaving"; visible: parent.noticeKind==="busy"; indeterminate: true
-            Layout.preferredWidth: 80; Layout.alignment: Qt.AlignVCenter }
-        M.Button { objectName: "statusSaveAs"; flat: true; text: L.saveAs; visible: parent.noticeKind==="error"; padding: Theme.space.S
-            onClicked: { shell.dismissNotice(); shell.trigger("save_as") } }
-        M.Button { objectName: "statusNoticeClose"; flat: true; iconName: "x"; tip: L.close; visible: parent.noticeKind.startsWith("error")
-            padding: Theme.space.S; onClicked: shell.dismissNotice() }
-        M.Button { objectName: "arrangeUndo"; flat: true; text: L.undo; visible: root.arrangeUndo!==null; padding: Theme.space.S; onClicked: root.undoArrange() }
-        // R598 (study 48): the one bar of the heavy jobs, the year among them (backend/work.py adopts its progress)
-        WorkBar { id: statusProgress; Layout.alignment: Qt.AlignVCenter }
-        // R623 (Daniel 15/11/2026: «togli da qua sotto in basso a destra i vari segnetti di to fix, to check, to know»):
-        // no counts of the checks in this bar; they are in the Checks panel (Ctrl+J, Ctrl+Shift+M, the panels' menu)
-        // ui/window.py: measure_label: what the selection measures. Where the pointer is went to the plan, by the
-        // scale (R484): here its width changed at every step of the pointer and moved the counts and the progress.
-        M.CopyLabel { objectName: "statusMeasure"; visible: text !== ""; textStyle: "secondary"
-            text: ["model","plant"].includes(root.phase) && !root.fileOpen && root.planItem && root.planItem.measureText!==undefined ? root.planItem.measureText : "" }
-        StatusButton { objectName: "statusPanelLeft"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "panel-left"; tip: shell.sideTip("left",workspace.edgeCards("left")); seen: workspace.has("left"); onClicked: workspace.toggleEdge("left")
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() } }
-        StatusButton { objectName: "statusPanelBottom"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "panel-bottom"; tip: shell.sideTip("bottom",workspace.edgeCards("bottom")); seen: workspace.has("bottom"); onClicked: workspace.toggleEdge("bottom")
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() } }
-        StatusButton { objectName: "statusPanelRight"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "panel-right"; tip: shell.sideTip("right",workspace.edgeCards("right")); seen: workspace.has("right"); onClicked: workspace.toggleEdge("right")
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() } }
-        StatusButton { id: statusHelpButton; objectName: "statusHelp"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "circle-question-mark"; tip: L.help; onClicked: root.helpOpen=!root.helpOpen
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() }
-            M.Menu { id: panelMenu; y: -implicitHeight
-                M.MenuItem { text: L.project; onTriggered: workspace.togglePanel("project") }
-                M.MenuItem { text: L.properties; onTriggered: workspace.togglePanel("properties") }
-                M.MenuItem { text: L.checks; onTriggered: workspace.togglePanel("checks") }
-                M.MenuItem { text: L.restore; onTriggered: workspace.restore() }
-            }
-        }
-        M.Button { objectName: "statusMeridio"; text: L.meridio; flat: true; padding: Theme.space.M; onClicked: root.helpOpen=!root.helpOpen
-            // As wide as the button of the Widgets (78 px): the Row's own implicit width lags behind its label.
-            implicitWidth: Theme.icon.CONTROL+Theme.space.XS+meridioWord.implicitWidth+2*Theme.space.M
-            contentItem: Row { spacing: Theme.space.XS
-                Image { objectName: "statusMeridioIcon"; width: Theme.icon.CONTROL; height: width; anchors.verticalCenter: parent.verticalCenter
-                    sourceSize: Qt.size(width, height); fillMode: Image.PreserveAspectFit
-                    // R619: Meridio still, his solid faces (gui/backend/assistant.FigureImages)
-                    source: root.partSources.assistant ? "image://assistant/sticker" : mascotSource }
-                M.CopyLabel { id: meridioWord; text: L.meridio; textStyle: "secondary"; color: Theme.colors.text; anchors.verticalCenter: parent.verticalCenter }
-            }
-        }
-        Item { Layout.preferredWidth: Theme.space.L }
-    }
-    // R628 (Daniel 15/11/2026: «non mi piace il fatto che non sia utilizzabile meridio» with a window open; his choice:
-    // the windows stay inside the program and Meridio stays over them, usable): Meridio's stage (M.Stage), in Qt's
-    // overlay over the windows (Theme.stack.ASSISTANT) and under the menus and tooltips (POPUP); only his own surfaces
-    // take the pointer (his character, his bubble, R570's shields)
-    M.Stage {
-        id: assistantStage; objectName: "assistantStage"
-        parent: T.Overlay.overlay
-        z: Theme.stack.ASSISTANT
-    }
-    Item {
-        id: meridio; objectName: "meridio"; parent: assistantStage.contentItem
-        visible: !root.fileOpen && !root.partSources.assistant
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        x: Math.max(0,root.width-shell.metrics.rightWidth-width-Theme.space.XXL)
-        y: Math.max(0,root.height-shell.metrics.checksHeight-height-Theme.space.XXL)
-        width: Theme.icon.TILE*2; height: width; z: 100
-        Behavior on x { enabled: root.helpMoving; NumberAnimation { duration: Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
-        Behavior on y { enabled: root.helpMoving; NumberAnimation { duration: Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
-        Image { anchors.fill: parent; source: mascotSource; sourceSize.width: width*Screen.devicePixelRatio; sourceSize.height: height*Screen.devicePixelRatio }
-        MouseArea { anchors.fill: parent; drag.target: meridio; drag.minimumX: 0; drag.maximumX: root.width-meridio.width
-            drag.minimumY: 0; drag.maximumY: root.height-meridio.height; cursorShape: Qt.SizeAllCursor
-            onClicked: root.helpOpen=!root.helpOpen }
-        Accessible.role: Accessible.Button; Accessible.name: L.meridio
-        M.Card {
-            visible: root.helpOpen; title: L.guide; closable: true; onClosed: root.helpOpen=false
-            width: Theme.size.BUBBLE_MIN_WIDTH; height: Theme.size.BUBBLE_MIN_HEIGHT
-            x: Math.max(-meridio.x,Math.min(-width-Theme.space.M,root.width-meridio.x-width))
-            y: Math.max(-meridio.y,Math.min(0,root.height-meridio.y-height))
-            M.ReadableText { anchors.fill: parent; text: shell.helpText(root.phase); wrapMode: Text.WordWrap; textStyle: "description" }
-        }
-    }
-    Loader {
-        // Above header, pages and footer (R612: Meridio «finisce dietro la barra degli strumenti»), and since R628 over
-        // the windows too: on Meridio's stage, in Qt's overlay, under the menus and tooltips. Not a full-window item of
-        // the overlay itself: there it would take the presses that close a popup (D05, D07), and a modal window would
-        // take his. The host and its layer are plain items, which take no press; only his surfaces do.
-        parent: assistantStage.contentItem
-        // visible even with File open: the host decides (the tour is hosted there, the character is not, R21 F6c)
-        anchors.fill: parent; source: root.partSources.assistant || ""
-        onLoaded: {
-            item.workbench=root
-            item.width=Qt.binding(()=>root.width)
-            item.height=Qt.binding(()=>root.height)
-        }
-    }
-    CommandDialogs { anchors.fill: parent }
-    Item {
-        id: fileVeil; objectName: "fileTransition"; parent: T.Overlay.overlay
-        x: 0; y: root.fileMotionTop; width: root.width; height: root.height-y-root.fileMotionBottom
-        property bool running: false
-        property real direction: 1
-        property real t: 0
-        readonly property real shown: 1 - Math.pow(1 - t, 3)
-        property int waitFrames: 0
-        property real lastFrame: 0
-        visible: running
-        z: Theme.stack.TRANSITION; clip: true
-        Rectangle {
-            // the window's ground over the new page, fading out: the page fades in
-            width: fileVeil.width; height: fileVeil.height
-            color: Theme.colors.window
-            opacity: 1-fileVeil.shown
-        }
-        Connections {
-            target: fileVeil.visible ? root : null
-            function onFrameSwapped() {
-                const now = Date.now()
-                if (fileVeil.waitFrames > 0) { fileVeil.waitFrames--; fileVeil.lastFrame = now; root.requestUpdate(); return }
-                const step = Math.min((now - fileVeil.lastFrame) / Theme.motion.FAST, .12)
-                fileVeil.lastFrame = now
-                fileVeil.t = Math.min(1, fileVeil.t + Math.max(step, .02))
-                if (fileVeil.t >= 1) fileVeil.running = false
-            }
-        }
-    }
-    MouseArea {
-        id: helpPicker; parent: T.Overlay.overlay; anchors.fill: parent; z: Theme.stack.PICKER
-        visible: false; cursorShape: Qt.WhatsThisCursor
-        onClicked: mouse => { visible=false; root.helpAt(mouse.x,mouse.y) }
-        Keys.onEscapePressed: visible=false
-    }
```

<!-- Shell/Workbench.qml -->
### Shell/Workbench.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/Workbench.qml
+++ Shell/Workbench.qml
@@ -8 +8 @@
-import "../../.." as Prototype
+import Casa.Dialogs as D
@@ -11,0 +12,20 @@
+    required property var controller
+    property var shell: controller.scaffold
+    // Keep references, not snapshots. A binding follows only the command it displays.
+    readonly property var commandStates: {
+        const states = Object.create(null)
+        for (const command of controller.commands) states[command.id] = command
+        return states
+    }
+    property var filesBackend: shell.filePage
+    property var filesSettingsBackend: shell.preferences
+    property var filesDialogsBackend: null
+    property var closingBackend: shell.closing
+    property var recoveryBackend: shell.recovery
+    property var work: shell.work
+    property var filePart: shell.filePage
+    property var propertiesBackend: shell.properties
+    property Component headerSlot: null
+    property Component footerSlot: null
+    readonly property real bottomMargin: Theme.layout.GAP
+    readonly property real tabMargin: Theme.layout.GAP
@@ -13,2 +33,2 @@
-    width: 1600; height: 960; minimumWidth: 800; minimumHeight: 560
-    visible: false; title: L.title; color: Theme.colors.window
+    width: 1600; height: 960; minimumWidth: 600; minimumHeight: 560
+    visible: false; title: shell.words.title; color: Theme.colors.window
@@ -18 +38 @@
-        shell.closeRequested()
+        close.accepted = controller.request_close()
@@ -21 +41,4 @@
-    property string phase: "model"
+    property string phase: controller.currentPage
+    property string displayedPhase: phase
+    // the page whose workspace is in place: until then the pages keep the size they had (the PhaseLoaders below)
+    property string settledPhase: phase
@@ -23 +45,0 @@
-    property string displayedPhase: "model"
@@ -26,2 +48,2 @@
-        const ids = shell.phases.map(p => p.id)
-        leavingPhase = !Theme.reducedMotion && !fileShown && ids.includes(phase) && ids.includes(displayedPhase) && phase !== displayedPhase ? displayedPhase : ""
+        const ids = controller.pagesShown
+        leavingPhase = Theme.phaseMotion && !fileShown && ids.includes(phase) && ids.includes(displayedPhase) && phase !== displayedPhase ? displayedPhase : ""
@@ -36,14 +58,7 @@
-    Connections { target: Theme; function onReducedMotionChanged() { if (Theme.reducedMotion) { phaseExit.stop(); root.leavingPhase = "" } } }
-    property var visitedPhases: ["model"]
-    // The pages of the other phases are made a little at a time once the window is up, so that the first time a phase
-    // is entered does not stop everything for a second or two; entered before, the Loader finishes at once.
-    property bool pagesWarm: false
-    Timer { id: warmWait; interval: 1200; running: root.visible && !root.pagesWarm && !!root.partSources.plan; onTriggered: root.warmPages() }
-    // Not while the models under them are still changing: a list reset during the incubation is lost work and a warning.
-    Connections { target: backend; enabled: !root.pagesWarm; function onSceneChanged() { if(warmWait.running) warmWait.restart() } }
-    function warmPages() {
-        pagesWarm=true
-        // Not the report: its lists change under the incubator (Qt: «destroyed during incubation»), it is made on entry.
-        for(const p of shell.phases) if(p.id!=="report" && !visitedPhases.includes(p.id)) { visitedPhases=visitedPhases.concat([p.id]); inspectorPhases.append({phaseId:p.id}) }
-    }
-    ListModel { id: inspectorPhases; ListElement { phaseId: "model" } }
+    Connections { target: Theme; function onPhaseMotionChanged() { if (!Theme.phaseMotion) { phaseExit.stop(); root.leavingPhase = "" } } }
+
+    // Quotario 27/11/2026: the panels of the page coming, then its own workspace, each moved the centre, and the page
+    // in view was laid out at each width (a table of 1,000 rows two times for each change of page). The workspace is
+    // put at once, and the page follows the centre only when it is in place (settledPhase): no page follows it while
+    // the handler moves the panels, whatever order the bindings of `shown` are told in.
+    onPhaseChanged: { settledPhase=""; workspace.allowPanels(phase); const leaving=displayedPhase, coming=phase; if(leaving) workspace.switchPage(leaving, coming); phaseChanging(); M.Help.close(); workspace.arrangementChanged(); arrangeTimer.restart(); settledPhase=phase; phaseSelected(phase) }
@@ -51,15 +66,228 @@
-    // Plant opens on the plan alone, as in the Widgets; its 3D and split are chosen there (R402) and kept for the phase.
-    property var viewOfPhase: ({plant:"plan"})
-    property string viewPhase: "model"
-    function followView() {
-        if(!["model","plant"].includes(phase) || phase===viewPhase) return
-        viewOfPhase[viewPhase]=viewMode; viewPhase=phase
-        viewMode=viewOfPhase[phase] || "both"
-    }
-    onPhaseChanged: { phaseChanging(); M.Help.close(); followView(); if(!visitedPhases.includes(phase)) { visitedPhases=visitedPhases.concat([phase]); inspectorPhases.append({phaseId:phase}) }; workspace.arrangementChanged(); arrangeTimer.restart(); phaseSelected(phase) }
-    property bool fileOpen: false
-    property bool fileShown: false
-    // R537: something to save (the « *» of the title, app.py _retitle, measured once per change): the dot on File
-    property bool projectDirty: shell.projectDirty
-    // R549: a size changed while File was open is arranged once it closes (arrange waits for it)
-    onFileOpenChanged: { M.Help.close(); shell.fileRequested(fileOpen); if(!fileOpen) arrangeTimer.restart() }
+    // An opt-in host may supply the initial model before the hidden body creates its delegates.
+    signal pagePreparing(string pageId)
+    // Look at the first usable frame and then at idle time. Even the scheduler is
+    // created on demand, after the quiet interval; startup does not scan the other pages.
+    // A host can nominate one likely next page without changing tab order.
+    property string preloadFirst: ""
+    property bool preloadPaused: false
+    property bool preloadPresented: false
+    property bool preloadInputHeld: false
+    readonly property bool preloadIdle: preloadPresented && !preloadPaused && visible && visibility !== Window.Minimized
+        && !fileOpen && !menuFocused && !(barMenu && barMenu.visible) && !workspace.resizing && !workspace.draggedPanel
+        && !controller.isClosed && !controller.fileController.busy && !controller.dialogController.current
+        && !work.rows.length && !preloadInputHeld
+    onPreloadIdleChanged: deferPagePreparation(preloadPaused)
+
+    // If the host changes the objects a hidden page is being built from, an
+    // incomplete QML context may become invalid between slices. Keep the
+    // compiled source and ready items, retry only the unfinished body at rest.
+    function deferPagePreparation(contextChanged = false) {
+        if (!preloadPresented) return
+        preloadDelay.stop()
+        const warmup = pagePreloader.item
+        if (warmup?.loading) {
+            const page = warmup.loading
+            if (page.modelData.id === phase) warmup.restartIfPending()
+            else if (contextChanged && preloadFirst && !page.visited && !page.item) {
+                // Disposing a large, partially built tree can take the next
+                // frame. Keep that cost off the gesture that changed it.
+                warmup.restartPending = warmup.creating
+                preloadDelay.firstDone = true
+            }
+            warmup.pause()
+        }
+        if (preloadIdle) schedulePagePreparation(preloadDelay.quietInterval)
+    }
+
+    function schedulePagePreparation(interval) {
+        preloadDelay.interval = interval
+        preloadDelay.restart()
+    }
+
+    Timer {
+        id: preloadDelay
+        readonly property int firstIndex: root.preloadFirst
+            ? controller.pages.findIndex(page => page.id === root.preloadFirst) : -1
+        readonly property int quietInterval: firstIndex >= 0 && !firstDone ? Theme.motion.SIGN : 1500
+        property bool firstDone: false
+        readonly property int betweenPages: 350
+        onTriggered: {
+            if (!root.preloadIdle) return
+            const shown = pages.itemAt(controller.pages.findIndex(page => page.id === root.phase))
+            if (!shown?.contentReady) { root.schedulePagePreparation(quietInterval); return }
+            if (pagePreloader.item) pagePreloader.item.next()
+            else pagePreloader.active = true
+        }
+    }
+
+    Loader {
+        id: pagePreloader
+        objectName: "pagePreloader"
+        active: false
+        onLoaded: item.next()
+        sourceComponent: QtObject {
+            id: warmup
+            property M.PhaseLoader loading: null
+            property Component compiled: null
+            property bool creating: false
+            property bool restartPending: false
+            property Loader bar: null
+            property Connections barStatus: Connections {
+                target: warmup.bar
+                function onStatusChanged() { warmup.inspectLater.ask() }
+            }
+            // Slow frames (including a busy host) can consume an entire timeout.
+            // Abandon an incubation only when it has stopped making progress.
+            property Timer stall: Timer {
+                property int steps: 0
+                interval: 3000
+                function watch() { steps = controller.preload_steps; restart() }
+                onTriggered: {
+                    if (controller.preload_steps !== steps) watch()
+                    else warmup.finish(true)
+                }
+            }
+            property M.Later inspectLater: M.Later { onTriggered: warmup.inspect() }
+            property Connections compileStatus: Connections {
+                target: warmup.compiled
+                function onStatusChanged() { warmup.inspectLater.ask() }
+            }
+
+            function eligible(loader, shownIds) {
+                return loader && loader.modelData.preload === true && loader.modelData.enabled
+                    && shownIds.includes(loader.modelData.id) && !loader.shown && !loader.visited
+                    && !loader.preloaded && !loader.preloadFailed
+            }
+
+            function pause() {
+                if (loading.shown && creating && !loading.contentReady) return
+                stall.stop()
+                // Qt has no per-Loader pause with a shared controller. Keep the
+                // compiled source and retry only the hidden, unfinished Loader.
+                if (!controller.pausePreload()) {
+                    if (bar) bar.preparing = false
+                    if (!loading.item) creating = false
+                }
+            }
+
+            function inspect() {
+                if (!loading) return
+                if (loading.status === Loader.Error || compiled.status === Component.Error) finish(true)
+                else if ((loading.contentReady && bar?.status !== Loader.Loading) || (loading.shown && !creating)) finish(false)
+                else if (loading.shown || (root.preloadIdle && !preloadDelay.running))
+                    resume()
+            }
+
+            function restartIfPending() {
+                if (!restartPending) return
+                if (!loading.visited && !loading.item) creating = false
+                restartPending = false
+            }
+
+            function resume() {
+                if (!loading.visited && !loading.shown && !eligible(loading, controller.pagesShown)) { finish(true); return }
+                if (compiled.status !== Component.Ready) return
+                restartIfPending()
+                if (!controller.resumePreload(loading.modelData.id === root.preloadFirst)) { finish(true); return }
+                if (!creating) {
+                    // Compile separately. A gesture that arrives during compilation cannot
+                    // turn the subsequent object creation into a synchronous load.
+                    loading.preloadComponent = compiled
+                    const key = loading.modelData.id
+                    bar = phaseHeader.barFor(key) ?? null
+                    if (bar) {
+                        bar.preparing = true
+                        // In an ordered queue, incubate the toolbar and body in turn.
+                        // Interleaving their delegates can invalidate a pending context.
+                        if (root.preloadFirst && bar.status === Loader.Loading) {
+                            if (!stall.running) stall.watch()
+                            return
+                        }
+                    }
+                    loading.sizeForPreparation()
+                    creating = true
+                }
+                if (!stall.running) stall.watch()
+            }
+
+            function next() {
+                if (!root.preloadIdle) return
+                if (loading) { inspect(); return }
+                const shownIds = controller.pagesShown
+                const first = preloadDelay.firstIndex
+                const order = Array.from({length: pages.count}, (_, i) => i)
+                if (first > 0) order.unshift(...order.splice(first, 1))
+                for (const i of order) {
+                    const loader = pages.itemAt(i)
+                    if (!eligible(loader, shownIds)) continue
+                    if (!controller.preparePreload()) return
+                    // Let QML own the compiled component. Returning it through a
+                    // PySide slot can crash while Qt wraps the returned QObject.
+                    const component = Qt.createComponent(loader.modelData.source, Component.Asynchronous, warmup)
+                    if (!component) { loader.preloadFailed = true; continue }
+                    root.pagePreparing(loader.modelData.id)
+                    loading = loader
+                    compiled = component
+                    inspectLater.ask()
+                    return
+                }
+            }
+
+            function finish(failed) {
+                if (!loading) return
+                const first = loading.modelData.id === root.preloadFirst
+                if (first) preloadDelay.firstDone = true
+                if (failed) loading.preloadFailed = true
+                else if (creating) {
+                    if (first && !loading.visited) loading.sizeForPreparation()
+                    loading.preloaded = true
+                }
+                const loader = loading
+                stall.stop()
+                if (bar) bar.preparing = false
+                bar = null
+                controller.pausePreload()
+                restartPending = false
+                creating = false
+                loading = null
+                compiled = null
+                if (failed && !loader.shown && !loader.visited) loader.preloadComponent = null
+                if (root.preloadIdle && (first || !preloadDelay.running))
+                    root.schedulePagePreparation(first ? preloadDelay.quietInterval : preloadDelay.betweenPages)
+            }
+        }
+    }
+
+    M.Later { id: presentedLater; onTriggered: root.preloadPresented = true }
+    Connections {
+        target: root
+        enabled: controller.preloadEnabled === true && !root.preloadPresented
+        function onFrameSwapped() { if (root.visible) presentedLater.ask() }
+    }
+    Connections {
+        target: root
+        enabled: root.preloadPresented
+        function onPhaseSelected() {
+            if (root.preloadFirst) preloadDelay.firstDone = true
+            root.deferPagePreparation(true)
+        }
+    }
+    Connections {
+        target: controller
+        enabled: controller.preloadEnabled === true
+        ignoreUnknownSignals: true
+        function onPreloadInteraction(held) {
+            root.preloadInputHeld = held
+            root.deferPagePreparation()
+        }
+        function onChanged() {
+            const warmup = pagePreloader.item
+            if (warmup?.loading) warmup.inspectLater.ask()
+            else if (root.preloadIdle && !preloadDelay.running) root.schedulePagePreparation(preloadDelay.quietInterval)
+        }
+    }
+    property bool fileOpen: controller.activeView !== "pages"
+    property bool fileShown: fileOpen
+    function beginVeil() { fileVeil.t=0; fileVeil.waitFrames=1; fileVeil.running=true; root.requestUpdate() }
+    property bool projectDirty: controller.fileController.dirty
+    onFileOpenChanged: { beginVeil(); M.Help.close() }
@@ -68,28 +295,0 @@
-    // R483: the old page as a still picture over the window (backend/shell_motion.FileMotion.cover), faded out once the
-    // new page under it has been drawn (the first frame after the change), then frame by frame (at most 12 % in one, so a
-    // slow frame slows it and does not skip it), Theme.motion.FAST with a soft end. R521 (Daniel 07/11/2026: «nello
-    // spostamento tra le fasi, l'animazione non deve fare quel fastidioso spostamento da destra a sinistra»): a fade
-    // alone, nothing slides, forwards or back, to File or from it
-    // r24-fasi (studio 41, S1): no picture of the old page any more. It was Item.grabToImage of the whole window
-    // (3200 x 1920 on the Dell, read back from the card and uploaded again), 40-105 ms more to every change; a picture
-    // drawn on the card (ShaderEffectSource, tried in this branch, docs/quick/stato/r24-fasi.md) still cost two frames
-    // of waiting and the window drawn twice, and gained 0-25 ms. Now the new page comes at once and fades in from the
-    // window's ground (fileVeil, a plain veil of the ground's colour fading out over it): a fade alone, nothing slides
-    // (R483, R521). Never the synchronous grabWindow() (R21 F6c: it blocked for ever on lucciola leaving Relazione).
-    function captureFileMotion(serial, direction) {
-        // r23-unita: a window not yet laid out (as a test's hidden window): the change goes on unveiled
-        if (root.contentItem.parent.width < 1 || root.contentItem.parent.height < 1) { motion.covered(serial, false); return }
-        fileVeil.direction = direction || 1
-        motion.covered(serial, true)
-    }
-    function beginVeil() { fileVeil.t=0; fileVeil.waitFrames=1; fileVeil.running=true; root.requestUpdate() }
-    function applyPhase(value) {
-        if(fileOpen || fileShown) displayedPhase=value
-        workspace.rememberPhase()
-        fileOpen=false; fileShown=false; phase=value
-    }
-    function applyFile(opened) { fileShown=opened }
-    function playFileMotion(_after, _entering) { }
-    function stopFileMotion() { fileVeil.running=false }
-    // R23 F6 (docs/studio/39-contratto-backend-qml.md): the backend's requests to the window, answered here; the items
-    // are visited by name in QML (findNamed, in order, as AssistantHost.find), never from Python
@@ -108,17 +307,0 @@
-    Connections {
-        target: shell
-        function onViewModeRequested(mode) { root.viewMode = mode }
-        function onFileOpenRequested(opened) { root.fileOpen = opened }
-        function onPanelRequested(id) {
-            const p = workspace.panels.find(p => p.panelId === id)
-            if (!p) return
-            p.opened = true
-            workspace.selectPanel(id)
-        }
-        function onFocusRequested(name) { const item = root.findNamed(name); if (item) item.forceActiveFocus(Qt.ShortcutFocusReason) }
-        function onToolbarModeRequested(mode) { root.toolbarMode = mode }
-        function onToolbarPositionRequested(place) { root.toolbarPosition = place }
-        function onMenuBarRequested(open, always) { if (always !== null && always !== undefined) root.menuAlways = always; root.menuOpen = open }
-    }
-    Binding { target: shell; property: "planStatus"; value: root.planItem && root.planItem.statusText !== undefined ? root.planItem.statusText : "" }
-    Binding { target: root.planItem; property: "viewMode"; value: root.viewMode; when: !!root.planItem && root.planItem.viewMode !== undefined }
@@ -128,0 +312,3 @@
+    // the Python filter of the shell (alt.AltTap) is there: it alone tells a tap, since it sees the keys a shortcut
+    // takes before this item (Alt+Down, 21/11/2026); the handler below opened the menus after them
+    property bool altFilter: false
@@ -142 +328,2 @@
-        if(event.key===Qt.Key_Alt && altArmed && !workspace.draggedPanel) { altArmed=false; event.accepted=true; altTapped() }
+        if(event.key===Qt.Key_Alt && altArmed && !altFilter && !workspace.draggedPanel) { altArmed=false; event.accepted=true; altTapped() }
+        else if(event.key===Qt.Key_Alt) altArmed=false
@@ -177,15 +363,0 @@
-    // R597: the phase shown, for the help of the card's «?» (help_part.HelpBook.cardKey)
-    Binding { target: typeof helpBook !== "undefined" ? helpBook : null; property: "phase"; value: root.phase; when: target !== null }
-    property bool helpOpen: false
-    property point mascotHome: Qt.point(0,0)
-    property bool helpMoving: false
-    onHelpOpenChanged: {
-        helpMoving=true
-        if(helpOpen) {
-            mascotHome=Qt.point(meridio.x,meridio.y)
-            meridio.x=Math.max(Theme.space.L,workspace.slot("right").x-meridio.width)
-            meridio.y=Math.max(header.height+Theme.space.L,root.height/3)
-        } else { meridio.x=mascotHome.x; meridio.y=mascotHome.y }
-        helpMoveTimer.restart()
-    }
-    Timer { id: helpMoveTimer; interval: Theme.motion.SLOW; onTriggered: root.helpMoving=false }
@@ -193 +365 @@
-    property string viewMode: "both"
+    property string viewMode: "page"
@@ -196,7 +368 @@
-    readonly property real panelMinimum: (phase === "plant" ? 237 : 284) * Theme.type.BODY / 13
-    property int checkCount: backend.checkRows.length
-    property var partSources: ({})
-    property url planSource: partSources.plan || ""
-    property url view3dSource: partSources.view3d || ""
-    property var planItem: planLoader.item
-    property var chartItem: chart
+    readonly property real panelMinimum: 284 * Theme.type.BODY / 13
@@ -204,2 +370 @@
-    property var sceneItem: sceneLoader.item     // the 3D view and the central panel, for Meridio's home (AssistantHost)
-    property var centralItem: central
+    property var partSources: shell.partSources
@@ -211,0 +377,10 @@
+    // services["workspaces"] (scaffold.py): each page its own workspace, its panels and their arrangement remembered
+    // apart (Daniel 21/11/2026); without it one workspace for the window, as Meridiana
+    readonly property bool pageWorkspaces: shell.panelMemory==="page"
+    property var pageStates: ({})
+    function shapeKey(shape) { return pageWorkspaces ? shape+"@"+phase : shape }
+    // which panels a page has (scaffold.pagePanels), given to the cards at each change of page: a binding on each
+    // card's phaseAllowed made the arrangement's bindings loop at the start
+    readonly property var pagePanels: shell.pagePanels
+    readonly property var pageSpans: shell.pageSpans
+    function onPage(id, page) { const list=pagePanels[page]; return !list || list.indexOf(id)>=0 }
@@ -213,5 +388,24 @@
-    function savedLayout() { return {layout: cleanScreen && cleanLayout ? cleanLayout : workspace.snapshot(), shapes: shapeLayouts, dialogs: M.DialogSizes.sizes} }
-    // R549: the saved state comes with Project and Properties shown on their sides (shell_state.at_start); Checks as
-    // the window's height wants it, as at the first start
-    function restoreLayout(state) { arrange(); shapeLayouts=state.shapes; workspace.put(state.layout,false); checks.opened=arrangementInfo.checks_open
-        M.DialogSizes.sizes = state.dialogs || ({}) }
+    readonly property int layoutVersion: 2
+    function savedLayout() { return {version: layoutVersion, layout: cleanScreen && cleanLayout ? cleanLayout : workspace.snapshot(), shapes: shapeLayouts, dialogs: M.DialogSizes.sizes, toolbar: toolbarMode, position: toolbarPosition, menu: menuAlways,
+        pages: pageWorkspaces ? workspace.pagesWithCurrent() : ({})} }
+    function restoreLayout(saved) {
+        const state = saved ? JSON.parse(JSON.stringify(saved)) : null
+        // At startup, wait for the host panel delegates (the workspace's first turn). Later restores apply immediately.
+        if (workspace.initialized) applyLayout(state)
+        else { restoresAsked = restoresAsked.concat([state]); restoreLater.ask() }
+    }
+    function applyLayout(state) {
+        if (!state || state.version !== layoutVersion || !workspace.validLayout(state.layout)) {
+            pageStates = {}; shapeLayouts = {}; shapePins = {}
+            workspace.put(workspace.pageState(phase, true), false)
+            return
+        }
+        pageStates = state.pages || ({}); shapeLayouts = state.shapes || ({})
+        toolbarMode = state.toolbar || "auto"; toolbarPosition = state.position || "top"
+        menuAlways = state.menu || false; menuOpen = menuAlways
+        M.DialogSizes.sizes = state.dialogs || ({})
+        workspace.put(state.layout, false)
+    }
+    // the restores asked before the workspace was ready, in their order, a turn later (after the workspace's own)
+    property var restoresAsked: []
+    M.Later { id: restoreLater; onTriggered: { const asked = root.restoresAsked; root.restoresAsked = []; for (const state of asked) root.applyLayout(state) } }
@@ -219,2 +413,2 @@
-    onWidthChanged: arrangeTimer.restart()
-    onHeightChanged: arrangeTimer.restart()
+    onWidthChanged: { arrangeTimer.restart(); controller.dialogController.set_bounds(width, height) }
+    onHeightChanged: { arrangeTimer.restart(); controller.dialogController.set_bounds(width, height) }
@@ -222 +416,11 @@
-    Timer { id: arrangeTimer; interval: Theme.motion.NORMAL; onTriggered: root.arrange() }
+    Timer { id: arrangeTimer; interval: Theme.motion.NORMAL; onTriggered: {
+        root.arrange()
+        if (!root.preloadIdle || preloadDelay.firstIndex < 0) return
+        const first = pages.itemAt(preloadDelay.firstIndex)
+        if (first?.preloaded && !first.visited) {
+            // Finish laying out the next page at the new size before any
+            // other hidden page competes for the same frame.
+            root.deferPagePreparation(true)
+            first.sizeForPreparation()
+        }
+    } }
@@ -231 +435,5 @@
-        const next=shell.layoutFor(width,height,phase,{previous:was,toolbar:toolbarMode==="icons" ? "icons" : "text",needs:phaseHeader.layoutNeeds,columns:[workspace.leftExtent,workspace.rightExtent],checks:workspace.bottomExtent,pins:shapePins[was.shape || ""] || {}})
+        // a bar mode fixed by the host ("under", "beside": ShellController.bind) is what the bar shows, so the
+        // arrangement takes it as chosen and never says «the icons alone» while the words stay (the showcase, 20/11/2026)
+        const fixedBar=toolbarMode==="under" || toolbarMode==="beside" ? {bar:toolbarMode} : {}
+        const next=shell.layoutFor(width,height,phase,{previous:was,toolbar:toolbarMode==="icons" ? "icons" : "text",needs:phaseHeader.layoutNeeds,columns:[workspace.leftExtent,workspace.rightExtent],checks:workspace.bottomExtent,pins:Object.assign({},shapePins[was.shape || ""] || {},fixedBar)})
+        if(pageWorkspaces) { arrangementInfo=next; return }
@@ -234,2 +442,2 @@
-            if(was.shape) shapeLayouts[was.shape]=before
-            if(shapeLayouts[next.shape]) { workspace.put(shapeLayouts[next.shape]); remembered=true; sideProject(next.panels,false) }
+            if(was.shape) shapeLayouts[shapeKey(was.shape)]=before
+            if(workspace.validLayout(shapeLayouts[shapeKey(next.shape)])) { workspace.put(shapeLayouts[shapeKey(next.shape)]); remembered=true; sideProject(next.panels,false) }
@@ -258,2 +466,2 @@
-        if(panels==="together" && project.zone==="left") project.zone="right"
-        else if(back && panels==="apart" && project.zone==="right") project.zone="left"
+        if(panels==="together" && project.zone==="left") { workspace.unstack(project.panelId); project.zone="right" }
+        else if(back && panels==="apart" && project.zone==="right") { workspace.unstack(project.panelId); project.zone="left" }
@@ -275,22 +483,15 @@
-    property string inspectorTitle: phase==="plant" ? L.plant : phase==="report" ? L.deliverables : ["production","consumption","economics"].includes(phase) ? L.data : L.properties
-    function showPhase(value) { if(typeof motion!=="undefined" && motion) motion.phase(value, phase, fileOpen); else { fileOpen=false; phase=value } }
-    function openObjects() { if (objectPicker.visible) objectPicker.close(); else objectPicker.openFrom(phaseHeader.objectTool) }
-    function pickHelp() { helpPicker.visible=true }
-    function helpAt(x,y) {
-        let p=workspace.mapFromItem(helpPicker,x,y), node=workspace, hit=workspace.childAt(p.x,p.y)
-        while(hit) { p=hit.mapFromItem(node,p.x,p.y); node=hit; hit=node.childAt(p.x,p.y) }
-        helpFrom(node, workspace)
-    }
-    // R597: the help key, the help of what has the keyboard (a field's own, else its section's), in its bubble; nothing with a
-    // help under the focus: the phase's, on the card's «?» (or the status bar's «Aiuto» when the card is closed)
-    function contextHelp() { helpFrom(activeFocusItem, null) }
-    function helpFrom(node, stop) {
-        for (; node && node!==stop; node=node.parent) {
-            const key=typeof node.helpId==="string" ? node.helpId : ""
-            if(key) { M.Help.show(key, node.helpAnchor || node); return }
-        }
-        const mark=properties.helpAnchor
-        const card=mark.visible ? mark : statusHelpButton
-        M.Help.show(card===mark ? mark.helpKey : "phase."+root.phase, card)
-    }
-    function northUp() { if(planItem && planItem.northUp) planItem.northUp() }
+    function showPhase(value) { controller.select_page(value) }
+    // A page off (Page.enabled false) is passed over
+    function cyclePhase(delta) { const ids=phaseHeader.phases.filter(p=>p.enabled!==false).map(p=>p.id); showPhase(ids[(ids.indexOf(phase)+delta+ids.length)%ids.length]) }
+    function runCommand(command) {
+        if (command.startsWith("panel_")) workspace.togglePanel(command.substring(6))
+        else if (command === "side_left") workspace.toggleEdge("left")
+        else if (command === "default_layout") workspace.restore()
+        else if (command === "next_phase") cyclePhase(1)
+        else if (command === "previous_phase") cyclePhase(-1)
+        else if (command === "toolbar_text") toolbarMode=toolbarMode==="icons" ? "auto" : "icons"
+        // G5 (Daniel 21/11/2026): the bar of small buttons on two rows, on and off (View menu, Appearance)
+        else if (command === "toolbar_small") toolbarMode=toolbarMode==="small" ? "auto" : "small"
+        else if (command === "menu_bar") altTapped()
+        else if (command === "fullscreen") controller.frameController.toggle_fullscreen()
+    }
@@ -297,0 +499,3 @@
+    property bool escTaken: false
+    Shortcut { sequence: "Esc"; enabled: !root.escTaken; onActivated: { if(M.Help.close()) return; if(root.fileOpen) controller.show_view("pages"); else if(root.menuOpen && !root.menuAlways) { root.menuOpen=false; root.returnFocus() } else workspace.cancelDrag() } }
+    Connections { target: shell; function onCommandRequested(command) { root.runCommand(command) } }
@@ -305,43 +509,2 @@
-        M.MenuItem { text: L.tools; checkable: true; checked: root.toolsShown; onTriggered: root.toolsShown=!root.toolsShown }
-    }
-    // R375: the picker of 3D objects hangs from its tool button (PhaseHeader.objectTool); the command toggles it
-    ObjectPicker { id: objectPicker; objectName: "objectPicker"; parent: phaseHeader }
-    function cyclePhase(delta) {
-        const ids=shell.phases.map(p => p.id)
-        showPhase(ids[(ids.indexOf(phase)+delta+ids.length)%ids.length])
-    }
-    function runCommand(command) {
-        if(command==="tool_select") planItem.tool="select"
-        else if(command==="tool_building" || command==="rectangle") planItem.tool="rectangle"
-        // R538: on the view that has the focus, the plan or the 3D view, never on both
-        else if(command==="fit" || command==="zoom_in" || command==="zoom_out") {
-            const scene=sceneLoader.item && sceneLoader.item.visible && sceneLoader.item.activeFocus ? sceneLoader.item : null
-            if(command==="fit") { if(scene) scene.frameSelection(); else planItem.fit() }
-            else if(scene) scene.zoomBy(command==="zoom_in" ? 1 : -1)
-            else planItem.zoom*=command==="zoom_in" ? 1.2 : 1/1.2
-        }
-        else if(command==="view_plan") viewMode=viewMode==="plan" ? "both" : "plan"
-        else if(command==="view_3d") viewMode=viewMode==="3d" ? "both" : "3d"
-        else if(command==="view_both") viewMode="both"
-        else if(command==="panel_help") helpOpen=!helpOpen
-        else if(command==="side_left") workspace.toggleEdge("left")         // R549: Ctrl+B, the left side as in VS Code
-        else if(command.startsWith("panel_")) workspace.togglePanel(command.substring(6))
-        else if(command==="default_layout") workspace.restore()
-        else if(command==="clean_screen") {
-            if(!cleanScreen) { cleanLayout=workspace.snapshot(); workspace.panels.forEach(p=>p.opened=false); cleanScreen=true }
-            else { cleanScreen=false; workspace.put(cleanLayout); arrangeTimer.restart() }
-            workspace.arrangementChanged()
-        }
-        else if(command==="next_phase") cyclePhase(1)
-        else if(command==="previous_phase") cyclePhase(-1)
-        else if(command==="preferences") fileOpen=true
-        else if(command==="toolbar_text") toolbarMode=toolbarMode==="icons" ? "auto" : "icons"
-        else if(command==="focus_checks") { checks.opened=true; workspace.selectPanel("checks") }
-          else if(command==="focus_properties") { properties.opened=true; workspace.selectPanel("properties"); properties.forceActiveFocus() }
-        else if(command==="assistant") helpOpen=!helpOpen
-        else if(command==="context_help") contextHelp()
-        else if(command==="menu_bar") menuOpen=!menuOpen
-    }
-    // A little window of a page that stays open beside the work takes Esc for itself.
-    property bool escTaken: false
-    Shortcut { sequence: "Esc"; enabled: !root.escTaken; onActivated: { if(M.Help.close()) return; if(root.fileOpen) root.fileOpen=false; else if(root.menuOpen && !root.menuAlways) { root.menuOpen=false; root.returnFocus() } else { root.helpOpen=false; workspace.cancelDrag(); shell.escape() } } }
+        M.MenuItem { text: shell.words.tools; checkable: true; checked: root.toolsShown; onTriggered: root.toolsShown=!root.toolsShown }
+    }
@@ -362,0 +526,2 @@
+        TitleBar { width: root.width; controller: root.controller
+            visible: controller.frameController.mode === "casa"; height: visible ? implicitHeight : 0 }
@@ -365 +530,5 @@
-            height: root.menuOpen ? Theme.size.CONTROL : 0
+            // Daniel 21/11/2026 («la comparsa della barra menu Alt è molto scattosa e lenta», over a table of 50,000
+            // rows): its room is taken and given back in one step, so the page is laid out once; the bar comes and
+            // goes by its opacity and a slide, with the kit's duration and curve (before, its height grew frame by
+            // frame and every frame laid out the page and its table again)
+            height: root.menuOpen || menusFade.running ? Theme.size.CONTROL : 0
@@ -367 +536,3 @@
-            Behavior on height { NumberAnimation { duration: Theme.motion.NORMAL; easing.type: Theme.motion.EASE } }
+            opacity: root.menuOpen ? 1 : 0
+            Behavior on opacity { NumberAnimation { id: menusFade; duration: Theme.reducedMotion ? 0 : Theme.motion.NORMAL; easing.type: Theme.motion.EASE } }
+            transform: Translate { y: (menus.opacity-1)*Theme.space.S }
@@ -403,4 +574,5 @@
-                                text: modelData.text; shortcutText: modelData.keys.join(", "); tip: modelData.tip; enabled: modelData.enabled && shell.commandEnabled[modelData.id]!==false
-                                // R646: Full screen says it is on with the check of the menus
-                                // (not checkable: a click would break the binding; the window's state says it)
-                                checked: modelData.id==="fullscreen" && root.visibility===Window.FullScreen
+                                // R564: an entry off says why in the column of the keys (Command.reason), as MenuEntry
+                                text: modelData.text; shortcutText: commandStates[modelData.id]?.note || modelData.keys.join(", "); tip: modelData.tip; enabled: modelData.enabled && commandStates[modelData.id]?.enabled!==false
+                                // R646: Full screen says it is on with the check of the menus, and so does a command
+                                // with two states (Command.checked); not checkable: a click would break the binding
+                                checked: modelData.id==="fullscreen" && root.visibility===Window.FullScreen || commandStates[modelData.id]?.checked===true
@@ -416 +588,2 @@
-                                        text: modelData.text; shortcutText: modelData.keys.join(", "); tip: modelData.tip; enabled: modelData.enabled && shell.commandEnabled[modelData.id]!==false
+                                        text: modelData.text; shortcutText: commandStates[modelData.id]?.note || modelData.keys.join(", "); tip: modelData.tip; enabled: modelData.enabled && commandStates[modelData.id]?.enabled!==false
+                                        checked: commandStates[modelData.id]?.checked===true
@@ -433 +606 @@
-            trailingCanMove: views.shown         // R553: above the views when the bar has no room; no views, it stays
+            trailingCanMove: false         // R553: above the views when the bar has no room; no views, it stays
@@ -435 +608 @@
-            selectedTool: root.planItem ? root.planItem.tool : ""
+            selectedTool: ""
@@ -437 +610 @@
-            barMode: root.toolbarMode==="auto" ? (root.arrangementInfo.bar || (root.height < shell.metrics.lowWindow ? "beside" : "under")) : root.toolbarMode
+            preferredMode: root.toolbarMode==="auto" ? (root.arrangementInfo.bar || (root.height < shell.metrics.lowWindow ? "beside" : "under")) : root.toolbarMode
@@ -439 +612 @@
-            onFileRequested: root.fileOpen=!root.fileOpen
+            onFileRequested: controller.show_view(root.fileOpen ? "pages" : "file")
@@ -448,0 +622 @@
+            Component.onCompleted: M.ControlMetrics.watchTouchpad(this)
@@ -451 +625 @@
-                Repeater { model: sideTools.visible ? shell.phases.find(p=>p.id===root.phase).groups : []
+                Repeater { model: sideTools.visible ? phaseHeader.phases.find(p=>p.id===root.phase).groups : []
@@ -458,0 +633,3 @@
+                                // R731: as on the bar (PhaseHeader), the face's command whose job runs
+                                readonly property string busyTip: typeof work !== "undefined" && work !== null
+                                    ? work.busyCommands[face.command] || "" : ""
@@ -463,0 +641,2 @@
+                                        tipHost: sideLoader
+                                        disabledReason: commandStates[sideLoader.face.command]?.note || ""
@@ -466,3 +645,4 @@
-                                        iconName: sideLoader.face.icon; tip: sideLoader.face.tip
-                                        enabled: sideLoader.face.enabled && shell.commandEnabled[sideLoader.face.command]!==false
-                                        active: phaseHeader.toolMatches(sideLoader.face.command)
+                                        iconName: commandStates[sideLoader.face.command]?.currentIcon || sideLoader.face.icon; faceTip: sideLoader.face.tip
+                                        busyTip: sideLoader.busyTip
+                                        enabled: !busy && sideLoader.face.enabled && commandStates[sideLoader.face.command]?.enabled!==false
+                                        active: phaseHeader.toolMatches(sideLoader.face.command) || commandStates[sideLoader.face.command]?.checked===true
@@ -475,0 +656,2 @@
+                                        tipHost: sideLoader
+                                        disabledReason: commandStates[sideLoader.face.command]?.note || ""
@@ -478 +660 @@
-                                        iconName: sideLoader.face.icon; tip: sideLoader.face.faceTip
+                                        iconName: commandStates[sideLoader.face.command]?.currentIcon || sideLoader.face.icon; tip: sideLoader.face.faceTip
@@ -479,0 +662 @@
+                                        busyTip: sideLoader.busyTip
@@ -481,3 +664,3 @@
-                                        mainEnabled: sideLoader.face.enabled && shell.commandEnabled[sideLoader.face.command]!==false
-                                        active: phaseHeader.toolMatches(sideLoader.face.command)
-                                        stripActive: sideLoader.family.some(t=>t.command!==sideLoader.face.command && phaseHeader.toolMatches(t.command))
+                                        mainEnabled: !busyTip && sideLoader.face.enabled && commandStates[sideLoader.face.command]?.enabled!==false
+                                        active: phaseHeader.toolMatches(sideLoader.face.command) || commandStates[sideLoader.face.command]?.checked===true
+                                        stripActive: sideLoader.family.some(t=>t.command!==sideLoader.face.command && (phaseHeader.toolMatches(t.command) || commandStates[t.command]?.checked===true))
@@ -512,0 +696,4 @@
+        // set with the page (allowPanels): read in a binding of the cards' geometry, the page started its change
+        // handler in the middle of it (a binding loop)
+        property bool bottomUnderCenter: shell.bottomSpan==="center"
+        readonly property real centreShare: 0.6
@@ -526 +713,36 @@
-        property var panels: [project, properties, checks]
+        // R37 (Meridiana d338e66f): an edge or the line between two cards is being dragged: the cards hold what they
+        // show (DockPanel.held), the page in the middle keeps its size and is laid out once at the release
+        property bool resizing: false
+        // the sign of the border taken (Qt.SplitVCursor, Qt.SplitHCursor), kept by resizeCursorCover for the whole gesture
+        property int resizeCursor: Qt.ArrowCursor
+        // Daniel 21/11/2026 («vorrei che il contenuto si spostasse dinamicamente... come Electron»): the content follows
+        // the border live; what costs (the tables' heights and wrapped texts) waits for the release
+        // (ControlMetrics.resizing). Only when a step still costs past 33 ms, the median of the last five (from the new
+        // size to its frame drawn: `stepCosts`), the cards and the page hold their content for the rest of the drag
+        // (`holdContent`), as before. Not the time between frames: a hand moving slowly leaves long gaps with little
+        // work, and the content was held for nothing (21/11/2026, measured on the Dell)
+        property bool holdContent: false
+        property real stepAt: 0
+        property var stepCosts: []
+        readonly property real stepCost: stepCosts.length ? stepCosts[stepCosts.length-1] : 0
+        onResizingChanged: { holdContent=false; stepAt=0; if(resizing) stepCosts=[]; M.ControlMetrics.resizing=resizing }
+        function stepped() { if(resizing) { stepAt=Date.now(); root.requestUpdate() } }
+        Connections {
+            target: workspace.resizing && workspace.stepAt>0 ? root : null
+            function onFrameSwapped() {
+                // a second frame before the target lets go: no step to count
+                if(workspace.stepAt<=0) return
+                workspace.stepCosts=workspace.stepCosts.concat([Date.now()-workspace.stepAt])
+                workspace.stepAt=0
+                // the median of the last five: the first steps of a drag cost more (the table's first layout at a new
+                // width) and must not hold the content alone
+                const last=workspace.stepCosts.slice(-5).sort((a,b)=>a-b)
+                // and only after the first eight steps, which pay the first layout without the mask (about 40 ms)
+                if(!workspace.holdContent && workspace.stepCosts.length>=8 && last[2]>33) workspace.holdContent=true
+            }
+        }
+        property var panels: {
+            let list=[project, properties, checks]
+            for (let i=0; i<hostPanels.count; i++) { const p=hostPanels.itemAt(i); if(p) list.push(p) }
+            return list
+        }
@@ -544,0 +767,6 @@
+        // The centre, the cards and the resize handles share the same three lists.
+        // Drag previews still need a separate, hypothetical placement.
+        readonly property bool placingPage: !root.settledPhase
+        readonly property var leftSlices: slices("left", null)
+        readonly property var rightSlices: slices("right", null)
+        readonly property var bottomSlices: slices("bottom", null)
@@ -545,0 +774,7 @@
+            if (target) return slices(zone, target)
+            if (zone === "left") return leftSlices
+            if (zone === "right") return rightSlices
+            if (zone === "bottom") return bottomSlices
+            return slices(zone, null)
+        }
+        function slices(zone, target) {
@@ -565 +800 @@
-            const room=(across ? whole.width : whole.height)-gap*(line.length-1)
+            const room=Math.max(0,(across ? whole.width : whole.height)-gap*(line.length-1))
@@ -575 +810,22 @@
-        function put(state, animate=true) { if(!state) return; settling=animate; stacks=state.stacks || {left:[],right:[],bottom:[]}; weights=state.weights || {}; leftExtent=state.left;rightExtent=state.right;bottomExtent=state.bottom;selected=state.selected;root.viewMode=state.view
+        function validLayout(state) {
+            const zones = ["left", "right", "bottom"]
+            if (!state || !state.stacks || !state.weights || !state.selected || !Array.isArray(state.panels)
+                || !["page", "split", "focus"].includes(state.view)) return false
+            const byId = new Map()
+            for (const panel of state.panels) {
+                if (!panel || typeof panel.id !== "string" || byId.has(panel.id)
+                    || !panels.some(p => p.panelId === panel.id)
+                    || !zones.concat("floating").includes(panel.zone) || typeof panel.opened !== "boolean"
+                    || ![panel.x, panel.y, panel.width, panel.height].every(Number.isFinite)
+                    || panel.width <= 0 || panel.height <= 0) return false
+                byId.set(panel.id, panel)
+            }
+            return byId.size === panels.length && Object.values(state.weights).every(w => Number.isFinite(w) && w > 0)
+                && zones.every(zone => {
+                    const ids = state.stacks[zone]
+                    return Number.isFinite(state[zone]) && state[zone] > 0 && typeof state.selected[zone] === "string"
+                        && Array.isArray(ids) && new Set(ids).size === ids.length
+                        && ids.every(id => id === "*" || byId.get(id)?.zone === zone)
+                })
+        }
+        function put(state, animate=true) { if(!state) return; settling=animate; stacks=state.stacks; weights=state.weights; leftExtent=state.left;rightExtent=state.right;bottomExtent=state.bottom;selected=state.selected;root.viewMode=state.view
@@ -581,0 +838 @@
+        function panelFlush(id) { return root.controller.panels.find(panel => panel.id === id)?.flush === true }
@@ -584,0 +842,11 @@
+            return bounds(zone, has("left",target) ? leftExtent : null, has("right",target) ? rightExtent : null,
+                          has("bottom",target) ? bottomExtent : null, bottomUnderCenter)
+        }
+        function preparationArea(key) {
+            if (!root.pageWorkspaces || key !== root.preloadFirst) return central
+            const state = validLayout(root.pageStates[key]) ? root.pageStates[key] : pageState(key, true)
+            const extent = side => state.panels.some(p => p.opened && p.zone === side && root.onPage(p.id, key)) ? state[side] : null
+            return bounds("center", extent("left"), extent("right"), extent("bottom"),
+                          (root.pageSpans[key] || shell.bottomSpan) === "center")
+        }
+        function bounds(zone, left, right, bottom, underCenter) {
@@ -586,3 +854,7 @@
-            const l=has("left",target) ? Math.round(Math.min(leftExtent,width*0.32)) : 0
-            const r=has("right",target) ? Math.round(Math.max(root.panelMinimum,Math.min(rightExtent,width*0.34))) : 0
-            const b=has("bottom",target) ? Math.round(Math.min(bottomExtent,height*0.48)) : 0
+            const l=left !== null ? Math.round(Math.min(left,width*0.32)) : 0
+            const r=right !== null ? Math.round(Math.max(root.panelMinimum,Math.min(right,width*0.34))) : 0
+            // bottom_span "center": in a low window the bottom panel gives way before the centre (Daniel 20/11/2026:
+            // at 1100 x 700 the Description stood higher than the bill): the centre keeps at least centreShare of
+            // the height, the panel takes the rest, never less than Theme.size.PANEL_MIN nor more than its own extent
+            const b=bottom !== null ? Math.round(Math.min(bottom,underCenter
+                ? Math.max(Theme.size.PANEL_MIN,height*(1-centreShare)-Theme.layout.GAP) : height*0.48)) : 0
@@ -590 +862,3 @@
-            if(zone==="left") return Qt.rect(0,0,l,height-b-bg)
+            // services["bottom_span"]: "wide" (Meridiana) runs the bottom under the left and the centre; "center" only
+            // under the centre, and the left goes to the foot as the right does
+            if(zone==="left") return Qt.rect(0,0,l,underCenter ? height : height-b-bg)
@@ -592 +866 @@
-            if(zone==="bottom") return Qt.rect(0,height-b,width-r-rg,b)
+            if(zone==="bottom") return underCenter ? Qt.rect(l+lg,height-b,width-l-lg-r-rg,b) : Qt.rect(0,height-b,width-r-rg,b)
@@ -594,0 +869,34 @@
+        // A page's workspace at its first visit, as its host declared it (scaffold.workspaceFor); what it does not
+        // declare stays as the window has it. `home`: as at the first start (Restore the default layout)
+        function pageState(page, home) {
+            const w=shell.workspaceFor(page)
+            const size=side=>side==="left" && w.leftFraction > 0
+                ? Math.max(Theme.size.PANEL_MIN, Math.round(width * w.leftFraction))
+                : w.sizes[side]!==undefined ? w.sizes[side] : home ? w.firstSizes[side]
+                : side==="left" ? leftExtent : side==="right" ? rightExtent : bottomExtent
+            return {stacks:Object.assign({left:[],right:[],bottom:[]}, w.stacks),weights:{},
+                left:size("left"),right:size("right"),bottom:size("bottom"),
+                selected:{left:"project",right:"properties",bottom:"checks"},view:root.viewMode,
+                panels:panels.map(p=>({id:p.panelId,zone:w.zones[p.panelId] || w.homes[p.panelId] || p.zone,
+                    opened:!!w.open[p.panelId],x:p.floatX,y:p.floatY,width:p.floatWidth,height:p.floatHeight}))}
+        }
+        function pagesWithCurrent() { const states=Object.assign({},root.pageStates); states[root.phase]=snapshot(); return states }
+        // Leaving a page keeps its arrangement; the next page comes back as it was left, or as declared
+        function switchPage(from, to) {
+            if(!root.pageWorkspaces || !to || from===to) return
+            cancelDrag()
+            const states=Object.assign({},root.pageStates)
+            if(from) states[from]=snapshot()
+            root.pageStates=states
+            put(validLayout(states[to]) ? states[to] : pageState(to, true), false)
+        }
+        function allowPanels(page) { bottomUnderCenter=(root.pageSpans[page] || shell.bottomSpan)==="center"
+            for(const p of panels) p.phaseAllowed=root.onPage(p.panelId, page) }
+        property bool initialized: false
+        // the first arrangement a turn later, when the host's panel delegates are there
+        Component.onCompleted: initLater.ask()
+        M.Later { id: initLater; onTriggered: {
+            workspace.allowPanels(root.phase)
+            if (root.pageWorkspaces) workspace.put(workspace.pageState(root.phase, true), false)
+            workspace.initialized = true
+        } }
@@ -596 +904 @@
-        function togglePanel(id) { const p=panels.find(p => p.panelId===id); if(p) { if(p.opened && !p.selected) selectPanel(id); else p.opened=!p.opened; if(p.opened) selectPanel(id); arrangementChanged() } }
+        function togglePanel(id) { const p=panels.find(p => p.panelId===id); if(p && p.phaseAllowed) { if(p.opened && !p.selected) selectPanel(id); else p.opened=!p.opened; if(p.opened) selectPanel(id); arrangementChanged() } }
@@ -610,2 +918,2 @@
-                let back=(collapsedEdges[zone] || []).map(id=>panels.find(p=>p.panelId===id)).filter(p=>p && !p.opened)
-                if(!back.length) back=panels.filter(p=>p.panelId===homeCards[zone])
+                let back=(collapsedEdges[zone] || []).map(id=>panels.find(p=>p.panelId===id)).filter(p=>p && !p.opened && p.phaseAllowed)
+                if(!back.length) back=panels.filter(p=>p.panelId===homeCards[zone] && p.phaseAllowed && shell.hasPanel(p.panelId))
@@ -626,2 +934,2 @@
-            let back=(collapsedEdges[zone] || []).map(id=>panels.find(p=>p.panelId===id)).filter(p=>p && !p.opened)
-            if(!back.length) back=panels.filter(p=>p.panelId===homeCards[zone])
+            let back=(collapsedEdges[zone] || []).map(id=>panels.find(p=>p.panelId===id)).filter(p=>p && !p.opened && p.phaseAllowed)
+            if(!back.length) back=panels.filter(p=>p.panelId===homeCards[zone] && p.phaseAllowed && shell.hasPanel(p.panelId))
@@ -632,0 +941,2 @@
+            if(root.pageWorkspaces) { root.cleanScreen=false; root.shapeLayouts={}; root.shapePins={}; root.pageStates={}
+                put(pageState(root.phase, true)); shell.layoutRestored(false); return }
@@ -635 +945 @@
-            panels.forEach(p => p.opened=true)
+            panels.forEach(p => p.opened=shell.hasPanel(p.panelId))
@@ -642 +952 @@
-        function floatPanel(id) { const p=panels.find(p => p.panelId===id); p.floatX=p.x; p.floatY=p.y; p.floatWidth=p.width; p.floatHeight=p.height; p.zone="floating"; arrangementChanged() }
+        function floatPanel(id) { const p=panels.find(p => p.panelId===id); p.floatX=p.x; p.floatY=p.y; p.floatWidth=p.width; p.floatHeight=p.height; unstack(id); p.zone="floating"; arrangementChanged() }
@@ -794,21 +1104,19 @@
-        DockPanel { id: project; objectName: "leftPanel"; panelId: "project"; zone: "left"; title: L.project; workspace: root.workspaceItem
-            phaseAllowed: root.phase==="model" || root.phase==="plant"
-            phaseLeaving: root.leavingPhase!=="" && !!workspace.phaseCards.project && !phaseAllowed
-            Loader { objectName: "projectPartLoader"; anchors.fill: parent; source: root.partSources.project || "ProjectPanel.qml" } }
-        DockPanel { id: properties; objectName: "rightPanel"; panelId: "properties"; zone: "right"; title: root.inspectorTitle; workspace: root.workspaceItem
-            // R597, R564: the card's own «?», at the right end of its head as the sections' (Card.qml)
-            helpName: "propertiesHelp"; helpShown: root.phase !== "model" || typeof inspectors === "undefined"
-            helpKey: typeof helpBook !== "undefined" && helpBook ? helpBook.cardKey : ""
-            // R625: made again whole if Qt threw the warmed one away half made (M.WholeLoader)
-            Repeater { model: inspectorPhases
-                M.PhaseLoader { objectName: "propertiesPartLoader"; required property string phaseId
-                    anchors.fill: parent
-                    M.PhaseFade { current: root.phase===phaseId; leaving: root.leavingPhase===phaseId; animateEntry: root.leavingPhase!=="" }
-                    shown: root.phase===phaseId
-                    source: root.partSources[phaseId+"_properties"] || root.partSources[phaseId+"Inspector"] || (phaseId==="plant" ? root.partSources.plant : "") || root.partSources.properties || "PropertiesPanel.qml"
-                }
-            } }
-        DockPanel { id: checks; objectName: "checksPanel"; panelId: "checks"; zone: "bottom"; title: checksLoader.item && checksLoader.item.panelTitle!==undefined ? checksLoader.item.panelTitle : L.checks; workspace: root.workspaceItem
-            Loader { id: checksLoader; objectName: "checksPartLoader"; anchors.fill: parent; source: root.partSources.checks || "ChecksPanel.qml"
-                onLoaded: if(!root.partSources.checks) item.phase=Qt.binding(()=>root.phase) } }
-        Rectangle {
+        DockPanel { id: project; objectName: "leftPanel"; panelId: "project"; zone: "left"; title: shell.panelTitle("project"); workspace: root.workspaceItem
+            opened: shell.hasPanel("project")
+            Loader { anchors.fill: parent; source: shell.panelSource("project") } }
+        DockPanel { id: properties; objectName: "rightPanel"; panelId: "properties"; zone: "right"; title: shell.words.properties; workspace: root.workspaceItem
+            opened: shell.hasPanel("properties")
+            Loader { anchors.fill: parent; source: shell.panelSource("properties") || "PropertiesPanel.qml" } }
+        DockPanel { id: checks; objectName: "checksPanel"; panelId: "checks"; zone: "bottom"; title: shell.panelTitle("checks"); workspace: root.workspaceItem
+            opened: shell.hasPanel("checks")
+            Loader { anchors.fill: parent; source: shell.panelSource("checks") } }
+        Repeater { id: hostPanels; onItemAdded: (index, item) => item.phaseAllowed=root.onPage(item.panelId, root.phase); model: controller.panels.filter(p=>!["project","properties","checks"].includes(p.id))
+            DockPanel { required property var modelData
+                objectName: "panel_"+modelData.id; panelId: modelData.id; title: modelData.title || ""
+                zone: modelData.zone || "right"; workspace: root.workspaceItem
+                // Meridiana R597, R564: the card's own «?» (services['help'] has its text), as the «Deliverables» card
+                helpKey: modelData.help || ""
+                Loader { anchors.fill: parent; source: modelData.source || "" }
+            }
+        }
+        M.Surface {
@@ -821,44 +1129,30 @@
-            radius: Theme.radius.CARD; color: Theme.colors.panel; border.color: Theme.colors.line; clip: true
-            Loader {
-                id: viewsTop
-                objectName: "viewsTrailing"
-                readonly property url part: root.partSources[root.phase+"Trailing"] || ""
-                // R449: a url is never === "" (the band of 56 px stood empty above the views once the bar had no room)
-                active: part.toString() !== "" && views.shown && !phaseHeader.trailingShown && !root.cleanScreen
-                source: active ? part : ""
-                x: Theme.layout.PAD; y: Theme.layout.PAD; width: parent.width - 2 * x
-                // R553: the part's own height when it asks more (the shadows of Production one above the other)
-                height: active ? Math.max(3 * Math.ceil(Theme.measureText("Hg", "secondary").height) + 2 * Theme.space.XS,
-                                          item ? item.implicitHeight : 0) : 0
-            }
-            // A visual helper inside SplitView becomes a pane, even at zero width, with its own handle.
-            M.PhaseFade {
-                target: views
-                current: views.shown
-                leaving: ["model","plant"].includes(root.leavingPhase)
-                retained: true
-            }
-            T.SplitView {
-                id: views; anchors.fill: parent; anchors.margins: Theme.layout.PAD
-                anchors.topMargin: Theme.layout.PAD + (viewsTop.active ? viewsTop.height + Theme.space.S : 0)
-                orientation: root.viewsArrangement==="stacked" ? Qt.Vertical : Qt.Horizontal
-                // r24-fasi (studio 41, S5): the plan and the 3D stay up in the phases that do not show them, under
-                // the page of the phase, not drawn (opacity 0: the scene graph skips them, the 3D does not render) and
-                // out of reach (enabled): made visible again they were laid out, sized and rendered anew, 55 ms of
-                // Modellazione (the 3D's targets at 3200 x 1920 with MSAA)
-                readonly property bool shown: root.phase==="model" || root.phase==="plant"
-                handle: Rectangle { implicitWidth: Theme.space.S; implicitHeight: Theme.space.S; color: Theme.colors.panel }
-                Item {
-                    visible: root.viewMode!=="3d"; T.SplitView.fillWidth: true; T.SplitView.fillHeight: true; T.SplitView.minimumWidth: Theme.size.PANEL_MIN; T.SplitView.minimumHeight: Theme.size.PANEL_MIN
-                    clip: true
-                    // R504: while a card is carried the views keep their size (the room made by the cards clips
-                    // them at natural size): the 3D's buffers are not rebuilt at every target, and they take their place once, at the drop.
-                    DockView { id: planLoader; frozen: workspace.draggedPanel!==""; anchors.fill: !frozen ? parent : null
-                        source: root.planSource.toString() ? root.planSource : "../../../Plan.qml" }
-                    Row {
-                        visible: !root.planSource.toString()
-                        x: Theme.space.M; y: Theme.space.M; spacing: Theme.space.XXS
-                        M.ToolButton { iconName: "plan"; mode: "icons"; tip: L.plan; onClicked: root.viewMode="plan" }
-                        M.ToolButton { iconName: "3d"; mode: "icons"; tip: L.view3d; onClicked: root.viewMode="3d" }
-                        M.ToolButton { iconName: "both"; mode: "icons"; tip: L.both; onClicked: root.viewMode="both" }
-                        M.ToolButton { iconName: "fit"; mode: "icons"; tip: L.fit; onClicked: root.planItem.fit() }
+            readonly property bool framed: controller.pages.find(page => page.id === root.phase)?.framed !== false
+            readonly property bool flush: controller.pages.find(page => page.id === root.phase)?.flush === true
+            maskContent: flush; keepMaskOnResize: flush
+            color: framed ? Theme.colors.panel : "transparent"
+            border.color: Theme.colors.line; border.width: framed ? Theme.line.HAIR : 0
+            Repeater {
+                id: pages
+                model: controller.pages
+                M.PhaseLoader {
+                    id: phaseLoader
+                    required property var modelData
+                    objectName: "page_"+modelData.id
+                    // a page not in view keeps its size (a drag, the workspace of another page); the page in view follows
+                    // the centre, unless held during a drag or while its workspace is put (settledPhase)
+                    readonly property real pad: modelData.framed && !modelData.flush ? Theme.layout.PAD : 0
+                    readonly property bool follows: shown && root.settledPhase===modelData.id && !(workspace.resizing && workspace.holdContent)
+                    property real heldWidth: 0; property real heldHeight: 0
+                    x: pad; y: pad
+                    width: follows ? parent.width-2*pad : heldWidth
+                    height: follows ? parent.height-2*pad : heldHeight
+                    onWidthChanged: if(follows) heldWidth=width
+                    onHeightChanged: if(follows) heldHeight=height
+                    property bool visited: false
+                    property bool preloaded: false
+                    property bool preloadFailed: false
+                    property Component preloadComponent: null
+                    function sizeForPreparation() {
+                        const area = workspace.preparationArea(modelData.id)
+                        heldWidth = area.width - 2 * pad
+                        heldHeight = area.height - 2 * pad
@@ -865,0 +1160,25 @@
+                    function inspectPreparation() {
+                        const warmup = pagePreloader.item
+                        if (warmup?.loading === phaseLoader) warmup.inspectLater.ask()
+                    }
+                    onContentReadyChanged: if (contentReady) inspectPreparation()
+                    onStatusChanged: if (status === Loader.Error) inspectPreparation()
+                    M.PhaseFade {
+                        current: phaseLoader.shown
+                        leaving: root.leavingPhase === modelData.id
+                        // Let visibility-dependent layouts (split cards, tables) settle
+                        // without painting or accepting input on the hidden page.
+                        retained: phaseLoader.budgetedPreparation && phaseLoader.contentReady && modelData.id === root.preloadFirst
+                    }
+                    // A visit may precede the next idle turn. Drop the invalid
+                    // incubation before the foreground loader can promote it.
+                    shown: root.phase === modelData.id
+                        && !(pagePreloader.item?.loading === phaseLoader && pagePreloader.item.restartPending)
+                    onShownChanged: if(shown) { visited=true; if(item) item.forceActiveFocus() }
+                    onLoaded: if(shown && item) item.forceActiveFocus()
+                    // On the first visit use the normal foreground loading policy. Keeping
+                    // a visited page alive must not depend on a hidden preload's lifetime.
+                    budgetedPreparation: !visited && pagePreloader.item?.loading === phaseLoader && pagePreloader.item.creating
+                    wanted: visited || shown || preloaded || budgetedPreparation
+                    source: preloadComponent ? "" : modelData.source
+                    sourceComponent: preloadComponent
@@ -867,55 +1186 @@
-                Rectangle {
-                    objectName: "view3dHost"; visible: root.viewMode!=="plan" && (root.viewsArrangement!=="one" || root.viewMode==="3d")
-                    T.SplitView.preferredWidth: Math.round(views.width*0.45); T.SplitView.minimumWidth: Theme.size.PANEL_MIN
-                    T.SplitView.preferredHeight: Math.round(views.height/2); T.SplitView.minimumHeight: Theme.size.PANEL_MIN
-                    color: Theme.colors.d3.sky_bottom; radius: Theme.radius.VIEW; clip: true
-                    // r24-fasi: hidden (the plan alone), the 3D keeps its size, so its buffers are not made again
-                    DockView { id: sceneLoader; frozen: workspace.draggedPanel!==""; anchors.fill: !frozen && parent.visible ? parent : null; source: root.view3dSource }
-                    // R598: the views of a phase that does not show them are only transparent: the 3D is told
-                    Binding { target: sceneLoader.item; property: "onShow"; value: views.shown; when: !!sceneLoader.item && sceneLoader.item.onShow !== undefined }
-                    Column { anchors.centerIn: parent; spacing: Theme.space.M; visible: !root.view3dSource.toString()
-                        M.Icon { anchors.horizontalCenter: parent.horizontalCenter; iconName: "3d"; width: Theme.icon.TILE; height: width }
-                        M.CopyLabel { text: L.view3d; textStyle: "title"; anchors.horizontalCenter: parent.horizontalCenter }
-                        M.CopyLabel { text: L.placeholder; textStyle: "description" }
-                    }
-                    M.ToolButton { visible: !root.view3dSource.toString(); x: Theme.space.M; y: Theme.space.M; iconName: "both"; mode: "icons"; tip: L.both; onClicked: root.viewMode="both" }
-                }
-            }
-            // R437: the state of the numbers, the same on every page that shows them. The old ones stay, marked.
-            Rectangle {
-                id: yearBanner; objectName: "yearBanner"; z: 2
-                readonly property var year: shell.yearState
-                M.PhaseFade {
-                    current: ["production","consumption","economics","report"].includes(root.phase) && yearBanner.year.state==="stale"
-                    leaving: ["production","consumption","economics","report"].includes(root.leavingPhase) && yearBanner.year.state==="stale"
-                }
-                x: Theme.layout.PAD; y: Theme.layout.PAD; width: parent.width-2*Theme.layout.PAD
-                height: visible ? Theme.size.CONTROL+2*Theme.space.XS : 0
-                radius: Theme.radius.INNER; color: Theme.colors.select_bg
-                M.CopyLabel { objectName: "yearBannerText"; x: Theme.space.M; width: parent.width-x-yearCompute.width-2*Theme.space.M; anchors.verticalCenter: parent.verticalCenter
-                    text: backend.computing===true ? shell.yearComputing : yearBanner.year.text; elide: Text.ElideRight
-                    M.ToolTip { text: yearBanner.year.text; visible: bannerHover.hovered }
-                    HoverHandler { id: bannerHover } }
-                M.Button { id: yearCompute; objectName: "yearBannerCompute"; text: L.calculate; flat: true; enabled: backend.computing!==true
-                    anchors.right: parent.right; anchors.rightMargin: Theme.space.XS; anchors.verticalCenter: parent.verticalCenter
-                    onClicked: shell.trigger("compute") }
-            }
-            // R625 (the Balance page left empty): a page warmed while hidden and thrown away half made by Qt is made
-            // again, whole, when its phase is shown (M.WholeLoader)
-            Repeater { model: ["production","consumption","economics","report"]
-                M.PhaseLoader { required property string modelData
-                    objectName: "phasePageLoader-" + modelData
-                    anchors.fill: parent; anchors.margins: Theme.layout.PAD
-                    anchors.topMargin: Theme.layout.PAD+(yearBanner.visible ? yearBanner.height+Theme.space.S : 0)
-                    property bool visited: false
-                    M.PhaseFade { current: root.phase===modelData; leaving: root.leavingPhase===modelData }
-                    shown: root.phase===modelData
-                    onShownChanged: if(shown) visited=true
-                    wanted: visited || shown || (root.pagesWarm && modelData!=="report")
-                    source: root.partSources[modelData] || ""
-                }
-            }
-            Prototype.YearChart { id: chart; anchors.fill: parent; anchors.margins: Theme.layout.PAD
-                M.PhaseFade { current: root.phase==="production" && !root.partSources.production; leaving: root.leavingPhase==="production" && !root.partSources.production } }
-            M.CopyLabel { anchors.centerIn: parent; text: L.placeholder; textStyle: "description"
-                visible: !["model","plant","production"].includes(root.phase) && !root.partSources[root.phase] }
+            }
@@ -925,0 +1191 @@
+                id: handle
@@ -930 +1196 @@
-                x: vertical ? 0 : modelData==="left" ? workspace.slot("left").width : workspace.slot("right").x-Theme.layout.GAP
+                x: vertical ? workspace.slot("bottom").x : modelData==="left" ? workspace.slot("left").width : workspace.slot("right").x-Theme.layout.GAP
@@ -939,2 +1205,25 @@
-                onPressed: mouse => { workspace.settling=false; start=mapToItem(workspace,mouse.x,mouse.y)
-                    extent=modelData==="left" ? workspace.leftExtent : modelData==="right" ? workspace.rightExtent : workspace.bottomExtent }
+                onCanceled: { workspace.resizing=false; workspace.resizeCursor=Qt.ArrowCursor }
+                onPressed: mouse => { workspace.settling=false; workspace.resizing=true; workspace.resizeCursor=cursorShape
+                    start=mapToItem(workspace,mouse.x,mouse.y)
+                    extent=shown() }
+                // The size shown, not the one asked: past a limit the extent keeps what the pointer asked, and the next
+                // gesture started from there, the border standing still until the pointer made up the difference
+                // (21/11/2026, Quotario's Description dragged up past its largest size, then down). At the release the
+                // extent becomes the size shown.
+                function shown() { const r=workspace.slot(modelData); return modelData==="bottom" ? r.height : r.width }
+                function settle() {
+                    if(modelData==="left") workspace.leftExtent=shown()
+                    else if(modelData==="right") workspace.rightExtent=shown()
+                    else workspace.bottomExtent=shown()
+                }
+                // Daniel 21/11/2026 (Meridiana's borders jerky in every phase): one size for each turn of the events, as a
+                // column's edge (DataHeader): the pointer gives several moves in a frame, the page is laid out once
+                property point at
+                M.Later { id: stepLater; onTriggered: handle.apply() }
+                function apply(done) {
+                    if(!pressed && !done) return
+                    workspace.stepped()
+                    if(modelData==="left") workspace.leftExtent=Math.max(Theme.size.PANEL_MIN,extent+at.x-start.x)
+                    else if(modelData==="right") workspace.rightExtent=Math.max(root.panelMinimum,extent-at.x+start.x)
+                    else workspace.bottomExtent=Math.max(Theme.size.PANEL_MIN,extent-at.y+start.y)
+                }
@@ -943,4 +1232,2 @@
-                    const p=mapToItem(workspace,mouse.x,mouse.y)
-                    if(modelData==="left") workspace.leftExtent=Math.max(Theme.size.PANEL_MIN,extent+p.x-start.x)
-                    else if(modelData==="right") workspace.rightExtent=Math.max(root.panelMinimum,extent-p.x+start.x)
-                    else workspace.bottomExtent=Math.max(Theme.size.PANEL_MIN,extent-p.y+start.y)
+                    at=mapToItem(workspace,mouse.x,mouse.y)
+                    stepLater.ask()
@@ -947,0 +1235 @@
+                onReleased: { apply(true); settle(); workspace.resizing=false; workspace.resizeCursor=Qt.ArrowCursor }
@@ -950,0 +1239,10 @@
+        }
+        // Daniel 21/11/2026 (a recording of Quotario: the pointer showed the sign of moving a card, or of a text, while
+        // a border was dragged): Qt Quick takes the pointer's sign from the item under it, and at every move the pointer
+        // is past the thin handle until the border reaches it a frame later, or past a limit where the border stops. So,
+        // for the whole gesture, a cover over the workspace with the resizing sign; it takes no button.
+        MouseArea {
+            // over the whole window, the bar at the foot too
+            objectName: "resizeCursorCover"; parent: Window.contentItem; anchors.fill: parent; z: 1000
+            visible: workspace.resizing && workspace.resizeCursor !== Qt.ArrowCursor
+            acceptedButtons: Qt.NoButton; cursorShape: workspace.resizeCursor
@@ -969 +1267 @@
-            M.CopyLabel { id: hintText; anchors.centerIn: parent; text: L.altTabs; textStyle: "secondary"; color: Theme.colors.text2 }
+            M.CopyLabel { id: hintText; anchors.centerIn: parent; text: shell.words.altTabs; textStyle: "secondary"; color: Theme.colors.text2 }
@@ -1020 +1318,3 @@
-                onPressed: mouse => { workspace.settling=false; const p=mapToItem(workspace,mouse.x,mouse.y); start=across ? p.x : p.y; a=workspace.weights[modelData.first] || 1; b=workspace.weights[modelData.second] || 1 }
+                onReleased: { workspace.resizing=false; workspace.resizeCursor=Qt.ArrowCursor }
+                onCanceled: { workspace.resizing=false; workspace.resizeCursor=Qt.ArrowCursor }
+                onPressed: mouse => { workspace.settling=false; workspace.resizing=true; workspace.resizeCursor=cursorShape; const p=mapToItem(workspace,mouse.x,mouse.y); start=across ? p.x : p.y; a=workspace.weights[modelData.first] || 1; b=workspace.weights[modelData.second] || 1 }
@@ -1052 +1352 @@
-    footer: RowLayout {
+    footer: StatusBar {
@@ -1056,110 +1356,18 @@
-        // R645 (Daniel 15/11/2026: «il testo e i simboli fuori scheda vorrei che avessero margine sopra quanto ne hanno
-        // sotto»): a control's height and Theme.space.XS above and under it, and no gap over it (the cards end at its
-        // top): its signs 10 from the cards and 10 from the window's foot (until R645 19 and 10)
-        height: Theme.size.CONTROL+2*Theme.space.XS; spacing: Theme.space.XXS
-        // R486: as far from the window's side as the panels above and the bar's right end (Theme.layout.EDGE)
-        // R537 (study 38): a save told as Office and Blender do, in this bar: the tick of the checks when done, their
-        // stop sign for an error (in red, until its cross); the sentence of a save fades at its end (noticeFading).
-        readonly property string noticeKind: backend.error ? "" : shell.noticeKind
-        M.Icon { id: statusNoticeIcon; objectName: "statusNoticeIcon"; Layout.leftMargin: Theme.layout.EDGE; Layout.alignment: Qt.AlignVCenter
-            visible: parent.noticeKind==="done" || parent.noticeKind.startsWith("error")
-            name: parent.noticeKind.startsWith("error") ? "symbol:fail" : "symbol:ok"; dimDisabled: false
-            width: Theme.icon.CONTROL-2; height: width; opacity: statusHint.opacity }
-        M.CopyLabel { id: statusHint; objectName: "statusHint"; Layout.leftMargin: statusNoticeIcon.visible ? Theme.space.XS : Theme.layout.EDGE; Layout.alignment: Qt.AlignVCenter; text: backend.error || shell.notice || (["model","plant"].includes(root.phase) && !root.fileOpen ? (root.planItem && root.planItem.statusText!==undefined ? root.planItem.statusText : root.planItem && root.planItem.tool==="rectangle" ? L.drawHint : L.selectHint) : root.fileOpen ? "" : (backend.yearNote || ""))
-            textStyle: "secondary"; Layout.fillWidth: true; elide: Text.ElideRight
-            color: parent.noticeKind.startsWith("error") ? Theme.colors.danger : Theme.colors[spec.tone]
-            opacity: parent.noticeKind==="done" && shell.noticeFading ? 0 : 1
-            Behavior on opacity { NumberAnimation { duration: Theme.reducedMotion ? 0 : Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
-            // a sentence cut by a narrow window, whole under the pointer
-            HoverHandler { id: statusHintHover }
-            M.ToolTip { visible: statusHintHover.hovered && statusHint.truncated; text: statusHint.text } }
-        M.ProgressBar { objectName: "statusSaving"; visible: parent.noticeKind==="busy"; indeterminate: true
-            Layout.preferredWidth: 80; Layout.alignment: Qt.AlignVCenter }
-        M.Button { objectName: "statusSaveAs"; flat: true; text: L.saveAs; visible: parent.noticeKind==="error"; padding: Theme.space.S
-            onClicked: { shell.dismissNotice(); shell.trigger("save_as") } }
-        M.Button { objectName: "statusNoticeClose"; flat: true; iconName: "x"; tip: L.close; visible: parent.noticeKind.startsWith("error")
-            padding: Theme.space.S; onClicked: shell.dismissNotice() }
-        M.Button { objectName: "arrangeUndo"; flat: true; text: L.undo; visible: root.arrangeUndo!==null; padding: Theme.space.S; onClicked: root.undoArrange() }
-        // R598 (study 48): the one bar of the heavy jobs, the year among them (backend/work.py adopts its progress)
-        WorkBar { id: statusProgress; Layout.alignment: Qt.AlignVCenter }
-        // R623 (Daniel 15/11/2026: «togli da qua sotto in basso a destra i vari segnetti di to fix, to check, to know»):
-        // no counts of the checks in this bar; they are in the Checks panel (Ctrl+J, Ctrl+Shift+M, the panels' menu)
-        // ui/window.py: measure_label: what the selection measures. Where the pointer is went to the plan, by the
-        // scale (R484): here its width changed at every step of the pointer and moved the counts and the progress.
-        M.CopyLabel { objectName: "statusMeasure"; visible: text !== ""; textStyle: "secondary"
-            text: ["model","plant"].includes(root.phase) && !root.fileOpen && root.planItem && root.planItem.measureText!==undefined ? root.planItem.measureText : "" }
-        StatusButton { objectName: "statusPanelLeft"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "panel-left"; tip: shell.sideTip("left",workspace.edgeCards("left")); seen: workspace.has("left"); onClicked: workspace.toggleEdge("left")
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() } }
-        StatusButton { objectName: "statusPanelBottom"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "panel-bottom"; tip: shell.sideTip("bottom",workspace.edgeCards("bottom")); seen: workspace.has("bottom"); onClicked: workspace.toggleEdge("bottom")
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() } }
-        StatusButton { objectName: "statusPanelRight"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "panel-right"; tip: shell.sideTip("right",workspace.edgeCards("right")); seen: workspace.has("right"); onClicked: workspace.toggleEdge("right")
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() } }
-        StatusButton { id: statusHelpButton; objectName: "statusHelp"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "circle-question-mark"; tip: L.help; onClicked: root.helpOpen=!root.helpOpen
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() }
-            M.Menu { id: panelMenu; y: -implicitHeight
-                M.MenuItem { text: L.project; onTriggered: workspace.togglePanel("project") }
-                M.MenuItem { text: L.properties; onTriggered: workspace.togglePanel("properties") }
-                M.MenuItem { text: L.checks; onTriggered: workspace.togglePanel("checks") }
-                M.MenuItem { text: L.restore; onTriggered: workspace.restore() }
-            }
-        }
-        M.Button { objectName: "statusMeridio"; text: L.meridio; flat: true; padding: Theme.space.M; onClicked: root.helpOpen=!root.helpOpen
-            // As wide as the button of the Widgets (78 px): the Row's own implicit width lags behind its label.
-            implicitWidth: Theme.icon.CONTROL+Theme.space.XS+meridioWord.implicitWidth+2*Theme.space.M
-            contentItem: Row { spacing: Theme.space.XS
-                Image { objectName: "statusMeridioIcon"; width: Theme.icon.CONTROL; height: width; anchors.verticalCenter: parent.verticalCenter
-                    sourceSize: Qt.size(width, height); fillMode: Image.PreserveAspectFit
-                    // R619: Meridio still, his solid faces (gui/backend/assistant.FigureImages)
-                    source: root.partSources.assistant ? "image://assistant/sticker" : mascotSource }
-                M.CopyLabel { id: meridioWord; text: L.meridio; textStyle: "secondary"; color: Theme.colors.text; anchors.verticalCenter: parent.verticalCenter }
-            }
-        }
-        Item { Layout.preferredWidth: Theme.space.L }
-    }
-    // R628 (Daniel 15/11/2026: «non mi piace il fatto che non sia utilizzabile meridio» with a window open; his choice:
-    // the windows stay inside the program and Meridio stays over them, usable): Meridio's stage (M.Stage), in Qt's
-    // overlay over the windows (Theme.stack.ASSISTANT) and under the menus and tooltips (POPUP); only his own surfaces
-    // take the pointer (his character, his bubble, R570's shields)
-    M.Stage {
-        id: assistantStage; objectName: "assistantStage"
-        parent: T.Overlay.overlay
-        z: Theme.stack.ASSISTANT
-    }
-    Item {
-        id: meridio; objectName: "meridio"; parent: assistantStage.contentItem
-        visible: !root.fileOpen && !root.partSources.assistant
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        x: Math.max(0,root.width-shell.metrics.rightWidth-width-Theme.space.XXL)
-        y: Math.max(0,root.height-shell.metrics.checksHeight-height-Theme.space.XXL)
-        width: Theme.icon.TILE*2; height: width; z: 100
-        Behavior on x { enabled: root.helpMoving; NumberAnimation { duration: Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
-        Behavior on y { enabled: root.helpMoving; NumberAnimation { duration: Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
-        Image { anchors.fill: parent; source: mascotSource; sourceSize.width: width*Screen.devicePixelRatio; sourceSize.height: height*Screen.devicePixelRatio }
-        MouseArea { anchors.fill: parent; drag.target: meridio; drag.minimumX: 0; drag.maximumX: root.width-meridio.width
-            drag.minimumY: 0; drag.maximumY: root.height-meridio.height; cursorShape: Qt.SizeAllCursor
-            onClicked: root.helpOpen=!root.helpOpen }
-        Accessible.role: Accessible.Button; Accessible.name: L.meridio
-        M.Card {
-            visible: root.helpOpen; title: L.guide; closable: true; onClosed: root.helpOpen=false
-            width: Theme.size.BUBBLE_MIN_WIDTH; height: Theme.size.BUBBLE_MIN_HEIGHT
-            x: Math.max(-meridio.x,Math.min(-width-Theme.space.M,root.width-meridio.x-width))
-            y: Math.max(-meridio.y,Math.min(0,root.height-meridio.y-height))
-            M.ReadableText { anchors.fill: parent; text: shell.helpText(root.phase); wrapMode: Text.WordWrap; textStyle: "description" }
-        }
-    }
-    Loader {
-        // Above header, pages and footer (R612: Meridio «finisce dietro la barra degli strumenti»), and since R628 over
-        // the windows too: on Meridio's stage, in Qt's overlay, under the menus and tooltips. Not a full-window item of
-        // the overlay itself: there it would take the presses that close a popup (D05, D07), and a modal window would
-        // take his. The host and its layer are plain items, which take no press; only his surfaces do.
-        parent: assistantStage.contentItem
-        // visible even with File open: the host decides (the tour is hosted there, the character is not, R21 F6c)
-        anchors.fill: parent; source: root.partSources.assistant || ""
-        onLoaded: {
-            item.workbench=root
-            item.width=Qt.binding(()=>root.width)
-            item.height=Qt.binding(()=>root.height)
-        }
-    }
-    CommandDialogs { anchors.fill: parent }
+        shell: root.shell; workspace: workspace; panelMenu: panelMenu
+        undoShown: root.arrangeUndo!==null
+        onUndoArrange: root.undoArrange()
+        // an assistant trusted for the session (gui/casa/mcp_link.py): a sign while it lasts, a click ends it
+        buttons: StatusButton { objectName: "assistantTrust"; Layout.preferredWidth: Theme.size.CONTROL
+            visible: root.controller.assistantTrusted; iconName: "lock-open"; tip: root.controller.assistantTip
+            onClicked: root.controller.endAssistantTrust() }
+    }
+    CloseDialog {}
+    RecoveryDialog {}
+    CommandDialogs { anchors.fill: parent; controller: root.controller }
+    D.DialogLayer { anchors.fill: parent; controller: root.controller }
+    M.Menu { id: panelMenu
+        Repeater { model: workspace.panels
+            M.MenuItem { required property var modelData; text: modelData.title; enabled: modelData.phaseAllowed
+                onTriggered: workspace.togglePanel(modelData.panelId) } }
+    }
+    Connections { target: controller; function onClosed() { root.hide() } }
@@ -1195,6 +1402,0 @@
-    MouseArea {
-        id: helpPicker; parent: T.Overlay.overlay; anchors.fill: parent; z: Theme.stack.PICKER
-        visible: false; cursorShape: Qt.WhatsThisCursor
-        onClicked: mouse => { visible=false; root.helpAt(mouse.x,mouse.y) }
-        Keys.onEscapePressed: visible=false
-    }
```

<!-- Theme/Theme.qml -->
### Theme/Theme.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Theme/Theme.qml
+++ Theme/Theme.qml
@@ -6,25 +6,28 @@
-    readonly property color disabledText: themeTokens.disabledText
-    readonly property var colors: themeTokens.colors
-    readonly property var options: themeTokens.options
-    readonly property var status: themeTokens.status
-    readonly property var space: themeTokens.space
-    readonly property var radius: themeTokens.radius
-    readonly property var type: themeTokens.type
-    readonly property var size: themeTokens.size
-    readonly property var line: themeTokens.line
-    readonly property var motion: themeTokens.motion
-    readonly property var layout: themeTokens.layout
-    readonly property var bar: themeTokens.bar
-    readonly property var icon: themeTokens.icon
-    readonly property var stack: themeTokens.stack       // R616: what stands over what (design.Stack)
-    readonly property var highlight: themeTokens.highlight      // R617: every highlight's one scale (design.Highlight)
-    readonly property var annotation: themeTokens.annotation
-    readonly property var text: themeTokens.text
-    readonly property var signs: themeTokens.signs      // R643: the signs' drawings shared with the report
-    readonly property var tokens: themeTokens.tokens
-    readonly property string fontFamily: themeTokens.fontFamily
-    readonly property string barFontFamily: themeTokens.barFontFamily
-    readonly property bool dark: themeTokens.dark
-    readonly property bool reducedMotion: themeTokens.reducedMotion
-    readonly property string textSize: themeTokens.textSize
-    readonly property int revision: themeTokens.revision
+    readonly property color disabledText: _casa_tokens.disabledText
+    readonly property var colors: _casa_tokens.colors
+    readonly property var options: _casa_tokens.options
+    readonly property var status: _casa_tokens.status
+    readonly property var space: _casa_tokens.space
+    readonly property var radius: _casa_tokens.radius
+    readonly property var type: _casa_tokens.type
+    readonly property var size: _casa_tokens.size
+    readonly property var line: _casa_tokens.line
+    readonly property var motion: _casa_tokens.motion
+    readonly property var layout: _casa_tokens.layout
+    readonly property var bar: _casa_tokens.bar
+    readonly property var icon: _casa_tokens.icon
+    readonly property var stack: _casa_tokens.stack       // R616: what stands over what (design.Stack)
+    readonly property var highlight: _casa_tokens.highlight      // R617: every highlight's one scale (design.Highlight)
+    readonly property var annotation: _casa_tokens.annotation
+    readonly property var text: _casa_tokens.text
+    readonly property var tokens: _casa_tokens.tokens
+    readonly property string fontFamily: _casa_tokens.fontFamily
+    readonly property string barFontFamily: _casa_tokens.barFontFamily
+    readonly property string monoFontFamily: _casa_tokens.monoFontFamily
+    readonly property bool dark: _casa_tokens.dark
+    readonly property bool reducedMotion: _casa_tokens.reducedMotion
+    readonly property bool phaseMotion: _casa_tokens.phaseMotion
+    readonly property string textSize: _casa_tokens.textSize
+    readonly property string density: _casa_tokens.density
+    readonly property real rowAir: _casa_tokens.rowAir
+    readonly property int revision: _casa_tokens.revision
@@ -33 +36 @@
-        themeTokens.configure(options)
+        _casa_tokens.configure(options)
@@ -36,3 +39,11 @@
-    // R586 (c): a modal window's veil shown or gone (Controls/ModalVeil.qml), for the title bar
-    function veil(on, colour) {
-        if (themeTokens.veil !== undefined) themeTokens.veil(on, colour)
+    // tr(text), tr(text, context), tr(one, many, n): the forms of qsTr (casa/translator.py)
+    function tr(message, disambiguation, n) {
+        const revision = root.revision
+        if (disambiguation === undefined && n === undefined)
+            return _casa_tokens.translate(message)
+        return _casa_tokens.translateWith(message, disambiguation || "", n === undefined ? -1 : n)
+    }
+
+    // R586 (c): the current contribution of one modal to its owner's native title bar.
+    function veil(window, source, colour) {
+        if (_casa_tokens.veil !== undefined) _casa_tokens.veil(window, source, colour)
@@ -43 +54 @@
-        return themeTokens.tooltipLayout(text)
+        return _casa_tokens.tooltipLayout(text)
@@ -65 +76 @@
-        return themeTokens.glyphAxis(text, size, weight)
+        return _casa_tokens.glyphAxis(text, size, weight)
@@ -66,0 +78 @@
+
@@ -69 +81 @@
-        return themeTokens.textBlockInk(text, width, style || "body", condensed || false)
+        return _casa_tokens.textBlockInk(text, width, style || "body", condensed || false)
@@ -71 +82,0 @@
-
@@ -75 +86 @@
-        return themeTokens.measureText(text, style || "body", condensed || false)
+        return _casa_tokens.measureText(text, style || "body", condensed || false)
```

<!-- Controls/DataSheet.qml -->
### Controls/DataSheet.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ScrollPage.qml
+++ Controls/DataSheet.qml
@@ -2 +1,0 @@
-import QtQuick.Controls as C
@@ -5,7 +4,18 @@
-// A page that scrolls in a card, as ui/style.FitArea with QScrollArea: the air of the soft ends above and under it
-// (ui/fades.py), the bar's room always kept at the right (R100), the bar outside the page and outside the fades.
-// `implicitHeight` is what the page asks: a section is as tall as that, and scrolls only with less room (R337).
-// R21 F1: the one area that scrolls a page, in place of the ScrollView and Flickable of every page. It answers as a
-// ScrollView does (contentItem, availableWidth, availableHeight, contentHeight), so a page's own logic and its tests
-// keep reading the same names.
-Item {
+// A data page (docs/27-pagine-di-dati.md, Daniel 21/11/2026: variant B of the study): names and values to read, in
+// groups, each group a tile with its title over it. The page scrolls as a whole (ScrollPage).
+//  - `groups` is [{title, rows: [{label, value, kind}]}]. The app gives every value ready to read, in the user's
+//    language, and says its kind: "text" (the default), "long", "number", "percent", "money", "date", "bool" (true or
+//    false), nothing ("" or undefined) for a value not given.
+//  - Measures: a tile is at most Theme.size.READING wide; two columns of tiles, Theme.space.XL apart, as soon as the page
+//    holds them (2 * READING + XL), else one; the page never grows past that width. The sheet stands the page's margins
+//    from the sides (design.Layout.PAGE), in the middle (`align` "center") or at the left ("start").
+//  - Inside a tile everything is Theme.layout.TITLE_X from the four sides; a hair between two rows, Theme.space.M away
+//    from both. The group's title starts on the same line as the names (TITLE_X), Theme.space.M over its tile.
+//  - The columns are balanced: the groups keep their order and the second column starts where the two come nearest
+//    in height, so that two tiles of different heights side by side leave no hole at the foot of one.
+//  - A row: the name at the left, the value at the right end of the same line; a value that does not fit beside its
+//    name, and every "long" one, goes under the name, from the left, wrapping.
+//  - Every value can be selected and copied (ReadableText, Tab reaches it); the reader hears «name: value».
+//  - `compact`: the form of a low tile or a narrow panel (docs/27, rule 11): one column, no group titles, no page
+//    margins; `rows` alone ([{label, value, kind}]) is the same as one group without a title.
+ScrollPage {
@@ -13,64 +23,183 @@
-    default property alias content: page.data
-    property real leftMargin: Theme.space.M
-    property real rightMargin: 0
-    property real air: Theme.space.S
-    // R489 (Daniel 07/11/2026, Meridio's conversation): the air inside what scrolls, so the text fades out right up to
-    // the border instead of vanishing `air` px before it. R590: so in every page (the panels' sections cut their text
-    // 6 px under their heading)
-    property bool airInside: true
-    property alias spacing: page.spacing
-    property alias contentY: view.contentY
-    property alias flickable: view
-    property alias bar: bar
-    // R624: the soft ends are the content's own transparency (EdgeFades), they need no colour. `ground` is still set
-    // by Assistant/Conversation.qml and read by nothing: to go with that file's next change.
-    property color ground
-    readonly property real pageWidth: page.width
-    // the names of a ScrollView (contentItem an Item, as a ScrollView's: the Python side reads it as a QQuickItem)
-    readonly property Item contentItem: view
-    readonly property real availableWidth: page.width
-    readonly property real availableHeight: view.height
-    readonly property real contentHeight: view.contentHeight
-    implicitHeight: page.implicitHeight + (airInside ? 0 : 2 * air)
-    // R633: the heads of the page's sections held at its edges while it scrolls (HeldHeads.qml): M.PanelPage. The
-    // sections find the page by `keepsHeads` (Section.headKeeper) and come and go by themselves.
-    property bool keepHeads: false
-    // R637: the bar in the margin of the card at the page's right (M.ScrollBar.inMargin), and the page as
-    // wide as it is (M.PanelPage); otherwise its lane is kept inside the page (R100)
-    property bool barInMargin: false
-    readonly property bool keepsHeads: keepHeads
-    function keepHead(section) { heads.keep(section) }
-    function dropHead(section) { heads.drop(section) }
-    function headActivated(section) { heads.headActivated(section) }
-    function bodyShown(section) { return heads.bodyShown(section) }
-    // R21-F2: a field of many lines (M.TextArea) written in the page: the page keeps its cursor in view
-    property Item follow: null
-    Connections { target: root.follow; function onCursorRectangleChanged() {
-        if (!root.follow) return
-        const r = root.follow.cursorRectangle, top = root.follow.mapToItem(page, 0, r.y).y
-        if (top < view.contentY) view.contentY = Math.max(0, top)
-        else if (top + r.height > view.contentY + view.height) view.contentY = Math.min(view.contentHeight - view.height, top + r.height - view.height)
-    } }
-    Flickable {
-        id: view
-        y: root.airInside ? 0 : root.air
-        width: Math.max(0, root.width - (root.barInMargin ? 0 : Theme.size.SCROLLBAR))
-        height: Math.max(0, root.height - (root.airInside ? 0 : 2 * root.air))
-        contentWidth: width
-        contentHeight: page.implicitHeight
-        clip: true
-        boundsBehavior: Flickable.StopAtBounds
-        C.ScrollBar.vertical: ScrollBar { id: bar; fades: false; parent: root; flickable: view
-            inMargin: root.barInMargin; x: view.width; height: root.height }
-        Column {
-            id: page
-            x: root.leftMargin
-            width: Math.max(0, view.width - root.leftMargin - root.rightMargin)
-            spacing: Theme.space.S
-            topPadding: root.airInside ? root.air : 0
-            bottomPadding: topPadding
-        }
-    }
-    HeldHeads { id: heads; flickable: view; keeping: root.keepHeads; air: root.airInside ? root.air : 0; gap: root.spacing
-        overshoot: bar.reboundShift }
-    EdgeFades { flickable: view; held: heads }
+    property var groups: []
+    property var rows: []
+    property bool compact: false
+    // A sheet inside an existing card uses the card's ground and available width.
+    property bool embedded: false
+    readonly property var shown: groups.length || !rows.length ? groups : [{title: "", rows: rows}]
+    property string align: "center"
+    property string yesText: "Yes"
+    property string noText: "No"
+    property string emptyText: "Not given"
+    // design.Layout.PAGE (28 at the sides, 22 above and below): the theme gives QML its numbers, not this pair
+    readonly property real sideMargin: compact || embedded ? 0 : Theme.space.XXL + Theme.space.XS
+    readonly property real topMargin: compact || embedded ? 0 : Theme.space.XXL - Theme.space.XXS
+    readonly property real gap: Theme.space.XL
+    readonly property real pad: embedded ? 0 : Theme.layout.TITLE_X
+    readonly property real room: Math.max(0, pageWidth - 2 * sideMargin)
+    readonly property int columns: !compact && room >= 2 * Theme.size.READING + gap ? 2 : 1
+    readonly property real maxWidth: columns * Theme.size.READING + (columns - 1) * gap
+    readonly property real sheetWidth: embedded ? room : Math.min(maxWidth, room)
+    readonly property real sheetX: sideMargin + (align === "center" ? Math.floor((room - sheetWidth) / 2) : 0)
+    readonly property real tileWidth: (sheetWidth - (columns - 1) * gap) / columns
+    // the height a group will take, in lines of text, to balance the columns: its title, its rows, the long values'
+    // lines at the tile's measure
+    function weight(group) {
+        const revision = Theme.revision
+        const perLine = Math.max(1, tileWidth - 2 * pad)
+        let lines = 2
+        for (const row of group.rows) {
+            const text = String(row.value === undefined || row.value === null ? "" : row.value)
+            const long = row.kind === "long" || Theme.measureText(row.label + "  " + text, "body").width > perLine
+            lines += 1.4 + (long ? Math.ceil(Theme.measureText(text, "body").width / perLine) : 0)
+        }
+        return lines
+    }
+    readonly property var split: {
+        const groups = shown
+        if (columns < 2 || groups.length < 2) return [groups, []]
+        const weights = groups.map(weight)
+        const whole = weights.reduce((sum, w) => sum + w, 0)
+        let best = 1, bestGap = Infinity, sum = 0
+        for (let at = 1; at < groups.length; at++) {
+            sum += weights[at - 1]
+            const apart = Math.abs(whole - 2 * sum)
+            if (apart < bestGap) { bestGap = apart; best = at }
+        }
+        return [groups.slice(0, best), groups.slice(best)]
+    }
+    objectName: "dataSheet"
+    leftMargin: 0; air: topMargin; airInside: true; spacing: 0
+    balanceLane: embedded
+    Row {
+        objectName: "dataSheetBody"
+        x: root.sheetX
+        spacing: root.gap
+        Repeater {
+            model: root.columns
+            Column {
+                id: column
+                required property int index
+                objectName: "dataColumn" + index
+                width: root.tileWidth
+                spacing: root.gap
+                Repeater {
+                    model: root.split[column.index]
+                    // a group: its title, then its tile
+                    Column {
+                        id: group
+                        required property var modelData
+                        objectName: "dataGroup"
+                        width: column.width
+                        spacing: Theme.space.M
+                        Accessible.role: Accessible.Grouping
+                        Accessible.name: modelData.title
+                        Label {
+                            objectName: "dataGroupTitle"
+                            visible: text !== "" && !root.compact
+                            x: root.pad; width: group.width - 2 * root.pad
+                            text: group.modelData.title || ""; textStyle: "title"; wrapMode: Text.Wrap
+                            Accessible.role: Accessible.Heading
+                        }
+                        // the tile: the kit's one surface (R658), the field's ground, no line
+                        Surface {
+                            objectName: "dataTile"
+                            width: group.width; height: lines.height + 2 * root.pad
+                            color: root.embedded ? "transparent" : Theme.colors.field; borderWidth: 0
+                            Column {
+                                id: lines
+                                x: root.pad; y: root.pad; width: parent.width - 2 * root.pad
+                                spacing: Theme.space.M
+                                Repeater {
+                                    model: group.modelData.rows
+                                    Column {
+                                        id: line
+                                        required property var modelData
+                                        required property int index
+                                        width: lines.width
+                                        spacing: Theme.space.M
+                                        Rectangle {
+                                            visible: line.index > 0
+                                            width: parent.width; height: Theme.line.HAIR; color: Theme.colors.line_soft
+                                        }
+                                        DataRow { width: line.width; row: line.modelData; sheet: root }
+                                    }
+                                }
+                            }
+                        }
+                    }
+                }
+            }
+        }
+    }
+
+    // A row: the name at the left, the value at the right end of the line, or under the name from the left
+    component DataRow: Item {
+        id: entry
+        property var row: ({})
+        property Item sheet
+        readonly property real nameNatural: Math.ceil(Theme.measureText(row.label || "", "description").width) + Theme.space.XXS
+        readonly property bool stacked: row.kind === "long" || nameNatural + sheet.gap + shown.naturalWidth > width
+        objectName: "dataRow"
+        implicitHeight: stacked ? name.height + Theme.space.XXS + shown.height : Math.max(name.height, shown.height)
+        height: implicitHeight
+        Accessible.role: Accessible.Row
+        Accessible.name: (row.label || "") + ": " + shown.text
+        Label {
+            id: name
+            objectName: "dataName"
+            text: entry.row.label || ""
+            textStyle: "description"; color: Theme.colors.text2
+            width: entry.stacked ? entry.width : Math.min(entry.nameNatural, Math.max(0, entry.width - entry.sheet.gap - shown.naturalWidth))
+            wrapMode: Text.Wrap
+            // the value says the name too («name: value»): the reader does not hear it twice
+            Accessible.ignored: true
+        }
+        // the value, drawn by its kind
+        Item {
+            id: shown
+            readonly property var given: entry.row.value
+            readonly property string kind: entry.row.kind || "text"
+            readonly property bool empty: given === undefined || given === null || given === ""
+            readonly property bool flag: kind === "bool" && !empty
+            readonly property bool figures: ["number", "percent", "money", "date"].indexOf(kind) >= 0
+            readonly property string text: empty ? entry.sheet.emptyText : flag ? (given ? entry.sheet.yesText : entry.sheet.noText) : String(given)
+            readonly property bool quiet: empty || (flag && !given)
+            readonly property real markRoom: flag ? Theme.icon.CONTROL + Theme.space.XS : 0
+            readonly property real naturalWidth: markRoom + Math.ceil(Theme.measureText(text, "body").width) + Theme.space.XXS
+            readonly property real start: entry.stacked || entry.sheet.embedded ? 0 : Math.max(0, width - naturalWidth)
+            objectName: "dataValue"
+            x: entry.stacked ? 0 : name.width + entry.sheet.gap
+            y: entry.stacked ? name.height + Theme.space.XXS : 0
+            width: Math.max(0, entry.width - x)
+            height: words.implicitHeight
+            Icon {
+                objectName: "dataMark"
+                visible: shown.flag
+                name: shown.flag ? (shown.given ? "sign:check" : "control:minus") : ""
+                x: shown.start
+                y: Math.round((Theme.measureText("Hg", "body").height - height) / 2)
+                width: Theme.icon.CONTROL; height: width; dimDisabled: false
+                color: shown.quiet ? Theme.colors.muted : Theme.colors.icon_ink     // the soft stroke, docs/30-icone.md
+            }
+            ReadableText {
+                id: words
+                objectName: "dataWords"
+                x: shown.start + shown.markRoom
+                width: Math.max(0, shown.width - x)
+                text: shown.text
+                color: shown.quiet ? Theme.colors.muted : Theme.colors.text
+                font.features: shown.figures ? ({"tnum": 1}) : ({})
+                wrapMode: Text.Wrap
+                Accessible.name: entry.row.label ? entry.row.label + ": " + shown.text : shown.text
+            }
+        }
+        // the keyboard's ring round the value it reached (Theme.focusRing: only when Tab brought the focus there)
+        Rectangle {
+            objectName: "dataRing"
+            visible: Theme.focusRing(words)
+            x: shown.x + shown.start - Theme.space.XS; y: shown.y - Theme.space.XXS
+            width: Math.min(shown.width, shown.naturalWidth) + 2 * Theme.space.XS; height: shown.height + 2 * Theme.space.XXS
+            radius: Theme.radius.INNER; color: "transparent"
+            border.width: Theme.line.FOCUS; border.color: Theme.colors.focus
+        }
+    }
```

<!-- Controls/SummaryFigures.qml -->
### Controls/SummaryFigures.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/InfoGroup.qml
+++ Controls/SummaryFigures.qml
@@ -2 +1,0 @@
-import QtQuick.Controls as C
@@ -5,6 +4,11 @@
-// A group of figures to read at once (R419): the tile's surface and radius (ui/design: Radius.CARD on the field's colour,
-// as an inverter's card), columns of «label value» in the small text, a hair between them. As many rows as its height
-// holds; what does not fit is in the column's tooltip. Its size comes from outside and never from what it says, so that
-// the figures change under the pointer without anything moving. The words come ready: a column is {key, title, tip,
-// rows: [{label, value, tone, strong, mark}]}, and an empty column keeps its place.
-Rectangle {
+// The results at the head of a summary page (docs/27-pagine-di-dati.md, Daniel 21/11/2026: «vai con M1»), in the style
+// of Meridiana's results (its tiles of Production and of Economy, Charts/ResultsPage.qml): a tile each on the field's
+// ground, the card's radius, Theme.space.M apart. In a tile, Theme.space.L from its sides and Theme.space.M from its
+// top and foot: the name (small, second ink) with its qualifier as a badge on the same line; the number large
+// (display, figures of one width) with its unit beside it on the same baseline; the detail (small, second ink), with
+// room for two lines so that the numbers of a line stay at one height.
+// `figures` is [{label, figure, unit, detail, badge}]: the figure is the number alone, ready to read; the unit apart;
+// what qualifies it («partial») is the badge, never a word before the number.
+// Two, three or four in equal parts of the width; they go on two lines when a part would be narrower than its widest
+// number and unit (then two and two, or two and one). The tiles of a line are as tall as the tallest.
+Item {
@@ -12,60 +16,65 @@
-    property var columns: []
-    property var shares: []
-    color: Theme.colors.field
-    radius: Theme.radius.CARD
-    FontMetrics { id: small; font.family: Theme.fontFamily; font.pixelSize: Theme.type.SMALL }
-    readonly property real rowHeight: Math.floor(small.lineSpacing)
-    readonly property real pad: Theme.space.S
-    readonly property int rowsShown: Math.max(1, Math.floor((height - Theme.space.XXS) / rowHeight))
-    readonly property real blockHeight: rowsShown * rowHeight
-    Row {
-        x: root.pad; y: (root.height - root.blockHeight) / 2
-        Repeater {
-            model: root.columns.length
-            Item {
-                id: slot
-                required property int index
-                readonly property var info: root.columns[index] || ({})
-                readonly property real share: root.shares[index] || 1 / root.columns.length
-                readonly property var lines: (info.title ? [{label: "", value: info.title, tone: "text", strong: true}] : []).concat(info.rows || []).slice(0, root.rowsShown)
-                readonly property real labelWidth: {
-                    const revision = Theme.revision
-                    let widest = 0
-                    for (const line of (info.rows || [])) if (line.label) widest = Math.max(widest, Theme.measureText(line.label, "secondary").width)
-                    return Math.ceil(widest)
-                }
-                objectName: "info-" + (info.key || index)
-                width: (root.width - 2 * root.pad) * share; height: root.blockHeight
-                Rectangle {
-                    visible: slot.index > 0 && slot.info.rows !== undefined
-                    x: -Theme.line.HAIR; width: Theme.line.HAIR; height: parent.height; color: Theme.colors.line
-                }
-                Repeater {
-                    model: slot.lines
-                    Item {
-                        id: entry
-                        required property var modelData
-                        required property int index
-                        readonly property bool titled: modelData.label === ""
-                        readonly property real start: (slot.index > 0 ? Theme.space.M : 0) + (titled || slot.labelWidth === 0 ? 0 : slot.labelWidth + Theme.space.S)
-                        y: index * root.rowHeight; width: slot.width; height: root.rowHeight
-                        Label {
-                            visible: !entry.titled
-                            x: slot.index > 0 ? Theme.space.M : 0; width: slot.labelWidth; height: parent.height
-                            text: entry.modelData.label; textStyle: "secondary"; color: Theme.colors.muted
-                        }
-                        CopyLabel {
-                            id: value
-                            objectName: "info-value"
-                            x: entry.start; width: Math.max(0, parent.width - x - Theme.space.S - (entry.modelData.mark ? 13 + Theme.space.XS : 0)); height: parent.height
-                            text: entry.modelData.value; textStyle: "secondary"; elide: Text.ElideRight
-                            font.weight: entry.modelData.strong ? Theme.text.strong.weight : Theme.text.body.weight
-                            color: entry.modelData.tone === "muted" ? Theme.colors.muted : Theme.colors.text
-                        }
-                        Icon {
-                            id: mark
-                            // After the figure, so that the figures of a column stay aligned.
-                            visible: !!entry.modelData.mark
-                            x: value.x + Math.min(value.contentWidth, value.width) + Theme.space.XS; y: (parent.height - height) / 2; width: 13; height: 13; dimDisabled: false
-                            iconName: entry.modelData.mark ? "symbol:" + entry.modelData.mark : ""
-                        }
+    property var figures: []
+    readonly property real gap: Theme.space.M
+    readonly property real padX: Theme.space.L
+    readonly property real padY: Theme.space.M
+    // the least a part needs: its widest number and unit, and its margins (Meridiana: at least 165)
+    readonly property real least: {
+        const revision = Theme.revision
+        let widest = 0
+        for (const entry of figures)
+            widest = Math.max(widest, Theme.measureText(entry.figure || "", "display").width + Theme.space.XS
+                                      + Theme.measureText(entry.unit || "", "body").width)
+        return Math.ceil(widest) + 2 * padX
+    }
+    readonly property int fit: Math.max(1, Math.min(figures.length, Math.floor((width + gap) / (least + gap))))
+    readonly property int lines: Math.ceil(figures.length / fit)
+    readonly property int columns: Math.max(1, Math.ceil(figures.length / Math.max(1, lines)))
+    readonly property real part: Math.max(0, Math.floor((width - (columns - 1) * gap) / columns))
+    readonly property real partHeight: {
+        let tallest = 0
+        // During incubation count already includes delegates that itemAt cannot return yet.
+        // Follow the actual children as they arrive, including later changes to their text.
+        for (const tile of children) tallest = Math.max(tallest, tile.implicitHeight)
+        return tallest
+    }
+    objectName: "summaryFigures"
+    implicitHeight: lines ? lines * partHeight + (lines - 1) * gap : 0
+    height: implicitHeight
+    Repeater {
+        model: root.figures
+        Item {
+            id: slot
+            required property var modelData
+            required property int index
+            readonly property int column: index % root.columns
+            readonly property int line: Math.floor(index / root.columns)
+            implicitHeight: words.implicitHeight + 2 * root.padY
+            objectName: "summaryFigure" + index
+            x: column * (root.part + root.gap); y: line * (root.partHeight + root.gap)
+            width: root.part; height: root.partHeight
+            Accessible.role: Accessible.Grouping
+            Accessible.name: modelData.label + ": " + modelData.figure + " " + (modelData.unit || "")
+                             + (modelData.badge ? ", " + modelData.badge : "") + (modelData.detail ? ", " + modelData.detail : "")
+            // the tile: the kit's one surface (R658), the field's ground, no line
+            Surface {
+                anchors.fill: parent; color: Theme.colors.field; borderWidth: 0
+            }
+            Column {
+                id: words
+                x: root.padX; y: root.padY
+                width: Math.max(0, parent.width - 2 * root.padX)
+                spacing: Theme.space.XXS
+                Item {
+                    // as tall as the name alone: the badge stands on the name's line and moves no number
+                    width: parent.width; height: name.height
+                    Label {
+                        id: name
+                        width: Math.min(implicitWidth, parent.width - (badge.visible ? badge.width + Theme.space.M : 0))
+                        anchors.verticalCenter: parent.verticalCenter
+                        text: slot.modelData.label || ""; textStyle: "secondary"; color: Theme.colors.text2; elide: Text.ElideRight
+                    }
+                    Pill {
+                        id: badge
+                        visible: !!slot.modelData.badge
+                        x: name.width + Theme.space.M; anchors.verticalCenter: parent.verticalCenter
+                        variant: "badge"; text: slot.modelData.badge || ""; tone: "text2"
@@ -74,4 +83,20 @@
-                TextActions { id: descriptionCopy; target: slot; readOnly: true; wholeText: textEditing.plainHtml(slot.info.tip || ""); copyLabel: textEditing.labels.description }
-                C.ContextMenu.menu: TextMenu { actions: descriptionCopy }
-                HoverHandler { id: hover }
-                ToolTip { visible: hover.hovered && !!slot.info.tip; text: slot.info.tip || "" }
+                Item {
+                    width: parent.width; height: figure.implicitHeight
+                    CopyLabel {
+                        id: figure
+                        text: slot.modelData.figure || ""; textStyle: "display"
+                        font.features: ({"tnum": 1})
+                    }
+                    Label {
+                        x: figure.width + Theme.space.XS; anchors.baseline: figure.baseline
+                        text: slot.modelData.unit || ""; textStyle: "body"
+                    }
+                }
+                Label {
+                    id: detail
+                    width: parent.width
+                    // two lines kept, as Meridiana's tiles: the numbers of a line stay at one height
+                    height: Math.max(implicitHeight, 2 * Math.ceil(Theme.measureText("Hg", "secondary").height))
+                    text: slot.modelData.detail || ""; textStyle: "secondary"; color: Theme.colors.text2
+                    wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; verticalAlignment: Text.AlignTop
+                }
```

<!-- Controls/SummarySheet.qml -->
### Controls/SummarySheet.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ScrollPage.qml
+++ Controls/SummarySheet.qml
@@ -2 +1,0 @@
-import QtQuick.Controls as C
@@ -5,6 +4,5 @@
-// A page that scrolls in a card, as ui/style.FitArea with QScrollArea: the air of the soft ends above and under it
-// (ui/fades.py), the bar's room always kept at the right (R100), the bar outside the page and outside the fades.
-// `implicitHeight` is what the page asks: a section is as tall as that, and scrolls only with less room (R337).
-// R21 F1: the one area that scrolls a page, in place of the ScrollView and Flickable of every page. It answers as a
-// ScrollView does (contentItem, availableWidth, availableHeight, contentHeight), so a page's own logic and its tests
-// keep reading the same names.
+// A summary page (docs/27-pagine-di-dati.md): the results at the head (SummaryFigures) and their breakdown under them
+// (TotalsTree), in one column two reading columns and their gap wide at most (2 * Theme.size.READING + Theme.space.XL),
+// the page's margins from the sides (design.Layout.PAGE), in the middle. The results end where the table's figures
+// end, before the scroll bar's lane. The table fills the height left and scrolls by itself, the total in view.
+// `figures` as SummaryFigures; `model` and `labels` as TotalsTree; `tree` reaches the table (expandTo, sortByAmount).
@@ -13,59 +11,25 @@
-    default property alias content: page.data
-    property real leftMargin: Theme.space.M
-    property real rightMargin: 0
-    property real air: Theme.space.S
-    // R489 (Daniel 07/11/2026, Meridio's conversation): the air inside what scrolls, so the text fades out right up to
-    // the border instead of vanishing `air` px before it. R590: so in every page (the panels' sections cut their text
-    // 6 px under their heading)
-    property bool airInside: true
-    property alias spacing: page.spacing
-    property alias contentY: view.contentY
-    property alias flickable: view
-    property alias bar: bar
-    // R624: the soft ends are the content's own transparency (EdgeFades), they need no colour. `ground` is still set
-    // by Assistant/Conversation.qml and read by nothing: to go with that file's next change.
-    property color ground
-    readonly property real pageWidth: page.width
-    // the names of a ScrollView (contentItem an Item, as a ScrollView's: the Python side reads it as a QQuickItem)
-    readonly property Item contentItem: view
-    readonly property real availableWidth: page.width
-    readonly property real availableHeight: view.height
-    readonly property real contentHeight: view.contentHeight
-    implicitHeight: page.implicitHeight + (airInside ? 0 : 2 * air)
-    // R633: the heads of the page's sections held at its edges while it scrolls (HeldHeads.qml): M.PanelPage. The
-    // sections find the page by `keepsHeads` (Section.headKeeper) and come and go by themselves.
-    property bool keepHeads: false
-    // R637: the bar in the margin of the card at the page's right (M.ScrollBar.inMargin), and the page as
-    // wide as it is (M.PanelPage); otherwise its lane is kept inside the page (R100)
-    property bool barInMargin: false
-    readonly property bool keepsHeads: keepHeads
-    function keepHead(section) { heads.keep(section) }
-    function dropHead(section) { heads.drop(section) }
-    function headActivated(section) { heads.headActivated(section) }
-    function bodyShown(section) { return heads.bodyShown(section) }
-    // R21-F2: a field of many lines (M.TextArea) written in the page: the page keeps its cursor in view
-    property Item follow: null
-    Connections { target: root.follow; function onCursorRectangleChanged() {
-        if (!root.follow) return
-        const r = root.follow.cursorRectangle, top = root.follow.mapToItem(page, 0, r.y).y
-        if (top < view.contentY) view.contentY = Math.max(0, top)
-        else if (top + r.height > view.contentY + view.height) view.contentY = Math.min(view.contentHeight - view.height, top + r.height - view.height)
-    } }
-    Flickable {
-        id: view
-        y: root.airInside ? 0 : root.air
-        width: Math.max(0, root.width - (root.barInMargin ? 0 : Theme.size.SCROLLBAR))
-        height: Math.max(0, root.height - (root.airInside ? 0 : 2 * root.air))
-        contentWidth: width
-        contentHeight: page.implicitHeight
-        clip: true
-        boundsBehavior: Flickable.StopAtBounds
-        C.ScrollBar.vertical: ScrollBar { id: bar; fades: false; parent: root; flickable: view
-            inMargin: root.barInMargin; x: view.width; height: root.height }
-        Column {
-            id: page
-            x: root.leftMargin
-            width: Math.max(0, view.width - root.leftMargin - root.rightMargin)
-            spacing: Theme.space.S
-            topPadding: root.airInside ? root.air : 0
-            bottomPadding: topPadding
+    property var figures: []
+    property var model: []
+    property var labels: ({})
+    readonly property alias tree: totals
+    // design.Layout.PAGE (28 at the sides, 22 above and below), as DataSheet
+    readonly property real sideMargin: Theme.space.XXL + Theme.space.XS
+    readonly property real topMargin: Theme.space.XXL - Theme.space.XXS
+    readonly property real maxWidth: 2 * Theme.size.READING + Theme.space.XL
+    readonly property real sheetWidth: Math.max(0, Math.min(maxWidth, width - 2 * sideMargin))
+    objectName: "summarySheet"
+    Item {
+        objectName: "summaryColumn"
+        x: Math.floor((root.width - root.sheetWidth) / 2); y: root.topMargin
+        width: root.sheetWidth; height: Math.max(0, root.height - y)
+        SummaryFigures {
+            id: results
+            visible: root.figures.length > 0
+            width: parent.width - totals.lane
+            figures: root.figures
+        }
+        TotalsTree {
+            id: totals
+            y: results.visible ? results.height + Theme.space.XL : 0
+            width: parent.width; height: Math.max(0, parent.height - y)
+            model: root.model; labels: root.labels
@@ -74,3 +37,0 @@
-    HeldHeads { id: heads; flickable: view; keeping: root.keepHeads; air: root.airInside ? root.air : 0; gap: root.spacing
-        overshoot: bar.reboundShift }
-    EdgeFades { flickable: view; held: heads }
```

<!-- Controls/TotalsTree.qml -->
### Controls/TotalsTree.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Tree.qml
+++ Controls/TotalsTree.qml
@@ -2 +1,0 @@
-import QtQuick.Shapes
@@ -5,2 +4,15 @@
-import "TreeSelection.js" as TreeSelection
-Item {
+
+// The totals of a summary page (docs/27-pagine-di-dati.md, Daniel 21/11/2026: variant C of the study): chapters and
+// their parts as a table that opens and closes, in a column that never goes from one side of the window to the other
+// (its owner limits it: SummarySheet, two reading columns and their gap).
+// `model` is one root {id, text, amount, value, children}: `amount` is the text to read, `value` the same as a number
+// (the shares and the order need it). `labels` are the words: {title, name, amount, share, parentShare, byAmount,
+// byAmountTip, levels, all}. From the top:
+//  - the tools: the title, «By amount» (the rows of every level from the largest; off, the document's order) and the
+//    levels shown (1, 2, ... down to the deepest, then «All»); `tools` false leaves them to the page;
+//  - the names of the columns; the total, always in view over what scrolls, with a line under it;
+//  - the rows: the levels told by weight and ink (a chapter strong, a part in the text's weight, deeper in the second
+//    ink) as well as by the indent, a soft line over every chapter; the amounts in a column of figures of one width,
+//    then the share of the total and the share of the chapter, in the muted ink.
+// Keys as Tree: the arrows, Home, End, Return; a double click opens and closes. `activated(node)` on a click.
+FocusScope {
@@ -8,3 +19,0 @@
-    property bool framed: true
-    property bool sideSelection: false
-    property real rowHeight: Math.ceil(Theme.measureText("Ag", "body").height) + 4
@@ -12,0 +22,4 @@
+    property bool tools: true
+    property var labels: ({title: "", name: "", amount: "", share: "", parentShare: "", byAmount: "", byAmountTip: "", levels: "", all: ""})
+    property bool sortByAmount: false
+    property bool condensed: true
@@ -14,6 +26,0 @@
-    readonly property int count: flattened.length
-    readonly property var flattened: flatten(model, 0)
-    // More rows of one group with Ctrl and Shift (R439): off by default. A node's `group` says what goes together.
-    property bool multiSelect: false
-    property var selectedIds: []
-    property string selectionAnchor: ""
@@ -21,7 +28,79 @@
-    function pick(id, ctrl, shift) {
-        const done = TreeSelection.click(flattened.map(r => ({id: r.node.id, group: r.node.group || "", selectable: r.node.selectable})),
-                                         selectedIds, selectionAnchor, id, ctrl, shift)
-        selectedIds = done.selected; selectionAnchor = done.anchor
-    }
-    implicitWidth: Theme.size.READING / 2
-    implicitHeight: root.rowHeight * Math.min(6, count)+2
+    readonly property var lead: model.length === 1 ? model[0] : null
+    readonly property var topNodes: lead ? (lead.children || []) : model
+    readonly property real total: lead ? lead.value || 0 : topNodes.reduce((sum, node) => sum + (node.value || 0), 0)
+    readonly property var rows: flatten(topNodes, 0, total)
+    readonly property int count: rows.length
+    readonly property int levels: depthOf(topNodes)
+    // the measures, all from the theme
+    readonly property real inset: ControlMetrics.rowInset
+    // the names of the head and the figures of every line stand a card's title away from the two sides, as the
+    // results over the totals do: the scroll bar comes and goes in that margin
+    readonly property real side: Theme.layout.TITLE_X
+    // the scroll bar's lane at the right, always kept (no jump when the bar comes), and its gap: the rows, the head
+    // and the tools end before it (ControlMetrics.scrollLane, scrollGap, as a ScrollPage keeps its bar's room)
+    readonly property real lane: ControlMetrics.scrollLane + ControlMetrics.scrollGap
+    readonly property real contentRight: width - lane
+    readonly property real indentStep: Theme.space.L
+    readonly property real columnGap: Theme.space.XL
+    readonly property real rowHeight: Math.ceil(Theme.measureText("Ag", "body", condensed).height) + Theme.rowAir + Theme.space.XS
+    readonly property real amountWidth: {
+        const revision = Theme.revision
+        let widest = Theme.measureText(labels.amount || "", "caption").width
+        for (const node of (lead ? [lead] : topNodes)) widest = Math.max(widest, Theme.measureText(node.amount || "", "strong", condensed).width)
+        return Math.ceil(widest) + Theme.space.XS
+    }
+    readonly property real shareWidth: {
+        const revision = Theme.revision
+        return Math.ceil(Math.max(Theme.measureText(percent(1), "secondary").width,
+                                  Theme.measureText(labels.share || "", "caption").width,
+                                  Theme.measureText(labels.parentShare || "", "caption").width)) + Theme.space.XS
+    }
+    // what stands at the right of the names: the amount, the share of the total, the share of the chapter
+    readonly property real figuresWidth: amountWidth + 2 * (columnGap + shareWidth)
+    function percent(part) { return (100 * part).toLocaleString(Qt.locale(), "f", 1) + " %" }
+    function depthOf(nodes) {
+        let deepest = 0
+        for (const node of nodes) deepest = Math.max(deepest, 1 + (node.children ? depthOf(node.children) : 0))
+        return deepest
+    }
+    function flatten(nodes, depth, parentValue) {
+        const list = nodes.slice()
+        if (sortByAmount) list.sort((a, b) => (b.value || 0) - (a.value || 0))
+        let out = []
+        for (const node of list) {
+            const opens = !!node.children && node.children.length > 0
+            const open = opens && expandedIds.indexOf(node.id) >= 0
+            out.push({node: node, depth: depth, opens: opens, open: open, parentValue: parentValue})
+            if (open) out = out.concat(flatten(node.children, depth + 1, node.value || 0))
+        }
+        return out
+    }
+    // the levels open, 0 for all
+    property int shownLevels: 0
+    function expandTo(level) {
+        shownLevels = level
+        const ids = []
+        const walk = (nodes, depth) => {
+            for (const node of Array.from(nodes || [])) if (node.children && node.children.length) {
+                if (level === 0 || depth < level - 1) ids.push(node.id)
+                walk(node.children, depth + 1)
+            }
+        }
+        // a list from Python is a sequence, not an Array (Quotario 21/11/2026: Array.isArray false, nothing opened)
+        walk(topNodes ? Array.from(topNodes) : [], 0)
+        expandedIds = ids
+        if (currentIndex >= count) currentIndex = count - 1
+    }
+    function toggle(index) {
+        if (index < 0 || index >= count || !rows[index].opens) return
+        const next = expandedIds.slice(), at = next.indexOf(rows[index].node.id)
+        if (at < 0) next.push(rows[index].node.id); else next.splice(at, 1)
+        expandedIds = next
+        if (currentIndex >= count) currentIndex = count - 1
+    }
+    function select(index) { if (index >= 0 && index < count) { currentIndex = index; activated(rows[index].node) } }
+    objectName: "totalsTree"
+    Component.onCompleted: expandTo(shownLevels)
+    onModelChanged: expandTo(shownLevels)
+    implicitWidth: Theme.layout.PAGE_WIDTH
+    implicitHeight: toolRow.height + head.height + Math.min(12, count) * rowHeight
@@ -30,27 +109,2 @@
-    function flatten(nodes, depth) {
-        let rows = []
-        for (let node of nodes) {
-            rows.push({node: node, depth: depth})
-            if (node.children && expandedIds.indexOf(node.id) >= 0) rows = rows.concat(flatten(node.children, depth+1))
-        }
-        return rows
-    }
-    function toggle(index) {
-        if (index < 0 || index >= count) return
-        const node = flattened[index].node
-        if (!node.children || !node.children.length) return
-        const next = expandedIds.slice()
-        const at = next.indexOf(node.id)
-        if (at < 0) next.push(node.id); else next.splice(at, 1)
-        expandedIds = next
-        if (currentIndex >= count) currentIndex = count - 1
-    }
-    function select(index) {
-        if (index >= 0 && index < count) {
-            currentIndex = index
-            if (multiSelect) pick(flattened[index].node.id, false, false)
-            activated(flattened[index].node)
-        }
-    }
-    Keys.onDownPressed: select(Math.min(count-1, currentIndex+1))
-    Keys.onUpPressed: select(Math.max(0, currentIndex-1))
+    Keys.onDownPressed: select(Math.min(count - 1, currentIndex + 1))
+    Keys.onUpPressed: select(Math.max(0, currentIndex - 1))
@@ -59,3 +113,2 @@
-        const row = flattened[currentIndex]
-        if (expandedIds.indexOf(row.node.id) < 0) toggle(currentIndex)
-        else if (row.node.children && row.node.children.length) select(currentIndex+1)
+        if (rows[currentIndex].opens && !rows[currentIndex].open) toggle(currentIndex)
+        else if (rows[currentIndex].open) select(currentIndex + 1)
@@ -65,6 +118,4 @@
-        if (expandedIds.indexOf(flattened[currentIndex].node.id) >= 0) toggle(currentIndex)
-        else {
-            const depth = flattened[currentIndex].depth
-            for (let i=currentIndex-1; i>=0; i--) if (flattened[i].depth < depth) { select(i); break }
-        }
-    }
+        if (rows[currentIndex].open) { toggle(currentIndex); return }
+        for (let i = currentIndex - 1; i >= 0; i--) if (rows[i].depth < rows[currentIndex].depth) { select(i); break }
+    }
+    Keys.onReturnPressed: toggle(currentIndex)
@@ -73,6 +124,69 @@
-        else if (event.key === Qt.Key_End) { select(count-1); event.accepted = true }
-    }
-    Keys.onReturnPressed: if (currentIndex >= 0) activated(flattened[currentIndex].node)
-    Rectangle { anchors.fill: parent; visible: root.framed; color: Theme.colors.card; radius: Theme.radius.CONTROL; border.width: 1; border.color: Theme.colors.card_line }
-    ListView { id: view; anchors.fill: parent; anchors.margins: root.framed ? 1 : 0
-        anchors.rightMargin: (root.framed ? 1 : 0) + Theme.size.SCROLLBAR; clip: true; model: root.flattened; currentIndex: root.currentIndex
+        else if (event.key === Qt.Key_End) { select(count - 1); event.accepted = true }
+    }
+
+    // The tools: the title, the order, the levels
+    Item {
+        id: toolRow
+        objectName: "totalsTools"
+        visible: root.tools
+        // the tools under the title when the two do not stand on one line
+        readonly property bool stacked: root.side + title.implicitWidth + Theme.space.XL + tools.width > root.contentRight
+        width: root.width
+        height: visible ? (stacked ? 2 * Theme.size.CONTROL + Theme.space.XS : Theme.size.CONTROL) + Theme.space.M : 0
+        Label { id: title; x: root.side; height: Theme.size.CONTROL; text: root.labels.title || ""; textStyle: "title"; verticalAlignment: Text.AlignVCenter }
+        Row {
+            id: tools
+            x: root.contentRight - width; y: toolRow.stacked ? Theme.size.CONTROL + Theme.space.XS : 0
+            spacing: Theme.space.M
+            Button {
+                objectName: "totalsByAmount"
+                text: root.labels.byAmount || ""; iconName: "arrow-down"; checkable: true; checked: root.sortByAmount
+                // flat: on, it shows pressed (Button: a flat button that is on), as a tool of the bar
+                flat: true
+                tip: root.labels.byAmountTip || ""
+                onToggled: root.sortByAmount = checked
+            }
+            Label { height: Theme.size.CONTROL; text: root.labels.levels || ""; textStyle: "secondary"; verticalAlignment: Text.AlignVCenter }
+            Segments {
+                objectName: "totalsLevels"
+                model: Array.from({length: Math.max(0, root.levels - 1)}, (_, i) => String(i + 1)).concat([root.labels.all || "*"])
+                currentIndex: root.shownLevels === 0 ? model.length - 1 : root.shownLevels - 1
+                onActivated: index => root.expandTo(index === model.length - 1 ? 0 : index + 1)
+            }
+        }
+    }
+    // The head, over what scrolls: the names of the columns, the total, a line.
+    Column {
+        id: head
+        objectName: "totalsHead"
+        y: toolRow.height
+        width: root.width
+        Item {
+            width: parent.width; height: visible ? Math.ceil(Theme.measureText("Ag", "caption").height) + Theme.space.S : 0
+            Label { x: root.side; height: parent.height; text: root.labels.name || ""; textStyle: "caption" }
+            Figures { tree: root; x: root.contentRight - width - root.side; titles: true }
+        }
+        Item {
+            visible: root.lead !== null
+            width: parent.width; height: visible ? root.rowHeight + Theme.space.XS : 0
+            Label {
+                objectName: "totalsLeadName"
+                x: root.side; height: parent.height
+                width: Math.max(0, leadFigures.x - x - root.columnGap)
+                text: root.lead ? root.lead.text : ""; textStyle: "strong"; condensed: root.condensed; elide: Text.ElideRight
+            }
+            Figures {
+                id: leadFigures
+                tree: root
+                x: root.contentRight - width - root.side
+                amount: root.lead ? root.lead.amount || "" : ""; part: root.total > 0 ? 1 : -1; textStyle: "strong"
+            }
+        }
+        Rectangle { width: root.contentRight; height: Theme.line.HAIR; color: Theme.colors.line }
+    }
+    ListView {
+        id: view
+        objectName: "totalsRows"
+        y: head.y + head.height; width: root.width; height: Math.max(0, root.height - y)
+        clip: true; boundsBehavior: Flickable.StopAtBounds
+        model: root.rows; currentIndex: root.currentIndex
@@ -80,38 +194,102 @@
-        delegate: MenuItem { required property var modelData; required property int index
-            width: ListView.view.width; height: root.rowHeight; leftPadding: modelData.depth * 20; rightPadding: Theme.space.XXS; topPadding: 0; bottomPadding: 0
-            highlighted: root.multiSelect ? root.selectedIds.indexOf(modelData.node.id) >= 0 : root.currentIndex === index
-            text: modelData.node.text
-            Accessible.role: Accessible.TreeItem; Accessible.name: text
-            background: Rectangle {
-                color: parent.highlighted ? Theme.colors.select_bg : "transparent"
-                Rectangle {
-                    visible: root.sideSelection && parent.parent.highlighted
-                    width: Theme.space.XXS; height: parent.height - 2 * Theme.space.XXS
-                    y: Theme.space.XXS; radius: width / 2; color: Theme.colors.select_fg
-                }
-            }
-            contentItem: Row { spacing: Theme.space.XXS
-                Item { width: 20; height: parent.height
-                    opacity: !!modelData.node.children && modelData.node.children.length > 0 ? 1 : 0; anchors.verticalCenter: parent.verticalCenter
-                    Chevron { anchors.fill: parent; open: root.expandedIds.indexOf(modelData.node.id) >= 0 }     // R592
-                    TapHandler { onTapped: root.toggle(index) } }
-                Label { text: modelData.node.text; enabled: root.enabled; anchors.verticalCenter: parent.verticalCenter
-                    width: Math.max(0, view.width - modelData.depth * 20 - 20 - Theme.space.XXS * 2); elide: Text.ElideRight }
-            }
-            onPressed: root.currentIndex = index
-            // Moving focus away from a pressed MenuItem cancels its click on Qt 6.12.
-            onClicked: { root.forceActiveFocus(Qt.MouseFocusReason); root.select(index) }
-            onDoubleClicked: root.toggle(index)
-            MouseArea { anchors.fill: parent; enabled: root.multiSelect; acceptedButtons: Qt.LeftButton
-                onPressed: mouse => {
-                    mouse.accepted = !!(mouse.modifiers & (Qt.ControlModifier | Qt.ShiftModifier))
-                    if (mouse.accepted) {
-                        root.forceActiveFocus(Qt.MouseFocusReason); root.currentIndex = index
-                        root.pick(modelData.node.id, !!(mouse.modifiers & Qt.ControlModifier), !!(mouse.modifiers & Qt.ShiftModifier))
-                    }
-                } }
-        }
-        T.ScrollBar.vertical: ScrollBar { fades: false; parent: root; flickable: view; x: root.width-width-(root.framed ? 1 : 0)
-            y: root.framed ? 1 : 0; height: root.height-2*y }
-    }
-    EdgeFades { flickable: view }
+        T.ScrollBar.vertical: ScrollBar { fades: false; parent: root; flickable: view; x: view.width - width; y: view.y; height: view.height }
+        delegate: Item {
+            id: line
+            required property var modelData
+            required property int index
+            readonly property var node: modelData.node
+            readonly property bool chosen: root.currentIndex === index
+            // the levels by weight: a chapter strong, its parts in the text's weight, what is deeper in the second ink
+            readonly property string textStyle: modelData.depth === 0 ? "strong" : "body"
+            readonly property color ink: modelData.depth < 2 ? Theme.colors.text : Theme.colors.text2
+            readonly property real part: root.total > 0 ? (node.value || 0) / root.total : -1
+            width: view.width; height: root.rowHeight
+            Accessible.role: Accessible.TreeItem
+            Accessible.name: node.text + ", " + (node.amount || "") + (part >= 0 ? ", " + root.percent(part) : "")
+            // a soft line over every chapter but the first: the chapters read as blocks
+            Rectangle {
+                visible: line.modelData.depth === 0 && line.index > 0
+                x: root.inset; width: root.contentRight - 2 * x; height: Theme.line.HAIR; color: Theme.colors.line_soft
+            }
+            Rectangle {
+                x: root.inset; y: Theme.line.HAIR; width: root.contentRight - 2 * x; height: parent.height - 2 * y
+                radius: ControlMetrics.rowRadius
+                color: ControlMetrics.rowFill(line.chosen, hover.hovered, root.enabled)
+            }
+            HoverHandler { id: hover }
+            TapHandler {
+                onTapped: { root.forceActiveFocus(Qt.MouseFocusReason); root.select(line.index) }
+                onDoubleTapped: root.toggle(line.index)
+            }
+            Item {
+                id: arrow
+                x: root.inset + line.modelData.depth * root.indentStep
+                width: ControlMetrics.chevronBox; height: parent.height
+                visible: line.modelData.opens
+                Chevron { anchors.centerIn: parent; open: line.modelData.open; active: hover.hovered }
+                TapHandler { onTapped: { root.forceActiveFocus(Qt.MouseFocusReason); root.currentIndex = line.index; root.toggle(line.index) } }
+                // the hand where a click opens or closes (Daniel 27/11/2026, as the tables' arrow)
+                HoverHandler { cursorShape: Qt.PointingHandCursor }
+            }
+            Label {
+                id: name
+                objectName: "totalsName"
+                x: arrow.x + arrow.width + Theme.space.XXS; height: parent.height
+                width: Math.max(0, rowFigures.x - x - root.columnGap)
+                text: line.node.text; textStyle: line.textStyle; color: line.ink
+                condensed: root.condensed; elide: Text.ElideRight
+            }
+            ToolTip { text: line.node.text; visible: hover.hovered && name.truncated }
+            Figures {
+                id: rowFigures
+                tree: root
+                x: root.contentRight - width - root.side
+                amount: line.node.amount || ""; textStyle: line.textStyle; ink: line.ink
+                part: line.part
+                ofParent: line.modelData.parentValue > 0 ? (line.node.value || 0) / line.modelData.parentValue : -1
+            }
+        }
+    }
+    Rectangle {
+        visible: Theme.focusRing(root)
+        anchors.fill: parent; anchors.margins: -Theme.space.XXS; radius: Theme.radius.CONTROL; color: "transparent"
+        border.width: Theme.line.FOCUS; border.color: Theme.colors.focus
+    }
+
+    // One line of figures: the amount, the share of the total, the share of the chapter. The same item for the head and
+    // for every row, so that the columns stand one under the other; `titles` makes it the line of the columns' names.
+    component Figures: Item {
+        id: figures
+        property Item tree
+        property string amount: ""
+        property real part: -1
+        property real ofParent: -1
+        property string textStyle: "body"
+        property color ink: Theme.colors.text
+        property bool titles: false
+        readonly property string quiet: titles ? "caption" : "secondary"
+        width: figures.tree.figuresWidth; height: parent.height
+        Label {
+            objectName: "totalsAmount"
+            width: figures.tree.amountWidth; height: parent.height
+            text: figures.titles ? figures.tree.labels.amount || "" : figures.amount
+            textStyle: figures.titles ? "caption" : figures.textStyle; condensed: !figures.titles && figures.tree.condensed
+            color: figures.titles ? Theme.colors.muted : figures.ink
+            font.features: ({"tnum": 1}); horizontalAlignment: Text.AlignRight
+        }
+        Label {
+            objectName: "totalsShare"
+            x: figures.tree.amountWidth + figures.tree.columnGap
+            width: figures.tree.shareWidth; height: parent.height
+            text: figures.titles ? figures.tree.labels.share || "" : figures.part >= 0 ? figures.tree.percent(figures.part) : ""
+            textStyle: figures.quiet; color: Theme.colors.muted
+            font.features: ({"tnum": 1}); horizontalAlignment: Text.AlignRight
+        }
+        Label {
+            objectName: "totalsParentShare"
+            x: figures.tree.figuresWidth - figures.tree.shareWidth; width: figures.tree.shareWidth; height: parent.height
+            text: figures.titles ? figures.tree.labels.parentShare || "" : figures.ofParent >= 0 ? figures.tree.percent(figures.ofParent) : ""
+            textStyle: figures.quiet; color: Theme.colors.muted
+            font.features: ({"tnum": 1}); horizontalAlignment: Text.AlignRight
+        }
+
+    }
```

<!-- Shell/PhaseMore.qml -->
### Shell/PhaseMore.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/PhaseSplitButton.qml
+++ Shell/PhaseMore.qml
@@ -2 +1,0 @@
-import QtQuick.Shapes
@@ -7,2 +6,4 @@
-// Ribbon-specific adapter: the shared split control does not expose action
-// tips, destructive separators or the opening-on-press behaviour of R364.
+// G5 (Daniel 21/11/2026, docs/28-barra-piccola.md): «More» at the end of the bar of small buttons, when the last groups
+// do not fit. Its menu holds every command of those groups, in their order, a line between two groups, with the
+// keys, the tick of a command that is on and the reason of one that is off, as the menus of Alt. A press opens it,
+// as a split button's arrow.
@@ -11,23 +12,9 @@
-    property alias text: main.text
-    property alias tip: main.tip
-    property alias iconName: main.iconName
-    property alias mode: main.mode
-    property alias mainEnabled: main.enabled
-    property alias active: main.active
-    property var model: []
-    property string stripTip: ""
-    property bool stripActive: false
-    property real stripWidth: Theme.bar.STRIP
-    property alias menu: popup
-    readonly property bool menuOpened: popup.visible
-    function dismissMenu() { popup.close() }
-    signal clicked()
-    signal chosen(int index)
-    implicitWidth: main.implicitWidth+stripWidth
-    implicitHeight: main.implicitHeight
-    // R644: one ground for the two halves, the common rule of the split buttons
-    M.SplitGround {
-        objectName: root.objectName+"Ground"; anchors.fill: parent; split: main.width
-        on: main.active || root.stripActive; commandEnabled: main.enabled
-        commandHovered: main.hovered; commandDown: main.down
-        arrowHovered: arrow.hovered; arrowDown: arrow.down; menuOpen: popup.visible
+    property var groups: []
+    property string label: ""
+    readonly property var entries: {
+        const list = []
+        groups.forEach((group, index) => {
+            if (index > 0) list.push({separator: true})
+            for (const tool of group.tools) for (const one of [tool].concat(tool.more || [])) list.push(one)
+        })
+        return list
@@ -35,2 +22,4 @@
-    TapHandler { acceptedButtons: Qt.RightButton; onTapped: arrow.openMenu() }
-    // R614: the command is the plain button of the bar, with its icon and word in the same places and margins
+    readonly property bool menuOpened: menu.visible
+    function dismissMenu() { menu.close() }
+    objectName: "phaseMore"
+    implicitWidth: button.implicitWidth
@@ -38,14 +27,7 @@
-        id: main; width: parent.width-arrow.width; height: parent.height; focusPolicy: Qt.NoFocus
-        onClicked: root.clicked()
-        background: Item {}
-    }
-    M.Button {
-        id: arrow; objectName: root.objectName+"Arrow"; x: main.width; width: root.stripWidth; height: parent.height
-        padding: 0; flat: true; focusPolicy: Qt.NoFocus; tip: root.stripTip; Accessible.name: tip
-        background: Item {}
-        contentItem: Item { M.Arrow { anchors.fill: parent; active: arrow.hovered || arrow.down || popup.visible } }     // R592
-        // R476, R480: the menu is the arrow's (M.Button `menu`), opened at the press as QToolButton's arrow; the arrow
-        // stays pressed while it is open and a second press closes it. The flicker at the press (Daniel: «il flicker
-        // c'è nel momento in cui preme il pulsante») was the arrow's tooltip coming back for three frames (ToolTip.held).
-        menu: popup; menuBelow: false; menuOnPress: true
-        Keys.onDownPressed: openMenu()
+        id: button
+        objectName: "phaseMoreButton"
+        anchors.fill: parent
+        mode: "under"; text: root.label; iconName: "ellipsis"
+        tip: root.groups.map(group => group.title).join(", ")
+        menu: menu; menuBelow: true; menuOnPress: true
+        Accessible.name: root.label
@@ -54 +36,2 @@
-        id: popup; objectName: root.objectName+"Menu"; y: root.height
+        id: menu
+        objectName: "phaseMoreMenu"
@@ -56,2 +39 @@
-            model: root.model
-            // R564: the common entry; «Fill» off on a sub-field already full says why in the column of the keys
+            model: root.entries
@@ -60,6 +42,10 @@
-                required property int index
-                objectName: "phaseMenu_"+modelData.command
-                entry: ({text: modelData.title, icon: modelData.icon, keys: modelData.keys, tip: modelData.tip,
-                         danger: modelData.danger, note: shell.commandNote[modelData.command] || "",
-                         enabled: modelData.enabled && shell.commandEnabled[modelData.command]!==false})
-                onTriggered: root.chosen(index)
+                objectName: modelData.separator ? "phaseMoreLine" : "phaseMore_" + modelData.command
+                // R731: a command whose job runs says how to stop it and is not started again
+                readonly property string busyTip: !modelData.separator && typeof work !== "undefined" && work !== null
+                    ? work.busyCommands[modelData.command] || "" : ""
+                entry: modelData.separator ? ({separator: true})
+                    : ({text: modelData.title, icon: commandStates[modelData.command]?.currentIcon || modelData.icon, keys: modelData.keys, tip: "",
+                        note: busyTip || commandStates[modelData.command]?.note || "",
+                        checked: commandStates[modelData.command]?.checked === true,
+                        enabled: !busyTip && modelData.enabled && commandStates[modelData.command]?.enabled !== false})
+                onTriggered: if (!modelData.separator) shell.trigger(modelData.command)
@@ -67,2 +53,2 @@
-            onObjectAdded: (index, object) => popup.insertItem(index,object)
-            onObjectRemoved: (index, object) => popup.removeItem(object)
+            onObjectAdded: (index, object) => menu.insertItem(index, object)
+            onObjectRemoved: (index, object) => menu.removeItem(object)
@@ -71 +56,0 @@
-    Keys.onDownPressed: arrow.openMenu()
```

<!-- Shell/PhaseToolButton.qml -->
### Shell/PhaseToolButton.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/PhaseToolButton.qml
+++ Shell/PhaseToolButton.qml
@@ -9,0 +10,28 @@
+    // G5 (Daniel 21/11/2026, «tipo AutoCAD»): the small form, the icon alone in a square of PhaseHeader.smallSize, the name
+    // and the keys in the tooltip, which then always says them (docs/28-barra-piccola.md)
+    readonly property bool small: mode === "small"
+    property bool inlineLabel: false
+    // Command.large: the icon alone, at the bar's largest size (the word under the icon's), in every form
+    property bool large: false
+    readonly property bool beside: inlineLabel || mode === "beside"
+    textShown: inlineLabel || (!small && mode !== "icons")
+    // Meridiana R731 (Daniel 22/11/2026): the job this command started is in progress (work.busyCommands, its tooltip
+    // then). With its word, the job's thread under it; as a sign only (small, icons), the job's ring around the sign
+    // (sketch S1: the sign stays, so one sees which command works), inside the button, moving nothing. The command
+    // cannot start the job twice (PhaseHeader gives enabled false) and its tooltip says how to stop it.
+    property string busyTip: ""
+    readonly property bool busy: busyTip !== ""
+    readonly property bool ringed: busy && (small || mode === "icons")
+    property string faceTip: ""
+    tip: busy ? busyTip : faceTip
+    // The enabled Loader keeps receiving pointer moves when the face is off. One popup follows both states.
+    property Item tipHost: null
+    property string disabledReason: ""
+    property bool tipMenuShown: false
+    // a command off only because its job runs says how to stop it, not why it is off (R731)
+    readonly property string commandTip: busy || enabled ? shownTip : [tip, disabledReason].filter(line => line !== "").join("\n")
+    ownToolTip: !tipHost
+    Accessible.description: enabled ? tip : commandTip
+    M.CommandToolTip {
+        target: root; hoverHost: root.tipHost; text: root.commandTip; suppressed: root.tipMenuShown
+    }
@@ -13,7 +41,9 @@
-        M.Icon { id: symbol; iconName: root.iconName; width: Theme.bar.ICON[root.mode]; height: width
-            x: root.mode==="beside" ? Math.round((parent.width-width-Theme.bar.WORD_GAP-word.implicitWidth)/2) : (parent.width-width)/2
-            y: root.mode==="under" ? (parent.height-height-word.implicitHeight-Theme.space.XXS)/2 : (parent.height-height)/2
-            color: root.enabled ? Theme.colors.text : Theme.disabledText }
-        M.Label { id: word; text: root.text; textStyle: "secondary"; condensed: true; enabled: root.enabled
-            visible: root.mode!=="icons"
-            x: root.mode==="beside" ? symbol.x+symbol.width+Theme.bar.WORD_GAP : (parent.width-width)/2
+        M.Icon { id: symbol; objectName: "phaseFaceIcon"; iconName: root.iconName
+            width: root.large ? Theme.bar.ICON.under : root.small ? Theme.icon.CONTROL : Theme.bar.ICON[root.mode]; height: width
+            x: root.small && root.inlineLabel ? Theme.space.XS - root.leftPadding
+                : root.beside ? Math.round((parent.width-width-Theme.bar.WORD_GAP-word.implicitWidth)/2) : (parent.width-width)/2
+            // the kit's soft stroke (Icon's own colour, docs/30-icone.md), also when the command is on or pressed
+            y: root.mode==="under" ? (parent.height-height-word.implicitHeight-Theme.space.XXS)/2 : (parent.height-height)/2 }
+        M.Label { id: word; objectName: "phaseFaceLabel"; text: root.text; textStyle: "secondary"; condensed: true; enabled: root.enabled
+            visible: root.inlineLabel || (root.mode!=="icons" && !root.small)
+            x: root.beside ? symbol.x+symbol.width+Theme.bar.WORD_GAP : (parent.width-width)/2
@@ -20,0 +51,7 @@
+        M.ProgressBar { objectName: "toolBusy"; visible: root.busy && !root.ringed; indeterminate: true
+            width: visible ? parent.width - 2 * Theme.space.S : 0; x: Theme.space.S; y: parent.height - height }
+        // the job's ring round the sign (M.BusyRing, as a plain button's), inside the button, moving nothing
+        Loader { active: root.ringed
+            x: symbol.x + (symbol.width - width) / 2; y: symbol.y + (symbol.height - height) / 2
+            width: Math.min(symbol.width + 2 * Theme.space.XS, parent.width, parent.height); height: width
+            sourceComponent: M.BusyRing { objectName: "toolRing" } }
```

<!-- Shell/WorkBar.qml -->
### Shell/WorkBar.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/WorkBar.qml
+++ Shell/WorkBar.qml
@@ -6,5 +6,2 @@
-// R598 (study 48, chapter 4): the one bar of the jobs in the status bar, where the year's progress was (ui/waiting.py
-// Progress). Past Theme.motion.PATIENCE only: the first job's row (M.WorkRow: what the job is, its phase, its bar,
-// the percentage, the time left once it is known, Cancel). With more jobs: the first, and a pill with the number of
-// the others that opens their list, each the same row. The rows come worded from backend/work.py. In the footer's
-// row it takes no more than its words and gives way before the counts and the buttons: the first row's phase is cut.
+// Files without a progress provider get a single indeterminate row. A real job
+// takes precedence, including its completion tick while the file service catches up.
@@ -15,2 +12 @@
-    Layout.fillWidth: true
-    Layout.maximumWidth: implicitWidth
+    property bool fileBusy: false
@@ -18,4 +14,49 @@
-    readonly property bool busy: rows.length > 0
-    property bool waited: false
-    visible: busy && waited
-    onBusyChanged: { waited = false; if (busy) wait.restart(); else wait.stop() }
+    readonly property var current: rows.length ? rows[0] : fileBusy && !held ? {id: "file"} : null
+    property var displayed: null
+    property var held: null
+    visible: !!displayed
+    enabled: !!current && !held
+    opacity: 0
+
+    // QML timers advance with frames. At startup a whole file operation
+    // may fit between two frames, even though its deadline has passed.
+    property double started: 0
+    function due() { return started && Date.now() - started >= Theme.motion.PATIENCE }
+    function showCurrent(row) {
+        if (!row) return
+        const heldBefore = !!held
+        stay.stop()
+        farewell.stop()
+        held = null
+        displayed = row
+        bar.ensurePolished()
+        minimum.restart()
+        // A late first frame must not spend its only chance to draw at opacity zero.
+        const late = row.id === "file" ? 0 : Date.now() - started - Theme.motion.PATIENCE
+        arrival.stop()
+        opacity = heldBefore ? 1 : Math.max(opacity, Math.min(1, late / Math.max(1, Theme.motion.FAST)))
+        if (opacity < 1) arrival.start()
+    }
+    function complete() {
+        held = Object.assign({}, held, {deferTick: false})
+        stay.restart()
+    }
+    function finish() {
+        if (held?.deferTick && !minimum.running) complete()
+        if (!current && !held && displayed && !minimum.running) farewell.start()
+    }
+    onCurrentChanged: {
+        if (current) {
+            if (!started) started = Date.now()
+            if (held || farewell.running || ((!displayed || displayed.id === "file") && due())) showCurrent(current)
+            else if (displayed) displayed = current
+        } else {
+            started = 0
+            finish()
+        }
+    }
+    Connections {
+        target: bar.Window.window
+        enabled: !!bar.current && !bar.displayed
+        function onAfterAnimating() { if (bar.due()) bar.showCurrent(bar.current) }
+    }
@@ -23 +64,23 @@
-    Timer { id: wait; interval: Theme.motion.PATIENCE; onTriggered: bar.waited = true }
+    Timer { interval: Theme.motion.PATIENCE; running: !!bar.current && !bar.displayed
+        onTriggered: bar.showCurrent(bar.current) }
+    // Keep the row even if it ends in the frame after it was first drawn.
+    Timer { id: minimum; interval: Theme.motion.PATIENCE; onTriggered: bar.finish() }
+    Connections {
+        target: work
+        ignoreUnknownSignals: true
+        function onEnded(id, state) {
+            if (state !== "done" || !bar.current || String(bar.current.id) !== id) return
+            if (!bar.displayed && bar.due()) bar.showCurrent(bar.current)
+            if (!bar.displayed) return
+            bar.held = Object.assign({}, bar.displayed, {done: true, fraction: 1, deferTick: minimum.running})
+            if (!minimum.running) stay.restart()
+        }
+    }
+    Timer { id: stay; interval: Theme.motion.NORMAL + Theme.highlight.HOLD; onTriggered: farewell.start() }
+    NumberAnimation { id: arrival; target: bar; property: "opacity"; to: 1
+        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE }
+    NumberAnimation { id: farewell; target: bar; property: "opacity"; to: 0
+        duration: Theme.motion.FAST; easing.type: Theme.motion.EASE
+        onFinished: { bar.displayed = null; bar.held = null } }
+    // the line of the first row's words: the status bar sets them on the line of its own (Shell/StatusBar.qml)
+    baselineOffset: first.y + first.baselineOffset
@@ -25,2 +88,2 @@
-    M.WorkRow { row: bar.rows.length ? bar.rows[0] : ({}); named: true; inline: true; Layout.fillWidth: true
-        Layout.alignment: Qt.AlignVCenter }
+    M.WorkRow { id: first; row: bar.held || bar.displayed || ({}); named: true; inline: true; Layout.fillWidth: true
+        Layout.alignment: Qt.AlignBaseline }
```

<!-- Controls/Icon.qml -->
### Controls/Icon.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Icon.qml
+++ Controls/Icon.qml
@@ -13 +13,9 @@
-    property color color: enabled ? Theme.colors.text : Theme.disabledText
+    property color color: enabled ? Theme.colors.icon_ink : Theme.disabledText
+    // the second layer of the Phosphor Duotone drawing (docs/30-icone.md): the theme's one colour; the stroke's own at
+    // 20 %, as Phosphor draws it, when the icon is off or stands on the accent
+    property color duo: root.inactive || (root.dimDisabled && !root.enabled) || Qt.colorEqual(root.color, Theme.colors.accent_fg)
+                        ? Qt.alpha(root.color, 0.2) : Theme.colors.icon_duo
+    // the stroke chosen in Appearance (docs/30-icone.md): Phosphor's Light ("light"), or from Theme.icon.LIGHT_FROM up
+    readonly property string weight: dpr >= Theme.icon.LIGHT_MIN_DPR
+        && (Theme.icon.STROKE === "light" || (Theme.icon.STROKE === "auto" && root.width >= Theme.icon.LIGHT_FROM))
+        ? "light" : "regular"
@@ -16 +24,5 @@
-    readonly property real dpr: Screen.devicePixelRatio > 0 ? Screen.devicePixelRatio : 1
+    // Wayland can give the window a fractional DPR independently of the screen.
+    readonly property real dpr: Window.window && Window.window.devicePixelRatio > 0
+        ? Window.window.devicePixelRatio : 1
+    readonly property int pixelWidth: Math.round(width * dpr)
+    readonly property int pixelHeight: Math.round(height * dpr)
@@ -24,4 +36,3 @@
-        // sourceSize is an integer logical QSize. Match its rounded device size,
-        // then place that raster on device pixels, even in fractional layouts.
-        width: Math.round(Math.round(root.width) * root.dpr) / root.dpr
-        height: Math.round(Math.round(root.height) * root.dpr) / root.dpr
+        // Use the physical size in the URL to avoid rounding a logical QSize first.
+        width: root.pixelWidth / root.dpr
+        height: root.pixelHeight / root.dpr
@@ -30 +41,2 @@
-        source: root.name ? "image://casa/" + root.name + "/" + encodeURIComponent(root.color.toString())
+        source: root.name && root.pixelWidth > 0 && root.pixelHeight > 0
+                ? "image://casa/" + root.name + "/" + encodeURIComponent(root.color.toString())
@@ -32,3 +44,2 @@
-                + (root.variant ? "/" + root.variant : "") : ""
-        // Image applies the window DPR before asking the provider for pixels.
-        sourceSize: Qt.size(Math.round(root.width), Math.round(root.height))
+                + "/" + root.variant + "/" + encodeURIComponent(root.duo.toString()) + "/" + root.weight
+                + "/" + root.pixelWidth + "x" + root.pixelHeight : ""
@@ -36 +46,0 @@
-        fillMode: Image.PreserveAspectFit
```

<!-- Controls/Button.qml -->
### Controls/Button.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Button.qml
+++ Controls/Button.qml
@@ -2 +1,0 @@
-import QtQuick.Controls as C
@@ -9 +8,13 @@
-    C.ContextMenu.menu: TextMenu { actions: descriptionCopy }
+    // the menu of the tip's words (R683): opened by the right button and by the Menu key, not by Qt's ContextMenu,
+    // whose touch handling let a pinch or a drag over a popup reach the button behind it (R570)
+    // made at its first use: a menu made at once for every button of a page held the page up (Production and the
+    // report stayed blank on a real screen)
+    Component { id: descriptionMenuMaker; TextMenu { actions: descriptionCopy } }
+    property var descriptionMenu: null
+    function openDescriptionMenu(x, y) {
+        if (!descriptionMenu) descriptionMenu = descriptionMenuMaker.createObject(root)
+        descriptionMenu.popup(root, x, y)
+    }
+    TapHandler { acceptedButtons: Qt.RightButton; acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
+        onTapped: eventPoint => root.openDescriptionMenu(eventPoint.position.x, eventPoint.position.y) }
+    Keys.onMenuPressed: event => { root.openDescriptionMenu(0, root.height); event.accepted = true }
@@ -10,0 +22,7 @@
+    // R731, sketch S1 (Daniel 22/11/2026, «da fare bene esteticamente [...] considerando contesto, scheda, spazi»): the job
+    // this button started is in progress, `busyTip` its tooltip then (how to stop it). A button of its sign only wears
+    // the job's ring round the sign (M.BusyRing, the size of the sign and its air, never more than the button), inside
+    // the button, over nothing else, moving nothing; its sign is greyed and a click does not start the job again.
+    property string busyTip: ""
+    readonly property bool busy: busyTip !== ""
+    readonly property bool ringed: busy && text === "" && iconName !== ""
@@ -29,0 +48,2 @@
+    // A menu made at its first use (PhaseSplitButton's): asked for before the press or the key that opens it
+    signal menuWanted()
@@ -30,0 +51 @@
+        if (!menu && menuOnPress) menuWanted()
@@ -35,0 +57 @@
+        if (!menu) menuWanted()
@@ -52,0 +75,3 @@
+    // the style of its word: "strong" (13 px semibold) for a push button; "status" in the status bar, at the size of
+    // the bar's words (plan of 10/12/2026, point 8: «Annulla» stood higher and heavier than its neighbours)
+    property string textStyle: "strong"
@@ -54,2 +79,5 @@
-    font.pixelSize: Theme.text.strong.size
-    font.weight: Theme.text.strong.weight
+    font.pixelSize: (Theme.text[textStyle] || Theme.text.strong).size
+    font.weight: (Theme.text[textStyle] || Theme.text.strong).weight
+    // the baseline of its word, for a layout that sets texts and buttons on one line (Qt.AlignBaseline); a face of
+    // its own gives its own contentItem.baselineOffset
+    baselineOffset: contentItem ? contentItem.y + contentItem.baselineOffset : 0
@@ -62,0 +91 @@
+        baselineOffset: children[0].y + children[0].children[1].y + children[0].children[1].baselineOffset
@@ -63,0 +93 @@
+            // the icon in the kit's soft stroke (Icon's own colour, docs/30-icone.md), greyed while its job runs (R731)
@@ -65 +95 @@
-                color: root.enabled ? Theme.colors.text : Theme.disabledText }
+                color: root.enabled && !root.busy ? Theme.colors.icon_ink : Theme.disabledText }
@@ -68,0 +99,4 @@
+        // made only while the job runs (R598: most buttons never have one)
+        Loader { active: root.ringed; anchors.centerIn: parent
+            sourceComponent: BusyRing { objectName: "buttonRing"
+                width: Math.min(Theme.icon.CONTROL + 2 * Theme.space.XS, root.width, root.height); height: width } }
@@ -82,4 +116,15 @@
-    readonly property string shownTip: ControlMetrics.tipAdds(tip, textShown ? text : "", textCut) ? tip : ""
-    // R598: made only for a button that has a tooltip to show (most have none: a section's head, a number's steps)
-    Loader { active: root.shownTip !== ""
-        sourceComponent: Item { ToolTip { objectName: "controlTip"; parent: root; text: root.shownTip; visible: root.hovered && root.shownTip !== "" && !root.menuShown } } }
+    property bool ownToolTip: true
+    readonly property string shownTip: busy ? busyTip : ControlMetrics.tipAdds(tip, textShown ? text : "", textCut) ? tip : ""
+    // a click while the job runs does not reach the button's own handlers: the job is not started twice
+    MouseArea { anchors.fill: parent; visible: root.busy; acceptedButtons: Qt.LeftButton }
+    // R598: made only for a button that has a tooltip to show (most have none: a section's head, a number's steps), and
+    // only when the pointer first comes (27/11/2026: made with every button it was half of a button's cost, 0.85 of
+    // 1.56 ms on the laptop). Made, it stays; it opens after the hover goes on (`made`), so the first time waits the
+    // same delay as the others.
+    property bool tipMade: false
+    onHoveredChanged: if (hovered) tipMade = true
+    Loader { active: root.tipMade && root.ownToolTip && root.shownTip !== ""
+        sourceComponent: Item { ToolTip { objectName: "controlTip"; parent: root; text: root.shownTip
+            property bool made: false
+            Component.onCompleted: made = true
+            visible: made && root.hovered && root.shownTip !== "" && !root.menuShown } } }
```

<!-- Controls/MenuItem.qml -->
### Controls/MenuItem.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/MenuItem.qml
+++ Controls/MenuItem.qml
@@ -9,0 +10,2 @@
+    property int textElide: Text.ElideRight
+    readonly property bool textCut: word.truncated
@@ -70 +72,3 @@
-            Icon { anchors.fill: parent; name: root.iconName; visible: !root.checked; color: root.ink }
+            // the kit's soft stroke (docs/30-icone.md); off or destructive, the entry's own ink
+            Icon { anchors.fill: parent; name: root.iconName; visible: !root.checked
+                   color: root.danger || (!root.enabled && !root.heading) ? root.ink : Theme.colors.icon_ink }
@@ -76 +80 @@
-            color: root.heading ? Theme.colors.muted : root.ink; height: parent.height; elide: Text.ElideRight }
+            color: root.heading ? Theme.colors.muted : root.ink; height: parent.height; elide: root.textElide }
```

<!-- Controls/ToolButton.qml -->
### Controls/ToolButton.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ToolButton.qml
+++ Controls/ToolButton.qml
@@ -6,0 +7 @@
+    textShown: !compact && mode !== "icons"
@@ -8,3 +9,3 @@
-    topPadding: Theme.space.XXS
-    bottomPadding: Theme.space.XXS
-    focusPolicy: Qt.NoFocus
+    topPadding: compact ? 0 : Theme.space.XXS
+    bottomPadding: topPadding
+    focusPolicy: compact ? Qt.StrongFocus : Qt.NoFocus
@@ -19,2 +20,2 @@
-            y: !root.compact && root.mode === "under" ? 2 : Math.floor((parent.height-height)/2)
-            color: root.enabled ? Theme.colors.text : Theme.disabledText }
+            // the kit's soft stroke (Icon's own colour, docs/30-icone.md), also when the button is on or pressed
+            y: !root.compact && root.mode === "under" ? 2 : Math.floor((parent.height-height)/2) }
```

<!-- Shell/StatusButton.qml -->
### Shell/StatusButton.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/StatusButton.qml
+++ Shell/StatusButton.qml
@@ -11,2 +11,2 @@
-    padding: (Theme.size.CONTROL-Theme.icon.CONTROL)/2
-    topPadding: padding; bottomPadding: padding
+    padding: 0
+    topPadding: 0; bottomPadding: 0
@@ -14,2 +14,2 @@
-        M.Icon { anchors.centerIn: parent; iconName: root.iconName; width: Math.min(parent.width, parent.height); height: width
-            color: !root.seen ? Theme.colors.muted : Theme.colors.text }
+        M.Icon { anchors.centerIn: parent; iconName: root.iconName; width: Math.min(Theme.icon.CONTROL, parent.width, parent.height); height: width
+            color: !root.seen ? Theme.colors.muted : Theme.colors.icon_ink }   // the soft stroke, docs/30-icone.md
```

<!-- Controls/SplitHandle.qml -->
### Controls/SplitHandle.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/SplitHandle.qml
+++ Controls/SplitHandle.qml
@@ -4 +4 @@
-Rectangle {
+T.Control {
@@ -8 +7,0 @@
-    color: "transparent"
```

<!-- Controls/CheckBox.qml -->
### Controls/CheckBox.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/CheckBox.qml
+++ Controls/CheckBox.qml
@@ -6 +6 @@
-    implicitWidth: contentItem.implicitWidth
+    implicitWidth: text.length ? contentItem.implicitWidth : indicator.width
@@ -10,0 +11,3 @@
+    Accessible.name: text
+    Accessible.checkable: checkable
+    Accessible.checked: checked
@@ -13 +16,2 @@
-        y: ControlMetrics.firstLineMiddle(root.contentItem) - height / 2
+        x: root.text.length ? 0 : (root.width - width) / 2
+        y: (root.text.length ? ControlMetrics.firstLineMiddle(root.contentItem) : root.height / 2) - height / 2
```

<!-- Controls/ComboBox.qml -->
### Controls/ComboBox.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ComboBox.qml
+++ Controls/ComboBox.qml
@@ -25,0 +26,2 @@
+    readonly property string shownTip: contentItem && contentItem.truncated
+        ? (tip && tip !== displayText ? displayText + "\n" + tip : displayText) : tip
@@ -47 +49,2 @@
-    onOptionsChanged: follow()
+    // Qt resets its index when it installs a new model. Follow the value after that reset.
+    onModelChanged: follow()
@@ -51,0 +55 @@
+    Accessible.description: accessibleName !== "" ? displayText : tip
@@ -76 +80 @@
-    contentItem: Label { text: root.displayText; enabled: root.enabled; elide: Text.ElideRight; verticalAlignment: Text.AlignTop }
+    contentItem: Label { text: root.displayText; enabled: root.enabled; elide: Text.ElideMiddle; verticalAlignment: Text.AlignTop }
@@ -84,2 +88,2 @@
-    Loader { active: root.tip !== ""
-        sourceComponent: Item { ToolTip { parent: root; visible: root.hovered && root.tip !== "" && !root.listShown; text: root.tip } } }
+    Loader { active: root.tip !== "" || (root.hovered && root.shownTip !== "")
+        sourceComponent: Item { ToolTip { parent: root; visible: root.hovered && !root.listShown; text: root.shownTip } } }
@@ -87,0 +92 @@
+        textElide: Text.ElideMiddle; tip: textCut ? text : ""
```

<!-- Controls/ModalVeil.qml -->
### Controls/ModalVeil.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ModalVeil.qml
+++ Controls/ModalVeil.qml
@@ -5,3 +5,3 @@
-// (M.Dialog, a modal M.Popup). While it is shown it tells the theme, which veils the title bar too where the program
-// colours it (backend/window_frame.py: Windows 11's DWM colours, Wayland's decoration drawn by Qt).
-Rectangle {
+// (M.Dialog, a modal M.Popup). Qt owns these items and their input shielding. A single rectangle paints the strongest
+// veil below the stack. The same progress reaches the native frame of this window where its platform allows it.
+Item {
@@ -10,7 +10,33 @@
-    color: Theme.colors.press
-    readonly property bool showing: visible && opacity > 0
-    property bool _told: false
-    function tell(on) { if (on !== _told) { _told = on; Theme.veil(on, root.color) } }
-    onShowingChanged: tell(showing)
-    Component.onCompleted: tell(showing)
-    Component.onDestruction: tell(false)
+    required property real progress
+    readonly property real veilProgress: parent && visible && opacity > 0 ? progress : 0
+    readonly property color shade: Theme.colors.press
+    readonly property color contribution: Qt.rgba(shade.r, shade.g, shade.b, shade.a * veilProgress)
+    readonly property var owner: Window.window
+    property var reportedOwner: null
+    function publish() {
+        const next = veilProgress > 0 ? owner : null
+        if (reportedOwner && reportedOwner !== next) Theme.veil(reportedOwner, root, "transparent")
+        reportedOwner = next
+        if (next) Theme.veil(next, root, contribution)
+    }
+    onContributionChanged: publish()
+    onOwnerChanged: publish()
+    Component.onCompleted: publish()
+    Component.onDestruction: if (reportedOwner) Theme.veil(reportedOwner, root, "transparent")
+
+    readonly property var composition: {
+        let bottom = null
+        let strength = 0
+        if (parent) for (const sibling of parent.children) {
+            if (!(sibling.veilProgress > 0)) continue
+            if (!bottom || sibling.z < bottom.z) bottom = sibling
+            strength = Math.max(strength, sibling.veilProgress)
+        }
+        return {bottom, strength}
+    }
+    Rectangle {
+        anchors.fill: parent
+        visible: root.composition.bottom === root
+        color: root.shade
+        opacity: root.composition.strength
+    }
```

<!-- Controls/Reveal.qml -->
### Controls/Reveal.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Reveal.qml
+++ Controls/Reveal.qml
@@ -12 +12,3 @@
-    property real reveal: 1
+    property int duration: ControlMetrics.menuReveal
+    // Qt can show a modal dimmer just before aboutToShow. A closed reveal must start clear.
+    property real reveal: 0
@@ -19 +21,7 @@
-    function stop() { waitingFrame = false; revealing = false; reveal = 1 }
+    function stop(at = 0) { waitingFrame = false; revealing = false; reveal = at }
+    property Connections motion: Connections {
+        target: Theme
+        function onReducedMotionChanged() {
+            if (Theme.reducedMotion && (root.waitingFrame || root.revealing)) root.stop(1)
+        }
+    }
@@ -25 +33 @@
-            const step = Math.min((now - root.lastFrame) / ControlMetrics.menuReveal, ControlMetrics.menuStepMax)
+            const step = Math.min((now - root.lastFrame) / root.duration, ControlMetrics.menuStepMax)
```

<!-- Controls/Tabs.qml -->
### Controls/Tabs.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Tabs.qml
+++ Controls/Tabs.qml
@@ -1,0 +2 @@
+import QtQuick.Layouts
@@ -3,0 +5,2 @@
+    Layout.alignment: Qt.AlignHCenter
+    Layout.maximumWidth: parent ? parent.width : implicitWidth
```

<!-- Dialogs/FormFields.qml -->
### Dialogs/FormFields.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Dialogs/FormFields.qml
+++ Dialogs/FormFields.qml
@@ -10,0 +11,3 @@
+    function highlight(key) {
+        if (editable && backend && typeof backend.highlightField === "function") backend.highlightField(key)
+    }
@@ -16,0 +20 @@
+            enabled: root.editable && (!modelData.enabledWhen || !!root.backend.state[modelData.enabledWhen])
@@ -22 +26,9 @@
-                onHoveredChanged: if (root.editable) root.backend.highlightField(hovered ? row.modelData.key : "")
+                onHoveredChanged: {
+                    // Qt can enter the new row before it sends the old row its leave.
+                    if (hovered) publishHover.ask()
+                    else root.highlight("")
+                }
+            }
+            M.Later {
+                id: publishHover
+                onTriggered: if (rowHover.hovered && row.enabled) root.highlight(row.modelData.key)
@@ -31 +43 @@
-                color: root.editable ? Theme.colors.text : Theme.disabledText
+                color: row.enabled ? Theme.colors.text : Theme.disabledText
@@ -38 +49,0 @@
-                enabled: root.editable
@@ -64 +75 @@
-                        onActiveFocusChanged: root.backend.highlightField(activeFocus ? row.modelData.key : "")
+                        onActiveFocusChanged: root.highlight(activeFocus ? row.modelData.key : "")
```

<!-- Controls/Scrolling.qml -->
### Controls/Scrolling.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Scrolling.qml
+++ Controls/Scrolling.qml
@@ -10 +10 @@
-// - the touchpad's pixels move the content at once, one to one (Qt's Flickable lost the first ones of every gesture
+// - the touchpad's pixels move the content at once, as GTK on Linux and one to one elsewhere (Qt's Flickable lost the first ones of every gesture
@@ -12 +12 @@
-//   content goes on at the speed it had and slows down as a flick does (ControlMetrics.flickDeceleration), unless the
+//   content goes on at the speed it had and slows down with ControlMetrics.coastFriction, unless the
@@ -23,0 +24,7 @@
+    property bool touchpadOnly: false
+    enabled: !touchpadOnly || ControlMetrics.touchpad
+    orientation: ControlMetrics.touchpad && wheelClock && wheelClock.horizontal ? Qt.Horizontal : Qt.Vertical
+    property bool panelRebound: false
+    readonly property bool canRebound: panelRebound && !Theme.reducedMotion
+    readonly property var clockWindow: flickable ? flickable.Window.window : null
+    onClockWindowChanged: if (clockWindow && wheelClock) wheelClock.watch(clockWindow)
@@ -30,2 +37,2 @@
-    readonly property bool running: glide.running || coasting.running
-    readonly property string motion: glide.running ? "glide" : coasting.running ? "coast" : ""
+    readonly property bool running: glide.running || coasting.running || sidewaysCoast.running
+    readonly property string motion: glide.running ? "glide" : (coasting.running || sidewaysCoast.running) ? "coast" : ""
@@ -45,0 +53,7 @@
+    // With no phase information, use WheelHandler's own idle timeout, once per stream.
+    property bool implicitEnd: false
+    onActiveChanged: if (!active && implicitEnd) finishStream()
+    function finishStream() {
+        implicitEnd = false
+        if (_samples.length) coast(_samples[_samples.length - 1].t)
+    }
@@ -49,3 +63,6 @@
-    function sample(delta) {
-        const now = clock(), recent = _samples.filter(s => now - s.t <= ControlMetrics.coastWithin)
-        recent.push({t: now, d: delta})
+    function history(now) {
+        return _samples.filter(s => now >= s.t && now - s.t <= ControlMetrics.touchpadHistory)
+    }
+    function sample(delta, across = 0) {
+        const now = clock(), recent = history(now)
+        recent.push({t: now, d: delta, x: across})
@@ -52,0 +70 @@
+        if (ControlMetrics.linux) return   // both axes are evaluated once, at ScrollEnd
@@ -59 +77 @@
-        if (root.reach.running || Theme.reducedMotion) return
+        if (!canRebound || root.reach.running) return
@@ -74,0 +93,2 @@
+        if (implicitEnd && !ControlMetrics.touchpad) _samples = []
+        implicitEnd = ControlMetrics.touchpad && event.phase === Qt.NoScrollPhase
@@ -83,2 +103,7 @@
-        const gesture = event.phase !== Qt.NoScrollPhase
-        const across = event.pixelDelta.x !== 0 ? -event.pixelDelta.x : gesture ? 0 : -event.angleDelta.x * unit
+        const gesture = implicitEnd || event.phase !== Qt.NoScrollPhase
+        const update = implicitEnd || event.phase === Qt.ScrollUpdate
+        const factor = ControlMetrics.touchpadScale
+        const across = event.pixelDelta.x !== 0 ? -event.pixelDelta.x * factor : gesture ? 0 : -event.angleDelta.x * unit
+        // R752: fingers on the touchpad again while our coast goes: it stops where the content is. Qt Quick hands the
+        // handler no ScrollBegin without pixels, and the first step went from the coast's end (56-221 px in a frame)
+        if (gesture && (coasting.running || sidewaysCoast.running)) { stop(); speed = 0; _samples = [] }
@@ -91,5 +116,5 @@
-        const delta = pixels ? -event.pixelDelta.y : gesture ? 0 : -event.angleDelta.y * unit
-        if (delta === 0) return (across !== 0 || gesture) && (scrolls || sideways)
-        // R752: fingers on the touchpad again while our coast goes: it stops where the content is. Qt Quick hands the
-        // handler no ScrollBegin without pixels, and the first step went from the coast's end (56-221 px in a frame)
-        if (gesture && coasting.running) { coasting.stop(); speed = 0; _samples = [] }
+        const delta = pixels ? -event.pixelDelta.y * factor : gesture ? 0 : -event.angleDelta.y * unit
+        if (delta === 0) {
+            if (ControlMetrics.linux && update) sample(0, across)
+            return (across !== 0 || gesture) && (scrolls || sideways)
+        }
@@ -99 +124 @@
-            if (scrollLog) scrollLog.take(view, {phase: event.phase, delta: delta, from: from, how: around ? "outer" : "edge"})
+
@@ -113,3 +138 @@
-        if (event.phase === Qt.ScrollUpdate) sample(delta)
-        if (scrollLog) scrollLog.take(view, {phase: event.phase, delta: delta, from: from, to: to, speed: speed,
-                                             how: glide.running ? "glide" : "set", y: view.contentY})
+        if (update) sample(delta, across)
@@ -119 +142 @@
-    function stop() { glide.stop(); coasting.stop(); if (flickable) flickable.cancelFlick() }
+    function stop() { glide.stop(); coasting.stop(); sidewaysCoast.stop(); if (flickable) flickable.cancelFlick() }
@@ -126,7 +149,14 @@
-    function coast() {
-        const now = clock()
-        const moving = _samples.some(s => now - s.t <= ControlMetrics.coastWithin)
-                       && Math.abs(speed) >= ControlMetrics.coastMinimum
-        const v = Math.min(ControlMetrics.flickMaximum, Math.abs(speed)), k = ControlMetrics.coastFriction
-        const way = Math.sign(speed)
-        if (scrollLog) scrollLog.coast(flickable, {moving: moving, v: v * way, samples: _samples.length})
+    function coast(now = clock()) {
+        let vx = 0, vy = 0
+        if (ControlMetrics.linux) {
+            // GtkEventControllerScroll includes the stop event and the first delta.
+            const recent = history(now)
+            if (recent.length && now > recent[0].t) {
+                const rate = 1000 / (now - recent[0].t)
+                for (const step of recent) { vx += step.x; vy += step.d }
+                vx *= rate; vy *= rate
+            }
+        } else if (_samples.some(s => now - s.t <= ControlMetrics.coastWithin)
+                   && Math.abs(speed) >= ControlMetrics.coastMinimum) {
+            vy = Math.sign(speed) * Math.min(ControlMetrics.flickMaximum, Math.abs(speed))
+        }
@@ -134,11 +164,15 @@
-        if (!moving || Theme.reducedMotion || !scrolls) return
-        // R752: as GTK, v / k further on e^(-kt) (OutExpo is 1 - 2^(-10 t/T): k = 10 ln 2 / T), as far as the edge, where
-        // it arrives at the fingers' speed on the same curve, shorter
-        const to = Math.max(top, Math.min(end, flickable.contentY + way * v / k))
-        const left = Math.abs(to - flickable.contentY)
-        if (left < 1) return
-        coasting.from = flickable.contentY; coasting.to = to
-        coasting.duration = Math.round(1000 * 10 * Math.LN2 * Math.min(1 / k, left / v))
-        coasting.start()
-        if (scrollLog) scrollLog.coast(flickable, {from: coasting.from, to: to, ms: coasting.duration})
-        scrolled(to)
+        if (Theme.reducedMotion) return
+        if (sideways && vx) startCoast(sidewaysCoast, vx, flickable.contentX, flickable.originX,
+                           flickable.originX + flickable.contentWidth - flickable.width)
+        if (scrolls && startCoast(coasting, vy, flickable.contentY, top, end)) scrolled(coasting.to)
+    }
+    function startCoast(animation, velocity, from, low, high) {
+        // OutExpo is 1 - 2^(-10 t/T). Shorten the same easing near a boundary.
+        const k = ControlMetrics.coastFriction
+        const to = Math.max(low, Math.min(high, from + velocity / k))
+        const left = Math.abs(to - from)
+        if (!velocity || left < 1) return false
+        animation.from = from; animation.to = to
+        animation.duration = Math.round(1000 * 10 * Math.LN2 * Math.min(1 / k, left / Math.abs(velocity)))
+        animation.start()
+        return true
@@ -150 +184,3 @@
-        easing.type: Easing.OutExpo }
+        easing.type: Theme.motion.EASE_COAST }
+    property NumberAnimation sidewaysCoast: NumberAnimation { target: root.flickable; property: "contentX"
+        easing.type: Theme.motion.EASE_COAST }
@@ -161,2 +197,2 @@
-        if (!flickable) return
-        flickable.boundsBehavior = Flickable.DragAndOvershootBounds
+        if (!flickable || touchpadOnly) return
+        flickable.boundsBehavior = Qt.binding(() => canRebound ? Flickable.DragAndOvershootBounds : Flickable.StopAtBounds)
@@ -171 +207 @@
-        if (scrollLog) scrollLog.watch(root, flickable)            // R752: the diagnostic log, when it is on
+
```

<!-- Controls/Later.qml -->
### Controls/Later.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/LitSide.qml
+++ Controls/Later.qml
@@ -2 +1,0 @@
-import Casa.Theme
@@ -4,6 +3,15 @@
-// The common side highlight, in screen pixels.
-ViewStroke {
-    id: root
-    property point a: Qt.point(0, 0)
-    property point b: Qt.point(0, 0)
-    points: [a, b]
+// «Later, if I am still there»: what an element asks to do at the next turn of the events. An object that is the
+// element's own, so it goes with the element and what was asked goes with it. The one Qt.callLater of the kit is here,
+// on this object's own signal: Qt keeps the object with the call and skips it, saying nothing, once the object is gone.
+// A function given to Qt.callLater outlives its element instead: an anonymous one runs in a context already gone and
+// Qt says «ReferenceError ... during delayed function evaluation» (27/11/2026: a tooltip destroyed as a modal window
+// came). Asked several times in one turn it runs once, at the place of the last ask, with what else was asked in the
+// turn: Qt.callLater's own timing. A Timer of interval 0 was its first form: it rides on Qt's animation clock, and in
+// Quotario's bill of 1,002 items each frame took seconds after a row was placed with it (28/11/2026).
+//     Later { id: tidy; onTriggered: root.tidyUp() }          tidy.ask()
+// In a Popup, whose children are its content:  property Later tidy: Later { onTriggered: root.tidyUp() }
+// No element of the kit calls Qt.callLater itself (tests/casa/test_later.py).
+QtObject {
+    id: later
+    signal triggered()
+    function ask() { Qt.callLater(later.triggered) }
```

<!-- Controls/GrowingField.qml -->
### Controls/GrowingField.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/GrowingField.qml
+++ Controls/GrowingField.qml
@@ -48,0 +49,3 @@
+    // a turn later, each the field's own: the cursor followed once the new text is laid, and textEdited said
+    Later { id: followLater; onTriggered: view.follow() }
+    Later { id: editedLater; onTriggered: root.textEdited() }
@@ -110 +113 @@
-            onTextChanged: Qt.callLater(view.follow)
+            onTextChanged: followLater.ask()
@@ -125 +128 @@
-            Connections { target: area; enabled: area.activeFocus; function onTextChanged() { Qt.callLater(root.textEdited) } }
+            Connections { target: area; enabled: area.activeFocus; function onTextChanged() { editedLater.ask() } }
```

<!-- Controls/HeldHeads.qml -->
### Controls/HeldHeads.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/HeldHeads.qml
+++ Controls/HeldHeads.qml
@@ -68,2 +68,3 @@
-        measurePending = true; Qt.callLater(root.flushMeasure)
-    }
+        measurePending = true; measureLater.ask()
+    }
+    Later { id: measureLater; onTriggered: root.flushMeasure() }
```

<!-- Controls/KeyedRows.qml -->
### Controls/KeyedRows.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/KeyedRows.qml
+++ Controls/KeyedRows.qml
@@ -18 +18,2 @@
-    onRowsChanged: Qt.callLater(sync)
+    onRowsChanged: syncLater.ask()
+    readonly property Later syncLater: Later { onTriggered: root.sync() }
```

<!-- Controls/PhaseLoader.qml -->
### Controls/PhaseLoader.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/PhaseLoader.qml
+++ Controls/PhaseLoader.qml
@@ -10 +10,2 @@
-    asynchronous: !forced && (!shown || GraphicsInfo.api !== GraphicsInfo.Software)
+    property bool budgetedPreparation: false
+    asynchronous: !forced && (budgetedPreparation || !shown || GraphicsInfo.api !== GraphicsInfo.Software)
@@ -17 +18 @@
-        running: root.shown && root.status === Loader.Loading && !root.forced
+        running: root.shown && root.status === Loader.Loading && !root.forced && !root.budgetedPreparation
@@ -39,2 +40 @@
-        _remaking = true
-        Qt.callLater(_resume)
+        remakeSoon()
```

<!-- Controls/TextActions.qml -->
### Controls/TextActions.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/TextActions.qml
+++ Controls/TextActions.qml
@@ -70,0 +71,3 @@
+    // The menu's end, and what it leaves to do a turn later, when the focus has gone where the click sent it
+    // (finishEnd). The turn later is the menu's own (TextMenu, the table's menu of values), made at its first use: a
+    // timer here weighed on every button and every field. endValid: the target was still valid at one of the ends.
@@ -72 +75 @@
-        const valid = !invalidTarget && available
+        endValid = endValid || (!invalidTarget && available)
@@ -74,4 +77,5 @@
-        Qt.callLater(() => {
-            if (valid && identity === frozenIdentity && pendingExit && editor && !editor.activeFocus && available && focusExit) focusExit()
-            pendingExit = false; closingMenu = false
-        })
+    }
+    property bool endValid: false
+    function finishEnd() {
+        if (endValid && identity === frozenIdentity && pendingExit && editor && !editor.activeFocus && available && focusExit) focusExit()
+        endValid = false; pendingExit = false; closingMenu = false
```

<!-- Controls/WholeLoader.qml -->
### Controls/WholeLoader.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/WholeLoader.qml
+++ Controls/WholeLoader.qml
@@ -31,3 +31 @@
-        // the broken making let go of first, a new one at the next turn
-        _remaking = true
-        Qt.callLater(_resume)
+        remakeSoon()
@@ -34,0 +33,4 @@
+    // the broken making let go of first (not active), a new one at the next turn (PhaseLoader too)
+    function remakeSoon() { _remaking = true; resumeLater.ask() }
+    Later { id: resumeLater; onTriggered: root._resume() }
+    Later { id: remakeLater; onTriggered: root.remake() }
@@ -40,2 +42,2 @@
-    onStatusChanged: if (status === Loader.Error) Qt.callLater(remake)
-    onShownChanged: { if (!shown) _tries = 0; else Qt.callLater(remake) }
+    onStatusChanged: if (status === Loader.Error) remakeLater.ask()
+    onShownChanged: { if (!shown) _tries = 0; else remakeLater.ask() }
```

<!-- Controls/TextMenu.qml -->
### Controls/TextMenu.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/TextMenu.qml
+++ Controls/TextMenu.qml
@@ -12 +12,2 @@
-    onClosed: { textEditing.deactivateMenu(root); actions.end(); actions.popup = null }
+    onClosed: { textEditing.deactivateMenu(root); actions.end(); actions.popup = null; endLater.ask() }
+    property Later endLater: Later { onTriggered: root.actions.finishEnd() }
```

<!-- Controls/CommandToolTip.qml -->
### Controls/CommandToolTip.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/PhaseToolButton.qml
+++ Controls/CommandToolTip.qml
@@ -2,2 +1,0 @@
-import Casa.Theme
-import Casa.Controls as M
@@ -5 +3,3 @@
-M.ToolButton {
+// A passive hover surface for a control which may itself be disabled. Keep hoverHost
+// enabled and in the same window, normally the item's enclosing Loader or layout.
+Loader {
@@ -7,14 +7,20 @@
-    property bool primary: false
-    // R396 deliberately removes the old primary emphasis from Calculate/Place.
-    flat: true
-    // R614: the icon and the word in the middle in every mode, so that the air the width's steps leave is the same on the
-    // two sides, before the word as after it (up to a split button's strip: PhaseSplitButton's command is this button)
-    contentItem: Item {
-        M.Icon { id: symbol; iconName: root.iconName; width: Theme.bar.ICON[root.mode]; height: width
-            x: root.mode==="beside" ? Math.round((parent.width-width-Theme.bar.WORD_GAP-word.implicitWidth)/2) : (parent.width-width)/2
-            y: root.mode==="under" ? (parent.height-height-word.implicitHeight-Theme.space.XXS)/2 : (parent.height-height)/2
-            color: root.enabled ? Theme.colors.text : Theme.disabledText }
-        M.Label { id: word; text: root.text; textStyle: "secondary"; condensed: true; enabled: root.enabled
-            visible: root.mode!=="icons"
-            x: root.mode==="beside" ? symbol.x+symbol.width+Theme.bar.WORD_GAP : (parent.width-width)/2
-            y: root.mode==="under" ? symbol.y+symbol.height+Theme.space.XXS : (parent.height-height)/2 }
+    required property Item target
+    required property Item hoverHost
+    required property string text
+    property bool suppressed: false
+    readonly property bool hovered: !!target && target.visible && !!hoverHost && hoverHost.visible
+        && hoverHost.enabled && pointer.hovered && target.contains(target.mapFromItem(hoverHost, pointer.point.position))
+    HoverHandler { id: pointer; parent: root.hoverHost; enabled: !!root.hoverHost }
+    property bool visited: false
+    onHoveredChanged: if (hovered) visited = true
+    active: visited
+    sourceComponent: Item {
+        ToolTip {
+            objectName: "commandTip_" + (root.target ? root.target.objectName : "")
+            parent: root.hoverHost
+            text: root.text
+            pressed: root.suppressed || (!!root.target && root.target.pressed === true)
+            property bool made: false
+            Component.onCompleted: made = true
+            visible: made && root.hovered && root.text !== "" && !root.suppressed
+        }
```

<!-- Dialogs/FeedbackPage.qml -->
### Dialogs/FeedbackPage.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Dialogs/FeedbackPage.qml
+++ Dialogs/FeedbackPage.qml
@@ -4 +3,0 @@
-import QtQuick.Dialogs
@@ -31 +30 @@
-        M.Button { text: root.backend.labels.save; onClicked: save.open() }
+        M.Button { text: root.backend.labels.save; onClicked: save.ask({kind: "save", filters: ["Text (*.txt)"], suffix: "txt"}) }
@@ -34 +33 @@
-    FileDialog { id: save; fileMode: FileDialog.SaveFile; nameFilters: ["Text (*.txt)"]; defaultSuffix: "txt"; onAccepted: root.backend.saveDraft(selectedFile.toString()) }
+    SystemFileDialog { id: save; onAccepted: (purpose, chosen) => root.backend.saveDraft(chosen.toString()) }
```

<!-- Dialogs/SystemFileDialog.qml -->
### Dialogs/SystemFileDialog.qml

```diff
--- src/meridiana/gui/qml/Meridiana/File/FilePage.qml
+++ Dialogs/SystemFileDialog.qml
@@ -2 +1,0 @@
-import QtQuick.Controls.Basic as C
@@ -4,5 +3,16 @@
-import Casa.Theme
-import Casa.Controls as M
-import Casa.Settings
-
-Rectangle {
+// The system's selector of a file or of a folder, the only one of the kit and of the app: a new one for every
+// request, never one used again. Qt's selector through the portal (a Flatpak, QXdgDesktopPortalFileDialog in Qt 6.12)
+// keeps what the requests before gave it: it adds every name to the earlier ones and proposes the first, it writes
+// the answer's spaces again as %20 at every turn, and once it has saved it asks the portal to save for ever
+// (Quotario 04/12/2026: the exports after the first were offered the first one's name, Excel and PDF named «.csv»).
+//
+// ask({purpose, kind, title, folder, name, filters, suffix}), every field but `kind` may be left out:
+//   purpose  the word given back with the answer (which export, which field)
+//   kind     "open" a file to read, "save" a file to write, "folder"
+//   folder   where the selector begins, a URL
+//   name     a save: the file proposed, a URL with its folder, never the folder alone (the portal would propose the
+//            folder's own name and ask to replace it); an open: a file that is there, to show it chosen
+//   filters  the name filters of a file, as FileDialog takes them
+//   suffix   the extension added to a name written without one
+// A host that has paths makes the URLs with fileUrl().
+Item {
@@ -10,45 +20,21 @@
-    objectName: "filePage"
-    required property var backend
-    property var settingsBackend: null
-    property var dialogsBackend: null
-    property string displayedSection: backend.section
-    readonly property bool settingsMode: displayedSection.indexOf("preferences") === 0
-    // R630 (Daniel 15/11/2026: «il passaggio tra una pagina e l'altra di File e delle impostazioni è molto lento e
-    // scattante»): every page of File and of the Settings is made once and kept; a change of section fades the page
-    // that goes out while the one already made fades in, Theme.motion.NORMAL with a soft end, as File and the
-    // window do. Before, the page that went out was photographed (grabToImage: a frame on the graphics card and its
-    // reading back) and the new one was made from nothing in the middle of the click; in the Settings the click itself
-    // made every binding of the page ask Python its fields again (0.3-3 s of the window's thread). The measures:
-    // docs/quick/stato/r35-pagine-file.md.
-    readonly property var settingsKeys: ["appearance", "navigation", "keyboard", "assistant", "report", "maps", "performance", "privacy"]
-    readonly property var pageKeys: Object.keys(backend.sections)
-        .concat(settingsBackend ? settingsKeys.map(k => "preferences:" + k) : [])
-        .concat(dialogsBackend ? ["dialogs"] : [])
-    readonly property string currentPage: displayedSection === "new" || displayedSection === "registry" ? "dialogs"
-        : displayedSection === "preferences" ? "preferences:appearance" : displayedSection
-    // the pages not shown made ahead, a slice at a time between the frames, once File has come in; not with Qt's
-    // software renderer (off screen), whose frames are on this thread and where Qt's incubation does not go on:
-    // there a page is made the first time it is asked and kept
-    property bool ahead: false
-    property var dialogsType: null      // DialogsPage.qml compiled ahead (entrance.onFinished)
-    property bool still: false          // a change without its fade: File coming in, the page hidden
-    property int moving: 0              // the pages fading now
-    property real arrival: 1            // how far in the page asked for is (its opacity): the measures and the tests
-    readonly property bool changing: moving > 0
-    property real entranceOffset: 0
-    readonly property rect freeSide: side.freeSide
-    signal closed()
-    color: Theme.colors.panel; radius: Theme.radius.CARD
-    border.color: Theme.colors.line; border.width: Theme.line.HAIR
-    clip: true; focus: true
-    transform: Translate { x: root.entranceOffset }
-    // R630: one rule for the title of a page, File's and the Settings': the name of its entry in the column on the
-    // left (Open, Export, Appearance, Keyboard...), never the generic «Settings» over every section
-    function titleOf(key) { return backend.words[key.replace("preferences:", "")] || "" }
-    // the backends told first, the page shown after: this handler runs before Python's (QML hears a signal first),
-    // and the page of New and Clients and jobs made with the dialogs' kind of before built the map of New (0.5 s)
-    function applySection() {
-        const section = backend.section
-        if (section.indexOf("preferences") === 0 && settingsBackend) settingsBackend.showSection(section.split(":")[1] || "appearance")
-        if ((section === "new" || section === "registry") && dialogsBackend) dialogsBackend.open(section)
-        displayedSection = section
+    visible: false
+    signal accepted(string purpose, url chosen)
+    signal rejected(string purpose)
+    function ask(request) {
+        chooser.active = false          // the selector of the request before goes
+        chooser.sourceComponent = request.kind === "folder" ? folderSelector : fileSelector
+        chooser.active = true
+        const dialog = chooser.item
+        const name = request.name || ""
+        // the portal is told the folder only by currentFolder: a name alone would open wherever the person was last
+        const folder = request.folder || name.slice(0, name.lastIndexOf("/") + 1)
+        dialog.purpose = request.purpose || ""
+        if (request.title) dialog.title = request.title
+        if (folder !== "") dialog.currentFolder = folder
+        if (request.kind !== "folder") {
+            dialog.fileMode = request.kind === "save" ? FileDialog.SaveFile : FileDialog.OpenFile
+            dialog.nameFilters = request.filters || []
+            if (request.suffix) dialog.defaultSuffix = request.suffix
+            if (name !== "") dialog.selectedFile = name
+        }
+        dialog.open()
@@ -56,5 +42,7 @@
-    function applyStill() { still = true; applySection(); still = false }
-    function recount() {            // the pages fading, counted again (a page made again leaves no count behind)
-        let n = 0
-        for (let i = 0; i < pages.count; ++i) { const page = pages.itemAt(i); if (page && page.fading) ++n }
-        moving = n
+    // a path as the URL the selector takes: "/tmp/x", "C:\x" and a network share's "\\server\x" alike, with the
+    // characters a URL reads as something else (#, ?, %) written so that they stay in the name
+    function fileUrl(path) {
+        const forward = String(path).replace(/\\/g, "/")
+        if (forward === "") return ""
+        const written = encodeURI(forward).replace(/#/g, "%23").replace(/\?/g, "%3F")
+        return forward.startsWith("//") ? "file:" + written : "file://" + (forward.startsWith("/") ? "" : "/") + written
@@ -62,30 +50,8 @@
-    function compileDialogs() {
-        if (dialogsBackend && !dialogsType) dialogsType = Qt.createComponent("../Dialogs/DialogsPage.qml", Component.Asynchronous)
-    }
-    function showSection(key) { backend.selectSection(key) }
-    function enter() {
-        applyStill()
-        if (root.Window.window && root.Window.window.visible) entrance.restart()
-        else Qt.callLater(root.compileDialogs)
-        forceActiveFocus()
-    }
-    Component.onCompleted: applyStill()
-    Keys.onEscapePressed: root.closed()
-    Keys.onPressed: event => {
-        if (event.key === Qt.Key_Left && (event.modifiers & Qt.AltModifier)) { backend.back(); event.accepted = true }
-    }
-    Connections {
-        target: root.backend
-        function onSectionChanged() {
-            if (Theme.reducedMotion || !root.visible) root.applyStill()
-            else root.applySection()
-        }
-        function onClosed() { root.closed() }
-        function onFileDialogRequested(kind, title, start, filters) {
-            nativePicker.active = true
-            nativePicker.item.operation = kind
-            nativePicker.item.title = title
-            nativePicker.item.nameFilters = filters
-            nativePicker.item.fileMode = kind === "save" ? FileDialog.SaveFile : FileDialog.OpenFile
-            nativePicker.item.selectedFile = "file:///" + start.replace(/\\/g, "/")
-            nativePicker.item.open()
+    Loader { id: chooser; active: false }
+    Component {
+        id: fileSelector
+        FileDialog {
+            objectName: "systemFileDialog"
+            property string purpose: ""
+            onAccepted: root.accepted(purpose, selectedFile)
+            onRejected: root.rejected(purpose)
@@ -94,203 +60,7 @@
-    ParallelAnimation {
-        id: entrance
-        // R471: a short way and a soft end (it came 24 px with an even fade)
-        NumberAnimation { target: root; property: "entranceOffset"; from: Theme.space.M; to: 0; duration: Theme.motion.NORMAL; easing.type: Theme.motion.EASE }
-        NumberAnimation { target: root; property: "opacity"; from: 0; to: 1; duration: Theme.motion.NORMAL; easing.type: Theme.motion.EASE }
-        onFinished: {
-            root.ahead = true
-            // New and Clients and jobs are not made ahead (see the page «dialogs» below), but their file is read and
-            // compiled now, on Qt's loading thread: the first visit only makes the page (it compiled it too)
-            Qt.callLater(root.compileDialogs)        // a turn of its own, not with the pages started above
-        }
-    }
-    Rectangle {
-        id: navigation
-        objectName: "fileNavigation"
-        x: 1; y: 1 + Theme.space.S; width: Math.min(266, root.width * 0.34); height: parent.height - 2 - 2*Theme.space.S
-        color: Theme.colors.panel
-        M.ScrollPage {
-            leftMargin: 0; air: 0; spacing: 0; implicitHeight: 0
-            id: navScroll
-            anchors.fill: parent; anchors.leftMargin: Theme.space.M; anchors.rightMargin: Theme.space.XL + Theme.space.M - Theme.size.SCROLLBAR
-            anchors.topMargin: Theme.space.L; anchors.bottomMargin: Theme.space.L
-            // R630: the two columns, File's and the Settings', made once; going from one to the other shows the
-            // other (before, its 10-14 buttons were made again at every passage, 35-50 ms)
-            Repeater {
-                model: [["back", "rule1", "new", "open", "save", "registry", "rule2", "export", "rule3", "catalogues", "preferences", "help", "stretch", "quit"],
-                        ["back", "settingsBack", "appearance", "navigation", "keyboard", "assistant", "report", "maps", "performance", "privacy"]]
-                delegate: Column {
-                    id: navColumn; width: parent.width; spacing: Theme.space.XXS
-                    required property var modelData
-                    required property int index
-                    readonly property bool settings: index === 1
-                    readonly property bool shown: settings === root.settingsMode
-                    visible: shown
-                    Repeater {
-                        model: navColumn.modelData
-                        delegate: M.Button {
-                            required property string modelData
-                            property bool separator: modelData.startsWith("rule")
-                            property bool spacer: modelData === "stretch"
-                            property string keyHint: modelData === "back" ? "Esc" : modelData === "open" ? "Ctrl+O" : modelData === "new" ? "Ctrl+N" : modelData === "help" ? "F1" : ""
-                            objectName: navColumn.shown ? "fileNav_" + modelData : ""
-                            width: navColumn.width
-                            height: separator ? 2 * Theme.space.S + 1 : spacer ? Math.max(0, navScroll.height - 10 * Theme.size.NAV - 3 * (2 * Theme.space.S + 1) - 13 * Theme.space.XXS) : Theme.size.NAV
-                            enabled: !separator && !spacer
-                            flat: true
-                            text: root.backend.words[modelData] || modelData
-                            iconName: ({back:"arrow-left", settingsBack:"arrow-left", new:"file-plus", open:"folder-open", save:"save", registry:"library", export:"upload", catalogues:"library", preferences:"settings", help:"circle-question-mark", quit:"log-out", appearance:"eye", navigation:"select", keyboard:"keyboard", assistant:"wand", report:"file-text", maps:"map", performance:"zap", privacy:"lock"})[modelData] || ""
-                            active: navColumn.settings ? root.displayedSection === "preferences:" + modelData : root.displayedSection === modelData
-                            background: Rectangle {
-                                visible: !parent.separator && !parent.spacer
-                                radius: Theme.radius.CONTROL
-                                color: parent.down ? Theme.colors.press : parent.hovered ? Theme.colors.hover : parent.active ? Theme.colors.select_bg : "transparent"
-                                border.width: Theme.focusRing(parent) ? Theme.line.FOCUS : 0
-                                border.color: Theme.colors.focus
-                            }
-                            contentItem: Item {
-                                visible: !parent.separator && !parent.spacer
-                                implicitHeight: Theme.icon.LIST
-                                M.Icon { id: navIcon; name: parent.parent.iconName; width: Theme.icon.LIST; height: width; anchors.verticalCenter: parent.verticalCenter }
-                                M.CopyLabel { anchors.left: navIcon.right; anchors.leftMargin: Theme.space.M + Theme.space.XXS; anchors.verticalCenter: parent.verticalCenter; text: parent.parent.text }
-                                M.CopyLabel { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; text: parent.parent.keyHint; textStyle: "secondary" }
-                            }
-                            Rectangle {
-                                visible: parent.separator
-                                x: Theme.space.M; y: Theme.space.S
-                                width: parent.width - 2 * Theme.space.M; height: 1
-                                color: Theme.colors.line_soft
-                            }
-                            onClicked: {
-                                if (modelData === "back") root.closed()
-                                else if (modelData === "quit" || modelData === "new") root.backend.request(modelData)
-                                else root.showSection(modelData === "settingsBack" ? "open" : navColumn.settings ? "preferences:" + modelData : modelData === "preferences" ? "preferences:appearance" : modelData)
-                            }
-                        }
-                    }
-                }
-            }
-        }
-    }
-    Rectangle {
-        x: navigation.x + navigation.width - Theme.space.XL; y: 1 + Theme.space.S
-        width: Theme.line.HAIR; height: parent.height - 2 - 2*Theme.space.S
-        color: Theme.colors.line_soft
-    }
-    Item {
-        id: side
-        objectName: "fileRight"
-        // Daniel 15/11/2026 («spostalo, tienilo sul fianco libero»): what is right of the page, its column and its
-        // margins (New and Clients and jobs draw in their right margin too), the same edge for every page of File and
-        // of the Settings: Meridio's place while File is open (Assistant/AssistantHost.qml, fileSide). In a narrow
-        // window («ci sta che la colonna gli ceda quei 42px, ma porre dei limiti»), the column gives him the room he
-        // lacks there (his figure, his margin from the card's edge and as much from the page), as long as it stays as wide as
-        // ControlMetrics.pageLeast; below that it gives no more, and he may stand over its edge.
-        readonly property real pageX: root.backend.metrics.pageX
-        readonly property real column: width - 2 * pageX                       // the column with no limit
-        readonly property real meridioRoom: M.ControlMetrics.figure + 2 * Theme.space.L
-        readonly property real given: Math.max(0, Math.min(meridioRoom - (column - Math.min(Theme.layout.PAGE_WIDTH, column)),
-                                                           column - M.ControlMetrics.pageLeast))
-        // what the pages lay themselves out in (each with its margins): the side less what is given to Meridio
-        readonly property real pagesWidth: width - given
-        // R578: every page of File and of the Settings is at most Theme.layout.PAGE_WIDTH wide, after its margin
-        readonly property real pageWidth: Math.min(Theme.layout.PAGE_WIDTH, pagesWidth - 2 * pageX)
-        readonly property rect freeSide: Qt.rect(x + 2 * pageX + pageWidth, y, Math.max(0, width - 2 * pageX - pageWidth),
-                                                 height)
-        x: navigation.x + navigation.width; y: 1 + Theme.space.S
-        width: parent.width - x - 1; height: parent.height - 2 - 2*Theme.space.S
-        Repeater {
-            id: pages
-            model: root.pageKeys
-            onItemRemoved: root.recount()
-            delegate: Loader {
-                id: kept
-                required property string modelData
-                readonly property bool current: root.currentPage === modelData
-                readonly property bool settings: modelData.indexOf("preferences:") === 0
-                property bool made: false       // asked once: kept from then on
-                onCurrentChanged: { if (current) { made = true; root.arrival = opacity } }
-                onOpacityChanged: if (current) root.arrival = opacity
-                width: side.pagesWidth; height: side.height
-                z: current ? 1 : 0
-                opacity: current ? 1 : 0
-                visible: opacity > 0
-                // New and Clients and jobs show the dialogs' backend, which also draws the other windows: made while
-                // shown (and while fading out), never kept nor made ahead
-                active: modelData === "dialogs" ? current || opacity > 0
-                    : made || current || (root.ahead && GraphicsInfo.api !== GraphicsInfo.Software)
-                asynchronous: !current && GraphicsInfo.api !== GraphicsInfo.Software
-                sourceComponent: modelData === "dialogs" ? dialogsPage : settings ? settingsPage : fileSection
-                Component.onCompleted: if (current) { made = true; root.arrival = 1 }
-                readonly property bool fading: fade.running
-                onFadingChanged: root.recount()
-                Behavior on opacity {
-                    enabled: !root.still && !Theme.reducedMotion && root.visible
-                    NumberAnimation { id: fade; duration: Theme.motion.NORMAL; easing.type: Theme.motion.EASE }
-                }
-                Component {
-                    id: fileSection
-                    FileSection { backend: root.backend; section: kept.modelData; title: root.titleOf(kept.modelData) }
-                }
-                Component {
-                    id: settingsPage
-                    Item {
-                        Column {
-                            id: heading
-                            objectName: kept.current ? "settingsHeading" : ""
-                            x: root.backend.metrics.pageX; y: root.backend.metrics.pageY
-                            width: side.pageWidth; spacing: 0
-                            M.CopyLabel { objectName: kept.current ? "settingsTitle" : ""; text: root.titleOf(kept.modelData); textStyle: "display" }
-                            M.ReadableText { width: parent.width; text: root.backend.words.settingsLead; textStyle: "description"; wrapMode: Text.WordWrap }
-                        }
-                        SettingsPage {
-                            x: root.backend.metrics.pageX
-                            y: heading.y + heading.height + Theme.space.XXL
-                            width: side.pageWidth; height: parent.height - y - Theme.space.XXS
-                            backend: root.settingsBackend
-                            section: kept.modelData.replace("preferences:", "")
-                            shown: kept.current
-                        }
-                    }
-                }
-                Component {
-                    id: dialogsPage
-                    Item {
-                        Loader {
-                            width: Math.min(parent.width, side.pageWidth + 2 * root.backend.metrics.pageX); height: parent.height
-                            Component.onCompleted: setSource("../Dialogs/DialogsPage.qml", {backend: root.dialogsBackend})
-                        }
-                    }
-                }
-            }
-        }
-    }
-    Rectangle {
-        anchors.fill: parent; visible: root.backend.confirmation
-        color: Theme.colors.card; radius: Theme.radius.CARD; z: 10
-        MouseArea { anchors.fill: parent }
-        Column {
-            anchors.centerIn: parent; width: Math.min(parent.width - 2 * Theme.space.XXL, 500); spacing: Theme.space.L
-            M.CopyLabel { text: root.backend.words.unsaved; textStyle: "heading" }
-            M.ReadableText { text: root.backend.words.saveFirst; width: parent.width; wrapMode: Text.WordWrap }
-            Row {
-                spacing: Theme.space.M
-                M.Button { objectName: "fileConfirmSave"; text: root.backend.words.saveChanges; onClicked: root.backend.resolveChanges("save") }
-                M.Button { objectName: "fileConfirmDiscard"; text: root.backend.words.discard; onClicked: root.backend.resolveChanges("discard") }
-                M.Button { objectName: "fileConfirmCancel"; text: root.backend.words.cancel; onClicked: root.backend.resolveChanges("cancel") }
-            }
-        }
-    }
-    M.ReadableText {
-        anchors.left: side.left; anchors.right: parent.right; anchors.bottom: parent.bottom
-        anchors.margins: Theme.space.M
-        text: root.backend.error || root.backend.status; textStyle: "secondary"; wrapMode: Text.WordWrap
-        visible: text !== ""
-    }
-    Loader {
-        id: nativePicker; active: false
-        sourceComponent: Component {
-            FileDialog {
-                property string operation: "open"
-                onAccepted: root.backend.fileChosen(operation, selectedFile.toString())
-                onRejected: root.backend.cancelFileDialog()
-            }
+    Component {
+        id: folderSelector
+        FolderDialog {
+            objectName: "systemFileDialog"
+            property string purpose: ""
+            onAccepted: root.accepted(purpose, selectedFolder)
+            onRejected: root.rejected(purpose)
```

<!-- Controls/SplitButton.qml -->
### Controls/SplitButton.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/SplitButton.qml
+++ Controls/SplitButton.qml
@@ -22 +22,3 @@
-    SplitGround { objectName: root.objectName + "Ground"; anchors.fill: parent; split: main.width; on: main.active; commandEnabled: main.enabled
+    SplitGround { id: ground
+        actionMenu: root.menu
+        objectName: root.objectName + "Ground"; anchors.fill: parent; split: main.width; on: main.active; commandEnabled: main.enabled
@@ -25 +27 @@
-    TapHandler { acceptedButtons: Qt.RightButton; onTapped: arrow.openMenu() }
+    TapHandler { enabled: arrow.enabled; acceptedButtons: Qt.RightButton; onTapped: arrow.openMenu() }
@@ -29 +31 @@
-        menu: root.commandOpensMenu ? root.menu : null; menuBelow: root.compact; menuAnchor: root.compact ? root : null
+        menu: root.commandOpensMenu && arrow.enabled ? root.menu : null; menuBelow: root.compact; menuAnchor: root.compact ? root : null
@@ -34,0 +37,3 @@
+        enabled: ground.menuAvailable
+        hoverEnabled: enabled
+        onEnabledChanged: if (!enabled && root.menuShown && root.menu.opener === arrow) root.menu.close()
@@ -43 +48 @@
-                text: modelData.text; iconName: modelData.icon || ""; enabled: modelData.enabled !== false
+                text: modelData.text; iconName: modelData.icon || ""; enabled: modelData.enabled !== false; shown: modelData.shown !== false
@@ -47 +52 @@
-    Keys.onDownPressed: arrow.openMenu()
+    Keys.onDownPressed: event => { event.accepted = arrow.enabled; if (arrow.enabled) arrow.openMenu() }
```

<!-- Controls/SplitGround.qml -->
### Controls/SplitGround.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/SplitGround.qml
+++ Controls/SplitGround.qml
@@ -16,0 +17,15 @@
+    property var entries: []
+    property var entryEnabled: entry => entry.enabled !== false
+    // The toolbar has descriptors before it builds a popup. Other split buttons
+    // use the actual menu items, including an externally supplied menu.
+    property var actionMenu: null
+    readonly property bool menuAvailable: {
+        if (!actionMenu) return entries.some(entry => entryEnabled(entry))
+        if (!actionMenu.enabled || typeof actionMenu.itemAt !== "function") return false
+        for (let i = 0; i < actionMenu.count; i++) {
+            const item = actionMenu.itemAt(i)
+            if (item && item.enabled && item.shown !== false && !item.heading && !item.rule
+                    && typeof item.triggered === "function") return true
+        }
+        return false
+    }
@@ -29 +44 @@
-        width: root.commandEnabled ? root.width : root.width - root.split
+        width: (root.menuAvailable ? root.width : root.split) - x
@@ -41,0 +57 @@
+        visible: root.menuAvailable
```

<!-- Controls/CardLayout.qml -->
### Controls/CardLayout.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Card.qml
+++ Controls/CardLayout.qml
@@ -3 +3 @@
-Rectangle {
+Item {
@@ -21,6 +21,9 @@
-    property alias contentItem: body
-    // The frame can animate independently from a layout prepared at its destination size.
-    property real layoutWidth: width
-    property real layoutHeight: height
-    readonly property Item faceItem: face
-    Item { id: face; parent: root; z: 2; width: root.layoutWidth; height: root.layoutHeight }
+    readonly property Item bodyItem: body
+    property bool flush: false
+    property string subtitle: ""
+    property var job: null
+    property alias tools: toolsRow.data
+    property alias headRows: extraHead.data
+    property alias footRows: foot.data
+    readonly property Item flushItem: body
+    readonly property real seamY: seam.y
@@ -30,4 +32,0 @@
-    color: bare ? "transparent" : Theme.colors.panel
-    radius: Theme.radius.CARD
-    border.color: Theme.colors.card_line
-    border.width: bare ? 0 : Theme.line.HAIR
@@ -35 +34 @@
-    implicitHeight: bare ? body.childrenRect.height : heading.y + heading.height + body.childrenRect.height + Theme.layout.PAD + 5
+    implicitHeight: bare ? body.childrenRect.height : heading.y + heading.height + body.childrenRect.height + Theme.layout.PAD + ControlMetrics.titleGap
@@ -39,3 +38,12 @@
-    // R632: a band taller than the title (the docked cards' tabs) keeps the row's middle where the title's is, so the
-    // tabs stand as high as the Checks' own segments in their head (ChecksPage, toolsRow)
-    Item { id: heading; parent: face; x: Theme.layout.TITLE_X; y: 9-Math.ceil(Math.max(0, height-root.titleHeight)/2); width: parent.width-2*x; z: 2
+    // R740: with a margin of its own (a docked card) the title stands on the body's left line too
+    readonly property real titleX: ControlMetrics.cardMargin
+    // R755 (Daniel 22/11/2026: «non era rispettato il margine tra le linguette in alto e il bordo alto della scheda»):
+    // in a card with a margin of its own (a docked card) a band in the head's row (the tabs of a group, the Checks'
+    // segments) stands that margin from the card's top, as the body from its sides; the title alone keeps its line
+    readonly property real headTop: bodyMargin >= 0 ? bodyMargin : ControlMetrics.titleLine
+    // the height of a band a page lays in the head's row by itself (the Checks' segments): the row is as tall, its
+    // title on the row's middle
+    property real bandHeight: 0
+    readonly property real _titlePad: Math.max(0, Math.ceil((Math.max(bandHeight, toolsRow.implicitHeight) - titleHeight) / 2))
+    Item { id: heading; parent: root; x: root.titleX; width: parent.width-2*x; z: 2
+        y: root.bodyMargin >= 0 && height > root.titleHeight ? root.headTop : ControlMetrics.titleLine-Math.ceil(Math.max(0, height-root.titleHeight)/2)
@@ -43,2 +51,2 @@
-        height: !root.bare && (root.title || root.closable || extras.children.length > 1) ? Math.max(root.titleHeight, extras.implicitHeight) : 0
-        Flow { id: extras; width: Math.max(0, parent.width-(root.closable ? close.width+Theme.space.S-4 : 0)
+        height: !root.bare && (root.title || root.closable || extras.children.length > 1 || toolsRow.implicitWidth > 0) ? Math.max(root.titleHeight, root.bandHeight, extras.implicitHeight, toolsRow.implicitHeight) : 0
+        Flow { id: extras; width: Math.max(0, parent.width-(toolsRow.implicitWidth > 0 ? toolsRow.implicitWidth + Theme.space.S : 0)-(root.closable ? close.width+Theme.space.S-4 : 0)
@@ -47 +55,6 @@
-                height: root.titleHeight; elide: Text.ElideRight; visible: text !== "" && root.titleShown }
+                topPadding: root._titlePad; bottomPadding: root._titlePad; height: root.titleHeight + 2 * root._titlePad
+                elide: Text.ElideRight; visible: text !== "" && root.titleShown }
+        }
+        Row { id: toolsRow
+            anchors.right: help.visible ? help.left : close.visible ? close.left : parent.right
+            anchors.verticalCenter: parent.verticalCenter; spacing: Theme.space.XS
@@ -66 +79,7 @@
-    Item { id: body; parent: face; x: root._side
+    // While an edge of the workspace is dragged the body keeps the size it had (Shell/DockPanel.qml, held): the card
+    // follows the pointer and clips it, and what it holds is laid out again once, at the release. Unset (-1), the body
+    // follows the card. (Meridiana d338e66f, R37)
+    property real bodyWidth: -1
+    property real bodyHeight: -1
+    Item { id: body; parent: root; x: root.flush ? 0 : root._side
+        readonly property bool flushZone: root.flush
@@ -69,2 +88,36 @@
-        y: (root.bare ? 0 : heading.height ? heading.y+heading.height+(root.bodyMargin >= 0 ? root.bodyMargin - root.border.width : 5) : root._side) + root.bodyTop
-        width: Math.max(0, parent.width-2*x); height: Math.max(0, parent.height-y-root._side) }
+        y: root.flush ? seam.y + seam.height : (root.bare ? 0 : heading.height ? heading.y+heading.height+(root.bodyMargin >= 0 ? root.bodyMargin - Theme.line.HAIR : ControlMetrics.titleGap) : root._side) + root.bodyTop
+        width: root.bodyWidth >= 0 ? root.bodyWidth : Math.max(0, parent.width-2*x)
+        height: root.bodyHeight >= 0 ? root.bodyHeight : Math.max(0, (root.flush ? footLine.y : parent.height-root._side)-y) }
+
+    readonly property bool working: !!job && job.id !== undefined
+    property bool showJob: false
+    onWorkingChanged: if (!working) showJob = false
+    Timer { running: root.working; interval: Theme.motion.SIGN; onTriggered: root.showJob = root.working }
+    Column { id: headerStack; parent: root
+        x: ControlMetrics.cardMargin; width: Math.max(0, parent.width - 2*x)
+        y: heading.height ? heading.y + heading.height + root.bodyTop + Theme.space.XXS : ControlMetrics.headPad + root.bodyTop
+        spacing: Theme.space.S
+        Label { visible: !root.showJob && text !== ""; text: root.subtitle; width: parent.width
+            textStyle: "secondary"; color: Theme.colors.muted; elide: Text.ElideRight }
+        Loader { active: root.showJob; visible: active; width: parent.width
+            sourceComponent: WorkWords { row: root.job; cancelHost: toolsRow } }
+        // never hidden by itself: a row hidden by its parent stays hidden for the column that lays it, so once all
+        // were hidden none came back (Quotario 11/12/2026); empty, it is 0 high and the column above skips it
+        Column { id: extraHead; width: parent.width; spacing: Theme.space.S }
+    }
+    Rectangle { id: seam; parent: root; objectName: "cardSeam"
+        readonly property bool hasHead: heading.height > 0 || headerStack.implicitHeight > 0
+        y: hasHead ? headerStack.y + headerStack.height + ControlMetrics.headPad : 0
+        width: parent.width; height: root.flush && (hasHead || root.showJob) ? (root.showJob ? ControlMetrics.progressThread : Theme.line.HAIR) : 0
+        color: Theme.colors.line
+        Loader { anchors.fill: parent; active: root.showJob
+            sourceComponent: ProgressBar { seam: true
+                indeterminate: !root.job?.determinate; value: root.job?.fraction || 0 } }
+    }
+    Rectangle { id: footLine; parent: root; width: parent.width; color: Theme.colors.line
+        height: foot.shown ? Theme.line.HAIR : 0
+        y: foot.shown ? foot.y - ControlMetrics.headPad - height : parent.height }
+    // as the head's rows: never hidden by itself, `shown` while a button in it is
+    Row { id: foot; parent: root; readonly property bool shown: implicitWidth > 0; spacing: Theme.space.S
+        anchors.right: parent.right; anchors.rightMargin: ControlMetrics.cardMargin
+        anchors.bottom: parent.bottom; anchors.bottomMargin: ControlMetrics.headPad }
```

<!-- Controls/PagedPreview.qml -->
### Controls/PagedPreview.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Report/ReportPage.qml
+++ Controls/PagedPreview.qml
@@ -2,3 +2,3 @@
-import QtQuick.Controls.Basic as C
-import QtQuick.Layouts
-import QtQuick.Dialogs
+import QtQuick.Controls.Basic as QQC
+import QtQuick.Templates as T
+import Casa.Controls as C
@@ -6,2 +5,0 @@
-import Casa.Controls as M
-import "Outline.js" as Outline
@@ -9 +7 @@
-Item {
+Surface {
@@ -11,10 +9,6 @@
-    property var backend
-    // The phase toolbar supplies these commands when embedded in the main shell.
-    property bool showCommands: true
-    property bool showInspector: true
-    property real contentMargin: Theme.space.L - Theme.space.XXS
-    readonly property var words: backend ? backend.labels : ({})
-    // the contents in a card of the page (the page alone, the tests); in the workbench they are a card of their own
-    // (Workbench.qml, «contents», Daniel 21/11/2026)
-    property bool showContents: true
-    readonly property var outlineNodes: backend ? Outline.flat(Outline.nodesOf(Outline.rowsOf(backend.outline))) : []
+    surfaceKind: "view"
+    property var pages: []
+    property var outlineNodes: []
+    property var labels: ({})
+    property real paperWidth: 1123
+    property int total: count
@@ -22 +16,27 @@
-    // the paragraph the preview shows: the last starting at or before its page
+    property alias zoom: preview.zoom
+    property alias minZoom: preview.minZoom
+    property alias maxZoom: preview.maxZoom
+    readonly property alias currentPage: preview.currentPage
+    readonly property alias count: pageModel.count
+    property var pageSource: (page, widthPx) => page ? page.source : ""
+    // any menu, the kit's too (Meridiana 11/12/2026: typed as a Basic menu it refused C.Menu)
+    property T.Menu pageMenu: null
+    signal menuRequested(var page)
+    signal shownPageChanged(int page)
+    readonly property real deviceRatio: Screen.devicePixelRatio
+    onDeviceRatioChanged: redraw.restart()
+    property int renderWidth: 0
+    function focusPages() { preview.forceActiveFocus(Qt.OtherFocusReason) }
+    function zoomTo(value) { preview.zoomTo(value) }
+    function zoomBy(factor) { preview.zoomBy(factor) }
+    Timer { id: redraw; interval: Theme.motion.NORMAL
+        onTriggered: root.renderWidth = Math.max(1, Math.round((preview.pageWidth - 2) * root.Screen.devicePixelRatio)) }
+    Connections { target: preview; function onPageWidthChanged() { redraw.restart() } }
+    function setPage(i, page) {
+        if (i === 0 && count && savedLocation === null) rememberLocation()
+        if (i < pageModel.count) pageModel.set(i, page)
+        else pageModel.append(page)
+    }
+    onPagesChanged: { syncPages(); restoreSoon.ask() }
+    Later { id: restoreSoon; onTriggered: root.restoreLocation() }
+    Component.onCompleted: { syncPages(); redraw.restart() }
@@ -32,3 +52,2 @@
-        if (backend) backend.setReplacingPages(true)
-    }
-    function restoreLocation() {
+    }
+    function restoreLocation(outline) {
@@ -40 +59,2 @@
-            const node = outlineNodes.find(n => n.key === saved.key) || outlineNodes.find(n => n.key === saved.parentKey)
+            const nodes = outline || outlineNodes
+            const node = nodes.find(n => n.key === saved.key) || nodes.find(n => n.key === saved.parentKey)
@@ -43,5 +63 @@
-        // The index follows only the restored location, after the new layout has settled.
-        if (backend) backend.setReplacingPages(false)
-    }
-    // `animate` for the keys of the preview; a chapter chosen in the contents goes there at once, in one frame: the
-    // scroll animated through the pages between drew each page it swept and lit every chapter on its way
+    }
@@ -48,0 +65,2 @@
+        // a page just arrived has no place in the column until the next frame (y 0): place them all first
+        pageColumn.forceLayout()
@@ -56 +73,0 @@
-            // the last pages cannot come to the middle: the page asked is the one shown
@@ -63,4 +80 @@
-    Connections {
-        target: root.backend; ignoreUnknownSignals: true
-        function onPageAsked(page) { root.goToPage(page, false) }
-    }
+    Later { id: updatePageSoon; onTriggered: preview.updatePage() }
@@ -71,0 +86 @@
+    ListModel { id: pageModel }
@@ -73,84 +88,12 @@
-        const pages = backend ? backend.pages : []
-        for (let i = 0; i < pages.length; ++i) {
-            const row = {"source": pages[i].source, "ratio": pages[i].ratio, "page": pages[i].page}
-            if (i >= pageModel.count) pageModel.append(row)
-            else if (pageModel.get(i).source !== row.source) pageModel.set(i, row)
-        }
-        if (pageModel.count > pages.length) pageModel.remove(pages.length, pageModel.count - pages.length)
-    }
-    function setPage(i, page) {
-        const row = {"source": page.source, "ratio": page.ratio, "page": page.page}
-        if (i < pageModel.count) pageModel.set(i, row)
-        else pageModel.append(row)
-    }
-    property string pageTextTarget: ""
-    M.Menu {
-        id: reportPageMenu
-        property string targetKey: ""
-        onAboutToShow: targetKey = root.pageTextTarget
-        M.MenuItem { text: textEditing.labels.page; enabled: !reportText.busy && reportText.canCopy(reportPageMenu.targetKey); onTriggered: reportText.request(reportPageMenu.targetKey, true) }
-        M.MenuItem { text: textEditing.labels.readPage; enabled: !reportText.busy; onTriggered: reportText.request(reportPageMenu.targetKey, false) }
-    }
-    ListModel { id: pageModel }
-    Connections {
-        target: reportText
-        function onReadReady() { if (root.visible) pageTextDialog.open() }
-        function onErrorOccurred(message) { if (root.backend) root.backend.pageTextError(message) }
-    }
-    M.Dialog {
-        id: pageTextDialog
-        title: textEditing.labels.readPage
-        implicitWidth: M.ControlMetrics.dialogWidth.wide
-        acceptText: ""
-        rejectText: textEditing.labels.close
-        M.ReadableText { width: parent.width; text: reportText.text || textEditing.labels.noPageText; wrapMode: TextEdit.Wrap }
-    }
-    // R598: a new preview comes in a page per turn of the window (pageSet), then whole (pagesChanged)
-    Connections {
-        target: root.backend; ignoreUnknownSignals: true
-        function onPagesReplacing() { root.rememberLocation() }
-        function onPagesChanged() {
-            reportText.cancel(); root.syncPages()
-            Qt.callLater(root.restoreLocation)
-        }
-        function onPageTextCancelled() { reportText.cancel() }
-        function onPageSet(i, page) { root.setPage(i, page) }
-    }
-    implicitWidth: M.ControlMetrics.pageSize.report.width
-    implicitHeight: M.ControlMetrics.pageSize.report.height
-    clip: true
-    onVisibleChanged: { if (backend) backend.setActive(visible); if (!visible) reportText.cancel() }
-    Component.onCompleted: { syncPages(); if (backend) backend.setActive(visible) }
-    Component.onDestruction: if (backend) backend.setActive(false)
-
-    Rectangle { anchors.fill: parent; color: Theme.colors.panel }
-
-    M.Dialog {
-        id: staleExport; objectName: "reportStaleDialog"
-        title: root.words.staleTitle || ""
-        acceptText: root.words.computeExport || ""; rejectText: root.words.exportCancel || ""
-        // R607: «export as it is» on the window's row of buttons (at its left), not a button of its own in the body
-        actions: [{text: root.words.exportAnyway || ""}]
-        onActionTriggered: { staleExport.close(); root.backend.exportAsItIs() }
-        M.ReadableText { wrapMode: Text.WordWrap; text: root.words.staleBody || "" }
-        onAccepted: root.backend.recomputeThenExport()
-        onRejected: root.backend.dropExport()
-    }
-    Connections { target: root.backend; ignoreUnknownSignals: true; function onRecomputeAsked() { staleExport.open() } }
-    FileDialog {
-        id: attachmentsDialog
-        title: root.words.add || ""
-        fileMode: FileDialog.OpenFiles
-        nameFilters: ["PDF (*.pdf)"]
-        onAccepted: root.backend.addAttachments(selectedFiles)
-    }
-    FileDialog {
-        id: exportDialog
-        title: root.words.export || ""
-        fileMode: FileDialog.SaveFile
-        defaultSuffix: "pdf"
-        nameFilters: ["PDF (*.pdf)"]
-        onAccepted: root.backend.exportPdf(selectedFile.toString())
-    }
-
-    ColumnLayout {
+        const incoming = root.pages || []
+        for (let i = 0; i < incoming.length; ++i) {
+            if (i >= pageModel.count) pageModel.append(incoming[i])
+            else pageModel.set(i, incoming[i])
+        }
+        if (pageModel.count > incoming.length) pageModel.remove(incoming.length, pageModel.count - incoming.length)
+    }
+    QQC.ScrollView {
+        id: preview
+        objectName: "exportPreview"
+        // The host sets this viewport size. Its page column derives its width from the viewport.
+        implicitWidth: 0
@@ -158,14 +101,39 @@
-        anchors.margins: root.contentMargin
-        spacing: Theme.space.M
-        GridLayout {
-            columns: root.width < 700 ? 1 : 5
-            Layout.fillWidth: true
-            M.CopyLabel { text: root.words.title || ""; textStyle: "title"; Layout.fillWidth: true }
-            M.CopyLabel {
-                objectName: "reportStatus"
-                text: root.backend ? (root.backend.error || (root.backend.ready ? root.backend.status : "")) : ""
-                color: root.backend && root.backend.error ? Theme.colors.danger : Theme.colors.muted
-                textStyle: "secondary"
-                visible: text !== ""
-                Layout.maximumWidth: root.width * 0.6
-                elide: Text.ElideRight
+        clip: true
+        padding: root.frameThickness
+        background: null
+        activeFocusOnTab: true
+        Keys.onPressed: event => {
+            if (event.modifiers & (Qt.AltModifier | Qt.MetaModifier)) return
+            let page = 0
+            if (event.key === Qt.Key_PageDown) page = currentPage + 1
+            else if (event.key === Qt.Key_PageUp) page = currentPage - 1
+            else if (event.key === Qt.Key_Home) page = 1
+            else if (event.key === Qt.Key_End) page = pageModel.count
+            else return
+            root.goToPage(page, true); event.accepted = true
+        }
+        // R509: the pages fill the column up to 822 points, times the zoom
+        property real minZoom: 0.5
+        property real maxZoom: 4
+        property real zoom: 1
+        // the sheet's width at 96 dpi: A4 landscape 1123, upright 794 (Meridiana's report: 822 points)
+        readonly property real fitWidth: Math.max(120, Math.min(root.paperWidth, availableWidth - 2 * Theme.space.XL))
+        readonly property real pageWidth: Math.round(fitWidth * zoom)
+        property int currentPage: 1
+        onCurrentPageChanged: root.shownPageChanged(currentPage)
+        function zoomTo(value) {
+            const flick = contentItem, before = Math.max(1, pageWidth)
+            const centreX = flick.contentX + width / 2, centreY = flick.contentY + height / 2
+            zoom = Math.max(minZoom, Math.min(maxZoom, value))
+            const k = pageWidth / before
+            flick.contentX = Math.max(0, Math.min(contentWidth - width, centreX * k - width / 2))
+            flick.contentY = Math.max(0, Math.min(pageColumn.height - height, centreY * k - height / 2))
+        }
+        function zoomBy(factor) { zoomTo(zoom * factor) }
+        function updatePage() {
+            pageColumn.forceLayout()
+            const middle = contentItem.contentY + height / 2
+            let found = 1
+            for (let i = 0; i < pageRepeater.count; ++i) {
+                const row = pageRepeater.itemAt(i)
+                if (row && row.y <= middle) found = Number(row.page) || i + 1
@@ -173,12 +141,27 @@
-        // R510: the page's number and the zoom in a bar that stays put, never in a tip that rides on the page;
-        // R743 (Daniel 22/11/2026): on the title's row, at its right, so that the pages have the room
-        RowLayout {
-            id: previewBar
-            objectName: "reportPreviewBar"
-            Layout.fillWidth: true
-            visible: pageModel.count > 0
-            spacing: Theme.space.XS
-            M.CopyLabel {
-                objectName: "reportPageNumber"
-                textStyle: "secondary"; color: Theme.colors.muted; elide: Text.ElideRight
-                text: pageModel.count > 0 ? (root.words.pageOf || "").replace("{n}", preview.currentPage).replace("{total}", root.backend && root.backend.pageCount ? root.backend.pageCount : pageModel.count) : ""
+            currentPage = found
+        }
+        Connections {
+            target: preview.contentItem
+            function onContentYChanged() { preview.updatePage() }
+            function onMovementStarted() { scrollMove.stop() }
+        }
+        contentWidth: Math.max(availableWidth, pageWidth + 2 * Theme.space.XL)
+        QQC.ScrollBar.horizontal: C.ScrollBar {
+            orientation: Qt.Horizontal; parent: preview
+            x: root.frameThickness; y: preview.height - height - root.frameThickness
+            width: preview.width - 2*x
+            policy: preview.pageWidth + 2 * Theme.space.XL > preview.availableWidth ? QQC.ScrollBar.AsNeeded : QQC.ScrollBar.AlwaysOff
+        }
+        QQC.ScrollBar.vertical: C.ScrollBar { framed: true; shadowFrame: null; parent: preview; x: preview.width - width - root.frameThickness; y: root.frameThickness; height: preview.height - 2*y }
+        Column {
+            id: pageColumn
+            width: preview.contentWidth - Theme.space.XL
+            onHeightChanged: preview.updatePage()
+            topPadding: Theme.space.L
+            bottomPadding: Theme.space.XL
+            spacing: Theme.space.XL
+            // Ctrl and the wheel zoom the pages; the wheel alone scrolls them
+            WheelHandler {
+                acceptedModifiers: Qt.ControlModifier
+                target: null
+                onWheel: (event) => preview.zoomBy(event.angleDelta.y > 0 ? 1.25 : 1 / 1.25)
@@ -186,126 +169,16 @@
-            M.TextField {
-                id: pageEntry; objectName: "reportGoToPage"
-                Layout.preferredWidth: Math.ceil(Theme.measureText(String(pageModel.count), "body").width) + 2 * Theme.space.L
-                Accessible.name: root.words.goToPage || ""
-                text: String(preview.currentPage)
-                validator: IntValidator { bottom: 1; top: Math.max(1, pageModel.count) }
-                onAccepted: {
-                    if (acceptableInput) root.goToPage(Number(text), false)
-                    preview.forceActiveFocus(Qt.OtherFocusReason)
-                }
-                onActiveFocusChanged: if (!activeFocus) text = String(preview.currentPage)
-                Connections {
-                    target: preview
-                    function onCurrentPageChanged() { if (!pageEntry.activeFocus) pageEntry.text = String(preview.currentPage) }
-                }
-            }
-            M.ToolButton { objectName: "reportZoomOut"; mode: "icons"; iconName: "zoom_out"; Accessible.name: text; text: root.words.zoomOut || ""; enabled: preview.zoom > preview.minZoom + 0.001; onClicked: preview.zoomBy(1 / 1.25) }
-            M.CopyLabel {
-                objectName: "reportZoom"
-                Layout.preferredWidth: Math.ceil(Theme.measureText("300 %", "secondary").width) + Theme.space.S
-                horizontalAlignment: Text.AlignHCenter; textStyle: "secondary"; font.features: {"tnum": 1}
-                text: Math.round(preview.zoom * 100) + " %"
-                TapHandler { onTapped: preview.zoomTo(1) }
-            }
-            M.ToolButton { objectName: "reportZoomIn"; mode: "icons"; iconName: "zoom_in"; Accessible.name: text; text: root.words.zoomIn || ""; enabled: preview.zoom < preview.maxZoom - 0.001; onClicked: preview.zoomBy(1.25) }
-        }
-            M.Button { visible: root.showCommands; text: root.words.preview || ""; enabled: root.backend && root.backend.ready && !root.backend.busy; onClicked: root.backend.requestPreview() }
-            M.Button { visible: root.showCommands; text: root.words.export || ""; enabled: root.backend && root.backend.ready && !root.backend.busy; onClicked: exportDialog.open() }
-        }
-        // R437: the numbers and the report exported last, against the project as it is now.
-        M.CopyLabel {
-            objectName: "reportYearState"; Layout.fillWidth: true; textStyle: "secondary"; elide: Text.ElideRight
-            readonly property var exported: root.backend ? root.backend.exportState : undefined
-            text: exported ? [exported.numbers, exported.exported].filter(t => t).join("  ·  ") : ""
-            visible: text !== ""
-            color: exported && (exported.stale || exported.behind) ? Theme.colors.danger : Theme.colors.muted
-        }
-        // R598: the report's job in the one row of the jobs (its phase, bar, time left and Cancel), as in the status bar
-        M.WorkRow {
-            objectName: "reportWork"; Layout.fillWidth: true
-            row: typeof work !== "undefined" && work !== null ? work.slots.report : ({})
-        }
-        GridLayout {
-            Layout.fillWidth: true
-            Layout.fillHeight: true
-            columns: root.showInspector && root.width >= 850 ? 3 : 2
-            columnSpacing: Theme.space.L
-            rowSpacing: Theme.space.M
-            M.Card {
-                objectName: "reportOutlinePanel"
-                title: root.words.contents || ""
-                closable: true; closeTip: root.words.closeContents || ""
-                bodyMargin: M.ControlMetrics.cardMargin
-                visible: root.showContents && root.backend && root.backend.outlineOpen
-                Layout.preferredWidth: Math.min(280, root.width * 0.28)
-                Layout.fillHeight: true
-                Layout.rowSpan: root.showInspector && root.width < 850 ? 2 : 1
-                onClosed: root.backend.setOutlineOpen(false)
-                ReportContents { anchors.fill: parent; backend: root.backend }
-            }
-            ColumnLayout {
-                Layout.fillWidth: true
-                Layout.fillHeight: true
-                Layout.minimumWidth: 240
-                Layout.preferredHeight: root.width >= 850 ? 600 : 320
-                spacing: Theme.space.XS
-                M.Button {
-                    objectName: "reportOutlineToggle"
-                    text: root.words.contents || ""
-                    visible: root.showContents && root.backend && !root.backend.outlineOpen
-                    onClicked: root.backend.setOutlineOpen(true)
-                }
-            // Keep the empty state a sibling of the viewport, outside the scrollable paper. The frame is a Surface of
-            // the kit: it clips the shadow at the ends of the pages (EdgeFades) in its rounded corners.
-            M.Surface {
-                objectName: "reportPreviewFrame"
-                Layout.fillWidth: true
-                Layout.fillHeight: true
-                surfaceKind: "control"
-                borderColor: Theme.colors.card_line
-            C.ScrollView {
-                id: preview
-                objectName: "reportPreview"
-                anchors.fill: parent
-                clip: true
-                // R743 (Daniel 22/11/2026): the pages scroll in a frame of their own inside the card, as a table of the
-                // kit, with the shadow at its ends (M.ScrollBar framed)
-                padding: 1
-                background: null
-                activeFocusOnTab: true
-                Keys.onPressed: event => {
-                    if (event.modifiers & (Qt.AltModifier | Qt.MetaModifier)) return
-                    let page = 0
-                    if (event.key === Qt.Key_PageDown) page = currentPage + 1
-                    else if (event.key === Qt.Key_PageUp) page = currentPage - 1
-                    else if (event.key === Qt.Key_Home) page = 1
-                    else if (event.key === Qt.Key_End) page = pageModel.count
-                    else return
-                    root.goToPage(page, true); event.accepted = true
-                }
-                // R509: the pages fill the column up to 822 points, times the zoom; each is drawn from the PDF in the
-                // device pixels of the width it has once the zoom has settled, the old drawing scaled meanwhile.
-                readonly property real minZoom: 0.5
-                readonly property real maxZoom: 4
-                property real zoom: 1
-                readonly property real fitWidth: Math.max(120, Math.min(822, availableWidth - 2 * Theme.space.XL))
-                readonly property real pageWidth: Math.round(fitWidth * zoom)
-                property real drawnWidth: 0          // 0 until the first layout has settled
-                Component.onCompleted: { redraw.restart(); if (root.backend) root.backend.setShownPage(currentPage) }
-                property int currentPage: 1
-                onCurrentPageChanged: if (root.backend) root.backend.setShownPage(currentPage)
-                function zoomTo(value) {
-                    const flick = contentItem, before = Math.max(1, pageWidth)
-                    const centreX = flick.contentX + width / 2, centreY = flick.contentY + height / 2
-                    zoom = Math.max(minZoom, Math.min(maxZoom, value))
-                    const k = pageWidth / before
-                    flick.contentX = Math.max(0, Math.min(contentWidth - width, centreX * k - width / 2))
-                    flick.contentY = Math.max(0, Math.min(pages.height - height, centreY * k - height / 2))
-                }
-                function zoomBy(factor) { zoomTo(zoom * factor) }
-                function updatePage() {
-                    const middle = contentItem.contentY + height / 2
-                    let found = 1
-                    for (let i = 0; i < pageRepeater.count; ++i) {
-                        const row = pageRepeater.itemAt(i)
-                        if (row && row.y <= middle) found = Number(row.page) || i + 1
+            Repeater {
+                id: pageRepeater
+                model: pageModel
+                onCountChanged: updatePageSoon.ask()
+                delegate: Item {
+                    id: pageRow
+                    required property int index
+                    required property string source
+                    required property real ratio
+                    required property var page
+                    objectName: "exportPreviewPage"
+                    activeFocusOnTab: !!root.pageMenu
+                    QQC.ContextMenu.menu: root.pageMenu
+                    QQC.ContextMenu.onRequested: position => root.menuRequested(pageRow.page)
+                    Keys.onMenuPressed: event => {
+                        if (root.pageMenu) { root.menuRequested(pageRow.page); root.pageMenu.popup(pageRow); event.accepted = true }
@@ -313,88 +186,22 @@
-                    currentPage = found
-                }
-                onPageWidthChanged: redraw.restart()
-                Timer { id: redraw; interval: 150; onTriggered: preview.drawnWidth = preview.pageWidth }
-                Connections {
-                    target: preview.contentItem
-                    function onContentYChanged() { preview.updatePage() }
-                    function onMovementStarted() { scrollMove.stop() }
-                }
-                Connections { target: previewScroll.scrolling; function onScrolled() { scrollMove.stop() } }     // R741
-                contentWidth: Math.max(availableWidth, pageWidth + 2 * Theme.space.XL)
-                C.ScrollBar.horizontal.policy: pageWidth + 2 * Theme.space.XL > availableWidth ? C.ScrollBar.AsNeeded : C.ScrollBar.AlwaysOff
-                C.ScrollBar.vertical: M.ScrollBar { id: previewScroll; framed: true; parent: preview
-                    x: preview.width - width - 1; y: 1; height: preview.height - 2 }
-                Column {
-                    id: pages
-                    width: preview.contentWidth - Theme.space.XL
-                    onHeightChanged: preview.updatePage()          // laid out again: the pages moved under the middle
-                    topPadding: Theme.space.L
-                    bottomPadding: Theme.space.XL
-                    spacing: Theme.space.XL
-                    // Ctrl and the wheel zoom the pages, as in the plan; the wheel alone scrolls them.
-                    WheelHandler {
-                        acceptedModifiers: Qt.ControlModifier
-                        target: null
-                        onWheel: (event) => preview.zoomBy(event.angleDelta.y > 0 ? 1.25 : 1 / 1.25)
-                    }
-                    Repeater {
-                        id: pageRepeater
-                        model: pageModel
-                        onCountChanged: Qt.callLater(preview.updatePage)
-                        delegate: Item {
-                            id: pageRow
-                            required property string source
-                            required property real ratio
-                            required property string page
-                            objectName: "reportPreviewPage"
-                            activeFocusOnTab: true
-                            TapHandler { onTapped: pageRow.forceActiveFocus(Qt.MouseFocusReason) }
-                            Keys.onPressed: event => {
-                                if (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier))) {
-                                    root.pageTextTarget = pageRow.source; reportPageMenu.popup(pageRow, 0, pageRow.height); event.accepted = true
-                                }
-                            }
-                            C.ContextMenu.menu: reportPageMenu
-                            C.ContextMenu.onRequested: position => root.pageTextTarget = pageRow.source
-                            width: preview.pageWidth
-                            height: Math.round(width * ratio) + 2
-                            anchors.horizontalCenter: parent.horizontalCenter
-                            // Only the pages near the view are drawn: 38 pages at 2.000 px would be about a gigabyte.
-                            readonly property bool near: y + height > preview.contentItem.contentY - preview.height
-                                                         && y < preview.contentItem.contentY + 2 * preview.height
-                            // what this page wants drawn: its key and its width in device pixels, once the zoom and
-                            // the layout have settled (drawnWidth); `shown` the drawing it has, kept until the next
-                            // one is there, so a zoom never shows a blank page
-                            readonly property string want: near && preview.drawnWidth > 2 && source !== ""
-                                ? source + "/" + Math.round((preview.drawnWidth - 2) * Screen.devicePixelRatio) : ""
-                            property string asked: ""
-                            property string shown: ""
-                            function ask() {
-                                if (want === "") { asked = ""; shown = ""; return }
-                                if (want !== asked && root.backend) { asked = want; root.backend.drawPage(want) }
-                            }
-                            onWantChanged: Qt.callLater(ask)
-                            Connections {
-                                target: root.backend
-                                ignoreUnknownSignals: true
-                                function onPageDrawn(done) { if (done === pageRow.asked && done === pageRow.want) pageRow.shown = done }
-                            }
-                            Rectangle {
-                                anchors.fill: parent
-                                color: "white"
-                                border.color: Theme.colors.line
-                                Image {
-                                    objectName: "reportPreviewImage"
-                                    readonly property string want: pageRow.want
-                                    anchors.fill: parent
-                                    anchors.margins: 1
-                                    // drawn by a job on the pool, handed over here at once: never Python on the
-                                    // image reader's thread (report_pages.py)
-                                    source: pageRow.shown !== "" ? "image://reportpage/" + pageRow.shown : ""
-                                    asynchronous: false
-                                    fillMode: Image.PreserveAspectFit
-                                    smooth: true
-                                    mipmap: true
-                                    cache: false
-                                }
-                            }
+                    width: preview.pageWidth
+                    height: Math.round(width * ratio) + 2
+                    anchors.horizontalCenter: parent.horizontalCenter
+                    // only the pages near the view are drawn
+                    readonly property bool near: y + height > preview.contentItem.contentY - preview.height
+                                                 && y < preview.contentItem.contentY + 2 * preview.height
+                    Rectangle {
+                        anchors.fill: parent
+                        color: "white"
+                        border.color: Theme.colors.line
+                        Image {
+                            objectName: "exportPreviewImage"
+                            anchors.fill: parent
+                            anchors.margins: 1
+                            source: pageRow.near && root.renderWidth > 0 ? root.pageSource({source: pageRow.source, page: pageRow.page, ratio: pageRow.ratio}, root.renderWidth) : ""
+                            retainWhileLoading: true
+                            asynchronous: false
+                            fillMode: Image.PreserveAspectFit
+                            smooth: true
+                            mipmap: true
+                            cache: false
+                            Accessible.name: (root.labels.pageOf || "").replace("{n}", pageRow.page).replace("{total}", root.total)
@@ -405,22 +211,0 @@
-                M.EmptyState {
-                    objectName: "reportEmpty"
-                    anchors.centerIn: preview
-                    width: preview.availableWidth
-                    visible: !root.backend || !root.backend.ready
-                    iconName: "file-text"
-                    title: root.words.emptyTitle || ""
-                    description: root.backend && root.backend.problem ? root.backend.problem : root.words.empty || ""
-                    actionText: root.words.compute || ""
-                    busyText: root.words.computing || ""
-                    job: typeof work !== "undefined" && work !== null ? work.slots.year || ({}) : ({})
-                    onTriggered: root.backend.command("compute")
-                }
-            }
-            }
-            ReportInspector {
-                visible: root.showInspector
-                backend: root.backend
-                Layout.preferredWidth: 340
-                Layout.fillHeight: true
-                Layout.fillWidth: root.width < 850
-            }
```

<!-- Controls/PreviewTools.qml -->
### Controls/PreviewTools.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Report/ReportPage.qml
+++ Controls/PreviewTools.qml
@@ -2 +1,0 @@
-import QtQuick.Controls.Basic as C
@@ -4 +3 @@
-import QtQuick.Dialogs
+import Casa.Controls as C
@@ -6,21 +5,11 @@
-import Casa.Controls as M
-import "Outline.js" as Outline
-
-Item {
-    id: root
-    property var backend
-    // The phase toolbar supplies these commands when embedded in the main shell.
-    property bool showCommands: true
-    property bool showInspector: true
-    property real contentMargin: Theme.space.L - Theme.space.XXS
-    readonly property var words: backend ? backend.labels : ({})
-    // the contents in a card of the page (the page alone, the tests); in the workbench they are a card of their own
-    // (Workbench.qml, «contents», Daniel 21/11/2026)
-    property bool showContents: true
-    readonly property var outlineNodes: backend ? Outline.flat(Outline.nodesOf(Outline.rowsOf(backend.outline))) : []
-    property var savedLocation: null
-    // the paragraph the preview shows: the last starting at or before its page
-    function nodeAt(page) {
-        let found = null
-        for (const node of outlineNodes) if (node.page <= page) found = node
-        return found
+RowLayout {
+    required property Item preview
+    property var labels: ({})
+    id: previewBar
+    objectName: "exportPreviewBar"
+    visible: preview.count > 0
+    spacing: Theme.space.XS
+    C.CopyLabel {
+        objectName: "exportPageNumber"
+        textStyle: "secondary"; color: Theme.colors.muted; elide: Text.ElideRight
+        text: preview.count > 0 ? (previewBar.labels.pageOf || "").replace("{n}", preview.currentPage).replace("{total}", preview.total || preview.count) : ""
@@ -28,14 +17,9 @@
-    function rememberLocation() {
-        scrollMove.stop()
-        const node = nodeAt(preview.currentPage)
-        savedLocation = {key: node ? node.key : "", parentKey: node ? node.parentKey : "", page: preview.currentPage}
-        if (backend) backend.setReplacingPages(true)
-    }
-    function restoreLocation() {
-        const saved = savedLocation
-        savedLocation = null
-        if (pageModel.count === 0) {
-            scrollMove.stop(); preview.contentItem.contentY = 0; preview.currentPage = 1
-        } else if (saved) {
-            const node = outlineNodes.find(n => n.key === saved.key) || outlineNodes.find(n => n.key === saved.parentKey)
-            goToPage(node ? node.page : saved.page, false)
+    C.TextField {
+        id: pageEntry; objectName: "exportGoToPage"
+        Layout.preferredWidth: Math.ceil(Theme.measureText(String(preview.count), "body").width) + 2 * Theme.space.L
+        Accessible.name: previewBar.labels.goToPage || ""
+        text: String(preview.currentPage)
+        validator: IntValidator { bottom: 1; top: Math.max(1, preview.count) }
+        onAccepted: {
+            if (acceptableInput) preview.goToPage(Number(text), false)
+            preview.focusPages()
@@ -43,18 +27,4 @@
-        // The index follows only the restored location, after the new layout has settled.
-        if (backend) backend.setReplacingPages(false)
-    }
-    // `animate` for the keys of the preview; a chapter chosen in the contents goes there at once, in one frame: the
-    // scroll animated through the pages between drew each page it swept and lit every chapter on its way
-    function goToPage(number, animate) {
-        const index = Math.max(0, Math.min(pageRepeater.count - 1, Math.round(number) - 1))
-        const row = pageRepeater.itemAt(index)
-        if (!row) return
-        scrollMove.stop()
-        const top = Math.max(0, Math.min(row.y, preview.contentHeight - preview.availableHeight))
-        if (animate === false || Theme.reducedMotion) {
-            preview.contentItem.contentY = top
-            // the last pages cannot come to the middle: the page asked is the one shown
-            if (top < row.y) preview.currentPage = Number(row.page) || index + 1
-        } else {
-            scrollMove.to = top
-            scrollMove.start()
+        onActiveFocusChanged: if (!activeFocus) text = String(preview.currentPage)
+        Connections {
+            target: preview
+            function onCurrentPageChanged() { if (!pageEntry.activeFocus) pageEntry.text = String(preview.currentPage) }
@@ -63,3 +33,7 @@
-    Connections {
-        target: root.backend; ignoreUnknownSignals: true
-        function onPageAsked(page) { root.goToPage(page, false) }
+    C.ToolButton { objectName: "exportZoomOut"; mode: "icons"; iconName: "zoom_out"; Accessible.name: text; text: previewBar.labels.zoomOut || ""; enabled: preview.zoom > preview.minZoom + 0.001; onClicked: preview.zoomBy(1 / 1.25) }
+    C.CopyLabel {
+        objectName: "exportZoom"
+        Layout.preferredWidth: Math.ceil(Theme.measureText("300 %", "secondary").width) + Theme.space.S
+        horizontalAlignment: Text.AlignHCenter; textStyle: "secondary"; font.features: {"tnum": 1}
+        text: Math.round(preview.zoom * 100) + " %"
+        TapHandler { onTapped: preview.zoomTo(1) }
@@ -67,362 +41 @@
-    NumberAnimation {
-        id: scrollMove; target: preview.contentItem; property: "contentY"
-        duration: Theme.reducedMotion ? 0 : Theme.motion.NORMAL
-        easing.type: Theme.motion.EASE
-    }
-    function syncPages() {
-        const pages = backend ? backend.pages : []
-        for (let i = 0; i < pages.length; ++i) {
-            const row = {"source": pages[i].source, "ratio": pages[i].ratio, "page": pages[i].page}
-            if (i >= pageModel.count) pageModel.append(row)
-            else if (pageModel.get(i).source !== row.source) pageModel.set(i, row)
-        }
-        if (pageModel.count > pages.length) pageModel.remove(pages.length, pageModel.count - pages.length)
-    }
-    function setPage(i, page) {
-        const row = {"source": page.source, "ratio": page.ratio, "page": page.page}
-        if (i < pageModel.count) pageModel.set(i, row)
-        else pageModel.append(row)
-    }
-    property string pageTextTarget: ""
-    M.Menu {
-        id: reportPageMenu
-        property string targetKey: ""
-        onAboutToShow: targetKey = root.pageTextTarget
-        M.MenuItem { text: textEditing.labels.page; enabled: !reportText.busy && reportText.canCopy(reportPageMenu.targetKey); onTriggered: reportText.request(reportPageMenu.targetKey, true) }
-        M.MenuItem { text: textEditing.labels.readPage; enabled: !reportText.busy; onTriggered: reportText.request(reportPageMenu.targetKey, false) }
-    }
-    ListModel { id: pageModel }
-    Connections {
-        target: reportText
-        function onReadReady() { if (root.visible) pageTextDialog.open() }
-        function onErrorOccurred(message) { if (root.backend) root.backend.pageTextError(message) }
-    }
-    M.Dialog {
-        id: pageTextDialog
-        title: textEditing.labels.readPage
-        implicitWidth: M.ControlMetrics.dialogWidth.wide
-        acceptText: ""
-        rejectText: textEditing.labels.close
-        M.ReadableText { width: parent.width; text: reportText.text || textEditing.labels.noPageText; wrapMode: TextEdit.Wrap }
-    }
-    // R598: a new preview comes in a page per turn of the window (pageSet), then whole (pagesChanged)
-    Connections {
-        target: root.backend; ignoreUnknownSignals: true
-        function onPagesReplacing() { root.rememberLocation() }
-        function onPagesChanged() {
-            reportText.cancel(); root.syncPages()
-            Qt.callLater(root.restoreLocation)
-        }
-        function onPageTextCancelled() { reportText.cancel() }
-        function onPageSet(i, page) { root.setPage(i, page) }
-    }
-    implicitWidth: M.ControlMetrics.pageSize.report.width
-    implicitHeight: M.ControlMetrics.pageSize.report.height
-    clip: true
-    onVisibleChanged: { if (backend) backend.setActive(visible); if (!visible) reportText.cancel() }
-    Component.onCompleted: { syncPages(); if (backend) backend.setActive(visible) }
-    Component.onDestruction: if (backend) backend.setActive(false)
-
-    Rectangle { anchors.fill: parent; color: Theme.colors.panel }
-
-    M.Dialog {
-        id: staleExport; objectName: "reportStaleDialog"
-        title: root.words.staleTitle || ""
-        acceptText: root.words.computeExport || ""; rejectText: root.words.exportCancel || ""
-        // R607: «export as it is» on the window's row of buttons (at its left), not a button of its own in the body
-        actions: [{text: root.words.exportAnyway || ""}]
-        onActionTriggered: { staleExport.close(); root.backend.exportAsItIs() }
-        M.ReadableText { wrapMode: Text.WordWrap; text: root.words.staleBody || "" }
-        onAccepted: root.backend.recomputeThenExport()
-        onRejected: root.backend.dropExport()
-    }
-    Connections { target: root.backend; ignoreUnknownSignals: true; function onRecomputeAsked() { staleExport.open() } }
-    FileDialog {
-        id: attachmentsDialog
-        title: root.words.add || ""
-        fileMode: FileDialog.OpenFiles
-        nameFilters: ["PDF (*.pdf)"]
-        onAccepted: root.backend.addAttachments(selectedFiles)
-    }
-    FileDialog {
-        id: exportDialog
-        title: root.words.export || ""
-        fileMode: FileDialog.SaveFile
-        defaultSuffix: "pdf"
-        nameFilters: ["PDF (*.pdf)"]
-        onAccepted: root.backend.exportPdf(selectedFile.toString())
-    }
-
-    ColumnLayout {
-        anchors.fill: parent
-        anchors.margins: root.contentMargin
-        spacing: Theme.space.M
-        GridLayout {
-            columns: root.width < 700 ? 1 : 5
-            Layout.fillWidth: true
-            M.CopyLabel { text: root.words.title || ""; textStyle: "title"; Layout.fillWidth: true }
-            M.CopyLabel {
-                objectName: "reportStatus"
-                text: root.backend ? (root.backend.error || (root.backend.ready ? root.backend.status : "")) : ""
-                color: root.backend && root.backend.error ? Theme.colors.danger : Theme.colors.muted
-                textStyle: "secondary"
-                visible: text !== ""
-                Layout.maximumWidth: root.width * 0.6
-                elide: Text.ElideRight
-            }
-        // R510: the page's number and the zoom in a bar that stays put, never in a tip that rides on the page;
-        // R743 (Daniel 22/11/2026): on the title's row, at its right, so that the pages have the room
-        RowLayout {
-            id: previewBar
-            objectName: "reportPreviewBar"
-            Layout.fillWidth: true
-            visible: pageModel.count > 0
-            spacing: Theme.space.XS
-            M.CopyLabel {
-                objectName: "reportPageNumber"
-                textStyle: "secondary"; color: Theme.colors.muted; elide: Text.ElideRight
-                text: pageModel.count > 0 ? (root.words.pageOf || "").replace("{n}", preview.currentPage).replace("{total}", root.backend && root.backend.pageCount ? root.backend.pageCount : pageModel.count) : ""
-            }
-            M.TextField {
-                id: pageEntry; objectName: "reportGoToPage"
-                Layout.preferredWidth: Math.ceil(Theme.measureText(String(pageModel.count), "body").width) + 2 * Theme.space.L
-                Accessible.name: root.words.goToPage || ""
-                text: String(preview.currentPage)
-                validator: IntValidator { bottom: 1; top: Math.max(1, pageModel.count) }
-                onAccepted: {
-                    if (acceptableInput) root.goToPage(Number(text), false)
-                    preview.forceActiveFocus(Qt.OtherFocusReason)
-                }
-                onActiveFocusChanged: if (!activeFocus) text = String(preview.currentPage)
-                Connections {
-                    target: preview
-                    function onCurrentPageChanged() { if (!pageEntry.activeFocus) pageEntry.text = String(preview.currentPage) }
-                }
-            }
-            M.ToolButton { objectName: "reportZoomOut"; mode: "icons"; iconName: "zoom_out"; Accessible.name: text; text: root.words.zoomOut || ""; enabled: preview.zoom > preview.minZoom + 0.001; onClicked: preview.zoomBy(1 / 1.25) }
-            M.CopyLabel {
-                objectName: "reportZoom"
-                Layout.preferredWidth: Math.ceil(Theme.measureText("300 %", "secondary").width) + Theme.space.S
-                horizontalAlignment: Text.AlignHCenter; textStyle: "secondary"; font.features: {"tnum": 1}
-                text: Math.round(preview.zoom * 100) + " %"
-                TapHandler { onTapped: preview.zoomTo(1) }
-            }
-            M.ToolButton { objectName: "reportZoomIn"; mode: "icons"; iconName: "zoom_in"; Accessible.name: text; text: root.words.zoomIn || ""; enabled: preview.zoom < preview.maxZoom - 0.001; onClicked: preview.zoomBy(1.25) }
-        }
-            M.Button { visible: root.showCommands; text: root.words.preview || ""; enabled: root.backend && root.backend.ready && !root.backend.busy; onClicked: root.backend.requestPreview() }
-            M.Button { visible: root.showCommands; text: root.words.export || ""; enabled: root.backend && root.backend.ready && !root.backend.busy; onClicked: exportDialog.open() }
-        }
-        // R437: the numbers and the report exported last, against the project as it is now.
-        M.CopyLabel {
-            objectName: "reportYearState"; Layout.fillWidth: true; textStyle: "secondary"; elide: Text.ElideRight
-            readonly property var exported: root.backend ? root.backend.exportState : undefined
-            text: exported ? [exported.numbers, exported.exported].filter(t => t).join("  ·  ") : ""
-            visible: text !== ""
-            color: exported && (exported.stale || exported.behind) ? Theme.colors.danger : Theme.colors.muted
-        }
-        // R598: the report's job in the one row of the jobs (its phase, bar, time left and Cancel), as in the status bar
-        M.WorkRow {
-            objectName: "reportWork"; Layout.fillWidth: true
-            row: typeof work !== "undefined" && work !== null ? work.slots.report : ({})
-        }
-        GridLayout {
-            Layout.fillWidth: true
-            Layout.fillHeight: true
-            columns: root.showInspector && root.width >= 850 ? 3 : 2
-            columnSpacing: Theme.space.L
-            rowSpacing: Theme.space.M
-            M.Card {
-                objectName: "reportOutlinePanel"
-                title: root.words.contents || ""
-                closable: true; closeTip: root.words.closeContents || ""
-                bodyMargin: M.ControlMetrics.cardMargin
-                visible: root.showContents && root.backend && root.backend.outlineOpen
-                Layout.preferredWidth: Math.min(280, root.width * 0.28)
-                Layout.fillHeight: true
-                Layout.rowSpan: root.showInspector && root.width < 850 ? 2 : 1
-                onClosed: root.backend.setOutlineOpen(false)
-                ReportContents { anchors.fill: parent; backend: root.backend }
-            }
-            ColumnLayout {
-                Layout.fillWidth: true
-                Layout.fillHeight: true
-                Layout.minimumWidth: 240
-                Layout.preferredHeight: root.width >= 850 ? 600 : 320
-                spacing: Theme.space.XS
-                M.Button {
-                    objectName: "reportOutlineToggle"
-                    text: root.words.contents || ""
-                    visible: root.showContents && root.backend && !root.backend.outlineOpen
-                    onClicked: root.backend.setOutlineOpen(true)
-                }
-            // Keep the empty state a sibling of the viewport, outside the scrollable paper. The frame is a Surface of
-            // the kit: it clips the shadow at the ends of the pages (EdgeFades) in its rounded corners.
-            M.Surface {
-                objectName: "reportPreviewFrame"
-                Layout.fillWidth: true
-                Layout.fillHeight: true
-                surfaceKind: "control"
-                borderColor: Theme.colors.card_line
-            C.ScrollView {
-                id: preview
-                objectName: "reportPreview"
-                anchors.fill: parent
-                clip: true
-                // R743 (Daniel 22/11/2026): the pages scroll in a frame of their own inside the card, as a table of the
-                // kit, with the shadow at its ends (M.ScrollBar framed)
-                padding: 1
-                background: null
-                activeFocusOnTab: true
-                Keys.onPressed: event => {
-                    if (event.modifiers & (Qt.AltModifier | Qt.MetaModifier)) return
-                    let page = 0
-                    if (event.key === Qt.Key_PageDown) page = currentPage + 1
-                    else if (event.key === Qt.Key_PageUp) page = currentPage - 1
-                    else if (event.key === Qt.Key_Home) page = 1
-                    else if (event.key === Qt.Key_End) page = pageModel.count
-                    else return
-                    root.goToPage(page, true); event.accepted = true
-                }
-                // R509: the pages fill the column up to 822 points, times the zoom; each is drawn from the PDF in the
-                // device pixels of the width it has once the zoom has settled, the old drawing scaled meanwhile.
-                readonly property real minZoom: 0.5
-                readonly property real maxZoom: 4
-                property real zoom: 1
-                readonly property real fitWidth: Math.max(120, Math.min(822, availableWidth - 2 * Theme.space.XL))
-                readonly property real pageWidth: Math.round(fitWidth * zoom)
-                property real drawnWidth: 0          // 0 until the first layout has settled
-                Component.onCompleted: { redraw.restart(); if (root.backend) root.backend.setShownPage(currentPage) }
-                property int currentPage: 1
-                onCurrentPageChanged: if (root.backend) root.backend.setShownPage(currentPage)
-                function zoomTo(value) {
-                    const flick = contentItem, before = Math.max(1, pageWidth)
-                    const centreX = flick.contentX + width / 2, centreY = flick.contentY + height / 2
-                    zoom = Math.max(minZoom, Math.min(maxZoom, value))
-                    const k = pageWidth / before
-                    flick.contentX = Math.max(0, Math.min(contentWidth - width, centreX * k - width / 2))
-                    flick.contentY = Math.max(0, Math.min(pages.height - height, centreY * k - height / 2))
-                }
-                function zoomBy(factor) { zoomTo(zoom * factor) }
-                function updatePage() {
-                    const middle = contentItem.contentY + height / 2
-                    let found = 1
-                    for (let i = 0; i < pageRepeater.count; ++i) {
-                        const row = pageRepeater.itemAt(i)
-                        if (row && row.y <= middle) found = Number(row.page) || i + 1
-                    }
-                    currentPage = found
-                }
-                onPageWidthChanged: redraw.restart()
-                Timer { id: redraw; interval: 150; onTriggered: preview.drawnWidth = preview.pageWidth }
-                Connections {
-                    target: preview.contentItem
-                    function onContentYChanged() { preview.updatePage() }
-                    function onMovementStarted() { scrollMove.stop() }
-                }
-                Connections { target: previewScroll.scrolling; function onScrolled() { scrollMove.stop() } }     // R741
-                contentWidth: Math.max(availableWidth, pageWidth + 2 * Theme.space.XL)
-                C.ScrollBar.horizontal.policy: pageWidth + 2 * Theme.space.XL > availableWidth ? C.ScrollBar.AsNeeded : C.ScrollBar.AlwaysOff
-                C.ScrollBar.vertical: M.ScrollBar { id: previewScroll; framed: true; parent: preview
-                    x: preview.width - width - 1; y: 1; height: preview.height - 2 }
-                Column {
-                    id: pages
-                    width: preview.contentWidth - Theme.space.XL
-                    onHeightChanged: preview.updatePage()          // laid out again: the pages moved under the middle
-                    topPadding: Theme.space.L
-                    bottomPadding: Theme.space.XL
-                    spacing: Theme.space.XL
-                    // Ctrl and the wheel zoom the pages, as in the plan; the wheel alone scrolls them.
-                    WheelHandler {
-                        acceptedModifiers: Qt.ControlModifier
-                        target: null
-                        onWheel: (event) => preview.zoomBy(event.angleDelta.y > 0 ? 1.25 : 1 / 1.25)
-                    }
-                    Repeater {
-                        id: pageRepeater
-                        model: pageModel
-                        onCountChanged: Qt.callLater(preview.updatePage)
-                        delegate: Item {
-                            id: pageRow
-                            required property string source
-                            required property real ratio
-                            required property string page
-                            objectName: "reportPreviewPage"
-                            activeFocusOnTab: true
-                            TapHandler { onTapped: pageRow.forceActiveFocus(Qt.MouseFocusReason) }
-                            Keys.onPressed: event => {
-                                if (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier))) {
-                                    root.pageTextTarget = pageRow.source; reportPageMenu.popup(pageRow, 0, pageRow.height); event.accepted = true
-                                }
-                            }
-                            C.ContextMenu.menu: reportPageMenu
-                            C.ContextMenu.onRequested: position => root.pageTextTarget = pageRow.source
-                            width: preview.pageWidth
-                            height: Math.round(width * ratio) + 2
-                            anchors.horizontalCenter: parent.horizontalCenter
-                            // Only the pages near the view are drawn: 38 pages at 2.000 px would be about a gigabyte.
-                            readonly property bool near: y + height > preview.contentItem.contentY - preview.height
-                                                         && y < preview.contentItem.contentY + 2 * preview.height
-                            // what this page wants drawn: its key and its width in device pixels, once the zoom and
-                            // the layout have settled (drawnWidth); `shown` the drawing it has, kept until the next
-                            // one is there, so a zoom never shows a blank page
-                            readonly property string want: near && preview.drawnWidth > 2 && source !== ""
-                                ? source + "/" + Math.round((preview.drawnWidth - 2) * Screen.devicePixelRatio) : ""
-                            property string asked: ""
-                            property string shown: ""
-                            function ask() {
-                                if (want === "") { asked = ""; shown = ""; return }
-                                if (want !== asked && root.backend) { asked = want; root.backend.drawPage(want) }
-                            }
-                            onWantChanged: Qt.callLater(ask)
-                            Connections {
-                                target: root.backend
-                                ignoreUnknownSignals: true
-                                function onPageDrawn(done) { if (done === pageRow.asked && done === pageRow.want) pageRow.shown = done }
-                            }
-                            Rectangle {
-                                anchors.fill: parent
-                                color: "white"
-                                border.color: Theme.colors.line
-                                Image {
-                                    objectName: "reportPreviewImage"
-                                    readonly property string want: pageRow.want
-                                    anchors.fill: parent
-                                    anchors.margins: 1
-                                    // drawn by a job on the pool, handed over here at once: never Python on the
-                                    // image reader's thread (report_pages.py)
-                                    source: pageRow.shown !== "" ? "image://reportpage/" + pageRow.shown : ""
-                                    asynchronous: false
-                                    fillMode: Image.PreserveAspectFit
-                                    smooth: true
-                                    mipmap: true
-                                    cache: false
-                                }
-                            }
-                        }
-                    }
-                }
-            }
-                M.EmptyState {
-                    objectName: "reportEmpty"
-                    anchors.centerIn: preview
-                    width: preview.availableWidth
-                    visible: !root.backend || !root.backend.ready
-                    iconName: "file-text"
-                    title: root.words.emptyTitle || ""
-                    description: root.backend && root.backend.problem ? root.backend.problem : root.words.empty || ""
-                    actionText: root.words.compute || ""
-                    busyText: root.words.computing || ""
-                    job: typeof work !== "undefined" && work !== null ? work.slots.year || ({}) : ({})
-                    onTriggered: root.backend.command("compute")
-                }
-            }
-            }
-            ReportInspector {
-                visible: root.showInspector
-                backend: root.backend
-                Layout.preferredWidth: 340
-                Layout.fillHeight: true
-                Layout.fillWidth: root.width < 850
-            }
-        }
-    }
+    C.ToolButton { objectName: "exportZoomIn"; mode: "icons"; iconName: "zoom_in"; Accessible.name: text; text: previewBar.labels.zoomIn || ""; enabled: preview.zoom < preview.maxZoom - 0.001; onClicked: preview.zoomBy(1.25) }
```

<!-- Controls/ProgressBar.qml -->
### Controls/ProgressBar.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/ProgressBar.qml
+++ Controls/ProgressBar.qml
@@ -9,0 +10 @@
+    property bool seam: false
@@ -12 +13 @@
-    background: Rectangle { objectName: "progressGroove"; radius: height / 2; color: Theme.colors.line_soft }
+    background: Rectangle { objectName: "progressGroove"; radius: root.seam ? 0 : height / 2; color: Theme.colors.line_soft }
@@ -27 +28 @@
-            height: track.height; radius: height / 2
+            height: track.height; radius: root.seam ? 0 : height / 2
```

<!-- Controls/WorkWords.qml -->
### Controls/WorkWords.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/WorkRow.qml
+++ Controls/WorkWords.qml
@@ -5,15 +5 @@
-// R598 (study 48, chapter 4): the one row of a heavy job, the same in the status bar (Shell/WorkBar.qml), in its list
-// and in a page or a dialog that shows its own job (`M.WorkRow { row: work.slots.ifc_read }`). The row comes worded
-// from gui/backend/work.py: what the job is (title), the phase in hand (phase, "" when none), the bar (running
-// without an end when the job has no total), the percentage, the time left once it is known, Cancel. Without a row
-// (the job not there) it is hidden.
-//
-// R607 (Daniel 14/11/2026, «durante il caricamento gli elementi sono sballati»; among the sketches «il filo grigio (A)
-// ma con le parole sopra e la barra sotto (tipo in C)»): the words above, the thread (M.ProgressBar) under them, as wide
-// as the row. At the left what the job is doing: the title, then the phase, which takes the room left and is cut with
-// the dots (whole in its tooltip); at the right, small, the percentage and the time left, each as wide as its widest
-// words («100 %», work.texts.leftWidest) so that nothing moves while they change; the texts on one baseline. `inline`
-// is the status bar's form, one line high (sketch C, first column): title, phase in a column of its own
-// (ControlMetrics.workPhase), the thread taking the room left, percentage and time, Cancel. Inside a window whose own
-// «Cancel» stops the job (M.Dialog's body, stopsJobs) the row draws no Cancel: one command stops a job.
-ColumnLayout {
+RowLayout {
@@ -26,0 +13,9 @@
+    // in line, a job that ended well (`done` in the row the bar holds): the thread becomes a tick where it started,
+    // what is said only of a job in progress (percentage, time left, Cancel) goes with it, and nothing moves
+    readonly property bool done: !!job.done
+    property real sign: 0       // 0 the thread, 1 the tick
+    // A job that finishes just as its bar appears fills the thread first.
+    readonly property bool tick: done && !job.deferTick
+    onTickChanged: { becoming.stop(); sign = 0; if (tick) becoming.start() }
+    NumberAnimation { id: becoming; target: line; property: "sign"; to: 1
+        duration: Theme.reducedMotion ? 0 : Theme.motion.NORMAL; easing.type: Theme.motion.EASE }
@@ -29 +24 @@
-    property string cancelText: jobs ? work.texts.cancel : ""
+    property string cancelText: _casa_tokens.translate("Cancel")
@@ -33,0 +29 @@
+    property Item cancelHost: null
@@ -42,4 +37,0 @@
-    // the job that has shown a phase: in the status bar its column stays for the rest of the job
-    property var phasedJob: undefined
-    onJobChanged: if (job.phase) phasedJob = job.id
-    readonly property bool phased: !!job.phase || (job.id !== undefined && phasedJob === job.id)
@@ -51,0 +44,7 @@
+    // the words of a phase with every number as long as its longest and of its widest digit («pagina 1 di 26» measured
+    // as «pagina 00 di 00»): a count that runs keeps the phase as wide, so the bar does not move
+    function counted(text) {
+        const runs = text.match(/[0-9]+/g) || []
+        const longest = runs.reduce((most, run) => Math.max(most, run.length), 0)
+        return text.replace(/[0-9]+/g, "0".repeat(longest))
+    }
@@ -57,42 +56,53 @@
-    spacing: ControlMetrics.progressGap
-    RowLayout {
-        objectName: "workWords"
-        Layout.fillWidth: true
-        spacing: Theme.space.S
-        CopyLabel { objectName: line.named ? "statusProgressText" : "workText"; text: line.job.title || ""
-            textStyle: "secondary"; Layout.alignment: Qt.AlignBaseline }
-        CopyLabel { id: phase; objectName: line.named ? "statusProgressPhase" : "workPhase"; text: line.job.phase || ""
-            visible: line.inline ? line.phased : true; textStyle: "caption"; elide: Text.ElideRight
-            Layout.fillWidth: true; Layout.minimumWidth: 0
-            Layout.preferredWidth: line.inline ? ControlMetrics.workPhase : implicitWidth
-            Layout.maximumWidth: line.inline ? ControlMetrics.workPhase : Number.POSITIVE_INFINITY
-            Layout.alignment: Qt.AlignBaseline
-            HoverHandler { id: phaseHover }
-            ToolTip { visible: phaseHover.hovered && phase.truncated; text: phase.text } }
-        ProgressBar { objectName: line.inline ? line.barName : ""; visible: line.inline
-            Layout.fillWidth: true; Layout.minimumWidth: Theme.size.PROGRESS; Layout.preferredWidth: Theme.size.PROGRESS
-            Layout.alignment: Qt.AlignVCenter
-            indeterminate: !line.job.determinate; value: line.job.fraction || 0 }
-        CopyLabel { id: percent; objectName: line.named ? "statusProgressPercent" : "workPercent"; visible: !!line.job.determinate
-            text: line.job.percent || ""; textStyle: "caption"; horizontalAlignment: Text.AlignRight
-            readonly property real column: line.column(implicitWidth, widest.advanceWidth)
-            Layout.preferredWidth: column; Layout.minimumWidth: column; Layout.maximumWidth: column
-            Layout.alignment: Qt.AlignBaseline
-            TextMetrics { id: widest; font: percent.font; text: line.widestPercent } }
-        CopyLabel { id: leftText; objectName: line.named ? "statusProgressLeft" : "workLeft"
-            // kept for a job with a total (the only one that gets a time left): the estimate that comes moves nothing;
-            // at the left of its column, next to the percentage
-            visible: text !== "" || !!line.job.determinate
-            text: line.job.left ? "· " + line.job.left : ""; textStyle: "caption"; horizontalAlignment: Text.AlignLeft
-            readonly property real column: line.column(implicitWidth, line.leftWidest ? leftMetrics.advanceWidth : 0)
-            Layout.preferredWidth: column; Layout.minimumWidth: column; Layout.maximumWidth: column
-            Layout.alignment: Qt.AlignBaseline
-            TextMetrics { id: leftMetrics; font: leftText.font; text: "· " + line.leftWidest } }
-        Button { objectName: line.named ? "statusProgressCancel" : "workCancel"; flat: true
-            text: line.cancelText
-            visible: line.ownCancel && !!line.job.cancellable && text !== ""; padding: Theme.space.S; Layout.alignment: Qt.AlignVCenter
-            onClicked: if (line.jobs) work.cancel(line.job.id) }
-    }
-    // the thread under the words, as wide as the row
-    ProgressBar { objectName: line.inline ? "" : line.barName; visible: !line.inline; Layout.fillWidth: true
-        indeterminate: !line.job.determinate; value: line.job.fraction || 0 }
+    spacing: Theme.space.S
+    // the line of its words, for a bar that sets them on the line of its own (Shell/StatusBar.qml)
+    baselineOffset: title.y + title.baselineOffset
+    CopyLabel { id: title; objectName: line.named ? "statusProgressText" : "workText"; text: line.job.title || ""
+        textStyle: "secondary"; Layout.alignment: Qt.AlignBaseline
+        Layout.minimumWidth: line.cancelHost || line.named ? 0 : implicitWidth
+        Layout.fillWidth: line.named
+        Layout.maximumWidth: line.cancelHost ? Math.max(0, line.width / 2) : line.named ? Math.ceil(implicitWidth) + Theme.line.HAIR : implicitWidth
+        elide: Text.ElideRight
+        HoverHandler { id: titleHover }
+        ToolTip { visible: titleHover.hovered && parent.truncated; text: line.job.title || "" } }
+    CopyLabel { id: phase; objectName: line.named ? "statusProgressPhase" : "workPhase"; text: line.job.phase || ""
+        visible: line.inline ? text !== "" : true; textStyle: "caption"; elide: Text.ElideRight
+        // inline: its words (digits at their widest), up to the column's most; the bar takes what is left
+        readonly property real words: Math.min(line.column(implicitWidth, phaseWidest.advanceWidth),
+                                               ControlMetrics.workPhase)
+        Layout.fillWidth: true; Layout.minimumWidth: 0
+        Layout.preferredWidth: line.inline ? words : implicitWidth
+        Layout.maximumWidth: line.inline ? words : Number.POSITIVE_INFINITY
+        Layout.alignment: Qt.AlignBaseline
+        TextMetrics { id: phaseWidest; font: phase.font; text: line.counted(phase.text) }
+        HoverHandler { id: phaseHover }
+        ToolTip { visible: phaseHover.hovered && phase.truncated; text: phase.text } }
+    ProgressBar { id: thread; objectName: line.inline ? line.barName : ""; visible: line.inline
+        Layout.fillWidth: true; Layout.minimumWidth: line.named ? Theme.size.CONTROL : Theme.size.PROGRESS; Layout.preferredWidth: Theme.size.PROGRESS
+        Layout.alignment: Qt.AlignVCenter
+        indeterminate: !line.job.determinate && !line.done; value: line.job.fraction || 0
+        Binding { target: thread.background; property: "opacity"; value: 1 - line.sign }
+        Binding { target: thread.contentItem; property: "opacity"; value: 1 - line.sign }
+        CheckMark { objectName: line.named ? "statusProgressDone" : "workDone"; color: Theme.colors.text2
+            anchors.verticalCenter: parent.verticalCenter; opacity: line.sign; visible: opacity > 0 } }
+    CopyLabel { id: percent; objectName: line.named ? "statusProgressPercent" : "workPercent"; visible: !!line.job.determinate
+        text: line.job.percent || ""; textStyle: "caption"; horizontalAlignment: Text.AlignRight; opacity: 1 - line.sign
+        readonly property real column: line.column(implicitWidth, widest.advanceWidth)
+        Layout.preferredWidth: column; Layout.minimumWidth: column; Layout.maximumWidth: column
+        Layout.alignment: Qt.AlignBaseline
+        TextMetrics { id: widest; font: percent.font; text: line.widestPercent } }
+    CopyLabel { id: leftText; objectName: line.named ? "statusProgressLeft" : "workLeft"
+        // kept for a job with a total (the only one that gets a time left): the estimate that comes moves nothing;
+        // at the left of its column, next to the percentage
+        visible: (!line.named || line.width >= Theme.size.READING) && (text !== "" || !!line.job.determinate)
+        text: line.job.left ? "· " + line.job.left : ""; textStyle: "caption"; horizontalAlignment: Text.AlignLeft
+        opacity: 1 - line.sign
+        readonly property real column: line.column(implicitWidth, line.leftWidest ? leftMetrics.advanceWidth : 0)
+        Layout.preferredWidth: column; Layout.minimumWidth: column; Layout.maximumWidth: column
+        Layout.alignment: Qt.AlignBaseline
+        TextMetrics { id: leftMetrics; font: leftText.font; text: "· " + line.leftWidest } }
+    Button { id: cancel; parent: line.cancelHost || line; objectName: line.named ? "statusProgressCancel" : "workCancel"; flat: true
+        text: line.cancelText; opacity: 1 - line.sign; enabled: !line.done
+        // on the words' baseline (plan of 10/12/2026, point 8); in the status bar in the bar's own words
+        textStyle: line.inline ? "status" : "strong"
+        visible: line.ownCancel && !!line.job.cancellable && text !== ""; padding: Theme.space.S; Layout.alignment: Qt.AlignBaseline
+        onClicked: if (line.jobs) work.cancel(line.job.id) }
```

<!-- Controls/Help.qml -->
### Controls/Help.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Help.qml
+++ Controls/Help.qml
@@ -33 +33 @@
-        if (!entry.text) return
+        if (!entry.text && !(entry.groups && entry.groups.length)) return
@@ -38,0 +39 @@
+        if (typeof mark.exampleSelected === "function") made.exampleSelected.connect(mark.exampleSelected)
```

<!-- Controls/HelpMark.qml -->
### Controls/HelpMark.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/HelpMark.qml
+++ Controls/HelpMark.qml
@@ -16,0 +17 @@
+    signal exampleSelected(string example)
```

<!-- Controls/BarRule.qml -->
### Controls/BarRule.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/MenuSeparator.qml
+++ Controls/BarRule.qml
@@ -2 +2 @@
-import QtQuick.Templates as T
+import QtQuick.Layouts
@@ -4,7 +4,12 @@
-T.MenuSeparator {
-    implicitHeight: 2*Theme.space.XS + Theme.line.HAIR
-    padding: Theme.space.XS
-    // R662: as far in as the entries' content (MenuItem's rule), on both sides
-    leftPadding: ControlMetrics.menuItemPadH
-    rightPadding: ControlMetrics.menuItemPadH
-    contentItem: Rectangle { objectName: "menuRule"; implicitHeight: Theme.line.HAIR; color: Theme.colors.line }
+
+// Plan of 10/12/2026, point 9, variant A (Daniel, «tutto come consigliato»): the rule between two sections of a bar.
+// A hair in the line's colour (as MenuSeparator's), as tall as the bar's icons, `air` on each side. The bar shows it
+// only between two sections that are shown (Shell/StatusBar.qml): never a rule with nothing on one side.
+Item {
+    id: root
+    // the room on each side of the line; a layout with its own spacing gives the room less that spacing
+    property real air: Theme.space.L
+    implicitWidth: 2 * air + Theme.line.HAIR
+    implicitHeight: Theme.icon.CONTROL
+    Layout.alignment: Qt.AlignVCenter
+    Rectangle { objectName: "barRule"; x: root.air; width: Theme.line.HAIR; height: root.height; color: Theme.colors.line }
```

<!-- Controls/FormRow.qml -->
### Controls/FormRow.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Plant/PlantFormRow.qml
+++ Controls/FormRow.qml
@@ -1,0 +2 @@
+import QtQuick.Window
@@ -3 +3,0 @@
-import Casa.Controls as M
@@ -5,3 +5,7 @@
-// A row of ui/properties.make_form (QFormLayout, WrapLongRows): label and field on one line while they fit, the field
-// under its label when the panel is narrow. `labelWidth` holds a column for rows that go together; `wrapLabel` is the
-// label that goes on two lines before the field is pushed down (the words wrap, the field stays).
+// A form's row: a label and its field (plan of 10/12/2026, point 1; until then three rows written by hand, Meridiana's
+// PlantFormRow, PropertyEditor and SettingField, their labels 6 and 1 px off the field's words). Label and field on
+// one line while they fit, the field under its label when the place is narrow (ui/properties.make_form, QFormLayout
+// with WrapLongRows). The label's first line sits on the line of the field's words: the field's own baseline when
+// it gives one (TextField, ComboBox, a Button), else the line a field of the row's height puts its words on
+// (ControlMetrics.textBaseline, the rule of TextField and ComboBox). A label of more lines grows down, the field
+// stays on its first line.
@@ -10,0 +15,5 @@
+    // the label's column is kept even without words (a check indented under the fields above)
+    property bool labelShown: label !== ""
+    // a column for the rows that go together; 0: as wide as the label's words (`wrapLabel`: up to 120 px at 13 px,
+    // then the words wrap and the field stays)
+    property real labelWidth: 0
@@ -12 +21,2 @@
-    property real labelWidth: 0
+    // the width the label's words wrap at inside its column (PropertyForm's hints); 0: the column's
+    property real wrapWidth: 0
@@ -13,0 +24,4 @@
+    property real gap: Theme.space.S
+    // between the label and the field put under it
+    property real stackGap: Theme.space.XS
+    property string textStyle: "body"
@@ -14,0 +29,2 @@
+    // the label's words are read and copied as any text (ReadableText); a stop of the Tab key only where asked
+    property bool labelTabStop: false
@@ -16,6 +32,16 @@
-    readonly property real gap: Theme.space.S
-    readonly property real wanted: labelWidth > 0 ? labelWidth : wrapLabel ? Math.min(words.implicitWidth, 120 * Theme.type.BODY / 13) : words.implicitWidth
-    readonly property bool stacked: wanted + gap + fieldMinimum > width
-    readonly property real fieldHeight: slot.children.length ? slot.children[0].implicitHeight : Theme.size.CONTROL
-    implicitHeight: stacked ? words.implicitHeight + Theme.space.XS + fieldHeight : Math.max(words.height, fieldHeight)
-    M.ReadableText {
+    readonly property Item fieldItem: slot.children.length ? slot.children[0] : null
+    readonly property real wanted: !labelShown ? 0 : labelWidth > 0 ? labelWidth
+        : wrapLabel ? Math.min(words.implicitWidth, 120 * Theme.type.BODY / 13) : words.implicitWidth
+    // stacked when the label, the gap and the field's least do not fit; a host may give its own rule
+    property bool stacked: labelShown && wanted + gap + fieldMinimum > width
+    readonly property real fieldHeight: fieldItem ? fieldItem.implicitHeight : Theme.size.CONTROL
+    // where the field's words stand, from the field's top
+    readonly property real fieldBaseline: fieldItem && fieldItem.baselineOffset > 0 ? fieldItem.baselineOffset
+        : ControlMetrics.textBaseline(fieldHeight, labelMetrics, Screen.devicePixelRatio)
+    readonly property real labelTop: fieldBaseline - words.baselineOffset
+    // a label whose words stand higher than the field's top moves the field down, never out of the row
+    readonly property real lift: stacked ? 0 : Math.max(0, -labelTop)
+    implicitHeight: stacked ? words.implicitHeight + stackGap + fieldHeight
+        : Math.max(labelShown ? labelTop + lift + words.implicitHeight : 0, lift + fieldHeight)
+    FontMetrics { id: labelMetrics; font: words.font }
+    ReadableText {
@@ -23,3 +49,8 @@
-        width: root.stacked ? root.width : root.wanted
-        height: root.stacked ? implicitHeight : Math.max(implicitHeight, root.fieldHeight)
-        text: root.label; wrapMode: Text.Wrap
+        objectName: "formLabel"
+        visible: root.labelShown
+        x: 0
+        y: root.stacked ? 0 : root.labelTop + root.lift
+        readonly property real room: root.stacked ? root.width : root.wanted
+        width: root.wrapWidth > 0 ? Math.min(room, root.wrapWidth) : room
+        text: root.label; textStyle: root.textStyle; wrapMode: Text.Wrap
+        activeFocusOnTab: root.labelTabStop
@@ -29,2 +60,2 @@
-        x: root.stacked ? 0 : root.wanted + root.gap
-        y: root.stacked ? words.height + Theme.space.XS : 0
+        x: root.stacked || !root.labelShown ? 0 : root.wanted + root.gap
+        y: root.stacked ? words.height + root.stackGap : root.lift
@@ -34 +65 @@
-        M.ToolTip { visible: fieldHover.hovered && root.tip !== ""; text: root.tip }
+        ToolTip { visible: fieldHover.hovered && root.tip !== ""; text: root.tip }
```

<!-- Settings/SettingField.qml -->
### Settings/SettingField.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Settings/SettingField.qml
+++ Settings/SettingField.qml
@@ -21 +21,2 @@
-    GridLayout {
+    // the kit's one row of a label and its field (M.FormRow); an indented check keeps the labels' column, empty
+    M.FormRow {
@@ -23,10 +24,5 @@
-        columns: root.width < 520 || (root.field.kind === "bool" && !root.indentedCheck) ? 1 : 2
-        columnSpacing: Theme.space.S
-        rowSpacing: Theme.space.XS
-        M.ReadableText {
-            Layout.preferredWidth: parent.columns === 1 ? root.width : root.labelWidth
-            Layout.fillWidth: parent.columns === 1
-            text: root.indentedCheck ? "" : root.field.label
-            visible: root.field.kind !== "bool" || root.indentedCheck
-            wrapMode: Text.WordWrap
-        }
+        label: root.indentedCheck ? "" : root.field.label
+        labelShown: root.field.kind !== "bool" || root.indentedCheck
+        labelWidth: root.labelWidth
+        stacked: labelShown && root.width < 520
+        labelTabStop: true
@@ -34 +30 @@
-            Layout.fillWidth: true
+            width: parent.width
```

<!-- Shell/StatusBar.qml -->
### Shell/StatusBar.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Shell/Workbench.qml
+++ Shell/StatusBar.qml
@@ -2 +1,0 @@
-import QtQuick.Controls as T
@@ -4,2 +3 @@
-import QtQuick.Shapes
-import QtQml.Models
+import QtQuick.Window
@@ -8 +5,0 @@
-import "../../.." as Prototype
@@ -10,9 +7,54 @@
-T.ApplicationWindow {
-    id: root
-    objectName: "quickWindow"
-    width: 1600; height: 960; minimumWidth: 800; minimumHeight: 560
-    visible: false; title: L.title; color: Theme.colors.window
-    // with unsaved changes the closing waits for the answer to «Save the changes?» (backend/closing_part.py)
-    onClosing: (close) => {
-        if (typeof closingBackend !== "undefined" && closingBackend && !closingBackend.mayClose()) { close.accepted = false; return }
-        shell.closeRequested()
+// The bar at the foot of the window (plan of 10/12/2026, point 9: until then a row written inside Workbench.qml, in
+// the kit as in Meridiana). Four sections, in this order: the hint or the notice of a save, the job in progress
+// (WorkBar), what the selection measures (`measure`) and the buttons (the panels' and the host's `buttons`). A rule
+// (M.BarRule, variant A) stands only between two sections that are shown: none is left alone when a job ends.
+// Workbench.qml puts it as the window's footer and gives it the window's parts; its objectNames are the ones the tests
+// and the guides look for.
+Item {
+    id: bar
+    objectName: "statusBar"
+    property var shell: null
+    property var workspace: null
+    // the menu of the panels, opened by a right click on a panel's button
+    property var panelMenu: null
+    // «Undo» of the last arrangement of the cards, shown while it can be undone
+    property bool undoShown: false
+    signal undoArrange()
+    // the sentence at the left and the kind of the notice of a save: the scaffold's, unless the host words its own
+    property string hint: shell ? shell.notice || shell.summary : ""
+    property string noticeKind: shell ? shell.noticeKind : ""
+    // what the selection measures (Meridiana's measure_label): its section is shown while it has words
+    property string measure: ""
+    // the host's buttons: beside «Save as» for a notice (Meridiana's «Retry»), after the panels' (help, assistant).
+    property alias noticeButtons: noticeRow.data
+    property alias buttons: extraButtons.data
+    // the room after the last button, to the window's side
+    property real endMargin: Theme.space.L
+    readonly property bool hintShown: statusHint.text !== "" || statusNoticeIcon.visible
+        || statusSaveAs.visible || statusNoticeClose.visible || arrangeUndo.visible || noticeRow.visibleChildren.length > 0
+    readonly property bool jobShown: statusProgress.visible
+    readonly property bool measuresShown: measureLabel.visible
+    readonly property bool buttonsShown: statusPanelLeft.visible || statusPanelBottom.visible || statusPanelRight.visible
+        || extraButtons.visibleChildren.length > 0
+    // R645 (Daniel 15/11/2026: «il testo e i simboli fuori scheda vorrei che avessero margine sopra quanto ne hanno
+    // sotto»): a control's height and Theme.layout.FOOT above and under it, and no gap over it (the cards end at its
+    // top): its signs 8 from the cards and 8 from the window's foot (until R645 19 and 10, until 23/11/2026 10 and 10)
+    height: Theme.size.CONTROL + 2 * Theme.layout.FOOT
+    readonly property real spacing: Theme.space.XXS
+    // the line of the bar's words (plan of 10/12/2026, point 8): the hint, the job's words, the measure and the text
+    // buttons stand on it, the signs in the middle. Fixed by the bar's height and its words' font with the rule of a
+    // field's words (ControlMetrics.textBaseline), not by the layout's baseline: that moved with what was in the bar
+    // (the hint went 2.5 px up when a job came, its button being the tallest)
+    readonly property real wordsLine: M.ControlMetrics.textBaseline(height, wordMetrics, Screen.devicePixelRatio)
+    FontMetrics { id: wordMetrics; font: statusHint.font }
+    // Anchor each section to the window, never to the width of a transient sibling.
+    readonly property real step: Theme.size.CONTROL + spacing
+    readonly property real panelStart: width - endMargin - step * (3 + extraButtons.children.length)
+    readonly property real measureWidth: Math.min(Theme.size.PLACEHOLDER, Math.floor(width / 7))
+    readonly property real jobEnd: measureRule.x - spacing
+    readonly property real jobStart: Math.max(Theme.size.PLACEHOLDER + Theme.size.CONTROL, Math.floor(width / 5), jobEnd - Theme.size.READING - Theme.size.PROGRESS)
+    readonly property real hintEnd: jobShown ? jobRule.x : measuresShown ? measureRule.x : buttonRule.x
+    component Fade: NumberAnimation { duration: Theme.motion.FAST; easing.type: Theme.motion.EASE }
+    component Divider: M.BarRule {
+        air: Theme.space.L - bar.spacing
+        anchors.verticalCenter: parent.verticalCenter
@@ -20,10 +62,31 @@
-    font.family: Theme.fontFamily; font.pixelSize: Theme.type.BODY
-    property string phase: "model"
-    property string leavingPhase: ""
-    property string displayedPhase: "model"
-    function phaseChanging() {
-        phaseExit.stop()
-        const ids = shell.phases.map(p => p.id)
-        leavingPhase = !Theme.reducedMotion && !fileShown && ids.includes(phase) && ids.includes(displayedPhase) && phase !== displayedPhase ? displayedPhase : ""
-        displayedPhase = phase
-        if (leavingPhase) phaseExit.start()
+    M.Icon { id: statusNoticeIcon; objectName: "statusNoticeIcon"; x: Theme.layout.EDGE
+        anchors.verticalCenter: parent.verticalCenter
+        visible: bar.noticeKind === "done" || bar.noticeKind.startsWith("error")
+        name: bar.noticeKind.startsWith("error") ? "symbol:fail" : "symbol:ok"; dimDisabled: false
+        width: Theme.icon.CONTROL - 2; height: width; opacity: visible ? statusHint.opacity : 0
+        Behavior on opacity { Fade {} } }
+    M.CopyLabel { id: statusHint; objectName: "statusHint"
+        x: statusNoticeIcon.x + statusNoticeIcon.width + Theme.space.XS
+        y: bar.wordsLine - baselineOffset; text: bar.hint
+        width: Math.max(0, (actions.width ? actions.x : bar.hintEnd) - x - bar.spacing)
+        textStyle: "secondary"; elide: Text.ElideRight
+        color: bar.noticeKind.startsWith("error") ? Theme.colors.danger : Theme.colors[spec.tone]
+        opacity: bar.noticeKind === "done" && bar.shell.noticeFading ? 0 : 1
+        Behavior on opacity { NumberAnimation { duration: Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
+        HoverHandler { id: statusHintHover }
+        M.ToolTip { visible: statusHintHover.hovered && statusHint.truncated; text: statusHint.text } }
+    RowLayout {
+        id: actions
+        x: jobRule.x - width; height: bar.height; spacing: bar.spacing
+        M.Button { id: statusSaveAs; objectName: "statusSaveAs"; flat: true; textStyle: "status"; text: bar.shell ? bar.shell.words.saveAs : ""
+            visible: bar.noticeKind === "error"; padding: Theme.space.S
+            Layout.alignment: Qt.AlignTop; Layout.topMargin: bar.wordsLine - baselineOffset
+            onClicked: { bar.shell.dismissNotice(); bar.shell.trigger("save_as") } }
+        RowLayout { id: noticeRow; objectName: "statusNoticeButtons"; visible: children.length > 0; spacing: bar.spacing
+            Layout.alignment: Qt.AlignVCenter }
+        M.Button { id: statusNoticeClose; objectName: "statusNoticeClose"; flat: true; iconName: "x"; tip: bar.shell ? bar.shell.words.close : ""
+            visible: bar.noticeKind.startsWith("error"); padding: Theme.space.S; Layout.alignment: Qt.AlignVCenter
+            onClicked: bar.shell.dismissNotice() }
+        M.Button { id: arrangeUndo; objectName: "arrangeUndo"; flat: true; textStyle: "status"; text: bar.shell ? bar.shell.words.undo : ""
+            visible: bar.undoShown; padding: Theme.space.S; onClicked: bar.undoArrange()
+            Layout.alignment: Qt.AlignTop; Layout.topMargin: bar.wordsLine - baselineOffset }
@@ -31,4 +94,25 @@
-    SequentialAnimation {
-        id: phaseExit
-        PauseAnimation { duration: Theme.motion.FAST }
-        ScriptAction { script: root.leavingPhase = "" }
+    Divider { id: jobRule; objectName: "statusRuleJob"; x: bar.jobStart - width - bar.spacing
+        visible: bar.hintShown && bar.jobShown; opacity: statusProgress.opacity }
+    WorkBar { id: statusProgress; fileBusy: bar.noticeKind === "busy"
+        x: bar.jobStart; y: bar.wordsLine - baselineOffset; width: Math.max(0, bar.jobEnd - x) }
+    Divider { id: measureRule; objectName: "statusRuleMeasures"; x: measureLabel.x - width - bar.spacing
+        visible: bar.measuresShown && (bar.hintShown || bar.jobShown); opacity: measureLabel.opacity }
+    M.CopyLabel { id: measureLabel; objectName: "statusMeasure"; visible: bar.measure !== "" || opacity > 0
+        x: buttonRule.x - width - bar.spacing; y: bar.wordsLine - baselineOffset
+        width: bar.measureWidth
+        // Keep the last reading until its fade ends.
+        Binding on text { when: bar.measure !== ""; value: bar.measure; restoreMode: Binding.RestoreNone }
+        textStyle: "secondary"; elide: Text.ElideRight
+        opacity: bar.measure !== "" ? 1 : 0; Behavior on opacity { Fade {} }
+        HoverHandler { id: measureHover }
+        M.ToolTip { visible: measureHover.hovered && measureLabel.truncated; text: measureLabel.text } }
+    Divider { id: buttonRule; objectName: "statusRuleButtons"; x: bar.panelStart - width - bar.spacing
+        visible: bar.buttonsShown && (bar.hintShown || bar.jobShown || bar.measuresShown) }
+    component PanelButton: StatusButton {
+        required property int position
+        required property bool available
+        x: bar.panelStart + position * bar.step; anchors.verticalCenter: parent.verticalCenter
+        width: Theme.size.CONTROL; enabled: available
+        visible: available || opacity > 0
+        opacity: available ? 1 : 0; Behavior on opacity { Fade {} }
+        TapHandler { acceptedButtons: Qt.RightButton; onTapped: bar.panelMenu.open() }
@@ -36,1165 +120,14 @@
-    Connections { target: Theme; function onReducedMotionChanged() { if (Theme.reducedMotion) { phaseExit.stop(); root.leavingPhase = "" } } }
-    property var visitedPhases: ["model"]
-    // The pages of the other phases are made a little at a time once the window is up, so that the first time a phase
-    // is entered does not stop everything for a second or two; entered before, the Loader finishes at once.
-    property bool pagesWarm: false
-    Timer { id: warmWait; interval: 1200; running: root.visible && !root.pagesWarm && !!root.partSources.plan; onTriggered: root.warmPages() }
-    // Not while the models under them are still changing: a list reset during the incubation is lost work and a warning.
-    Connections { target: backend; enabled: !root.pagesWarm; function onSceneChanged() { if(warmWait.running) warmWait.restart() } }
-    function warmPages() {
-        pagesWarm=true
-        // Not the report: its lists change under the incubator (Qt: «destroyed during incubation»), it is made on entry.
-        for(const p of shell.phases) if(p.id!=="report" && !visitedPhases.includes(p.id)) { visitedPhases=visitedPhases.concat([p.id]); inspectorPhases.append({phaseId:p.id}) }
-    }
-    ListModel { id: inspectorPhases; ListElement { phaseId: "model" } }
-    signal phaseSelected(string phase)
-    // Plant opens on the plan alone, as in the Widgets; its 3D and split are chosen there (R402) and kept for the phase.
-    property var viewOfPhase: ({plant:"plan"})
-    property string viewPhase: "model"
-    function followView() {
-        if(!["model","plant"].includes(phase) || phase===viewPhase) return
-        viewOfPhase[viewPhase]=viewMode; viewPhase=phase
-        viewMode=viewOfPhase[phase] || "both"
-    }
-    onPhaseChanged: { phaseChanging(); M.Help.close(); followView(); if(!visitedPhases.includes(phase)) { visitedPhases=visitedPhases.concat([phase]); inspectorPhases.append({phaseId:phase}) }; workspace.arrangementChanged(); arrangeTimer.restart(); phaseSelected(phase) }
-    property bool fileOpen: false
-    property bool fileShown: false
-    // R537: something to save (the « *» of the title, app.py _retitle, measured once per change): the dot on File
-    property bool projectDirty: shell.projectDirty
-    // R549: a size changed while File was open is arranged once it closes (arrange waits for it)
-    onFileOpenChanged: { M.Help.close(); shell.fileRequested(fileOpen); if(!fileOpen) arrangeTimer.restart() }
-    property real fileMotionTop: menus.height+phaseHeader.rowHeight
-    property real fileMotionBottom: footer.height
-    // R483: the old page as a still picture over the window (backend/shell_motion.FileMotion.cover), faded out once the
-    // new page under it has been drawn (the first frame after the change), then frame by frame (at most 12 % in one, so a
-    // slow frame slows it and does not skip it), Theme.motion.FAST with a soft end. R521 (Daniel 07/11/2026: «nello
-    // spostamento tra le fasi, l'animazione non deve fare quel fastidioso spostamento da destra a sinistra»): a fade
-    // alone, nothing slides, forwards or back, to File or from it
-    // r24-fasi (studio 41, S1): no picture of the old page any more. It was Item.grabToImage of the whole window
-    // (3200 x 1920 on the Dell, read back from the card and uploaded again), 40-105 ms more to every change; a picture
-    // drawn on the card (ShaderEffectSource, tried in this branch, docs/quick/stato/r24-fasi.md) still cost two frames
-    // of waiting and the window drawn twice, and gained 0-25 ms. Now the new page comes at once and fades in from the
-    // window's ground (fileVeil, a plain veil of the ground's colour fading out over it): a fade alone, nothing slides
-    // (R483, R521). Never the synchronous grabWindow() (R21 F6c: it blocked for ever on lucciola leaving Relazione).
-    function captureFileMotion(serial, direction) {
-        // r23-unita: a window not yet laid out (as a test's hidden window): the change goes on unveiled
-        if (root.contentItem.parent.width < 1 || root.contentItem.parent.height < 1) { motion.covered(serial, false); return }
-        fileVeil.direction = direction || 1
-        motion.covered(serial, true)
-    }
-    function beginVeil() { fileVeil.t=0; fileVeil.waitFrames=1; fileVeil.running=true; root.requestUpdate() }
-    function applyPhase(value) {
-        if(fileOpen || fileShown) displayedPhase=value
-        workspace.rememberPhase()
-        fileOpen=false; fileShown=false; phase=value
-    }
-    function applyFile(opened) { fileShown=opened }
-    function playFileMotion(_after, _entering) { }
-    function stopFileMotion() { fileVeil.running=false }
-    // R23 F6 (docs/studio/39-contratto-backend-qml.md): the backend's requests to the window, answered here; the items
-    // are visited by name in QML (findNamed, in order, as AssistantHost.find), never from Python
-    function findNamed(name) {
-        let top = root.contentItem
-        while (top.parent) top = top.parent
-        const pending = [top]
-        while (pending.length) {
-            const item = pending.pop()
-            if (item.objectName === name) return item
-            const kids = item.children || []
-            for (let i = kids.length - 1; i >= 0; i--) pending.push(kids[i])
-        }
-        return null
-    }
-    Connections {
-        target: shell
-        function onViewModeRequested(mode) { root.viewMode = mode }
-        function onFileOpenRequested(opened) { root.fileOpen = opened }
-        function onPanelRequested(id) {
-            const p = workspace.panels.find(p => p.panelId === id)
-            if (!p) return
-            p.opened = true
-            workspace.selectPanel(id)
-        }
-        function onFocusRequested(name) { const item = root.findNamed(name); if (item) item.forceActiveFocus(Qt.ShortcutFocusReason) }
-        function onToolbarModeRequested(mode) { root.toolbarMode = mode }
-        function onToolbarPositionRequested(place) { root.toolbarPosition = place }
-        function onMenuBarRequested(open, always) { if (always !== null && always !== undefined) root.menuAlways = always; root.menuOpen = open }
-    }
-    Binding { target: shell; property: "planStatus"; value: root.planItem && root.planItem.statusText !== undefined ? root.planItem.statusText : "" }
-    Binding { target: root.planItem; property: "viewMode"; value: root.viewMode; when: !!root.planItem && root.planItem.viewMode !== undefined }
-    property bool menuOpen: false
-    property bool menuAlways: false
-    property var barMenu: null          // the menu of the bar now open (R475)
-    property bool altArmed: false
-    // R317, R527: Alt held while a card is carried makes the middle of the card under the pointer a tab. Told by the
-    // window's filter (backend/window_frame.AltTap.held), down and up, so the target answers with the mouse still.
-    property bool altHeld: false
-    function setAltHeld(down) { if(altHeld===!!down) return; altHeld=!!down; workspace.retarget() }
-    function altPressed(event) {
-        if(event.key===Qt.Key_Alt) setAltHeld(true)
-        if(event.key===Qt.Key_Alt && !(event.modifiers & Qt.ControlModifier) && !workspace.draggedPanel) { altArmed=true; event.accepted=true }
-        else altArmed=false
-    }
-    function altReleased(event) {
-        // with the window's filter (backend/window_frame.AltTap, R481) the tap comes to altTapped and its release
-        // never gets here; this is for a workbench made without it
-        if(event.key===Qt.Key_Alt) setAltHeld(false)
-        if(event.key===Qt.Key_Alt && altArmed && !workspace.draggedPanel) { altArmed=false; event.accepted=true; altTapped() }
-    }
-    // R481: Alt alone, wherever the focus is. Hidden: the bar shows with the focus on its first title. Shown: it hides
-    // (a menu of it closed first) and the focus goes back where it was. Always shown (menuAlways): the focus goes to
-    // it and back.
-    property var focusBeforeMenu: null
-    readonly property bool menuFocused: { const f=root.activeFocusItem; let n=f; while(n) { if(n===menus) return true; n=n.parent } return false }
-    function altTapped() {
-        const showing = menuAlways ? !menuFocused && !(barMenu && barMenu.visible) : !menuOpen
-        if(showing) {
-            focusBeforeMenu = root.activeFocusItem
-            menuOpen = true
-            focusMenu(0)
-        } else {
-            if(barMenu && barMenu.visible) barMenu.close()
-            menuOpen = menuAlways
-            returnFocus()
-        }
-    }
-    function returnFocus() {
-        const back = focusBeforeMenu
-        focusBeforeMenu = null
-        if(back && back.visible && back.enabled !== false) back.forceActiveFocus()
-        else workspace.forceActiveFocus()
-    }
-    // a click outside the bar hides it, as Esc does (the click takes the focus where it lands)
-    function pointerPressedAt(x, y) {
-        if(!menuOpen || menuAlways || (barMenu && barMenu.visible)) return
-        const p = menus.mapFromItem(null, x, y)
-        if(p.x < 0 || p.y < 0 || p.x > menus.width || p.y > menus.height) { menuOpen = false; focusBeforeMenu = null }
-    }
-    function focusMenu(index) {
-        const button=menuEntries.itemAt((index+menuEntries.count)%menuEntries.count)
-        if(button) button.forceActiveFocus(Qt.MenuBarFocusReason)
-    }
-    // R597: the phase shown, for the help of the card's «?» (help_part.HelpBook.cardKey)
-    Binding { target: typeof helpBook !== "undefined" ? helpBook : null; property: "phase"; value: root.phase; when: target !== null }
-    property bool helpOpen: false
-    property point mascotHome: Qt.point(0,0)
-    property bool helpMoving: false
-    onHelpOpenChanged: {
-        helpMoving=true
-        if(helpOpen) {
-            mascotHome=Qt.point(meridio.x,meridio.y)
-            meridio.x=Math.max(Theme.space.L,workspace.slot("right").x-meridio.width)
-            meridio.y=Math.max(header.height+Theme.space.L,root.height/3)
-        } else { meridio.x=mascotHome.x; meridio.y=mascotHome.y }
-        helpMoveTimer.restart()
-    }
-    Timer { id: helpMoveTimer; interval: Theme.motion.SLOW; onTriggered: root.helpMoving=false }
-    property bool transitions: true
-    property string viewMode: "both"
-    property alias leftWidth: workspace.leftExtent
-    property alias rightWidth: workspace.rightExtent
-    readonly property real panelMinimum: (phase === "plant" ? 237 : 284) * Theme.type.BODY / 13
-    property int checkCount: backend.checkRows.length
-    property var partSources: ({})
-    property url planSource: partSources.plan || ""
-    property url view3dSource: partSources.view3d || ""
-    property var planItem: planLoader.item
-    property var chartItem: chart
-    property var workspaceItem: workspace
-    property var sceneItem: sceneLoader.item     // the 3D view and the central panel, for Meridio's home (AssistantHost)
-    property var centralItem: central
-    property string toolbarMode: "auto"
-    property string toolbarPosition: "top"
-    property bool cleanScreen: false
-    property var cleanLayout: null
-    property var arrangementInfo: ({})
-    property var shapeLayouts: ({})
-    // R628: with the sizes given by hand to the windows, by their kind (M.DialogSizes)
-    function savedLayout() { return {layout: cleanScreen && cleanLayout ? cleanLayout : workspace.snapshot(), shapes: shapeLayouts, dialogs: M.DialogSizes.sizes} }
-    // R549: the saved state comes with Project and Properties shown on their sides (shell_state.at_start); Checks as
-    // the window's height wants it, as at the first start
-    function restoreLayout(state) { arrange(); shapeLayouts=state.shapes; workspace.put(state.layout,false); checks.opened=arrangementInfo.checks_open
-        M.DialogSizes.sizes = state.dialogs || ({}) }
-    property string viewsArrangement: arrangementInfo.views || "side"
-    onWidthChanged: arrangeTimer.restart()
-    onHeightChanged: arrangeTimer.restart()
-    onToolbarModeChanged: arrangeTimer.restart()
-    Timer { id: arrangeTimer; interval: Theme.motion.NORMAL; onTriggered: root.arrange() }
-    // ui/window.py _arrange: what the window should be for its size; said, with its Undo for a few seconds, when the
-    // program moved something (Daniel: nothing changes by surprise). D23.
-    property var shapePins: ({})
-    property var arrangeUndo: null
-    Timer { id: arrangeUndoTimer; interval: 15000; onTriggered: root.arrangeUndo=null }
-    function arrange() {
-        if(fileOpen || cleanScreen) return
-        const was=arrangementInfo, before=was.shape ? workspace.snapshot() : null
-        const next=shell.layoutFor(width,height,phase,{previous:was,toolbar:toolbarMode==="icons" ? "icons" : "text",needs:phaseHeader.layoutNeeds,columns:[workspace.leftExtent,workspace.rightExtent],checks:workspace.bottomExtent,pins:shapePins[was.shape || ""] || {}})
-        let remembered=false
-        if(next.shape!==was.shape) {
-            if(was.shape) shapeLayouts[was.shape]=before
-            if(shapeLayouts[next.shape]) { workspace.put(shapeLayouts[next.shape]); remembered=true; sideProject(next.panels,false) }
-            else {
-                sideProject(next.panels,true)
-                checks.opened=next.checks_open
-                workspace.selectPanel("properties")
-            }
-        } else {
-            if(next.checks_open!==was.checks_open) checks.opened=next.checks_open
-            if(next.panels!==was.panels) sideProject(next.panels,true)
-        }
-        arrangementInfo=next
-        workspace.arrangementChanged()
-        if(was.shape) {
-            const said=shell.arrangedSay(was,next,remembered)
-            if(said.fields.length || remembered) { arrangeUndo={before:before,was:was,fields:said.fields}; arrangeUndoTimer.restart() }
-        }
-    }
-    // R549: the side of Project follows the room. A window too narrow for two columns has it as a tab beside Properties
-    // on the right; once there is room again it goes back to the left (`back`), also within one shape: «medium» goes
-    // from 800 px to well past NARROW, and Niri opens a window at half the laptop's screen (800 x 828) and widens it
-    // there, where the side was set only when the shape changed and Project stayed behind Properties. A card on the
-    // bottom or floating is the user's and stays.
-    function sideProject(panels, back) {
-        if(panels==="together" && project.zone==="left") project.zone="right"
-        else if(back && panels==="apart" && project.zone==="right") project.zone="left"
-        workspace.arrangementChanged()
-    }
-    function undoArrange() {
-        if(!arrangeUndo) return
-        const undo=arrangeUndo
-        arrangeUndo=null; arrangeUndoTimer.stop()
-        const pins=Object.assign({},shapePins)
-        pins[arrangementInfo.shape]=shell.arrangePinned(pins[arrangementInfo.shape] || {},undo.was,undo.fields)
-        shapePins=pins
-        workspace.put(undo.before)
-        arrangementInfo=Object.assign({},undo.was,{shape:arrangementInfo.shape})
-        arrange()
-        arrangeUndo=null
-        shell.arrangeBack()
-    }
-    property string inspectorTitle: phase==="plant" ? L.plant : phase==="report" ? L.deliverables : ["production","consumption","economics"].includes(phase) ? L.data : L.properties
-    function showPhase(value) { if(typeof motion!=="undefined" && motion) motion.phase(value, phase, fileOpen); else { fileOpen=false; phase=value } }
-    function openObjects() { if (objectPicker.visible) objectPicker.close(); else objectPicker.openFrom(phaseHeader.objectTool) }
-    function pickHelp() { helpPicker.visible=true }
-    function helpAt(x,y) {
-        let p=workspace.mapFromItem(helpPicker,x,y), node=workspace, hit=workspace.childAt(p.x,p.y)
-        while(hit) { p=hit.mapFromItem(node,p.x,p.y); node=hit; hit=node.childAt(p.x,p.y) }
-        helpFrom(node, workspace)
-    }
-    // R597: the help key, the help of what has the keyboard (a field's own, else its section's), in its bubble; nothing with a
-    // help under the focus: the phase's, on the card's «?» (or the status bar's «Aiuto» when the card is closed)
-    function contextHelp() { helpFrom(activeFocusItem, null) }
-    function helpFrom(node, stop) {
-        for (; node && node!==stop; node=node.parent) {
-            const key=typeof node.helpId==="string" ? node.helpId : ""
-            if(key) { M.Help.show(key, node.helpAnchor || node); return }
-        }
-        const mark=properties.helpAnchor
-        const card=mark.visible ? mark : statusHelpButton
-        M.Help.show(card===mark ? mark.helpKey : "phase."+root.phase, card)
-    }
-    function northUp() { if(planItem && planItem.northUp) planItem.northUp() }
-    property bool toolsShown: true
-    M.Menu {
-        id: titleMenu; objectName: "cardTitleMenu"
-        Repeater { model: workspace.panels
-            M.MenuItem { required property var modelData; text: modelData.title; checkable: true
-                checked: modelData.opened && modelData.phaseAllowed; enabled: modelData.phaseAllowed
-                onTriggered: { modelData.opened=!modelData.opened; if(modelData.opened) workspace.selectPanel(modelData.panelId); else workspace.arrangementChanged() } }
-        }
-        M.MenuItem { text: L.tools; checkable: true; checked: root.toolsShown; onTriggered: root.toolsShown=!root.toolsShown }
-    }
-    // R375: the picker of 3D objects hangs from its tool button (PhaseHeader.objectTool); the command toggles it
-    ObjectPicker { id: objectPicker; objectName: "objectPicker"; parent: phaseHeader }
-    function cyclePhase(delta) {
-        const ids=shell.phases.map(p => p.id)
-        showPhase(ids[(ids.indexOf(phase)+delta+ids.length)%ids.length])
-    }
-    function runCommand(command) {
-        if(command==="tool_select") planItem.tool="select"
-        else if(command==="tool_building" || command==="rectangle") planItem.tool="rectangle"
-        // R538: on the view that has the focus, the plan or the 3D view, never on both
-        else if(command==="fit" || command==="zoom_in" || command==="zoom_out") {
-            const scene=sceneLoader.item && sceneLoader.item.visible && sceneLoader.item.activeFocus ? sceneLoader.item : null
-            if(command==="fit") { if(scene) scene.frameSelection(); else planItem.fit() }
-            else if(scene) scene.zoomBy(command==="zoom_in" ? 1 : -1)
-            else planItem.zoom*=command==="zoom_in" ? 1.2 : 1/1.2
-        }
-        else if(command==="view_plan") viewMode=viewMode==="plan" ? "both" : "plan"
-        else if(command==="view_3d") viewMode=viewMode==="3d" ? "both" : "3d"
-        else if(command==="view_both") viewMode="both"
-        else if(command==="panel_help") helpOpen=!helpOpen
-        else if(command==="side_left") workspace.toggleEdge("left")         // R549: Ctrl+B, the left side as in VS Code
-        else if(command.startsWith("panel_")) workspace.togglePanel(command.substring(6))
-        else if(command==="default_layout") workspace.restore()
-        else if(command==="clean_screen") {
-            if(!cleanScreen) { cleanLayout=workspace.snapshot(); workspace.panels.forEach(p=>p.opened=false); cleanScreen=true }
-            else { cleanScreen=false; workspace.put(cleanLayout); arrangeTimer.restart() }
-            workspace.arrangementChanged()
-        }
-        else if(command==="next_phase") cyclePhase(1)
-        else if(command==="previous_phase") cyclePhase(-1)
-        else if(command==="preferences") fileOpen=true
-        else if(command==="toolbar_text") toolbarMode=toolbarMode==="icons" ? "auto" : "icons"
-        else if(command==="focus_checks") { checks.opened=true; workspace.selectPanel("checks") }
-          else if(command==="focus_properties") { properties.opened=true; workspace.selectPanel("properties"); properties.forceActiveFocus() }
-        else if(command==="assistant") helpOpen=!helpOpen
-        else if(command==="context_help") contextHelp()
-        else if(command==="menu_bar") menuOpen=!menuOpen
-    }
-    // A little window of a page that stays open beside the work takes Esc for itself.
-    property bool escTaken: false
-    Shortcut { sequence: "Esc"; enabled: !root.escTaken; onActivated: { if(M.Help.close()) return; if(root.fileOpen) root.fileOpen=false; else if(root.menuOpen && !root.menuAlways) { root.menuOpen=false; root.returnFocus() } else { root.helpOpen=false; workspace.cancelDrag(); shell.escape() } } }
-    Repeater {
-        model: shell.keyCommands
-        delegate: Item {
-            required property var modelData
-            Shortcut {
-                sequences: modelData.keys
-                enabled: !modelData.keys.some(k => k.length===1) || !root.activeFocusItem || root.activeFocusItem.cursorPosition===undefined
-                onActivated: shell.trigger(modelData.id)
-            }
-        }
-    }
-    header: Column {
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        spacing: 0
-        Row {
-            id: menus; objectName: "altMenuBar"
-            height: root.menuOpen ? Theme.size.CONTROL : 0
-            visible: height>0; clip: true
-            Behavior on height { NumberAnimation { duration: Theme.motion.NORMAL; easing.type: Theme.motion.EASE } }
-            x: Theme.layout.EDGE
-            Repeater {
-                id: menuEntries
-                model: shell.menus
-                M.Button {
-                    id: menuButton
-                    required property var modelData
-                    required property int index
-                    objectName: "mainMenu_"+index
-                    readonly property bool menuOpened: menuPopup.visible
-                    text: modelData.title; flat: true
-                    active: activeFocus || menuPopup.visible
-                    Keys.onRightPressed: root.focusMenu(index+1)
-                    Keys.onLeftPressed: root.focusMenu(index-1)
-                    Keys.onDownPressed: menuPopup.open()
-                    Keys.onReturnPressed: menuPopup.open()
-                    Keys.onEnterPressed: menuPopup.open()
-                    // R475: a second click on the same title closes its menu; passing over the next title while a
-                    // menu is open opens that one, as in a menu bar.
-                    onClicked: menuPopup.visible ? menuPopup.close() : menuPopup.open()
-                    onHoveredChanged: if (hovered && root.barMenu && root.barMenu !== menuPopup && root.barMenu.visible) menuPopup.open()
-                    Shortcut { sequence: "Alt+"+menuButton.modelData.mnemonic
-                        onActivated: { root.menuOpen=true; menuPopup.open() }
-                        // Two menus with one letter (Varianti, Aiuto): each press goes to the next, as in a menu bar.
-                        onActivatedAmbiguously: { root.menuOpen=true; menuPopup.open() } }
-                    M.Menu {
-                        id: menuPopup; y: menuButton.height
-                        objectName: "mainMenuPopup_" + menuButton.index
-                        // a press on its own title is the title's: it closes the menu by the click above
-                        closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent
-                        onAboutToShow: { if (root.barMenu && root.barMenu !== menuPopup) root.barMenu.close(); root.barMenu = menuPopup }
-                        onClosed: if (root.barMenu === menuPopup) root.barMenu = null
-                        Repeater {
-                            model: menuButton.modelData.commands
-                            M.MenuItem { required property var modelData
-                                text: modelData.text; shortcutText: modelData.keys.join(", "); tip: modelData.tip; enabled: modelData.enabled && shell.commandEnabled[modelData.id]!==false
-                                // R646: Full screen says it is on with the check of the menus
-                                // (not checkable: a click would break the binding; the window's state says it)
-                                checked: modelData.id==="fullscreen" && root.visibility===Window.FullScreen
-                                onTriggered: { shell.trigger(modelData.id); root.menuOpen=root.menuAlways } }
-                        }
-                        Instantiator {
-                            model: menuButton.modelData.submenus
-                            delegate: M.Menu {
-                                required property var modelData
-                                title: modelData.title
-                                Repeater { model: modelData.commands
-                                    M.MenuItem { required property var modelData
-                                        text: modelData.text; shortcutText: modelData.keys.join(", "); tip: modelData.tip; enabled: modelData.enabled && shell.commandEnabled[modelData.id]!==false
-                                        onTriggered: { shell.trigger(modelData.id); root.menuOpen=root.menuAlways } }
-                                }
-                            }
-                            onObjectAdded: (index, object) => menuPopup.insertMenu(index+3,object)
-                            onObjectRemoved: (index, object) => menuPopup.removeMenu(object)
-                        }
-                    }
-                }
-            }
-        }
-        PhaseHeader {
-            id: phaseHeader; objectName: "phaseBar"
-            width: root.width-2*Theme.layout.EDGE; x: Theme.layout.EDGE
-            phase: root.phase; fileOpen: root.fileShown; dirty: root.projectDirty
-            leavingPhase: root.leavingPhase
-            trailingSource: root.partSources[root.phase+"Trailing"] || ""
-            trailingCanMove: views.shown         // R553: above the views when the bar has no room; no views, it stays
-            onLayoutNeedsChanged: arrangeTimer.restart()
-            selectedTool: root.planItem ? root.planItem.tool : ""
-            barVisible: !root.fileShown && !root.cleanScreen && root.toolbarPosition==="top" && root.toolsShown
-            barMode: root.toolbarMode==="auto" ? (root.arrangementInfo.bar || (root.height < shell.metrics.lowWindow ? "beside" : "under")) : root.toolbarMode
-            onPhaseChosen: phase => root.showPhase(phase)
-            onFileRequested: root.fileOpen=!root.fileOpen
-        }
-    }
-    Item {
-        id: sideTools; visible: root.toolbarPosition==="left" && !root.fileShown && !root.cleanScreen && root.toolsShown
-        // Native QToolBar: 33 px buttons and 2 px padding, no surrounding card.
-        property real buttonExtent: Theme.icon.BAR+2*Theme.space.XS+3
-        x: 0; y: 0; width: buttonExtent+2*Theme.space.XXS
-        height: parent.height
-        Flickable { anchors.fill: parent; anchors.margins: Theme.space.XXS; contentHeight: sideColumn.height; clip: true
-            Column { id: sideColumn; spacing: Theme.space.XXS
-                // Built only while the tools stand on the left (06/11/2026): hidden, they were rebuilt at every phase.
-                Repeater { model: sideTools.visible ? shell.phases.find(p=>p.id===root.phase).groups : []
-                    Column { required property var modelData; spacing: Theme.space.XXS
-                        Repeater { model: modelData.tools
-                            Loader {
-                                id: sideLoader
-                                required property var modelData
-                                property var family: [modelData].concat(modelData.more)
-                                property var face: !modelData.fixed ? (family.find(t=>phaseHeader.toolMatches(t.command)) || modelData) : modelData
-                                sourceComponent: modelData.more.length ? sideSplit : sidePlain
-                                Component {
-                                    id: sidePlain
-                                    PhaseToolButton {
-                                        objectName: "sideTool_"+sideLoader.modelData.command
-                                        mode: "icons"; width: sideTools.buttonExtent; height: width
-                                        text: sideLoader.face.label
-                                        iconName: sideLoader.face.icon; tip: sideLoader.face.tip
-                                        enabled: sideLoader.face.enabled && shell.commandEnabled[sideLoader.face.command]!==false
-                                        active: phaseHeader.toolMatches(sideLoader.face.command)
-                                        onClicked: shell.trigger(sideLoader.face.command)
-                                    }
-                                }
-                                Component {
-                                    id: sideSplit
-                                    PhaseSplitButton {
-                                        objectName: "sideTool_"+sideLoader.modelData.command
-                                        mode: "icons"; width: sideTools.buttonExtent; height: width; stripWidth: Theme.space.M
-                                        text: sideLoader.face.label
-                                        iconName: sideLoader.face.icon; tip: sideLoader.face.faceTip
-                                        stripTip: sideLoader.modelData.stripTip
-                                        enabled: sideLoader.family.some(t=>t.enabled)
-                                        mainEnabled: sideLoader.face.enabled && shell.commandEnabled[sideLoader.face.command]!==false
-                                        active: phaseHeader.toolMatches(sideLoader.face.command)
-                                        stripActive: sideLoader.family.some(t=>t.command!==sideLoader.face.command && phaseHeader.toolMatches(t.command))
-                                        model: sideLoader.family
-                                        onClicked: shell.trigger(sideLoader.face.command)
-                                        onChosen: index=>shell.trigger(sideLoader.family[index].command)
-                                    }
-                                }
-                            }
-                        }
-                        Item { width: sideTools.buttonExtent; height: Theme.space.S
-                            Rectangle { anchors.centerIn: parent; width: parent.width-2*Theme.space.XS; height: Theme.line.HAIR; color: Theme.colors.line_soft }
-                        }
-                    }
-                }
-            }
-        }
-    }
-    Item {
-        id: workspace
-        objectName: "workspace"
-        anchors.fill: parent; anchors.leftMargin: Theme.layout.EDGE+(sideTools.visible ? sideTools.width : 0); anchors.rightMargin: Theme.layout.EDGE
-        // R645: no gap at the foot: the bar under the cards keeps its words and signs as far from the cards above as
-        // from the window's foot (its own half height)
-        anchors.topMargin: Theme.layout.GAP; anchors.bottomMargin: 0
-        visible: !root.fileShown
-        focus: true
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        property real leftExtent: shell.metrics.leftWidth
-        property real rightExtent: shell.metrics.rightWidth
-        property real bottomExtent: shell.metrics.checksHeight
-        property int revision: 0
-        readonly property bool phaseTransition: root.leavingPhase!==""
-        property var phaseSlots: ({})
-        property var phaseCards: ({})
-        function rememberPhase() {
-            // Snapshot before changing the phase: retiring a card must not slide its neighbours under it.
-            const slots={}, cards={}
-            for(const zone of ["left","right","bottom","center"]) slots[zone]=slot(zone)
-            if(!has("left")) delete slots.left
-            for(const card of panels) if(card.visible) cards[card.panelId]=true
-            phaseSlots=slots; phaseCards=cards
-        }
-        property bool settling: false
-        property var panels: [project, properties, checks]
-        property var selected: ({left:"project",right:"properties",bottom:"checks"})
-        property string draggedPanel: ""
-        property point dragStart
-        property point dragOrigin
-        property string candidate: ""
-        property string targetZone: ""
-        property bool grouping: false
-        // Each zone is a line of slices: "*" the cards in tabs, any other a card with a slice of its own (ui/dock_motion.py).
-        property var stacks: ({left:[],right:[],bottom:[]})
-        property var weights: ({})
-        property var dragTarget: null
-        function stackedHere(panel) { return (stacks[panel.zone] || []).includes(panel.panelId) }
-        function tabMembers(zone) { const r=revision; return members(zone).filter(p=>!(stacks[zone] || []).includes(p.panelId)) }
-        // A tab joins the shared group, replacing a standalone slice if necessary.
-        // The preview and the committed topology use exactly the same operation.
-        function tabLine(line, anchor) {
-            return line.includes("*") ? line.filter(id=>id!==anchor) : line.map(id=>id===anchor ? "*" : id)
-        }
-        function sliceList(zone, target=dragTarget) {
-            const r=revision
-            const here=panels.filter(p=>p && p.opened && p.phaseAllowed && p.zone===zone && (!target || p.panelId!==draggedPanel))
-            const ids=here.map(p=>p.panelId), own=(stacks[zone] || []).filter(id=>ids.includes(id))
-            let line=(stacks[zone] || []).filter(id=>id==="*" || ids.includes(id))
-            const tabs=ids.filter(id=>!own.includes(id))
-            if(!line.includes("*") && tabs.length) line=["*"].concat(line)
-            if(line.includes("*") && !tabs.length) line=line.filter(id=>id!=="*")
-            if(target && target.zone===zone && target.where==="tab") line=tabLine(line,target.anchor)
-            if(target && target.zone===zone && target.where!=="tab") {
-                let at=line.length
-                if(target.anchor) { const key=line.includes(target.anchor) ? target.anchor : "*"; const i=line.indexOf(key); if(i>=0) at=target.where==="before" ? i : i+1 }
-                line=line.slice(0,at).concat([draggedPanel]).concat(line.slice(at))
-            }
-            return line
-        }
-        function sliceRect(zone, key, target=dragTarget) {
-            const line=sliceList(zone,target), whole=slot(zone,target), i=line.indexOf(key)
-            if(i<0) return whole
-            const across=zone==="bottom", gap=Theme.layout.GAP
-            const room=(across ? whole.width : whole.height)-gap*(line.length-1)
-            const sum=line.reduce((n,id)=>n+(weights[id] || 1),0)
-            let at=0
-            for(let k=0;k<i;k++) at+=Math.round(room*(weights[line[k]] || 1)/sum)+gap
-            const size=i===line.length-1 ? room+gap*(line.length-1)-at : Math.round(room*(weights[key] || 1)/sum)
-            return across ? Qt.rect(whole.x+at,whole.y,size,whole.height) : Qt.rect(whole.x,whole.y+at,whole.width,size)
-        }
-        function place(panel) { return sliceRect(panel.zone,stackedHere(panel) ? panel.panelId : "*") }
-        function snapshot() { return {stacks:JSON.parse(JSON.stringify(stacks)),weights:Object.assign({},weights),left:leftExtent,right:rightExtent,bottom:bottomExtent,selected:Object.assign({},selected),view:root.viewMode,
-            panels:panels.map(p=>({id:p.panelId,zone:p.zone,opened:p.opened,x:p.floatX,y:p.floatY,width:p.floatWidth,height:p.floatHeight}))} }
-        function put(state, animate=true) { if(!state) return; settling=animate; stacks=state.stacks || {left:[],right:[],bottom:[]}; weights=state.weights || {}; leftExtent=state.left;rightExtent=state.right;bottomExtent=state.bottom;selected=state.selected;root.viewMode=state.view
-            state.panels.forEach(s=>{ const p=panels.find(p=>p.panelId===s.id);if(!p) return;p.zone=s.zone;p.opened=s.opened;p.floatX=s.x;p.floatY=s.y;p.floatWidth=s.width;p.floatHeight=s.height })
-            arrangementChanged(); if(animate) settleTimer.restart(); else settleTimer.stop() }
-        signal arrangementChanged()
-        onArrangementChanged: revision++
-        function members(zone) { const r=revision; return panels.filter(p => p && p.opened && p.phaseAllowed && p.zone===zone) }
-        function has(zone, target=dragTarget) { return sliceList(zone,target).length>0 }
-        function activePanel(zone) { const list=tabMembers(zone); return list.some(p => p.panelId===selected[zone]) ? selected[zone] : list.length ? list[0].panelId : "" }
-        function slot(zone, target=dragTarget) {
-            if(phaseTransition && phaseSlots[zone]) return phaseSlots[zone]
-            // Whole pixels: the 3D renders to a texture, and a texture at a fraction is resampled and blurred.
-            const l=has("left",target) ? Math.round(Math.min(leftExtent,width*0.32)) : 0
-            const r=has("right",target) ? Math.round(Math.max(root.panelMinimum,Math.min(rightExtent,width*0.34))) : 0
-            const b=has("bottom",target) ? Math.round(Math.min(bottomExtent,height*0.48)) : 0
-            const lg=l>0 ? Theme.layout.GAP : 0, rg=r>0 ? Theme.layout.GAP : 0, bg=b>0 ? Theme.layout.GAP : 0
-            if(zone==="left") return Qt.rect(0,0,l,height-b-bg)
-            if(zone==="right") return Qt.rect(width-r,0,r,height)
-            if(zone==="bottom") return Qt.rect(0,height-b,width-r-rg,b)
-            return Qt.rect(l+lg,0,width-l-lg-r-rg,height-b-bg)
-        }
-        function selectPanel(id) { const p=panels.find(p => p.panelId===id); const next=Object.assign({},selected); next[p.zone]=id; selected=next; arrangementChanged() }
-        function togglePanel(id) { const p=panels.find(p => p.panelId===id); if(p) { if(p.opened && !p.selected) selectPanel(id); else p.opened=!p.opened; if(p.opened) selectPanel(id); arrangementChanged() } }
-        // R549 (Daniel 08/11/2026, as VS Code): each button of the status bar is a side, the left, the bottom, the right,
-        // whatever cards stand there; its picture always says the truth. Shown, it hides all the cards of its side,
-        // a group of tabs as a whole (the tab in front is kept in `selected`); the side empty, it brings back the
-        // cards it hid last, there, and when it never hid any the card of that side at the first start. One card
-        // alone is closed by its X or from the Panels menu, by its name. Before, the bottom button took the cards of
-        // the right side too, and Project moved to the right answered to the left one.
-        property var collapsedEdges: ({})
-        readonly property var homeCards: ({left:"project",bottom:"checks",right:"properties"})
-        function toggleEdge(zone) {
-            const here=panels.filter(p=>p.opened && p.phaseAllowed && !p.floating && p.zone===zone)
-            if(here.length) { collapsedEdges[zone]=here.map(p=>p.panelId); here.forEach(p=>p.opened=false) }
-            else {
-                // hidden by this button and not opened elsewhere since; when none is left, the side's own card
-                let back=(collapsedEdges[zone] || []).map(id=>panels.find(p=>p.panelId===id)).filter(p=>p && !p.opened)
-                if(!back.length) back=panels.filter(p=>p.panelId===homeCards[zone])
-                back.forEach(p=>{ if(p.zone!==zone) { unstack(p.panelId); p.zone=zone; settling=true; settleTimer.restart() } p.opened=true })
-                if(back.length===1) selectPanel(back[0].panelId)
-            }
-            arrangementChanged()
-        }
-        function unstack(id) {
-            const next=Object.assign({},stacks)
-            for(const zone of Object.keys(next)) next[zone]=(next[zone] || []).filter(x=>x!==id)
-            stacks=next
-        }
-        // What a side's button says: the cards there now, or the ones it would bring back
-        function edgeCards(zone) {
-            const r=revision, shown=panels.filter(p=>p.opened && p.phaseAllowed && !p.floating && p.zone===zone)
-            if(shown.length) return {shown:true,titles:shown.map(p=>p.title)}
-            let back=(collapsedEdges[zone] || []).map(id=>panels.find(p=>p.panelId===id)).filter(p=>p && !p.opened)
-            if(!back.length) back=panels.filter(p=>p.panelId===homeCards[zone])
-            return {shown:false,titles:back.map(p=>p.title)}
-        }
-        function restore() {
-            if(layoutUndo.running && previousLayout) { layoutUndo.stop(); put(previousLayout); previousLayout=null; shell.layoutRestored(true); return }
-            previousLayout=snapshot(); layoutUndo.restart(); cancelDrag()
-            root.cleanScreen=false; root.shapeLayouts={}; root.shapePins={}; stacks={left:[],right:[],bottom:[]}; weights={}
-            settling=true; project.zone="left"; properties.zone="right"; checks.zone="bottom"
-            panels.forEach(p => p.opened=true)
-            leftExtent=shell.metrics.leftWidth; rightExtent=shell.metrics.rightWidth; bottomExtent=shell.metrics.checksHeight
-            selected={left:"project",right:"properties",bottom:"checks"}; arrangementChanged(); settleTimer.restart()
-            shell.layoutRestored(false)
-        }
-        property var previousLayout: null
-        Timer { id: layoutUndo; interval: 15000; onTriggered: workspace.previousLayout=null }
-        function floatPanel(id) { const p=panels.find(p => p.panelId===id); p.floatX=p.x; p.floatY=p.y; p.floatWidth=p.width; p.floatHeight=p.height; p.zone="floating"; arrangementChanged() }
-        function beginDrag(panel, pos) {
-            if(landing) completeLanding()
-            settling=false; dragTarget=null; ghostReady=false; panel.frozen=Qt.rect(panel.x,panel.y,panel.width,panel.height)
-            // Hit targets stay where they were when picked up; reflow must not retarget the same pointer.
-            const areas={}
-            for(const card of panels) areas[card.panelId]=Qt.rect(card.x,card.y,card.width,card.height)
-            dragAreas=areas
-            draggedPanel=panel.panelId; dragStart=pos; dragOrigin=Qt.point(panel.x,panel.y)
-            ghost.opacity=0.94
-            ghost.x=panel.x; ghost.y=panel.y; ghost.width=panel.width; ghost.height=panel.height; ghost.title=panel.title
-            ghostPicture.sourceItem=panel.faceItem; ghostPicture.scheduleUpdate()
-            candidate=""; targetZone=""
-        }
-        // R504, the zones (docs/studio/36-aggancio-schede.md). A band `band` wide along the workspace's left, right
-        // and bottom sides: inside it the nearest side wins, whatever the half of the window (Daniel: «nell'ultimo
-        // centimetro in basso deve preferire la parte bassa»); a card of that side lying under the point takes the
-        // new one beside itself, by the half of the point along the side. Elsewhere, a card under the point takes it
-        // in its own column or row, before or after itself by the half of the point; a tab behind it never by
-        // default (R317, R527: Daniel, «mi propone di sovrapporre le schede tra di loro anche se non premo la
-        // scorciatoia»): only with Alt held, and then the middle third is the tab, the first and last thirds before
-        // and after it. Over the centre: nothing, it floats.
-        readonly property real band: Theme.space.XXXL
-        readonly property real inertia: Theme.space.M
-        property var dragAreas: ({})
-        function hitRect(panel) { return draggedPanel && dragAreas[panel.panelId] ? dragAreas[panel.panelId] : Qt.rect(panel.x,panel.y,panel.width,panel.height) }
-        function panelAt(pos, zone) {
-            return panels.find(p => {
-                if(p.panelId===draggedPanel || !p.visible || p.floating || (zone && p.zone!==zone)) return false
-                const r=hitRect(p)
-                return zone==="bottom" ? pos.x>=r.x && pos.x<=r.x+r.width
-                    : zone ? pos.y>=r.y && pos.y<=r.y+r.height
-                    : pos.x>=r.x && pos.x<=r.x+r.width && pos.y>=r.y && pos.y<=r.y+r.height
-            })
-        }
-        function targetAt(pos) {
-            const sides=[[pos.x,"left"],[width-pos.x,"right"],[height-pos.y,"bottom"]].sort((a,b)=>a[0]-b[0])
-            if(sides[0][0]<band) {
-                const zone=sides[0][1], there=panelAt(pos,zone)
-                if(!there) return {zone:zone,anchor:"",where:"after"}
-                const r=hitRect(there), share=zone==="bottom" ? (pos.x-r.x)/Math.max(1,r.width) : (pos.y-r.y)/Math.max(1,r.height)
-                return {zone:zone,anchor:there.panelId,where:share<0.5 ? "before" : "after"}
-            }
-            const hit=panelAt(pos,"")
-            if(hit) {
-                const r=hitRect(hit), share=hit.zone==="bottom" ? (pos.x-r.x)/Math.max(1,r.width) : (pos.y-r.y)/Math.max(1,r.height)
-                if(!root.altHeld) return {zone:hit.zone,anchor:hit.panelId,where:share<0.5 ? "before" : "after",card:true}
-                return {zone:hit.zone,anchor:hit.panelId,where:share<1/3 ? "before" : share>2/3 ? "after" : "tab",card:true}
-            }
-            return {zone:"floating",anchor:"",where:"after"}
-        }
-        function sameTarget(a, b) { return !!a && !!b && a.zone===b.zone && a.anchor===b.anchor && a.where===b.where }
-        // Inertia (R317 of the Widgets): the zone the pointer is in holds until the pointer is `inertia` inside the
-        // next one, so the answer does not hop at a boundary.
-        function settledTarget(pos) {
-            const wanted=targetAt(pos), here=pendingTarget
-            if(!here || sameTarget(wanted,here) || pos.x<0 || pos.y<0 || pos.x>width || pos.y>height) return wanted
-            for(const d of [[inertia,0],[-inertia,0],[0,inertia],[0,-inertia],
-                            [inertia,inertia],[inertia,-inertia],[-inertia,inertia],[-inertia,-inertia]]) {
-                const probe=Qt.point(Math.max(0,Math.min(width,pos.x+d[0])),Math.max(0,Math.min(height,pos.y+d[1])))
-                if(sameTarget(targetAt(probe),here)) return here
-            }
-            return wanted
-        }
-        property point dragAt
-        function moveDrag(pos) {
-            // The carried card is at the pointer at once; the zones answer after the dwell, nothing else is laid out.
-            ghost.x=Math.max(0,Math.min(width-Theme.size.PANEL_MIN,dragOrigin.x+pos.x-dragStart.x))
-            ghost.y=Math.max(0,Math.min(height-Theme.size.CONTROL,dragOrigin.y+pos.y-dragStart.y))
-            dragAt=pos
-            aim(settledTarget(pos))
-        }
-        // Alt down or up with the mouse still: the target where the pointer is, at once (no inertia: the key is
-        // a choice, not a boundary crossed by the hand).
-        function retarget() { if(draggedPanel) aim(targetAt(dragAt)) }
-        function aim(target) {
-            const name=target.zone+"|"+target.anchor+"|"+target.where
-            if(candidate!==name) {
-                candidate=name; pendingTarget=target
-                // The outline answers at once; the dwell brings the drop zone and the room made by the others.
-                if(target.zone==="floating") hint.hide(); else hint.show(previewRect(target))
-                if(Theme.reducedMotion) acceptTarget(); else dwell.restart()
-            }
-        }
-        property var pendingTarget: null
-        // Both signals promise the exact projected layout, including the space freed at the origin.
-        function previewRect(target) {
-            if(target.where==="tab") return sliceRect(target.zone,"*",target)
-            return sliceRect(target.zone,draggedPanel,target)
-        }
-        function titleMenuAt(x,y) { titleMenu.popup(workspace,x,y) }
-        function finishDrag() {
-            if(!draggedPanel || landing) return
-            // Commit the target belonging to the single displayed promise, never a fresh pointer hit.
-            const p=panels.find(p => p.panelId===draggedPanel), target=hint.shown ? pendingTarget : dragTarget || pendingTarget
-            settling=true; landing=true; p.floatX=ghost.x; p.floatY=ghost.y; p.floatWidth=ghost.width; p.floatHeight=ghost.height
-            const next=Object.assign({},stacks)
-            for(const zone of Object.keys(next)) next[zone]=(next[zone] || []).filter(id=>id!==p.panelId)
-            if(target && target.zone!=="floating") {
-                const zone=target.zone
-                if(target.where==="tab") {
-                    next[zone]=tabLine(next[zone] || [],target.anchor)
-                    const chosen=Object.assign({},selected); chosen[zone]=p.panelId; selected=chosen
-                }
-                else {
-                    let line=sliceList(zone).filter(id=>id!==p.panelId)
-                    let at=line.length
-                    if(target.anchor) { const key=line.includes(target.anchor) ? target.anchor : "*"; const i=line.indexOf(key); if(i>=0) at=target.where==="before" ? i : i+1 }
-                    next[zone]=line.slice(0,at).concat([p.panelId]).concat(line.slice(at))
-                }
-                p.zone=zone
-            } else p.zone="floating"
-            stacks=next
-            // Commit the topology under the carried picture; show the real card only at arrival.
-            dragTarget=null; pendingTarget=null; dwell.stop(); hint.hide()
-            arrangementChanged()
-            landingRect=p.floating ? Qt.rect(p.floatX,p.floatY,p.floatWidth,p.floatHeight) : place(p)
-            if(Theme.reducedMotion) completeLanding(); else landingFlight.start()
-            settleTimer.restart()
-        }
-        property bool landing: false
-        property rect landingRect
-        function completeLanding() {
-            if(!landing) return
-            landingFlight.stop()
-            const p=panels.find(p=>p.panelId===draggedPanel)
-            p.frozen=landingRect
-            landing=false
-            cancelDrag()
-        }
-        SequentialAnimation {
-            id: landingFlight
-            ParallelAnimation {
-                NumberAnimation { target: ghost; property: "x"; to: workspace.landingRect.x; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-                NumberAnimation { target: ghost; property: "y"; to: workspace.landingRect.y; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-                NumberAnimation { target: ghost; property: "width"; to: workspace.landingRect.width; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-                NumberAnimation { target: ghost; property: "height"; to: workspace.landingRect.height; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-                NumberAnimation { target: ghost; property: "opacity"; to: 1; duration: Theme.motion.CAREFUL; easing.type: Theme.motion.EASE }
-            }
-            ScriptAction { script: workspace.completeLanding() }
-        }
-        Connections { target: Theme; function onReducedMotionChanged() { if(Theme.reducedMotion) workspace.completeLanding() } }
-        function cancelDrag() { if(landing) { completeLanding(); return }; draggedPanel=""; candidate=""; targetZone=""; grouping=false; dragTarget=null; pendingTarget=null; ghostReady=false; dwell.stop(); hint.hide() }
-        property bool ghostReady: false
-        function acceptTarget() {
-            if(!pendingTarget || landing) return
-            if(!dragTarget || dragTarget.zone==="floating") dropZone.jumpTo(hint.shown ? Qt.rect(hint.x,hint.y,hint.width,hint.height) : Qt.rect(ghost.x,ghost.y,ghost.width,ghost.height))
-            hint.hide()
-            settling=true; dragTarget=pendingTarget; targetZone=pendingTarget.zone; grouping=pendingTarget.where==="tab"
-        }
-        Timer { id: dwell; interval: Theme.motion.DWELL; onTriggered: workspace.acceptTarget() }
-        Timer { id: settleTimer; interval: Theme.motion.CAREFUL; onTriggered: workspace.settling=false }
-        DockPanel { id: project; objectName: "leftPanel"; panelId: "project"; zone: "left"; title: L.project; workspace: root.workspaceItem
-            phaseAllowed: root.phase==="model" || root.phase==="plant"
-            phaseLeaving: root.leavingPhase!=="" && !!workspace.phaseCards.project && !phaseAllowed
-            Loader { objectName: "projectPartLoader"; anchors.fill: parent; source: root.partSources.project || "ProjectPanel.qml" } }
-        DockPanel { id: properties; objectName: "rightPanel"; panelId: "properties"; zone: "right"; title: root.inspectorTitle; workspace: root.workspaceItem
-            // R597, R564: the card's own «?», at the right end of its head as the sections' (Card.qml)
-            helpName: "propertiesHelp"; helpShown: root.phase !== "model" || typeof inspectors === "undefined"
-            helpKey: typeof helpBook !== "undefined" && helpBook ? helpBook.cardKey : ""
-            // R625: made again whole if Qt threw the warmed one away half made (M.WholeLoader)
-            Repeater { model: inspectorPhases
-                M.PhaseLoader { objectName: "propertiesPartLoader"; required property string phaseId
-                    anchors.fill: parent
-                    M.PhaseFade { current: root.phase===phaseId; leaving: root.leavingPhase===phaseId; animateEntry: root.leavingPhase!=="" }
-                    shown: root.phase===phaseId
-                    source: root.partSources[phaseId+"_properties"] || root.partSources[phaseId+"Inspector"] || (phaseId==="plant" ? root.partSources.plant : "") || root.partSources.properties || "PropertiesPanel.qml"
-                }
-            } }
-        DockPanel { id: checks; objectName: "checksPanel"; panelId: "checks"; zone: "bottom"; title: checksLoader.item && checksLoader.item.panelTitle!==undefined ? checksLoader.item.panelTitle : L.checks; workspace: root.workspaceItem
-            Loader { id: checksLoader; objectName: "checksPartLoader"; anchors.fill: parent; source: root.partSources.checks || "ChecksPanel.qml"
-                onLoaded: if(!root.partSources.checks) item.phase=Qt.binding(()=>root.phase) } }
-        Rectangle {
-            id: central; objectName: "centralPanel"
-            DockMotion on x { settling: workspace.settling }
-            DockMotion on y { settling: workspace.settling }
-            DockMotion on width { settling: workspace.settling }
-            DockMotion on height { settling: workspace.settling }
-            x: workspace.slot("center").x; y: 0; width: workspace.slot("center").width; height: workspace.slot("center").height
-            radius: Theme.radius.CARD; color: Theme.colors.panel; border.color: Theme.colors.line; clip: true
-            Loader {
-                id: viewsTop
-                objectName: "viewsTrailing"
-                readonly property url part: root.partSources[root.phase+"Trailing"] || ""
-                // R449: a url is never === "" (the band of 56 px stood empty above the views once the bar had no room)
-                active: part.toString() !== "" && views.shown && !phaseHeader.trailingShown && !root.cleanScreen
-                source: active ? part : ""
-                x: Theme.layout.PAD; y: Theme.layout.PAD; width: parent.width - 2 * x
-                // R553: the part's own height when it asks more (the shadows of Production one above the other)
-                height: active ? Math.max(3 * Math.ceil(Theme.measureText("Hg", "secondary").height) + 2 * Theme.space.XS,
-                                          item ? item.implicitHeight : 0) : 0
-            }
-            // A visual helper inside SplitView becomes a pane, even at zero width, with its own handle.
-            M.PhaseFade {
-                target: views
-                current: views.shown
-                leaving: ["model","plant"].includes(root.leavingPhase)
-                retained: true
-            }
-            T.SplitView {
-                id: views; anchors.fill: parent; anchors.margins: Theme.layout.PAD
-                anchors.topMargin: Theme.layout.PAD + (viewsTop.active ? viewsTop.height + Theme.space.S : 0)
-                orientation: root.viewsArrangement==="stacked" ? Qt.Vertical : Qt.Horizontal
-                // r24-fasi (studio 41, S5): the plan and the 3D stay up in the phases that do not show them, under
-                // the page of the phase, not drawn (opacity 0: the scene graph skips them, the 3D does not render) and
-                // out of reach (enabled): made visible again they were laid out, sized and rendered anew, 55 ms of
-                // Modellazione (the 3D's targets at 3200 x 1920 with MSAA)
-                readonly property bool shown: root.phase==="model" || root.phase==="plant"
-                handle: Rectangle { implicitWidth: Theme.space.S; implicitHeight: Theme.space.S; color: Theme.colors.panel }
-                Item {
-                    visible: root.viewMode!=="3d"; T.SplitView.fillWidth: true; T.SplitView.fillHeight: true; T.SplitView.minimumWidth: Theme.size.PANEL_MIN; T.SplitView.minimumHeight: Theme.size.PANEL_MIN
-                    clip: true
-                    // R504: while a card is carried the views keep their size (the room made by the cards clips
-                    // them at natural size): the 3D's buffers are not rebuilt at every target, and they take their place once, at the drop.
-                    DockView { id: planLoader; frozen: workspace.draggedPanel!==""; anchors.fill: !frozen ? parent : null
-                        source: root.planSource.toString() ? root.planSource : "../../../Plan.qml" }
-                    Row {
-                        visible: !root.planSource.toString()
-                        x: Theme.space.M; y: Theme.space.M; spacing: Theme.space.XXS
-                        M.ToolButton { iconName: "plan"; mode: "icons"; tip: L.plan; onClicked: root.viewMode="plan" }
-                        M.ToolButton { iconName: "3d"; mode: "icons"; tip: L.view3d; onClicked: root.viewMode="3d" }
-                        M.ToolButton { iconName: "both"; mode: "icons"; tip: L.both; onClicked: root.viewMode="both" }
-                        M.ToolButton { iconName: "fit"; mode: "icons"; tip: L.fit; onClicked: root.planItem.fit() }
-                    }
-                }
-                Rectangle {
-                    objectName: "view3dHost"; visible: root.viewMode!=="plan" && (root.viewsArrangement!=="one" || root.viewMode==="3d")
-                    T.SplitView.preferredWidth: Math.round(views.width*0.45); T.SplitView.minimumWidth: Theme.size.PANEL_MIN
-                    T.SplitView.preferredHeight: Math.round(views.height/2); T.SplitView.minimumHeight: Theme.size.PANEL_MIN
-                    color: Theme.colors.d3.sky_bottom; radius: Theme.radius.VIEW; clip: true
-                    // r24-fasi: hidden (the plan alone), the 3D keeps its size, so its buffers are not made again
-                    DockView { id: sceneLoader; frozen: workspace.draggedPanel!==""; anchors.fill: !frozen && parent.visible ? parent : null; source: root.view3dSource }
-                    // R598: the views of a phase that does not show them are only transparent: the 3D is told
-                    Binding { target: sceneLoader.item; property: "onShow"; value: views.shown; when: !!sceneLoader.item && sceneLoader.item.onShow !== undefined }
-                    Column { anchors.centerIn: parent; spacing: Theme.space.M; visible: !root.view3dSource.toString()
-                        M.Icon { anchors.horizontalCenter: parent.horizontalCenter; iconName: "3d"; width: Theme.icon.TILE; height: width }
-                        M.CopyLabel { text: L.view3d; textStyle: "title"; anchors.horizontalCenter: parent.horizontalCenter }
-                        M.CopyLabel { text: L.placeholder; textStyle: "description" }
-                    }
-                    M.ToolButton { visible: !root.view3dSource.toString(); x: Theme.space.M; y: Theme.space.M; iconName: "both"; mode: "icons"; tip: L.both; onClicked: root.viewMode="both" }
-                }
-            }
-            // R437: the state of the numbers, the same on every page that shows them. The old ones stay, marked.
-            Rectangle {
-                id: yearBanner; objectName: "yearBanner"; z: 2
-                readonly property var year: shell.yearState
-                M.PhaseFade {
-                    current: ["production","consumption","economics","report"].includes(root.phase) && yearBanner.year.state==="stale"
-                    leaving: ["production","consumption","economics","report"].includes(root.leavingPhase) && yearBanner.year.state==="stale"
-                }
-                x: Theme.layout.PAD; y: Theme.layout.PAD; width: parent.width-2*Theme.layout.PAD
-                height: visible ? Theme.size.CONTROL+2*Theme.space.XS : 0
-                radius: Theme.radius.INNER; color: Theme.colors.select_bg
-                M.CopyLabel { objectName: "yearBannerText"; x: Theme.space.M; width: parent.width-x-yearCompute.width-2*Theme.space.M; anchors.verticalCenter: parent.verticalCenter
-                    text: backend.computing===true ? shell.yearComputing : yearBanner.year.text; elide: Text.ElideRight
-                    M.ToolTip { text: yearBanner.year.text; visible: bannerHover.hovered }
-                    HoverHandler { id: bannerHover } }
-                M.Button { id: yearCompute; objectName: "yearBannerCompute"; text: L.calculate; flat: true; enabled: backend.computing!==true
-                    anchors.right: parent.right; anchors.rightMargin: Theme.space.XS; anchors.verticalCenter: parent.verticalCenter
-                    onClicked: shell.trigger("compute") }
-            }
-            // R625 (the Balance page left empty): a page warmed while hidden and thrown away half made by Qt is made
-            // again, whole, when its phase is shown (M.WholeLoader)
-            Repeater { model: ["production","consumption","economics","report"]
-                M.PhaseLoader { required property string modelData
-                    objectName: "phasePageLoader-" + modelData
-                    anchors.fill: parent; anchors.margins: Theme.layout.PAD
-                    anchors.topMargin: Theme.layout.PAD+(yearBanner.visible ? yearBanner.height+Theme.space.S : 0)
-                    property bool visited: false
-                    M.PhaseFade { current: root.phase===modelData; leaving: root.leavingPhase===modelData }
-                    shown: root.phase===modelData
-                    onShownChanged: if(shown) visited=true
-                    wanted: visited || shown || (root.pagesWarm && modelData!=="report")
-                    source: root.partSources[modelData] || ""
-                }
-            }
-            Prototype.YearChart { id: chart; anchors.fill: parent; anchors.margins: Theme.layout.PAD
-                M.PhaseFade { current: root.phase==="production" && !root.partSources.production; leaving: root.leavingPhase==="production" && !root.partSources.production } }
-            M.CopyLabel { anchors.centerIn: parent; text: L.placeholder; textStyle: "description"
-                visible: !["model","plant","production"].includes(root.phase) && !root.partSources[root.phase] }
-        }
-        Repeater {
-            model: ["left","right","bottom"]
-            MouseArea {
-                required property string modelData
-                objectName: modelData+"ResizeHandle"
-                visible: workspace.has(modelData)
-                property bool vertical: modelData==="bottom"
-                x: vertical ? 0 : modelData==="left" ? workspace.slot("left").width : workspace.slot("right").x-Theme.layout.GAP
-                y: vertical ? workspace.slot("bottom").y-Theme.layout.GAP : 0
-                width: vertical ? workspace.slot("bottom").width : Theme.layout.GAP
-                // A side handle ends with its own slot, above any card below it.
-                height: vertical ? Theme.layout.GAP : workspace.slot(modelData).height
-                cursorShape: vertical ? Qt.SplitVCursor : Qt.SplitHCursor
-                hoverEnabled: true
-                property point start
-                property real extent
-                onPressed: mouse => { workspace.settling=false; start=mapToItem(workspace,mouse.x,mouse.y)
-                    extent=modelData==="left" ? workspace.leftExtent : modelData==="right" ? workspace.rightExtent : workspace.bottomExtent }
-                onPositionChanged: mouse => {
-                    if(!pressed) return
-                    const p=mapToItem(workspace,mouse.x,mouse.y)
-                    if(modelData==="left") workspace.leftExtent=Math.max(Theme.size.PANEL_MIN,extent+p.x-start.x)
-                    else if(modelData==="right") workspace.rightExtent=Math.max(root.panelMinimum,extent-p.x+start.x)
-                    else workspace.bottomExtent=Math.max(Theme.size.PANEL_MIN,extent-p.y+start.y)
-                }
-                Rectangle { anchors.centerIn: parent; width: parent.vertical ? parent.width : Theme.line.HAIR
-                    height: parent.vertical ? Theme.line.HAIR : parent.height; color: Theme.colors.accent; visible: parent.pressed }
-            }
-        }
-        M.DropOutline { id: hint; z: 49 }
-        // R527: over a card, without Alt, a word on the key that makes it a tab, low in the card, out of the way of
-        // the outline's halves' meeting line; gone with Alt held (the whole card outlined says it).
-        Rectangle {
-            id: tabHint; objectName: "tabHint"; z: 51
-            readonly property var target: workspace.pendingTarget
-            readonly property var card: target && target.card ? workspace.panels.find(p=>p.panelId===target.anchor) : null
-            readonly property bool shown: workspace.draggedPanel!=="" && !!card && !root.altHeld
-            property rect place
-            onCardChanged: if(card) place=Qt.rect(card.x,card.y,card.width,card.height)
-            x: Math.round(place.x+(place.width-width)/2); y: Math.round(place.y+place.height-height-M.ControlMetrics.inset-Theme.layout.PAD)
-            width: hintText.implicitWidth+2*Theme.space.S; height: hintText.implicitHeight+2*Theme.space.XXS
-            radius: Theme.radius.CONTROL; color: Theme.colors.panel
-            border.color: Theme.colors.line; border.width: Theme.line.HAIR
-            visible: opacity>0
-            opacity: shown ? 1 : 0
-            Behavior on opacity { NumberAnimation { duration: Theme.reducedMotion ? 0 : Theme.motion.FAST } }
-            M.CopyLabel { id: hintText; anchors.centerIn: parent; text: L.altTabs; textStyle: "secondary"; color: Theme.colors.text2 }
-        }
-        Item {
-            // ui/dock_motion.py Reflow.paintEvent: where the card will fall, dashed, with its name.
-            id: dropZone; objectName: "dropZone"; z: 50
-            readonly property var target: workspace.dragTarget
-            readonly property bool shown: workspace.draggedPanel!=="" && target!==null && target.zone!=="floating" && !hint.shown && !workspace.landing
-            // The promise stands at its exact final rectangle; only the surrounding cards animate.
-            property rect lastArea
-            property bool animated: true
-            function jumpTo(r) { animated=false; lastArea=r; animated=true }
-            readonly property rect area: {
-                if(!shown) return lastArea
-                return workspace.previewRect(target)
-            }
-            onAreaChanged: if(shown) lastArea=area
-            visible: shown && opacity>0
-            opacity: shown ? 1 : 0
-            Behavior on opacity { NumberAnimation { duration: Theme.reducedMotion ? 0 : Theme.motion.FAST } }
-            x: area.x; y: area.y; width: area.width; height: area.height
-            Shape {
-                anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
-                ShapePath {
-                    // The neutral ground and border shared with the immediate outline: one place says «here».
-                    id: dropPath
-                    strokeColor: Theme.colors.card_line; strokeWidth: Theme.line.HAIR; strokeStyle: ShapePath.DashLine
-                    fillColor: Theme.colors.hover
-                    PathRectangle {
-                        x: dropPath.strokeWidth/2; y: x
-                        width: Math.max(0,dropZone.width-dropPath.strokeWidth)
-                        height: Math.max(0,dropZone.height-dropPath.strokeWidth)
-                        radius: Math.max(0,Theme.radius.CARD-dropPath.strokeWidth/2)
-                    }
-                }
-            }
-            M.CopyLabel { anchors.centerIn: parent; text: ghost.title; color: Theme.colors.text2 }
-        }
-        Repeater {
-            // Between two slices of a zone, the line that shares them out.
-            model: { const r=workspace.revision, list=[]; for(const zone of ["left","right","bottom"]) { const line=workspace.sliceList(zone); for(let i=0;i+1<line.length;i++) list.push({zone:zone,first:line[i],second:line[i+1]}) } return list }
-            MouseArea {
-                required property var modelData
-                objectName: "sliceHandle"
-                readonly property bool across: modelData.zone==="bottom"
-                readonly property rect one: workspace.sliceRect(modelData.zone,modelData.first)
-                x: across ? one.x+one.width : one.x; y: across ? one.y : one.y+one.height
-                width: across ? Theme.layout.GAP : one.width; height: across ? one.height : Theme.layout.GAP
-                cursorShape: across ? Qt.SplitHCursor : Qt.SplitVCursor; hoverEnabled: true; z: 40
-                property real start
-                property real a
-                property real b
-                onPressed: mouse => { workspace.settling=false; const p=mapToItem(workspace,mouse.x,mouse.y); start=across ? p.x : p.y; a=workspace.weights[modelData.first] || 1; b=workspace.weights[modelData.second] || 1 }
-                onPositionChanged: mouse => {
-                    if(!pressed) return
-                    const p=mapToItem(workspace,mouse.x,mouse.y), whole=workspace.slot(modelData.zone), line=workspace.sliceList(modelData.zone)
-                    const room=across ? whole.width : whole.height, sum=line.reduce((n,id)=>n+(workspace.weights[id] || 1),0)
-                    const moved=((across ? p.x : p.y)-start)*sum/Math.max(1,room), least=Theme.size.PANEL_MIN*sum/Math.max(1,room)
-                    const first=Math.max(least,Math.min(a+b-least,a+moved))
-                    const next=Object.assign({},workspace.weights); next[modelData.first]=first; next[modelData.second]=a+b-first; workspace.weights=next
-                }
-            }
-        }
-        M.Card { id: ghost; objectName: "cardLift"; property string sourceId: workspace.draggedPanel; titleShown: false
-            // The frame changes size; its content picture stays at natural size and is clipped.
-            visible: sourceId!==""; opacity: 0.94; clip: true; z: 51; color: Theme.colors.panel; border.color: Theme.colors.line
-            ShaderEffectSource { id: ghostPicture; parent: ghost; live: false; recursive: false
-                width: sourceItem ? sourceItem.width : 0
-                height: sourceItem ? sourceItem.height : 0
-                onScheduledUpdateCompleted: workspace.ghostReady=true }
-        }
-    }
-    Item {
-        id: filePage
-        objectName: "filePage"; visible: root.fileShown
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        anchors.fill: parent; anchors.leftMargin: Theme.layout.EDGE; anchors.rightMargin: Theme.layout.EDGE
-        anchors.topMargin: Theme.layout.GAP; anchors.bottomMargin: 0       // R645, as the cards
-        Loader { objectName: "filePartLoader"; anchors.fill: parent; source: root.partSources.file || "FallbackFile.qml" }
-    }
-    // R536 (Daniel: «le schede che si spostano devono superare le scritte al fondo»): the bar at the foot under the
-    // window's content, so a card carried, floating or docked low is drawn over its words, never under them (the
-    // window has no background item: below the content there is only its colour).
-    footer: RowLayout {
-        z: -1
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        // R645 (Daniel 15/11/2026: «il testo e i simboli fuori scheda vorrei che avessero margine sopra quanto ne hanno
-        // sotto»): a control's height and Theme.space.XS above and under it, and no gap over it (the cards end at its
-        // top): its signs 10 from the cards and 10 from the window's foot (until R645 19 and 10)
-        height: Theme.size.CONTROL+2*Theme.space.XS; spacing: Theme.space.XXS
-        // R486: as far from the window's side as the panels above and the bar's right end (Theme.layout.EDGE)
-        // R537 (study 38): a save told as Office and Blender do, in this bar: the tick of the checks when done, their
-        // stop sign for an error (in red, until its cross); the sentence of a save fades at its end (noticeFading).
-        readonly property string noticeKind: backend.error ? "" : shell.noticeKind
-        M.Icon { id: statusNoticeIcon; objectName: "statusNoticeIcon"; Layout.leftMargin: Theme.layout.EDGE; Layout.alignment: Qt.AlignVCenter
-            visible: parent.noticeKind==="done" || parent.noticeKind.startsWith("error")
-            name: parent.noticeKind.startsWith("error") ? "symbol:fail" : "symbol:ok"; dimDisabled: false
-            width: Theme.icon.CONTROL-2; height: width; opacity: statusHint.opacity }
-        M.CopyLabel { id: statusHint; objectName: "statusHint"; Layout.leftMargin: statusNoticeIcon.visible ? Theme.space.XS : Theme.layout.EDGE; Layout.alignment: Qt.AlignVCenter; text: backend.error || shell.notice || (["model","plant"].includes(root.phase) && !root.fileOpen ? (root.planItem && root.planItem.statusText!==undefined ? root.planItem.statusText : root.planItem && root.planItem.tool==="rectangle" ? L.drawHint : L.selectHint) : root.fileOpen ? "" : (backend.yearNote || ""))
-            textStyle: "secondary"; Layout.fillWidth: true; elide: Text.ElideRight
-            color: parent.noticeKind.startsWith("error") ? Theme.colors.danger : Theme.colors[spec.tone]
-            opacity: parent.noticeKind==="done" && shell.noticeFading ? 0 : 1
-            Behavior on opacity { NumberAnimation { duration: Theme.reducedMotion ? 0 : Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
-            // a sentence cut by a narrow window, whole under the pointer
-            HoverHandler { id: statusHintHover }
-            M.ToolTip { visible: statusHintHover.hovered && statusHint.truncated; text: statusHint.text } }
-        M.ProgressBar { objectName: "statusSaving"; visible: parent.noticeKind==="busy"; indeterminate: true
-            Layout.preferredWidth: 80; Layout.alignment: Qt.AlignVCenter }
-        M.Button { objectName: "statusSaveAs"; flat: true; text: L.saveAs; visible: parent.noticeKind==="error"; padding: Theme.space.S
-            onClicked: { shell.dismissNotice(); shell.trigger("save_as") } }
-        M.Button { objectName: "statusNoticeClose"; flat: true; iconName: "x"; tip: L.close; visible: parent.noticeKind.startsWith("error")
-            padding: Theme.space.S; onClicked: shell.dismissNotice() }
-        M.Button { objectName: "arrangeUndo"; flat: true; text: L.undo; visible: root.arrangeUndo!==null; padding: Theme.space.S; onClicked: root.undoArrange() }
-        // R598 (study 48): the one bar of the heavy jobs, the year among them (backend/work.py adopts its progress)
-        WorkBar { id: statusProgress; Layout.alignment: Qt.AlignVCenter }
-        // R623 (Daniel 15/11/2026: «togli da qua sotto in basso a destra i vari segnetti di to fix, to check, to know»):
-        // no counts of the checks in this bar; they are in the Checks panel (Ctrl+J, Ctrl+Shift+M, the panels' menu)
-        // ui/window.py: measure_label: what the selection measures. Where the pointer is went to the plan, by the
-        // scale (R484): here its width changed at every step of the pointer and moved the counts and the progress.
-        M.CopyLabel { objectName: "statusMeasure"; visible: text !== ""; textStyle: "secondary"
-            text: ["model","plant"].includes(root.phase) && !root.fileOpen && root.planItem && root.planItem.measureText!==undefined ? root.planItem.measureText : "" }
-        StatusButton { objectName: "statusPanelLeft"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "panel-left"; tip: shell.sideTip("left",workspace.edgeCards("left")); seen: workspace.has("left"); onClicked: workspace.toggleEdge("left")
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() } }
-        StatusButton { objectName: "statusPanelBottom"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "panel-bottom"; tip: shell.sideTip("bottom",workspace.edgeCards("bottom")); seen: workspace.has("bottom"); onClicked: workspace.toggleEdge("bottom")
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() } }
-        StatusButton { objectName: "statusPanelRight"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "panel-right"; tip: shell.sideTip("right",workspace.edgeCards("right")); seen: workspace.has("right"); onClicked: workspace.toggleEdge("right")
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() } }
-        StatusButton { id: statusHelpButton; objectName: "statusHelp"; Layout.preferredWidth: Theme.size.CONTROL; iconName: "circle-question-mark"; tip: L.help; onClicked: root.helpOpen=!root.helpOpen
-            TapHandler { acceptedButtons: Qt.RightButton; onTapped: panelMenu.open() }
-            M.Menu { id: panelMenu; y: -implicitHeight
-                M.MenuItem { text: L.project; onTriggered: workspace.togglePanel("project") }
-                M.MenuItem { text: L.properties; onTriggered: workspace.togglePanel("properties") }
-                M.MenuItem { text: L.checks; onTriggered: workspace.togglePanel("checks") }
-                M.MenuItem { text: L.restore; onTriggered: workspace.restore() }
-            }
-        }
-        M.Button { objectName: "statusMeridio"; text: L.meridio; flat: true; padding: Theme.space.M; onClicked: root.helpOpen=!root.helpOpen
-            // As wide as the button of the Widgets (78 px): the Row's own implicit width lags behind its label.
-            implicitWidth: Theme.icon.CONTROL+Theme.space.XS+meridioWord.implicitWidth+2*Theme.space.M
-            contentItem: Row { spacing: Theme.space.XS
-                Image { objectName: "statusMeridioIcon"; width: Theme.icon.CONTROL; height: width; anchors.verticalCenter: parent.verticalCenter
-                    sourceSize: Qt.size(width, height); fillMode: Image.PreserveAspectFit
-                    // R619: Meridio still, his solid faces (gui/backend/assistant.FigureImages)
-                    source: root.partSources.assistant ? "image://assistant/sticker" : mascotSource }
-                M.CopyLabel { id: meridioWord; text: L.meridio; textStyle: "secondary"; color: Theme.colors.text; anchors.verticalCenter: parent.verticalCenter }
-            }
-        }
-        Item { Layout.preferredWidth: Theme.space.L }
-    }
-    // R628 (Daniel 15/11/2026: «non mi piace il fatto che non sia utilizzabile meridio» with a window open; his choice:
-    // the windows stay inside the program and Meridio stays over them, usable): Meridio's stage (M.Stage), in Qt's
-    // overlay over the windows (Theme.stack.ASSISTANT) and under the menus and tooltips (POPUP); only his own surfaces
-    // take the pointer (his character, his bubble, R570's shields)
-    M.Stage {
-        id: assistantStage; objectName: "assistantStage"
-        parent: T.Overlay.overlay
-        z: Theme.stack.ASSISTANT
-    }
-    Item {
-        id: meridio; objectName: "meridio"; parent: assistantStage.contentItem
-        visible: !root.fileOpen && !root.partSources.assistant
-        Keys.onPressed: event => root.altPressed(event)
-        Keys.onReleased: event => root.altReleased(event)
-        x: Math.max(0,root.width-shell.metrics.rightWidth-width-Theme.space.XXL)
-        y: Math.max(0,root.height-shell.metrics.checksHeight-height-Theme.space.XXL)
-        width: Theme.icon.TILE*2; height: width; z: 100
-        Behavior on x { enabled: root.helpMoving; NumberAnimation { duration: Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
-        Behavior on y { enabled: root.helpMoving; NumberAnimation { duration: Theme.motion.SLOW; easing.type: Theme.motion.EASE } }
-        Image { anchors.fill: parent; source: mascotSource; sourceSize.width: width*Screen.devicePixelRatio; sourceSize.height: height*Screen.devicePixelRatio }
-        MouseArea { anchors.fill: parent; drag.target: meridio; drag.minimumX: 0; drag.maximumX: root.width-meridio.width
-            drag.minimumY: 0; drag.maximumY: root.height-meridio.height; cursorShape: Qt.SizeAllCursor
-            onClicked: root.helpOpen=!root.helpOpen }
-        Accessible.role: Accessible.Button; Accessible.name: L.meridio
-        M.Card {
-            visible: root.helpOpen; title: L.guide; closable: true; onClosed: root.helpOpen=false
-            width: Theme.size.BUBBLE_MIN_WIDTH; height: Theme.size.BUBBLE_MIN_HEIGHT
-            x: Math.max(-meridio.x,Math.min(-width-Theme.space.M,root.width-meridio.x-width))
-            y: Math.max(-meridio.y,Math.min(0,root.height-meridio.y-height))
-            M.ReadableText { anchors.fill: parent; text: shell.helpText(root.phase); wrapMode: Text.WordWrap; textStyle: "description" }
-        }
-    }
-    Loader {
-        // Above header, pages and footer (R612: Meridio «finisce dietro la barra degli strumenti»), and since R628 over
-        // the windows too: on Meridio's stage, in Qt's overlay, under the menus and tooltips. Not a full-window item of
-        // the overlay itself: there it would take the presses that close a popup (D05, D07), and a modal window would
-        // take his. The host and its layer are plain items, which take no press; only his surfaces do.
-        parent: assistantStage.contentItem
-        // visible even with File open: the host decides (the tour is hosted there, the character is not, R21 F6c)
-        anchors.fill: parent; source: root.partSources.assistant || ""
-        onLoaded: {
-            item.workbench=root
-            item.width=Qt.binding(()=>root.width)
-            item.height=Qt.binding(()=>root.height)
-        }
-    }
-    CommandDialogs { anchors.fill: parent }
-    Item {
-        id: fileVeil; objectName: "fileTransition"; parent: T.Overlay.overlay
-        x: 0; y: root.fileMotionTop; width: root.width; height: root.height-y-root.fileMotionBottom
-        property bool running: false
-        property real direction: 1
-        property real t: 0
-        readonly property real shown: 1 - Math.pow(1 - t, 3)
-        property int waitFrames: 0
-        property real lastFrame: 0
-        visible: running
-        z: Theme.stack.TRANSITION; clip: true
-        Rectangle {
-            // the window's ground over the new page, fading out: the page fades in
-            width: fileVeil.width; height: fileVeil.height
-            color: Theme.colors.window
-            opacity: 1-fileVeil.shown
-        }
-        Connections {
-            target: fileVeil.visible ? root : null
-            function onFrameSwapped() {
-                const now = Date.now()
-                if (fileVeil.waitFrames > 0) { fileVeil.waitFrames--; fileVeil.lastFrame = now; root.requestUpdate(); return }
-                const step = Math.min((now - fileVeil.lastFrame) / Theme.motion.FAST, .12)
-                fileVeil.lastFrame = now
-                fileVeil.t = Math.min(1, fileVeil.t + Math.max(step, .02))
-                if (fileVeil.t >= 1) fileVeil.running = false
-            }
-        }
-    }
-    MouseArea {
-        id: helpPicker; parent: T.Overlay.overlay; anchors.fill: parent; z: Theme.stack.PICKER
-        visible: false; cursorShape: Qt.WhatsThisCursor
-        onClicked: mouse => { visible=false; root.helpAt(mouse.x,mouse.y) }
-        Keys.onEscapePressed: visible=false
-    }
+    PanelButton { id: statusPanelLeft; objectName: "statusPanelLeft"; position: 0
+        available: !!bar.workspace && (bar.workspace.has("left") || bar.workspace.edgeCards("left").titles.length > 0)
+        iconName: "panel-left"; tip: bar.workspace ? bar.shell.sideTip("left", bar.workspace.edgeCards("left")) : ""
+        seen: !!bar.workspace && bar.workspace.has("left"); onClicked: bar.workspace.toggleEdge("left") }
+    PanelButton { id: statusPanelBottom; objectName: "statusPanelBottom"; position: 1
+        available: !!bar.workspace && (bar.workspace.has("bottom") || bar.workspace.edgeCards("bottom").titles.length > 0)
+        iconName: "panel-bottom"; tip: bar.workspace ? bar.shell.sideTip("bottom", bar.workspace.edgeCards("bottom")) : ""
+        seen: !!bar.workspace && bar.workspace.has("bottom"); onClicked: bar.workspace.toggleEdge("bottom") }
+    PanelButton { id: statusPanelRight; objectName: "statusPanelRight"; position: 2
+        available: !!bar.workspace && (bar.workspace.has("right") || bar.workspace.edgeCards("right").titles.length > 0)
+        iconName: "panel-right"; tip: bar.workspace ? bar.shell.sideTip("right", bar.workspace.edgeCards("right")) : ""
+        seen: !!bar.workspace && bar.workspace.has("right"); onClicked: bar.workspace.toggleEdge("right") }
+    RowLayout { id: extraButtons; objectName: "statusButtons"; spacing: bar.spacing
+        x: bar.panelStart + 3 * bar.step; anchors.verticalCenter: parent.verticalCenter }
```

<!-- Controls/TreeBranch.qml -->
### Controls/TreeBranch.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Table.qml
+++ Controls/TreeBranch.qml
@@ -2 +1,0 @@
-import QtQuick.Controls as C
@@ -4 +2,0 @@
-import QtQuick.Templates as T
@@ -6,22 +4,2 @@
-// r23-tabelle (F5): the one table of the Quick interface, in place of PlantTable (the strings of Impianto),
-// VirtualResultTable and CommonResultTable (the results) and the delegate of the comparison written in CommandDialogs.
-//
-// columns: [{key, title, unit, numeric, weight, minWidth, chars, wrap, sortable, sortKey}]
-//   a column is at least `minWidth` px wide (or `chars` characters of the body text, 8 when neither is given) and takes
-//   its `weight` of the room left; when the minimums do not fit, the table scrolls sideways and only the columns in
-//   view are made (the annual matrices of 366 days). A text too long ends with dots and is whole in the tooltip;
-//   `wrap: true` lets it go on more lines instead (the row grows with the cells in view).
-// model: a JS array of objects, or a live model (QAbstractListModel, ListModel: the columns' keys are its roles; it
-//   sorts itself); rows are made only while in view (ListView, reuseItems).
-// sorting: a click on a `sortable` heading sorts by it, a second click turns the order; `sortKey` reads another field
-//   (the raw number behind a formatted text).
-// selection (docs/quick/regole.md, R529): with selectionMode "multiple" a click starts again with that row, Shift+click
-//   adds, Ctrl+click toggles; "single" (the default) keeps one row; "none" none. Indices are always of the model.
-// variant: "card" (on a card) or "view" (on the ground of a view: the results).
-// The bar keeps its lane (R520, `room`), the rows dissolve under heading and total (EdgeFades), the ends rebound
-// (M.ScrollBar's Rebound).
-// framed: the table in its own outline, Theme.radius.CONTROL round, as a list (R555, Daniel 14/11/2026: «agli angoli
-//   arrotondati manca il contorno, i due in alto (l'intestazione ci dipinge sopra) e quello in basso a sinistra (le righe
-//   ci dipingono sopra)»): the outline is drawn above heading, rows, fades and total, and the square corners outside
-//   its arcs are painted in `outside`, the ground the table stands on, so nothing inside shows past the round corners
-//   whatever is chosen, hovered or scrolled under them.
+
+// A single silhouette, also where an intermediate twig meets the continuing stem.
@@ -29,19 +7,15 @@
-    id: root
-    property var columns: []
-    property var model: []
-    property int currentIndex: -1
-    property var selection: []
-    property string selectionMode: "single"
-    // a row is chosen at the press (the Widgets lists); false: at the tap, when choosing reshapes what is around the
-    // table (the strings: «Stringa scelta» opens above it) and would take the drag that scrolls it away
-    property bool selectOnPress: true
-    property string variant: "card"
-    property bool framed: false
-    // the first opaque ground above the table (a card, a dialog's window, a page)
-    property color outside: _groundAbove()
-    function _groundAbove() {
-        const revision = Theme.revision
-        for (let up = root.parent; up; up = up.parent) {
-            const own = up.background !== undefined && up.background !== null ? up.background.color : undefined
-            if (own !== undefined && own.a > .99) return own
-            if (up.color !== undefined && up.color.a > .99) return up.color
+    id: branch
+    objectName: "treeBranch"
+    required property bool twig
+    required property bool last
+    required property color ink
+    readonly property real line: ControlMetrics.branchLine
+    readonly property real bend: Theme.radius.CARD
+    implicitWidth: bend + line / 2
+    readonly property real dpr: Screen.devicePixelRatio
+    readonly property point origin: {
+        // A scrolling contentItem, a reused delegate and a moved panel all shift the pixel grid.
+        let left = 0, top = 0
+        for (let item = branch; item; item = item.parent) {
+            left += item.x
+            top += item.y
@@ -49 +23 @@
-        return Theme.colors.panel
+        return Qt.point(left, top)
@@ -51,35 +25,5 @@
-    property int sortColumn: -1
-    property bool sortAscending: true
-    property var total: null
-    // one line under the rows in place of the totals per column (the strings: how many, the modules left out)
-    property string summary: ""
-    property real rowHeight: Theme.size.NAV
-    // the cell drawn strong (the best of a comparison): a function (row, column) -> bool
-    property var emphasis: null
-    property string emptyTitle: ""
-    property string emptyDescription: ""
-    property string emptyActionText: ""
-    // names for the tests and the tools: the view, a row (+ model index), a cell (+ row-column), heading and total
-    property string viewName: "tableView"
-    property string rowName: ""
-    property string cellName: ""
-    property string headerName: "tableHeader"
-    property string totalName: "tableTotal"
-    readonly property alias view: rows
-    // the rows made ahead of the ones in view, in the background (ListView's cacheBuffer); 0 for a table that a section
-    // makes and takes away at once (Settings > Keyboard): a row still being made when the table goes is a warning
-    property alias cacheBuffer: rows.cacheBuffer
-    readonly property int count: rows.count
-    readonly property color ground: variant === "view" ? Theme.colors.view : Theme.colors.card
-    // a heading of one line when no column has a unit (the shortcuts): the line of the units would stand empty
-    readonly property bool unitRow: columns.some(col => (col.unit || "") !== "")
-    signal rowActivated(int index)
-    signal rowDoubleClicked(int index)
-    signal emptyTriggered()
-    implicitWidth: Theme.size.READING
-    implicitHeight: Theme.size.NAV * 8
-    // R631, R601: the height that shows every row, for a table laid in a page that already scrolls (a section of a
-    // panel): it takes this and never scrolls inside it. At least a row each (the rows not made yet have no height).
-    readonly property real wholeHeight: rows.count ? header.height + Math.max(rows.contentHeight, rows.count * rowHeight) + footer.height : implicitHeight
-    activeFocusOnTab: true
-    Accessible.role: Accessible.Table
+    readonly property real topPx: Math.round(origin.y * dpr)
+    readonly property real bottomPx: Math.round((origin.y + height) * dpr)
+    readonly property real middle: (topPx + bottomPx) / (2 * dpr) - origin.y
+    readonly property real base: middle + line / 2
+    readonly property real tangent: middle - bend
@@ -87,37 +31,10 @@
-    property alias cellCopy: cellCommands
-    property string frozenCell: ""
-    property string frozenRows: ""
-    TextActions { id: cellCommands; readOnly: true; wholeText: root.frozenCell }
-    TextActions { id: rowCommands; target: root; popup: valueMenu; readOnly: true; wholeText: root.frozenRows
-        canSelectAllOverride: root.selectionMode === "multiple" && root.count > (root.selection.length || (root.currentIndex >= 0 ? 1 : 0))
-        selectAllHandler: () => root.selection = Array.from({length:root.count}, (_,i)=>root.sourceOf(i)) }
-    function modelRow(index) {
-        return !live ? rowsOf[index] : typeof model.get === "function" ? model.get(index) : textEditing.modelRow(model, index)
-    }
-    function quoted(value) {
-        const t = String(value)
-        return /[\t\n\r"]/.test(t) ? '"' + t.replace(/"/g, '""') + '"' : t
-    }
-    function selectedText() {
-        const result = [columns.map(c => quoted((c.title || "") + (c.unit ? " (" + c.unit + ")" : ""))).join("\t")]
-        for (let display = 0; display < count; ++display) {
-            const source = sourceOf(display)
-            if (isSelected(source)) result.push(columns.map(c => quoted(cell(modelRow(source), c))).join("\t"))
-        }
-        return result.length > 1 ? result.join("\n") : ""
-    }
-    function copyRows() { frozenRows = selectedText(); rowCommands.execute("copy") }
-    function freezeCell(source, column) {
-        const col = columns[column]
-        frozenCell = col ? cell(modelRow(source), col) + (col.unit ? " " + col.unit : "") : ""
-        frozenRows = selectedText()
-    }
-    Menu {
-        id: valueMenu
-        onAboutToShow: { rowCommands.begin(); textEditing.activateMenu(rowCommands, valueMenu) }
-        onClosed: { textEditing.deactivateMenu(valueMenu); rowCommands.end() }
-        readonly property bool targetAvailable: root.visible && root.enabled
-        onTargetAvailableChanged: if (!targetAvailable) close()
-        MenuItem { text: textEditing.labels.cell; enabled: cellCommands.allowed("copy"); onTriggered: cellCommands.execute("copy") }
-        MenuItem { text: textEditing.labels.rows; enabled: rowCommands.allowed("copy"); onTriggered: rowCommands.execute("copy") }
-        MenuItem { text: textEditing.labels.selectAll; enabled: rowCommands.allowed("selectAll"); onTriggered: rowCommands.execute("selectAll") }
+    function contour(top, bottom) {
+        const w = line, outer = implicitWidth, inner = outer - w
+        if (!twig) return "M0 " + top + "H" + w + "V" + bottom + "H0Z"
+        // Concentric quarter circles end at their common centre's x: no horizontal tail.
+        let path = "M0 " + top + "H" + w + "V" + tangent
+                 + "A" + inner + " " + inner + " 0 0 0 " + outer + " " + (base - w)
+                 + "V" + base + "A" + outer + " " + outer + " 0 0 1 "
+        if (last) return path + "0 " + tangent + "Z"
+        const join = tangent + Math.sqrt(w * (2 * outer - w))
+        return path + w + " " + join + "V" + bottom + "H0Z"
@@ -126,3 +43,3 @@
-    // ---- columns: widths, lefts, the ones in view
-    function _minWidth(col) {
-        return col.minWidth !== undefined ? col.minWidth : (col.chars || 8) * Theme.type.BODY * 0.62 + 2 * Theme.space.M
+    Loader {
+        anchors.fill: parent
+        sourceComponent: GraphicsInfo.api === GraphicsInfo.Software ? softwareContour : rasterContour
@@ -130,152 +47,8 @@
-    readonly property real available: Math.max(0, width - tableBar.room)
-    readonly property var widths: {
-        const mins = columns.map(col => _minWidth(col))
-        const least = mins.reduce((a, b) => a + b, 0)
-        const weights = columns.map(col => col.weight || 1)
-        const sum = Math.max(1e-6, weights.reduce((a, b) => a + b, 0))
-        const extra = Math.max(0, available - least)
-        return mins.map((m, i) => m + extra * weights[i] / sum)
-    }
-    readonly property var lefts: {
-        let x = 0
-        const out = []
-        for (const w of widths) { out.push(x); x += w }
-        out.push(x)
-        return out
-    }
-    readonly property real contentWidth: Math.max(available, lefts[lefts.length - 1] || 0)
-    function columnWidth(index) { return widths[index] || 0 }
-    function columnLeft(index) { return lefts[index] || 0 }
-    readonly property int firstColumn: {
-        const x = rows.contentX
-        let i = 0
-        while (i < columns.length - 1 && lefts[i + 1] <= x) i++
-        return i
-    }
-    // a fixed number of cells per row while the width stays (the Repeater is not made again at each column scrolled)
-    readonly property int columnsInView: {
-        if (!columns.length) return 0
-        const narrowest = Math.max(1, Math.min.apply(null, widths))
-        return Math.min(columns.length, Math.ceil(available / narrowest) + 1)
-    }
-    function cell(row, column) {
-        const value = row && column ? row[column.key] : undefined
-        return value === undefined || value === null ? "" : String(value)
-    }
-
-    // ---- order (sorting) and selection, in model indices
-    readonly property bool live: model !== null && model !== undefined && typeof model === "object" && model.length === undefined
-    readonly property var rowsOf: !live && model && model.length !== undefined ? model : []
-    readonly property var order: {
-        const n = rowsOf.length
-        const out = Array.from({length: n}, (_, i) => i)
-        const col = columns[sortColumn]
-        if (!col || col.sortable !== true) return out
-        const key = col.sortKey || col.key, sign = sortAscending ? 1 : -1
-        out.sort((a, b) => {
-            const x = rowsOf[a] ? rowsOf[a][key] : null, y = rowsOf[b] ? rowsOf[b][key] : null
-            if (x === y) return a - b
-            if (x === null || x === undefined) return 1
-            if (y === null || y === undefined) return -1
-            const c = typeof x === "number" && typeof y === "number" ? x - y
-                    : String(x).localeCompare(String(y), Qt.locale().name, {numeric: true})
-            return c === 0 ? a - b : sign * c
-        })
-        return out
-    }
-    function sortBy(index) {
-        if (index === sortColumn) sortAscending = !sortAscending
-        else { sortColumn = index; sortAscending = true }
-    }
-    function isSelected(index) {
-        if (index < 0) return false
-        return selectionMode === "multiple" ? selection.indexOf(index) >= 0 || (selection.length === 0 && index === currentIndex)
-                                            : selectionMode === "single" && index === currentIndex
-    }
-    function displayOf(index) { return live ? index : order.indexOf(index) }
-    function sourceOf(at) { return live ? at : order[at] }
-    function select(index, modifiers) {
-        if (index < 0 || index >= rows.count || selectionMode === "none") return
-        const mods = modifiers || Qt.NoModifier
-        if (selectionMode === "multiple" && (mods & (Qt.ControlModifier | Qt.ShiftModifier))) {
-            const next = selection.length ? selection.slice() : (currentIndex >= 0 ? [currentIndex] : [])
-            const own = next.indexOf(index)
-            if (mods & Qt.ControlModifier) { if (own >= 0) next.splice(own, 1); else next.push(index) }
-            else if (own < 0) next.push(index)
-            selection = next
-        } else {
-            selection = selectionMode === "multiple" ? [index] : []
-        }
-        currentIndex = index
-        rowActivated(index)
-    }
-    function step(delta) {
-        if (!rows.count) return
-        const here = currentIndex >= 0 ? displayOf(currentIndex) : -1
-        select(sourceOf(Math.max(0, Math.min(rows.count - 1, here + delta))))
-    }
-    onCurrentIndexChanged: if (currentIndex >= 0) {
-        const at = displayOf(currentIndex)
-        if (at >= 0) rows.positionViewAtIndex(at, ListView.Contain)
-    }
-    Keys.onShortcutOverride: event => { event.accepted = event.matches(StandardKey.Copy) || event.matches(StandardKey.SelectAll) }
-    Keys.onPressed: event => {
-        if (event.matches(StandardKey.Copy)) { copyRows(); event.accepted = true; return }
-        if (event.matches(StandardKey.SelectAll)) {
-            if (selectionMode === "multiple") selection = Array.from({length:count}, (_,i)=>sourceOf(i)); event.accepted = true; return
-        }
-        if (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier))) {
-            freezeCell(currentIndex, 0); valueMenu.popup(root, 0, header.height); event.accepted = true; return
-        }
-        if (event.key === Qt.Key_Home) { if (rows.count) select(sourceOf(0)); event.accepted = true }
-        else if (event.key === Qt.Key_End) { if (rows.count) select(sourceOf(rows.count - 1)); event.accepted = true }
-    }
-    Keys.onDownPressed: step(1)
-    Keys.onUpPressed: step(-1)
-    Keys.onReturnPressed: if (currentIndex >= 0) rowActivated(currentIndex)
-
-    // ---- one tooltip for every text cut short (a ToolTip in each cell would be a popup per cell)
-    property Item _tipCell: null
-    ToolTip { parent: root._tipCell || root; visible: root._tipCell !== null && root._tipCell.truncated === true
-        text: root._tipCell ? root._tipCell.text : "" }
-
-    Rectangle { anchors.fill: parent; color: root.ground; visible: root.variant === "view" || root.framed
-        radius: root.framed ? Theme.radius.CONTROL : 0 }
-
-    component Cell: Label {
-        id: cellText
-        required property int column
-        property bool headed: false
-        readonly property var spec: root.columns[column] || ({})
-        x: root.columnLeft(column) - (headed ? rows.contentX : 0)
-        width: root.columnWidth(column)
-        visible: column < root.columns.length
-        leftPadding: Theme.space.M
-        rightPadding: Theme.space.M
-        horizontalAlignment: spec.numeric ? Text.AlignRight : Text.AlignLeft
-        wrapMode: spec.wrap ? Text.Wrap : Text.NoWrap
-        elide: spec.wrap ? Text.ElideNone : Text.ElideRight
-        HoverHandler { onHoveredChanged: if (hovered) root._tipCell = cellText; else if (root._tipCell === cellText) root._tipCell = null }
-    }
-
-    Rectangle { id: header; objectName: root.headerName; width: parent.width
-        height: root.unitRow ? Theme.size.NAV + Theme.text.caption.size + Theme.space.XS : Theme.size.NAV
-        color: Theme.colors.field; visible: rows.count > 0; clip: true
-        readonly property real contentX: rows.contentX
-        Repeater { model: root.columnsInView
-            Item { id: heading; required property int index
-                readonly property int column: root.firstColumn + index
-                readonly property var spec: root.columns[column] || ({})
-                readonly property bool sortable: spec.sortable === true
-                readonly property bool sorted: sortable && root.sortColumn === column
-                x: root.columnLeft(column) - rows.contentX; width: root.columnWidth(column); height: header.height
-                visible: column < root.columns.length
-                Column { id: titles; y: root.unitRow ? Theme.space.S : Math.round((header.height - height) / 2); width: parent.width
-                    Cell { column: heading.column; headed: true; x: 0; text: heading.spec.title || ""; textStyle: "secondary"
-                        rightPadding: Theme.space.M + (heading.sorted ? Theme.space.L : 0) }
-                    Cell { column: heading.column; headed: true; x: 0; text: heading.spec.unit || ""; textStyle: "caption"; visible: root.unitRow }
-                }
-                Arrow { visible: heading.sorted; direction: root.sortAscending ? "up" : "down"; width: Theme.icon.CONTROL; height: Theme.icon.CONTROL     // R592
-                    anchors.right: parent.right; anchors.rightMargin: Theme.space.S; y: titles.y }
-                TapHandler { enabled: heading.sortable; onTapped: root.sortBy(heading.column) }
-                HoverHandler { enabled: heading.sortable; cursorShape: Qt.PointingHandCursor }
+    Component {
+        id: softwareContour
+        Shape {
+            preferredRendererType: Shape.CurveRenderer
+            ShapePath {
+                strokeColor: "transparent"
+                fillColor: branch.ink
+                PathSvg { path: branch.contour(0, branch.height) }
@@ -285,38 +58,19 @@
-    ListView { id: rows; objectName: root.viewName; anchors.top: header.bottom; anchors.bottom: footer.top; width: parent.width; clip: true
-        model: root.live ? root.model : root.order.length; reuseItems: true
-        contentWidth: root.contentWidth
-        flickableDirection: Flickable.AutoFlickIfNeeded
-        boundsBehavior: Flickable.StopAtBounds
-        delegate: Rectangle { id: row; required property int index; required property var model
-            C.ContextMenu.menu: valueMenu
-            C.ContextMenu.onRequested: position => {
-                root.forceActiveFocus(Qt.PopupFocusReason)
-                let column = 0
-                while (column + 1 < root.columns.length && root.columnLeft(column + 1) <= position.x) ++column
-                root.freezeCell(row.source, column)
-            }
-            readonly property int source: root.live ? index : root.order[index] === undefined ? -1 : root.order[index]
-            readonly property var rowData: root.live ? model : source >= 0 ? root.rowsOf[source] : null
-            objectName: root.rowName ? root.rowName + source : ""
-            width: root.contentWidth
-            height: Math.max(root.rowHeight, cells.tallest + Theme.space.S)
-            color: root.isSelected(source) ? Theme.colors.select_bg : hover.hovered ? Theme.colors.hover : "transparent"
-            Accessible.role: Accessible.Row
-            Accessible.selected: root.isSelected(source)
-            Accessible.name: root.columns.map(col => root.cell(rowData, col)).join(", ")
-            Item { id: cells; anchors.fill: parent
-                property real tallest: 0
-                function measure() {
-                    let h = 0
-                    for (const c of children) if (c.visible && c.spec && c.spec.wrap) h = Math.max(h, c.implicitHeight)
-                    tallest = h
-                }
-                Repeater { model: root.columnsInView
-                    Cell { required property int index
-                        column: root.firstColumn + index
-                        objectName: root.cellName ? root.cellName + row.source + "-" + column : ""
-                        height: parent.height; verticalAlignment: Text.AlignVCenter
-                        text: root.cell(row.rowData, spec)
-                        textStyle: typeof root.emphasis === "function" && row.rowData && root.emphasis(row.rowData, spec) ? "strong" : "body"
-                        onImplicitHeightChanged: cells.measure()
-                    }
+    Component {
+        id: rasterContour
+        Item {
+            Image {
+                // Use the physical pixel grid and one transparent column at either side.
+                readonly property real leftPx: Math.floor(branch.origin.x * branch.dpr) - 1
+                readonly property int pixelsWide: Math.ceil((branch.origin.x + branch.width) * branch.dpr) - leftPx + 1
+                readonly property int pixelsHigh: Math.max(1, branch.bottomPx - branch.topPx)
+                x: leftPx / branch.dpr - branch.origin.x
+                y: branch.topPx / branch.dpr - branch.origin.y
+                width: pixelsWide / branch.dpr
+                height: pixelsHigh / branch.dpr
+                smooth: false
+                source: {
+                    if (branch.height <= 0) return ""
+                    const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + pixelsWide + '" height="' + pixelsHigh
+                              + '" viewBox="' + x + ' ' + y + ' ' + width + ' ' + height
+                              + '"><path fill="' + branch.ink + '" d="' + branch.contour(y, y + height) + '"/></svg>'
+                    return "data:image/svg+xml," + encodeURIComponent(svg)
@@ -325,28 +78,0 @@
-            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: Theme.line.HAIR; color: Theme.colors.line_soft }
-            HoverHandler { id: hover }
-            TapHandler { id: tap
-                // the row is chosen at the press, as the Widgets lists do (test_fidelity), with the press's modifiers;
-                // at the tap when selectOnPress is false
-                onPressedChanged: if (pressed) {
-                    root.forceActiveFocus(Qt.MouseFocusReason)
-                    if (root.selectOnPress) root.select(row.source, tap.point.modifiers)
-                }
-                onTapped: if (!root.selectOnPress) root.select(row.source, tap.point.modifiers)
-                onDoubleTapped: root.rowDoubleClicked(row.source)
-            }
-        }
-        T.ScrollBar.vertical: ScrollBar { id: tableBar; fades: false }
-        T.ScrollBar.horizontal: ScrollBar { fades: false }
-    }
-    EdgeFades { flickable: rows; barRoom: tableBar.room }
-    Rectangle { id: footer; objectName: root.totalName; anchors.bottom: parent.bottom; width: parent.width; clip: true
-        height: (root.total || root.summary) && rows.count ? root.rowHeight : 0; visible: height > 0; color: Theme.colors.field
-        readonly property real contentX: rows.contentX
-        Label { id: summaryText; visible: root.summary !== ""; width: root.available; height: parent.height; leftPadding: Theme.space.M
-            rightPadding: Theme.space.M; verticalAlignment: Text.AlignVCenter; textStyle: "strong"; text: root.summary; elide: Text.ElideRight
-            HoverHandler { onHoveredChanged: if (hovered) root._tipCell = summaryText; else if (root._tipCell === summaryText) root._tipCell = null } }
-        Repeater { model: root.summary ? 0 : root.columnsInView
-            Cell { required property int index
-                column: root.firstColumn + index; headed: true
-                height: parent.height; verticalAlignment: Text.AlignVCenter
-                textStyle: "strong"; text: root.total ? root.cell(root.total, spec) : "" }
@@ -355,16 +80,0 @@
-    EmptyState { anchors.fill: parent; visible: rows.count === 0; title: root.emptyTitle; description: root.emptyDescription
-        actionText: root.emptyActionText; onTriggered: root.emptyTriggered() }
-    // framed: the four square corners outside the round ones, in the ground outside, then the outline over everything
-    Shape { id: corners; objectName: "tableCorners"; anchors.fill: parent; z: 20; visible: root.framed
-        preferredRendererType: Shape.CurveRenderer
-        readonly property real r: Theme.radius.CONTROL
-        ShapePath { strokeWidth: -1; fillColor: root.outside; fillRule: ShapePath.OddEvenFill
-            PathSvg { readonly property real w: root.width
-                readonly property real h: root.height
-                readonly property real r: corners.r
-                path: `M0,0 H${w} V${h} H0 Z M${r},0 H${w - r} A${r},${r} 0 0 1 ${w},${r} V${h - r} A${r},${r} 0 0 1 ${w - r},${h}`
-                      + ` H${r} A${r},${r} 0 0 1 0,${h - r} V${r} A${r},${r} 0 0 1 ${r},0 Z` }
-        }
-    }
-    Rectangle { objectName: "tableFrame"; anchors.fill: parent; z: 21; visible: root.framed; color: "transparent"
-        radius: Theme.radius.CONTROL; border.width: Theme.line.HAIR; border.color: Theme.colors.line }
```

<!-- Controls/Highlight.qml -->
### Controls/Highlight.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Controls/Highlight.qml
+++ Controls/Highlight.qml
@@ -23 +23,2 @@
-    // kept while active; otherwise it goes after Theme.highlight.HOLD
+    // kept while active; otherwise it goes after `hold`: Theme.highlight.HOLD, shorter for a confirmation that
+    // leaves nothing lit (DataTable's copy)
@@ -24,0 +26 @@
+    property int hold: Theme.highlight.HOLD
@@ -58 +60 @@
-    Timer { interval: Theme.highlight.HOLD; running: root.active && !root.persistent; onTriggered: root.active = false }
+    Timer { interval: root.hold; running: root.active && !root.persistent; onTriggered: root.active = false }
```

<!-- Dialogs/McpReview.qml -->
### Dialogs/McpReview.qml

```diff
--- src/meridiana/gui/qml/Meridiana/Dialogs/DialogLayer.qml
+++ Dialogs/McpReview.qml
@@ -1,0 +2 @@
+import QtQuick.Layouts
@@ -3,4 +3,0 @@
-import Casa.Catalog
-import Casa.File as F
-import QtQuick.Dialogs
-import Casa.Theme
@@ -8 +5,6 @@
-Item {
+// The assistant's request (gui/casa/mcp_review.py, WindowReview): Meridiana's mcpReview window of the DialogLayer
+// with the answers of the common review. No is the button with the focus: Return, Esc, the close and the time
+// running out refuse. Yes is the action at the left. «Allow for this session» is a box of its own, empty each time,
+// ticked on purpose before Yes (review B3 of 11/12/2026: a click meant for Yes gave the trust). The text is plain:
+// the document's values are quoted and their control characters shown (review_text).
+M.Dialog {
@@ -10,14 +12,16 @@
-    anchors.fill: parent
-    z: Theme.stack.DIALOG          // R616: over the views (design.Stack); its windows stand in Qt's overlay (R628)
-    property var dialogsBackend: filesDialogsBackend
-    F.ProjectFilePicker { backend: filesBackend }
-    M.Dialog {
-        objectName: "mcpReview"
-        title: shellTasks.mcpReview.title || ""
-        visible: title !== ""
-        implicitWidth: M.ControlMetrics.dialogSize.dxf.width
-        acceptText: shellTasks.mcpReview.accept || ""
-        rejectText: root.dialogsBackend.labels.cancel
-        acceptOnReturn: false
-        onAccepted: shellTasks.confirmMcp(true)
-        onRejected: shellTasks.confirmMcp(false)
+    property var review: null
+    readonly property var texts: review ? review.texts : ({})
+    objectName: "mcpReview"
+    title: texts.title || ""
+    subtitle: texts.note || ""
+    visible: review !== null && review.shown
+    onVisibleChanged: trust.checked = false
+    implicitWidth: M.ControlMetrics.dialogSize.message.width
+    acceptText: texts.no || ""
+    rejectText: ""
+    actions: [{text: texts.yes || ""}]
+    onActionTriggered: review.answer(trust.visible && trust.checked ? "session" : "yes")
+    onAccepted: if (review) review.answer("no")
+    onRejected: if (review) review.answer("no")
+    ColumnLayout {
+        spacing: M.ControlMetrics.dialogGap
@@ -25,2 +29,3 @@
-            width: parent.width
-            text: shellTasks.mcpReview.text || ""
+            objectName: "mcpReviewText"
+            Layout.fillWidth: true
+            text: root.texts.body || ""
@@ -30,29 +35,5 @@
-    }
-    Connections { target: fileCatalogBackend; function onImportRequested(kind) { productFile.nameFilters = kind === 'modules' ? ['PVsyst (*.pan *.PAN)'] : ['PVsyst (*.ond *.OND)']; productFile.open() } }
-    FileDialog { id: productFile; onAccepted: fileCatalogBackend.readProduct(selectedFile.toString()) }
-    // R586: the file's windows are the common window (DialogWindow, M.Dialog), centred and modal
-    DialogWindow {
-        id: dialog
-        objectName: "fileDialogOverlay"
-        backend: root.dialogsBackend
-        visible: filePart.dialogVisible
-        onClosed: if (filePart.dialogVisible) { dialogsBackend.cancel(); filePart.dismissDialog() }
-    }
-    M.Dialog {
-        objectName: "fileCatalogDialog"
-        implicitWidth: M.ControlMetrics.dialogWidth.page; implicitHeight: M.ControlMetrics.dialogSize.fileCatalog.height
-        bodyScrolls: false
-        title: fileCatalogBackend.texts.title || ""
-        visible: filePart.catalogVisible
-        rejectText: filesDialogsBackend.labels.cancel
-        acceptText: filePart.catalogChoosing ? fileCatalogBackend.texts.choose : ""
-        acceptEnabled: filePart.catalogChoosing && fileCatalogBackend.canChoose
-        acceptOnReturn: false
-        acceptCheck: () => { fileCatalogBackend.choose(); return false }
-        onClosed: filePart.closeCatalog()
-        Loader {
-            active: filePart.catalogVisible
-            sourceComponent: CatalogPage {
-                backend: fileCatalogBackend
-                embedded: filePart.catalogChoosing; windowButtons: true; showChoose: false
-            }
+        M.CheckBox {
+            id: trust
+            objectName: "mcpTrust"
+            visible: (root.texts.session || "") !== ""
+            text: root.texts.session || ""
@@ -61,105 +41,0 @@
-    Connections {
-        target: filePart
-        function onLogoRequested() { logoFile.open() }
-        function onExportRequested() { exportReport.open() }
-    }
-    Connections {
-        target: filesActions
-        function onExportIfcRequested() { exportIfc.open() }
-        function onExportDxfRequested() { exportDxf.open() }
-        function onExportPvVariantRequested() { exportPvConfirmation.open() }
-        function onImportPvRequested() { importPv.open() }
-        function onImportPvPreviewReady() { importPvPreview.open() }
-    }
-    FileDialog {
-        id: exportIfc; title: filesActions.labels.exporting; fileMode: FileDialog.SaveFile
-        // R513: the plan as a DXF beside the two IFC
-        // r22-ifc: the plant added to the architect's own IFC, fourth
-        nameFilters: [filesActions.labels.ifcAll, filesActions.labels.ifcPlant, filesActions.labels.dxfPlan, filesActions.labels.ifcOriginal]; defaultSuffix: "ifc"
-        onAccepted: selectedNameFilter.index === 2
-            ? dxfOptions.show(selectedFile.toString(), filesActions.dxfFrames(), filesActions.dxfParts, filesActions.labels)
-            : filesActions.exportIfc(selectedFile.toString(), ["all", "plant", "", "original"][selectedNameFilter.index])
-    }
-    FileDialog {
-        id: exportDxf; title: filesActions.labels.dxfTitle; fileMode: FileDialog.SaveFile
-        nameFilters: [filesActions.labels.dxfPlan]; defaultSuffix: "dxf"
-        onAccepted: dxfOptions.show(selectedFile.toString(), filesActions.dxfFrames(), filesActions.dxfParts, filesActions.labels)
-    }
-    DxfOptions {
-        id: dxfOptions
-        onChosen: (url, frame, parts) => filesActions.exportDxf(url, frame, parts)
-    }
-    M.Dialog {
-        id: exportPvConfirmation
-        objectName: "pvExportConfirmation"
-        implicitWidth: M.ControlMetrics.dialogSize.dxf.width
-        title: filesActions.labels.pvTitle
-        acceptText: filesActions.labels.pvChoose
-        rejectText: filesActions.labels.cancel
-        onAccepted: exportPv.open()
-        M.ReadableText {
-            width: parent.width
-            text: filesActions.labels.pvScope
-            wrapMode: Text.Wrap
-        }
-    }
-    FileDialog {
-        id: exportPv
-        objectName: "pvExportPicker"
-        title: filesActions.labels.pvTitle
-        fileMode: FileDialog.SaveFile
-        options: FileDialog.DontConfirmOverwrite
-        nameFilters: [filesActions.labels.pvFilter]
-        defaultSuffix: "json"
-        onAccepted: filesActions.exportPvVariant(selectedFile.toString())
-    }
-    FileDialog {
-        id: importPv
-        objectName: "pvImportPicker"
-        title: filesActions.labels.pvImportTitle
-        nameFilters: [filesActions.labels.pvFilter]
-        onAccepted: filesActions.previewPvImport(selectedFile.toString())
-    }
-    M.Dialog {
-        id: importPvPreview
-        objectName: "pvImportPreview"
-        z: Theme.stack.ASSISTANT_WINDOW  // Keep the review actions above the floating assistant.
-        implicitWidth: M.ControlMetrics.dialogSize.dxf.width
-        title: filesActions.labels.pvImportReview
-        acceptText: filesActions.pvImportCanSave ? filesActions.labels.pvImportSave : ""
-        rejectText: filesActions.labels.cancel
-        acceptOnReturn: false
-        onAccepted: savePvCopy.open()
-        onRejected: filesActions.discardPvImport()
-        M.ReadableText {
-            width: parent.width
-            text: filesActions.pvImportPreview
-            textFormat: Text.PlainText
-            wrapMode: Text.Wrap
-        }
-    }
-    FileDialog {
-        id: savePvCopy
-        objectName: "pvImportSavePicker"
-        title: filesActions.labels.pvImportSave
-        fileMode: FileDialog.SaveFile
-        options: FileDialog.DontConfirmOverwrite
-        nameFilters: [filesActions.labels.pvImportMer]
-        defaultSuffix: "mer"
-        onAccepted: filesActions.savePvImport(selectedFile.toString())
-        onRejected: filesActions.discardPvImport()
-    }
-    FileDialog {
-        id: logoFile; title: filesSettingsBackend.text.logo
-        nameFilters: [filesSettingsBackend.text.logoFilter]
-        onAccepted: filePart.putReportLogo(selectedFile.toString())
-    }
-    FileDialog {
-        id: exportReport
-        title: reportBackend.labels.export
-        fileMode: FileDialog.SaveFile
-        // R460: the PDF, or the same report editable as ODT (LibreOffice) or DOCX (Word)
-        nameFilters: [reportBackend.labels.pdfFilter, reportBackend.labels.odtFilter, reportBackend.labels.docxFilter]
-        defaultSuffix: ["pdf", "odt", "docx"][Math.max(0, selectedNameFilter.index)]
-        onAccepted: reportBackend.exportReport(selectedFile.toString(), selectedNameFilter.index)
-    }
```
