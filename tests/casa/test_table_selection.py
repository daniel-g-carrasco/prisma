# SPDX-License-Identifier: GPL-3.0-or-later
"""The rows chosen in the DataTable and what is done with them (21/11/2026, Daniel on Quotario: «con tasto destro mi
toglie la selezione complessiva e mi seleziona solo una voce e non mi dà grandi capacità di controllo»), with the
system's gestures in a real window (CASA_COLLAUDO=1) and QTest's offscreen: the right button on a row already chosen
keeps the group and the menu gets all of it; Ctrl+A chooses every row shown (after the filters), Esc none; the host's
commands in the menu with the number of rows, off with their reason; rows dragged to a new place (rowsMovable): the
label and the line in the accent, the scroll near the foot, Esc and a release out of the table cancel, the release asks
the host with the rows, the row they land before and its group. CASA_ROWS_PHOTO names a photo taken during the drag."""
import os
import unittest

import _setup
from PySide6.QtCore import QObject, QPoint, QPointF, QRect, Qt

from . import _pointer as gesture
from ._surface_probe import until
from .table_fixtures import TableScene

CTRL = Qt.KeyboardModifier.ControlModifier


def button_frame(window):
    '''Keep the original pixels even at a device scale above one.'''
    result = window.contentItem().grabToImage()
    until(lambda: result is not None and not result.image().isNull())
    return result.image()


def check_row_button(test, window, image, cell, button):
    '''The visible stroke, not the SVG artboard, must be centred in the hit target.'''
    from statistics import median

    scale = image.width() / window.width()
    pos = button.mapToScene(QPointF())
    top = (pos.y() - cell.mapToScene(QPointF()).y()) * scale
    bottom = (cell.height() - button.height()) * scale - top
    test.assertAlmostEqual(top, bottom, delta=0.5)
    test.assertGreaterEqual(min(top, bottom), scale * 2 - 0.5)
    left, first = pos.x() * scale, pos.y() * scale
    width, height = button.width() * scale, button.height() * scale
    pixels = {(x, y): image.pixelColor(x, y).getRgb()
              for x in range(round(left), round(left + width))
              for y in range(round(first), round(first + height))}
    background = [median(ch) for ch in zip(*pixels.values(), strict=True)]
    diff = {pair: max(abs(a - b) for a, b in zip(color, background, strict=True))
            for pair, color in pixels.items()}
    threshold = max(8, max(diff.values()) * .4)  # exclude the duotone wash and faint antialiasing
    ink = [pair for pair, contrast in diff.items() if contrast >= threshold]
    test.assertTrue(ink, button.objectName())
    xs, ys = zip(*ink, strict=True)
    test.assertAlmostEqual((min(xs) + max(xs) + 1) / 2, left + width / 2, delta=0.5)
    test.assertAlmostEqual((min(ys) + max(ys) + 1) / 2, first + height / 2, delta=0.5)
    return top


def named(root, name):
    stack = [root]
    while stack:
        item = stack.pop()
        if item.objectName() == name:
            return item
        stack.extend(item.childItems())
    return None


def shown(window, name):
    stack = [window.contentItem()]
    while stack:
        item = stack.pop()
        if item.objectName() == name and item.isVisible():
            return item
        stack.extend(item.childItems())
    return None


SCENE = """
import QtQuick
import Casa.Controls as C
Item {
    width: 1280; height: 800
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: table.rasterReady
    function hideCommands() {
        table.contextCommands = [{id: "hidden", shown: false, enabled: true,
                                  textFor: n => "Hidden", trigger: () => {}}]
    }
    property var asked: null
    property var moved: null
    property bool interactive: false
    property var download: null
    property bool allowDrop: true
    property var action: null
    property var edited: null
    property var nodeDrop: null
    C.Tree {
        id: tree; objectName: "dropTree"; x: table.width + 5; width: 200; height: 200; visible: parent.interactive
        model: [{id: "accept", text: "Cartella"}, {id: "refuse", text: "Archivio"}]
        canRename: node => node.id === "accept"
        onRenameRequested: (node, text) => model = [{id: node.id, text: text}, model[1]]
        canDrop: (keys, node) => node.id === "accept"
        onRowsDropped: (keys, node) => parent.nodeDrop = [keys, node.id]
    }
    function renderedCell(row, column) { return table.view.itemAtCell(Qt.point(column, row)) }
    C.DataTable { id: table; objectName: "chosenTable"; height: 640; reducedMotion: true
        width: parent.interactive && Window.window ? Math.min(1000, Window.window.width - tree.width - 5) : 1000
        model: fixtureModel; columns: fixtureColumns; state: fixtureState
        cellAction: parent.interactive ? (key, column, selected) => {
            if (column !== "number0") return null
            if (key === "e:1") return {icon: "plus", text: "Aggiungi", choices: [{text: "5 righe"}]}
            if (key === "e:3" && parent.download) return {progress: parent.download}
            if (key === "e:3") return {icon: "download-simple", text: "Download"}
            if (key === "e:4") return {icon: "arrow-square-out", text: "Site"}
            return selected ? {glyph: "−", text: "Rimuovi"} : null
        } : null
        onCellActionRequested: (key, column, choice) => parent.action = [key, column, choice]
        isNewRow: key => parent.interactive && key === "e:1"
        editable: (key, column) => isNewRow(key) && column === "description"
        onCellEdited: (key, column, text) => parent.edited = [key, column, text]
        canDrop: (keys, before, group) => parent.allowDrop
        onToggleRequested: key => fixtureModel.toggle(key)
        onContextRequested: keys => parent.asked = keys
        onRowsMoveRequested: (keys, before, group) => parent.moved = {keys: keys, before: before, group: group} }
}
"""


class TableSelectionTests(unittest.TestCase):
    def setUp(self):
        self.s = TableScene(False, SCENE)
        self.addCleanup(self.s.close)
        self.t = named(self.s.root, 'chosenTable')
        self.s.wait()

    def point(self, row, column=1):
        cell = self.s.cell(row, column)
        p = cell.mapToScene(QPointF(cell.width() / 2, cell.height() / 2))
        return QPoint(round(p.x()), round(p.y()))

    def edge(self, row):
        """The scene's y of the top of a row."""
        cell = self.s.cell(row, 1)
        return cell.mapToScene(QPointF(0, 0)).y()

    def choose(self, *rows):
        gesture.click(self.s.window, self.point(rows[0]))
        for row in rows[1:]:
            gesture.click(self.s.window, self.point(row), modifiers=CTRL)
        self.s.wait()
        self.assertEqual(sorted(self.s.state.selectedKeys), sorted(f'e:{r}' for r in rows))

    def value(self, name):
        got = self.s.root.property(name)
        return got.toVariant() if hasattr(got, 'toVariant') else got

    def close_menu(self):
        gesture.key(self.s.window, Qt.Key.Key_Escape)
        self.s.wait()

    def test_the_right_button_keeps_the_group_and_the_menu_gets_it(self):
        self.choose(2, 4, 5)
        gesture.click(self.s.window, self.point(4), Qt.MouseButton.RightButton)
        self.s.wait()
        self.assertTrue(self.t.findChild(QObject, 'dataContextMenu').property('visible'), 'the menu open')
        self.assertEqual(self.value('asked'), ['e:2', 'e:4', 'e:5'], 'the menu gets the rows, in their order')
        self.close_menu()
        self.assertEqual(sorted(self.s.state.selectedKeys), ['e:2', 'e:4', 'e:5'], 'the group kept')
        self.assertEqual(self.s.state.currentKey, 'e:4')
        # on a row out of the group: that row alone, as before
        gesture.click(self.s.window, self.point(7), Qt.MouseButton.RightButton)
        self.s.wait()
        self.close_menu()
        self.assertEqual(list(self.s.state.selectedKeys), ['e:7'])

    def test_ctrl_a_chooses_the_rows_shown_and_esc_none(self):
        self.s.model.reset_rows(query='1')         # a filter: only the rows with a 1 are shown
        self.s.wait()
        shown_rows = [self.s.model.rowKey(r) for r in range(self.s.model.rowCount())]
        self.assertLess(len(shown_rows), 600)
        gesture.click(self.s.window, self.point(1))
        gesture.key(self.s.window, 'a', CTRL)
        self.s.wait()
        self.assertEqual(list(self.s.state.selectedKeys), shown_rows, 'every row shown, none hidden by the filter')
        gesture.key(self.s.window, Qt.Key.Key_Escape)
        self.s.wait()
        self.assertEqual(list(self.s.state.selectedKeys), [], 'Esc: none chosen')

    def context_menu(self):
        gesture.click(self.s.window, self.point(2), Qt.MouseButton.RightButton)
        menu = self.t.findChild(QObject, 'dataContextMenu')
        until(lambda: menu.property('shown') == 1)
        self.s.wait()
        return menu.property('contentItem')

    def window_pixel(self, image, point):
        # The offscreen capture can have a physical raster and image DPR 1.
        window = self.s.window
        return (round(point.x() * image.width() / window.width()),
                round(point.y() * image.height() / window.height()))

    def context_foot(self, content):
        height = content.property('contentHeight')
        point = content.mapToScene(QPointF(content.width() / 2, height))
        image = self.s.window.grabWindow()
        x, y = self.window_pixel(image, point)
        return image.copy(QRect(x - 5, y - 3, 10, 3))

    def test_context_rule_has_no_tail_without_shown_commands(self):
        self.choose(2)
        content = self.context_menu()
        height = content.property('contentHeight')
        copy = shown(self.s.window, 'contextCopyWithHeaders')
        self.assertEqual(copy.y() + copy.height(), height)
        foot = self.context_foot(content)
        self.assertIsNone(shown(self.s.window, 'contextCommandRule'))
        self.close_menu()

        self.assertTrue(self.s.call('hideCommands'))
        content = self.context_menu()
        self.assertIsNone(shown(self.s.window, 'contextCommand-hidden'))
        self.assertIsNone(shown(self.s.window, 'contextCommandRule'))
        self.assertEqual(content.property('contentHeight'), height)
        copy = shown(self.s.window, 'contextCopyWithHeaders')
        self.assertEqual(copy.y() + copy.height(), height)
        actual_foot = self.context_foot(content)
        self.assertEqual(actual_foot.size(), foot.size())
        self.assertEqual(actual_foot.format(), foot.format())
        # Qt's software compositor may round nearly white pixels one level differently.
        difference = max(abs(a - b) for a, b in zip(actual_foot.constBits(), foot.constBits(), strict=True))
        self.assertLessEqual(difference, 1)

    def test_the_hosts_commands_with_the_number_of_rows(self):
        Command = _setup.shared('gui.casa.commands').Command
        removed = []
        remove = Command('remove', 'Remove', callback=lambda: removed.append(list(self.s.state.selectedKeys)),
                         counted=lambda n: f'Remove {n} items' if n != 1 else 'Remove 1 item')
        locked = Command('lock', 'Lock', enabled=False, reason='Read only', callback=lambda: None)
        self.t.setProperty('contextCommands', [remove, locked])
        self.choose(1, 2, 3)
        content = self.context_menu()
        entry = shown(self.s.window, 'contextCommand-remove')
        self.assertIsNotNone(entry, 'the host command in the menu')
        self.assertEqual(entry.property('text'), 'Remove 3 items')
        off = shown(self.s.window, 'contextCommand-lock')
        self.assertFalse(off.property('enabled'))
        self.assertEqual(off.property('shortcutText'), 'Read only', 'off, with its reason')
        copy = shown(self.s.window, 'contextCopyWithHeaders')
        rule = shown(self.s.window, 'contextCommandRule')
        self.assertIsNotNone(copy)
        self.assertIsNotNone(rule)
        self.assertEqual(copy.y() + copy.height(), rule.y())
        self.assertEqual(rule.y() + rule.height(), entry.y())
        self.assertEqual(entry.y() + entry.height(), off.y())
        self.assertEqual(off.y() + off.height(), content.property('contentHeight'))
        ink = rule.findChild(QObject, 'menuRule')
        point = ink.mapToScene(QPointF(ink.width() / 2, ink.height() / 2))
        image = self.s.window.grabWindow()
        x, y = self.window_pixel(image, point)
        self.assertIn(ink.property('color'), [image.pixelColor(x, y + dy) for dy in (-1, 0, 1)])
        p = entry.mapToScene(QPointF(entry.width() / 2, entry.height() / 2))
        gesture.click(self.s.window, QPoint(round(p.x()), round(p.y())))
        self.s.wait()
        self.assertEqual(removed, [['e:1', 'e:2', 'e:3']])

    def drag(self, start, to, steps=6):
        gesture.press(self.s.window, start)
        for i in range(1, steps + 1):
            gesture.move(self.s.window, QPoint(start.x() + (to.x() - start.x()) * i // steps,
                                               start.y() + (to.y() - start.y()) * i // steps))
            self.s.wait()

    def centre(self, item):
        point = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
        return QPoint(round(point.x()), round(point.y()))

    def photo(self, name):
        folder = os.environ.get('CASA_INTERACTION_PHOTOS')
        if folder:
            self.s.wait()
            self.assertTrue(self.s.window.grabWindow().save(os.path.join(folder, name + '.png')))

    def test_single_multi_and_excluded_rows(self):
        self.s.model.rowSelectable = lambda key: key not in ('e:1', 'e:3')
        self.choose(0)
        gesture.click(self.s.window, self.point(4), modifiers=Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(self.s.state.selectedKeys, ['e:0', 'e:2', 'e:4'])
        gesture.key(self.s.window, 'a', CTRL)
        self.assertEqual(len(self.s.state.selectedKeys), self.s.model.rowCount() - 2)
        self.t.setProperty('singleSelection', True)
        gesture.click(self.s.window, self.point(2), modifiers=CTRL)
        gesture.click(self.s.window, self.point(3))
        gesture.key(self.s.window, 'a', CTRL)
        self.assertEqual(len(self.s.state.selectedKeys), 1)
        self.assertNotIn(self.s.state.selectedKeys[0], ('e:1', 'e:3'))

    def test_download_replaces_the_action_in_its_cell(self):
        self.s.root.setProperty('interactive', True)
        self.s.wait()
        cell = self.s.cell(3, 2)
        self.assertIsNotNone(named(cell, 'rowAction'))

        def pixels():
            frame = button_frame(self.s.window)
            scale = frame.width() / self.s.window.width()
            origin = cell.mapToScene(QPointF())
            return frame.copy(round(origin.x() * scale), round(origin.y() * scale),
                              round(cell.width() * scale), round(cell.height() * scale))

        before = pixels()
        for job in ({'determinate': False}, {'determinate': True, 'fraction': .6}):
            self.s.root.setProperty('download', job)
            self.s.wait()
            ring = named(cell, 'rowProgress')
            self.assertTrue(ring.isVisible() and ring.width() > 0)
            self.assertEqual(ring.property('indeterminate'), not job['determinate'])
            self.assertEqual(ring.property('value'), job.get('fraction', 0))
            self.assertIsNone(named(cell, 'rowAction'))
        progress = pixels()
        self.assertNotEqual(progress, before, 'the software surface still shows the previous cell')
        self.s.root.setProperty('download', None)
        self.s.wait()
        self.assertIsNone(named(cell, 'rowProgress'))
        self.assertNotEqual(pixels(), progress, 'the ring stays after the download')
        self.assertIsNotNone(named(cell, 'rowAction'))

    def test_row_actions_have_equal_margins_and_centred_ink(self):
        self.s.root.setProperty('interactive', True)
        self.choose(2)
        self.s.wait()
        image = button_frame(self.s.window)
        margins = []
        for row, name in [(1, 'rowSplitActionCommand'), (1, 'rowSplitActionArrow'), (2, 'rowAction'),
                          (3, 'rowAction'), (4, 'rowAction')]:
            with self.subTest(row=row, name=name):
                cell = self.s.cell(row, 2)
                margins.append(check_row_button(self, self.s.window, image, cell, named(cell, name)))
        self.assertEqual(len(set(margins)), 1)

    def test_inline_buttons_menu_and_one_click_editor(self):
        self.s.root.setProperty('interactive', True)
        self.choose(2)
        button = named(self.s.cell(2, 2), 'rowAction')
        gesture.click(self.s.window, self.centre(button))
        self.assertEqual(self.value('action'), ['e:2', 'number0', -1])
        new = self.s.cell(1, 2)
        gesture.click(self.s.window, self.centre(named(new, 'rowSplitActionCommand')))
        self.assertEqual(self.value('action'), ['e:1', 'number0', -1])
        gesture.click(self.s.window, self.centre(named(new, 'rowSplitActionArrow')))
        self.s.wait()
        gesture.key(self.s.window, Qt.Key.Key_Down)
        gesture.key(self.s.window, Qt.Key.Key_Return)
        self.assertEqual(self.value('action'), ['e:1', 'number0', 0])
        gesture.click(self.s.window, self.point(1))
        self.assertTrue(self.t.property('editing'))
        gesture.key(self.s.window, 'a', CTRL)
        for char in 'Rampa':
            gesture.key(self.s.window, char)
        self.photo('K1-riga-in-modifica')
        gesture.key(self.s.window, Qt.Key.Key_Return)
        self.assertEqual(self.value('edited'), ['e:1', 'description', 'Rampa'])

    def test_drop_policy_section_and_tree(self):
        self.s.root.setProperty('interactive', True)
        self.t.setProperty('rowsMovable', True)
        self.s.model.toggle('e:0')
        self.s.wait()
        self.s.root.setProperty('allowDrop', False)
        start, end = self.point(2), self.point(5)
        self.drag(start, end)
        line = named(self.t, 'rowDropLine')
        self.assertFalse(line.isVisible())
        gesture.release(self.s.window, end)
        self.assertIsNone(self.value('moved'))
        self.s.root.setProperty('allowDrop', True)
        self.drag(start, end)
        self.assertTrue(line.isVisible())
        self.assertGreater(line.x(), 0)
        self.assertEqual(self.t.property('dropParentKey'), 'e:0')
        self.assertEqual(self.s.cell(0, 0).property('color'), self.t.property('selectionColor'))
        self.photo('K2-rilascio-in-sezione')
        gesture.release(self.s.window, end)
        self.assertEqual(self.value('moved')['group'], 'e:0')
        tree = named(self.s.root, 'dropTree')
        def node_point(index):
            local = QPointF(tree.width() / 2, 1 + (0.5 + index) * tree.property('rowHeight'))
            return tree.mapToScene(local).toPoint()
        for point, expected in ((node_point(1), None), (node_point(0), [['e:0/m:1'], 'accept'])):
            self.drag(start, point)
            self.assertFalse(self.t.findChild(QObject, 'rowDragScroll').property('running'))
            gesture.release(self.s.window, point)
            self.s.wait()
            self.assertEqual(self.value('nodeDrop'), expected)
        gesture.click(self.s.window, node_point(0))
        gesture.key(self.s.window, Qt.Key.Key_F2)
        self.s.wait()
        field = shown(self.s.window, 'treeNameEditor')
        self.assertIsNotNone(field)
        gesture.key(self.s.window, 'x')
        self.photo('K2-rinomina-nodo')
        gesture.key(self.s.window, Qt.Key.Key_Escape)
        gesture.key(self.s.window, Qt.Key.Key_F2)
        self.s.wait()
        self.assertEqual(shown(self.s.window, 'treeNameEditor').property('text'), 'Cartella')
        gesture.key(self.s.window, 'y')
        gesture.key(self.s.window, Qt.Key.Key_Return)
        self.s.wait()
        gesture.key(self.s.window, Qt.Key.Key_F2)
        self.s.wait()
        self.assertEqual(shown(self.s.window, 'treeNameEditor').property('text'), 'y')

    def test_rows_dragged_to_a_new_place(self):
        self.t.setProperty('rowsMovable', True)
        self.s.wait()
        self.choose(2, 3)
        target = QPoint(self.point(6).x(), round(self.edge(6)) + 3)       # the upper half of row 6
        self.drag(self.point(2), target)
        label, line = named(self.t, 'rowDragLabel'), named(self.t, 'rowDropLine')
        self.assertTrue(label.isVisible(), 'the label follows the pointer')
        self.assertIn('2', label.childItems()[0].property('text'), '«2 rows»')
        self.assertAlmostEqual(label.mapToScene(QPointF(0, label.height() / 2)).y(), target.y(), delta=2)
        self.assertTrue(line.isVisible(), 'the line where they will land')
        self.assertAlmostEqual(line.mapToScene(QPointF(0, line.height() / 2)).y(), self.edge(6), delta=2)
        self.assertEqual(line.property('color'), self.s.tokens.property('colors')['accent'])
        if os.environ.get('CASA_ROWS_PHOTO'):
            self.s.window.grabWindow().save(os.environ['CASA_ROWS_PHOTO'])
        gesture.release(self.s.window, target)
        self.s.wait()
        self.assertEqual(self.value('moved'), {'keys': ['e:2', 'e:3'], 'before': 'e:6', 'group': ''})
        self.assertFalse(label.isVisible())
        self.assertEqual(sorted(self.s.state.selectedKeys), ['e:2', 'e:3'], 'the group still chosen')

    def test_esc_and_a_release_out_of_the_table_cancel_a_drag(self):
        self.t.setProperty('rowsMovable', True)
        self.s.wait()
        self.drag(self.point(1), self.point(5))
        gesture.key(self.s.window, Qt.Key.Key_Escape)
        self.s.wait()
        self.assertFalse(named(self.t, 'rowDragLabel').isVisible(), 'Esc: the label goes')
        gesture.release(self.s.window, self.point(5))
        self.s.wait()
        self.assertIsNone(self.value('moved'))
        out = QPoint(round(self.t.mapToScene(QPointF(self.t.width(), 0)).x()) + 120, self.point(5).y())
        self.drag(self.point(1), out)
        self.assertFalse(named(self.t, 'rowDropLine').isVisible(), 'out of the table: no place to land')
        gesture.release(self.s.window, out)
        self.s.wait()
        self.assertIsNone(self.value('moved'))
        self.assertEqual(list(self.s.state.selectedKeys), ['e:1'])

    def test_near_the_foot_the_rows_scroll_and_a_group_is_named(self):
        self.t.setProperty('rowsMovable', True)
        view = self.t.property('view')
        self.assertEqual(view.property('contentY'), 0)
        foot = QPoint(self.point(1).x(), round(self.t.mapToScene(QPointF(0, self.t.height() - 8)).y()))
        self.drag(self.point(1), foot)
        gesture.pump(400) if gesture.REAL else [self.s.wait() for _ in range(8)]
        self.assertGreater(view.property('contentY'), 0, 'the rows scroll under the label')
        gesture.key(self.s.window, Qt.Key.Key_Escape)
        gesture.release(self.s.window, foot)
        self.s.wait()
        view.setProperty('contentY', 0)
        # Expanding the group preserves the top row that TableView has laid out.
        until(lambda: view.property('topRow') == 0 and self.s.cell(0, 1) is not None)
        self.s.model.toggle('e:0')
        self.assertEqual(self.s.model.rowKey(3), 'e:0/m:2')
        row = self.s.model.rowForKey('e:0/m:5')
        until(lambda: self.s.cell(3, 1) is not None and self.s.cell(row, 1) is not None)
        target = QPoint(self.point(3).x(), round(self.edge(3)) + 3)
        self.drag(self.point(row), target)
        gesture.release(self.s.window, target)
        self.s.wait()
        self.assertEqual(self.value('moved'), {'keys': ['e:0/m:5'], 'before': 'e:0/m:2', 'group': 'e:0'})


class MixedValuesTests(unittest.TestCase):
    def test_several_rows_with_different_values(self):
        module = _setup.shared('gui.casa.properties')
        changes = []
        shared = module.PropertyModule.shared
        self.assertEqual(shared([4, 4]), {'value': 4})
        self.assertEqual(shared([4, 8]), {'value': '', 'mixed': True})
        schema = [{'key': 'rows', 'title': 'Rows', 'fields': [
            {'id': 'size', 'label': 'Size', 'kind': 'number', **shared([4, 8])},
            {'id': 'name', 'label': 'Name', **shared(['a', 'a'])}]}]
        backend = module.PropertyModule(schema, commit=lambda key, value: changes.append((key, value)) or True)
        size, name = backend.sections[0]['fields']
        self.assertEqual((size.data['display'], size.data['mixed'], size.data['mixedText']), ('', True, 'Different values'))
        self.assertEqual(name.data['display'], 'a')
        self.assertTrue(backend.commit('size', 12, backend.epoch))
        self.assertEqual(changes, [('size', 12)], 'a value written goes to the host, once for all the rows')
        self.assertFalse(size.data['mixed'])


if __name__ == '__main__':
    unittest.main()
