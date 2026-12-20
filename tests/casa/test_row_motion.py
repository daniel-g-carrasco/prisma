# SPDX-License-Identifier: GPL-3.0-or-later
"""The kit's rows move (the proposals of 09/12/2026 chosen by Daniel on 10/12/2026), from the gesture, offscreen.

Every motion: the result is there at the first frame, a press or a key ends it at once, «less motion» and a change
larger than the rows in view make it immediate."""
import time
import unittest
from contextlib import contextmanager

from PySide6.QtCore import QMetaObject, QModelIndex, QObject, QPointF, Qt, Signal
from PySide6.QtQml import QJSValue, QQmlEngine
from PySide6.QtTest import QTest

from ._surface_probe import class_name, until
from .table_fixtures import TableScene, arrow_of
from .test_core import messages

FAST = 110


def value(item, name):
    found = item.property(name)
    return found.toVariant() if isinstance(found, QJSValue) else found


def find(item, name):
    if item.objectName() == name:
        return item
    for child in item.childItems():
        found = find(child, name)
        if found is not None:
            return found
    return None


def pump(ms):
    from ._surface_probe import APP
    deadline = time.monotonic() + ms / 1000
    while time.monotonic() < deadline:
        APP.processEvents()


# A host's own changes of the synthetic rows, as an app's model makes them.
def _place(m, keys):
    m.keys = keys
    m.lookup = {k: i for i, k in enumerate(keys)}


def _insert(m, row, keys):
    m.beginInsertRows(QModelIndex(), row, row + len(keys) - 1)
    _place(m, m.keys[:row] + keys + m.keys[row:])
    m.endInsertRows()


def _remove(m, row):
    m.beginRemoveRows(QModelIndex(), row, row)
    _place(m, m.keys[:row] + m.keys[row + 1:])
    m.endRemoveRows()


def _told(m, first=0, last=None):
    last = len(m.keys) - 1 if last is None else last
    m.dataChanged.emit(m.index(first, 0), m.index(last, m.columnCount() - 1), [0, 256])


class _Host(QObject):
    """The host's answer, called from the table's JavaScript (DataTable.commanded)."""
    run = Signal()


class RowMotionTests(unittest.TestCase):
    @contextmanager
    def scene(self, source=None):
        with messages() as warnings:
            scene = TableScene(False, source)
            try:
                scene.root.setProperty('reducedMotion', False)
                yield scene
            finally:
                scene.close()
        self.assertEqual(warnings, [])

    def toggle(self, s, key):
        """As the arrow and the keys do: DataTable.toggleAt, a command of the person, whose rows move."""
        s.call('toggleAt', key, s.model.rowForKey(key), key in s.model.expanded)

    def heights(self, s, first, last):
        return [s.cell(r, 0).property('height') for r in range(first, last + 1)]

    def test_immediate_long_branch_reuses_its_first_column_contours(self):
        with self.scene() as s:
            s.root.setProperty('rowMotion', False)
            s.wait()
            opener = arrow_of(s.cell(1, 0)).childItems()[0]
            slot = find(s.cell(1, 0), 'treeBranch')
            self.assertIsNotNone(slot)
            self.assertFalse(slot.isVisible())
            for expanded in (True, False, True):
                s.model.toggle('e:0')
                s.wait()
                self.assertIs(find(s.cell(1, 0), 'treeBranch'), slot)
                self.assertEqual(slot.isVisible(), expanded)
                first = s.cell(1, 0)
                self.assertIs(arrow_of(first).childItems()[0], opener)
                self.assertEqual(opener.isVisible(), not expanded)
                self.assertEqual(first.onExpander(first.property('stemX')), not expanded)
                if expanded:
                    self.assertTrue(slot.property('twig'))
                self.assertIsNone(find(s.cell(1, 1), 'treeBranch'))
            s.root.setProperty('treeLines', False)
            s.wait()
            self.assertIsNone(find(s.cell(1, 0), 'treeBranch'))

    def test_growing_leaf_clips_a_full_height_twig(self):
        with self.scene() as s:
            row = s.cell(1, 0)
            point = row.mapToScene(QPointF(row.property('stemX'), row.property('expanderMiddle'))).toPoint()
            QTest.mouseClick(s.window, Qt.LeftButton, pos=point)
            self.assertEqual(s.model.rowKey(2), 'e:1/m:0')

            def twig():
                # Row 2 may still be the old top-level delegate. Wait for the
                # leaf's Loader, not for the end of the height animation.
                leaf = s.cell(2, 0)
                return find(leaf, 'treeBranch') if leaf is not None else None

            until(lambda: twig() is not None)
            self.assertEqual(twig().height(), s.root.property('rowHeight'))
            s.wait()

    def test_arrow_and_twigs_follow_the_row_clock_in_both_directions(self):
        with self.scene() as s:
            # the row clock alone: the arrow's own clock (turnMotion) is followed below
            s.root.setProperty('turnMotion', False)
            self.toggle(s, 'e:1')
            motion = s.root.property('extension').animation
            motion.setCurrentTime(FAST // 2)
            half = motion.currentValue()
            self.assertAlmostEqual(half, 0.875)
            last = find(s.cell(3, 0), 'treeBranch')
            self.assertAlmostEqual(last.property('progress'), half)
            self.assertAlmostEqual(last.property('revealed'), 0.625)
            motion.setCurrentTime(80)
            first = s.cell(2, 0)
            self.assertTrue(first.height().is_integer())
            self.assertEqual(first.y() + first.height(), s.cell(3, 0).y())
            motion.setCurrentTime(6)
            stem = find(s.cell(1, 0), 'treeBranch')
            self.assertTrue(0 < stem.property('revealed') < 1)
            self.assertEqual(find(s.cell(2, 0), 'treeBranch').property('revealed'), 0)
            s.root.finishMotion()
            s.wait()
            self.toggle(s, 'e:1')
            s.root.setProperty('closeProgress', half)
            outgoing = find(find(s.root, 'closingRows'), 'treeBranch')
            self.assertEqual(outgoing.property('revealed'), 0)
            self.assertAlmostEqual(find(s.cell(1, 0), 'treeBranch').property('revealed'), 0.375)
            s.root.finishMotion()
            s.wait()
            self.assertIsNone(find(s.cell(1, 0), 'treeBranch'))

    def test_an_opened_entry_grows_its_rows_and_ends_with_their_heights(self):
        with self.scene() as s:
            row_height = s.root.property('rowHeight')
            self.toggle(s, 'e:1')
            # the rows are in the model at once; they grow from nought
            self.assertEqual(s.model.rowKey(2), 'e:1/m:0')
            grown = len(s.model.children['e:1'])
            self.assertEqual((s.root.property('growFirst'), s.root.property('growLast')), (2, 1 + grown))
            self.assertTrue(s.root.property('extension').property('busy'))
            # the first frame has them at nought, not whole
            heights = value(s.root, 'rowHeights')
            self.assertEqual([heights[k] for k in s.model.children['e:1']], [0] * grown)
            until(lambda: not s.root.property('extension').property('busy'))
            s.wait()
            self.assertEqual(self.heights(s, 2, 1 + grown), [row_height] * grown)
            self.assertEqual(s.root.property('growFirst'), -1)

    def test_a_press_ends_a_growth_at_once(self):
        with self.scene() as s:
            self.toggle(s, 'e:1')
            self.assertTrue(s.root.property('extension').property('busy'))
            viewport = s.root.findChild(QObject, 'dataViewport')
            QTest.mouseClick(s.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                             viewport.mapToScene(QPointF(300, 5 * s.root.property('rowHeight') + 4)).toPoint())
            self.assertFalse(s.root.property('extension').property('busy'))
            self.assertEqual(s.root.property('growFirst'), -1)

    def test_a_closed_entry_slides_the_rows_below_up_and_fades_its_rows(self):
        with self.scene() as s:
            s.model.toggle('e:3')
            s.root.finishMotion()
            s.wait()
            before = s.cell(4 + len(s.model.children['e:3']), 0).property('y')
            self.toggle(s, 'e:3')
            # the rows below are already in their places in the model, drawn where they were
            shift = s.root.property('closeShift')
            self.assertGreater(shift, 0)
            self.assertEqual(s.root.property('closeFrom'), 4)
            self.assertEqual(len(value(s.root, 'closingRows')), len(s.model.children['e:3']))
            until(lambda: s.root.property('closeShift') == 0)
            self.assertEqual(value(s.root, 'closingRows'), [])
            s.wait()
            self.assertEqual(s.cell(4, 0).property('y'), before - shift)

    def assertCells(self, s, rows=8):
        """Every row in place with its cell: the next click lands on the row it sees."""
        s.wait()
        height = s.root.property('rowHeight')
        for row in range(rows):
            cell = s.cell(row, 0)
            self.assertIsNotNone(cell, f'row {row} has no cell')
            self.assertEqual((cell.property('y'), cell.property('height')), (row * height, height))

    def command(self, s, change):
        """As the host's «+» and «Remove rows» (the sample's Files.qml): the change run through DataTable.commanded."""
        host = _Host()
        QQmlEngine.setObjectOwnership(host, QQmlEngine.ObjectOwnership.CppOwnership)
        host.run.connect(lambda: change(s.model))
        answer = s.engine.evaluate('(function (host) { return function () { host.run() } })')
        s.call('commanded', answer.call([s.engine.newQObject(host)]))
        self.assertFalse(s.root.property('commanding'))

    def test_rows_changed_by_the_host_are_there_at_once_with_their_cells(self):
        """Daniel 18/12/2026: rows that open move; an edit, a paste, undo and redo are there at once. Only the table's
        own disclosure (DataTable.toggleAt) and the person's commands (commanded, below) grow or close rows. Quotario
        19/12/2026: a row split in the measurement book, inserted and then told again with all the others, was left
        without a cell and the next click missed it."""
        changes = {
            'inserted': lambda m: (_insert(m, 2, ['e:1/n:0']), _told(m)),
            'pasted': lambda m: _insert(m, 3, ['e:2/p:0', 'e:2/p:1', 'e:2/p:2']),
            'split': lambda m: (_insert(m, 2, ['e:1/n:0']), _told(m, 1, 2)),
            'removed': lambda m: (_remove(m, 2), _told(m)),
        }
        for turn in (True, False):
            for name, change in changes.items():
                with self.subTest(change=name, turnMotion=turn), self.scene() as s:
                    s.root.setProperty('turnMotion', turn)
                    change(s.model)
                    self.assertEqual(s.root.property('growFirst'), -1)
                    self.assertFalse(s.root.property('extension').property('busy'))
                    self.assertEqual(s.root.property('closeFrom'), -1)
                    self.assertCells(s)

    def test_rows_a_command_adds_grow_and_those_it_takes_close_with_their_cells(self):
        """Daniel 19/12/2026 (proposals 5 and 6 of 10/12/2026): the rows the «+» adds grow from nought, those «Remove
        rows» takes close where they were, also when the host tells every row again at once, as Quotario's book does;
        the growing row has its cell as soon as it has a height, and every row has its own at the end."""
        changes = {
            'added': (lambda m: _insert(m, 2, ['e:1/n:0']), True),
            'added and told again': (lambda m: (_insert(m, 2, ['e:1/n:0']), _told(m)), True),
            'removed': (lambda m: _remove(m, 2), False),
            'removed and told again': (lambda m: (_remove(m, 2), _told(m)), False),
        }
        for turn in (True, False):
            for name, (change, grows) in changes.items():
                with self.subTest(change=name, turnMotion=turn), self.scene() as s:
                    s.root.setProperty('turnMotion', turn)
                    height = s.root.property('rowHeight')
                    self.command(s, change)
                    extension = s.root.property('extension')
                    if grows:
                        self.assertEqual((s.root.property('growFirst'), s.root.property('growLast')), (2, 2))
                        self.assertTrue(extension.property('busy'))
                        # held halfway, so that a slow frame cannot carry the growth to its end before the look
                        extension.animation.pause()
                        extension.animation.setCurrentTime(FAST // 2)
                        s.wait()
                        middle = s.cell(2, 0)
                        self.assertIsNotNone(middle, 'the growing row has no cell')
                        self.assertTrue(0 < middle.property('height') < height, middle.property('height'))
                        self.assertEqual(s.root.property('growFirst'), 2)       # still growing
                        extension.animation.resume()
                        until(lambda e=extension: not e.property('busy'))
                    else:
                        self.assertEqual(s.root.property('closeFrom'), 2)
                        self.assertGreater(s.root.property('closeShift'), 0)
                        until(lambda: s.root.property('closeShift') == 0)
                    self.assertEqual((s.root.property('growFirst'), s.root.property('closeFrom')), (-1, -1))
                    self.assertCells(s)

    def test_toggle_at_without_the_state_reads_it_from_the_row(self):
        """A host's double click opens and closes as the arrow does: toggleAt(key, row), the row's state read by the
        table (Quotario's regional lists, 19/12/2026)."""
        with self.scene() as s:
            # from JavaScript, as a host does: a call from Python must give every argument
            QQmlEngine.setObjectOwnership(s.root, QQmlEngine.ObjectOwnership.CppOwnership)
            double_click = s.engine.evaluate('(function (table) { table.toggleAt("e:1", 1) })')
            table = s.engine.newQObject(s.root)
            double_click.call([table])
            self.assertEqual(s.root.property('growFirst'), 2)
            self.assertEqual(find(s.root, 'branchMotion').property('opening'), True)
            s.root.finishMotion()
            s.wait()
            double_click.call([table])
            self.assertEqual(s.root.property('closeFrom'), 2)
            self.assertEqual(find(s.root, 'branchMotion').property('opening'), False)
            self.assertNotIn('e:1', s.model.expanded)

    def test_an_opened_entry_told_again_keeps_the_cells_of_its_rows(self):
        """A host may tell its rows again while answering a disclosure: the rows still growing go on growing to their
        heights, or they stayed at nought, without a cell, after the growth."""
        with self.scene() as s:
            m = s.model
            s.root.toggleRequested.connect(lambda key: _told(m))
            self.toggle(s, 'e:1')
            self.assertGreaterEqual(s.root.property('growFirst'), 0)
            until(lambda: not s.root.property('extension').property('busy'))
            self.assertCells(s)

    def test_less_motion_and_a_long_change_are_immediate(self):
        with self.scene() as s:
            s.root.setProperty('reducedMotion', True)
            self.toggle(s, 'e:1')
            self.assertFalse(s.root.property('extension').property('busy'))
            self.assertEqual(s.root.property('growFirst'), -1)
            s.root.setProperty('reducedMotion', False)
            # entry 0 has 300 rows: more than the rows in view
            self.toggle(s, 'e:0')
            self.assertFalse(s.root.property('extension').property('busy'))
            # closing it retracts only its rows in view: test_click_retracts_only_the_visible_part_of_a_very_long_branch

    def test_immediate_rows_still_turn_the_arrow_then_trace_the_branch(self):
        # Daniel 14 and 16/12/2026: the arrow turns, then the branch comes out of its tip; closing the other way
        # round; the rows of a table without row motion are there at once, only the drawing moves
        with self.scene() as s:
            s.root.setProperty('rowMotion', False)
            s.wait()
            row = s.cell(1, 0)
            point = row.mapToScene(QPointF(row.property('stemX'), row.property('expanderMiddle'))).toPoint()
            QTest.mouseClick(s.window, Qt.LeftButton, pos=point)
            clock = find(s.root, 'branchMotion')
            self.assertEqual((clock.property('row'), clock.property('opening')), (1, True))
            self.assertEqual(s.root.property('growFirst'), -1)                # no row grows
            self.assertFalse(s.root.property('extension').property('busy'))
            # the clock held where it is, to read the frames
            held = [a for a in clock.findChildren(QObject) if 'NumberAnimation' in class_name(a)]
            self.assertEqual(len(held), 1)
            QMetaObject.invokeMethod(held[0], 'stop')
            arrow = arrow_of(s.cell(1, 0)).childItems()[0]
            s.wait()
            height = s.root.property('rowHeight')
            self.assertEqual([s.cell(r, 0).property('height') for r in (2, 3)], [height, height])  # whole at once
            clock.setProperty('phase', 0.5)                                   # the arrow half turned, no branch yet
            self.assertAlmostEqual(arrow.property('progress'), 0.5)
            self.assertEqual(find(s.cell(2, 0), 'treeBranch').property('revealed'), 0)
            clock.setProperty('phase', 1.5)                                   # turned, the branch half out
            self.assertEqual(arrow.property('progress'), 1)
            self.assertTrue(0 < find(s.cell(2, 0), 'treeBranch').property('revealed') < 1)
            QMetaObject.invokeMethod(clock, 'advance')                        # the clock goes on to its end
            until(lambda: clock.property('row') < 0)
            self.assertEqual(find(s.cell(2, 0), 'treeBranch').property('revealed'), 1)
            row = s.cell(1, 0)
            QTest.mouseClick(s.window, Qt.LeftButton, pos=point)
            self.assertEqual(s.model.rowKey(2), 'e:2')                       # the rows gone at once
            self.assertEqual(value(s.root, 'closingRows'), [])
            self.assertEqual((clock.property('row'), clock.property('opening')), (1, False))
            self.assertLessEqual(clock.property('phase'), 1)                  # nothing to retract: the arrow turns
            until(lambda: clock.property('row') < 0)

    def test_less_motion_or_turn_motion_off_leave_the_arrow_still(self):
        for name, setting in (('reducedMotion', True), ('turnMotion', False)):
            with self.subTest(name), self.scene() as s:
                s.root.setProperty('rowMotion', False)
                s.root.setProperty(name, setting)
                s.wait()
                row = s.cell(1, 0)
                point = row.mapToScene(QPointF(row.property('stemX'), row.property('expanderMiddle'))).toPoint()
                QTest.mouseClick(s.window, Qt.LeftButton, pos=point)
                self.assertEqual(s.model.rowKey(2), 'e:1/m:0')
                self.assertEqual(find(s.root, 'branchMotion').property('row'), -1)

    def test_click_retracts_only_the_visible_part_of_a_very_long_branch(self):
        with self.scene() as s:
            s.model.toggle('e:0')
            s.wait()
            row = s.cell(0, 0)
            point = row.mapToScene(QPointF(row.property('stemX'), row.property('expanderMiddle'))).toPoint()
            bottom = s.root.property('view').property('bottomRow')
            QTest.mouseClick(s.window, Qt.LeftButton, pos=point)
            self.assertEqual(s.model.rowKey(1), 'e:1')
            self.assertEqual(len(value(s.root, 'closingRows')), bottom)
            self.assertIsNotNone(find(s.cell(0, 0), 'treeBranch'))
            until(lambda: find(s.root, 'branchMotion').property('row') < 0)
            self.assertEqual(value(s.root, 'closingRows'), [])

    def test_the_copied_rows_light_the_thread_which_goes_away(self):
        with self.scene() as s:
            s.state.choose('e:2', 0)
            s.state.choose('e:3', Qt.KeyboardModifier.ShiftModifier.value)
            s.root.forceActiveFocus()
            QTest.keyClick(s.window, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
            self.assertIn('E:2', s.root.property('copied').upper())
            runs = value(s.root, 'copyFlash')
            self.assertEqual(len(runs), 1)
            flash = find(s.root, 'copyFlash')
            self.assertIsNotNone(flash)
            pump(FAST)
            self.assertGreater(flash.property('opacity'), 0)
            until(lambda: not value(s.root, 'copyFlash'), timeout=3)

    def test_the_drop_line_slides_and_the_carried_label_settles(self):
        with self.scene() as s:
            s.root.setProperty('rowsMovable', True)
            h = s.root.property('rowHeight')
            top = s.root.property('headerHeight')
            s.root.setProperty('dragKeys', ['e:8'])
            s.root.followRows(300, top + 2 * h + 4)
            line = s.root.findChild(QObject, 'rowDropLine')
            self.assertTrue(line.property('visible'))
            first = line.property('y')
            s.root.followRows(300, top + 5 * h + 4)
            # the line starts where it was and slides to the new gap
            self.assertAlmostEqual(line.property('y'), first, delta=1)
            until(lambda: s.root.property('dropLag') == 0)
            self.assertGreater(line.property('y'), first + 2 * h)
            label = s.root.findChild(QObject, 'rowDragLabel')
            s.root.finishRowDrag()
            self.assertTrue(label.property('visible'))
            until(lambda: not label.property('visible'))

    def test_a_key_ends_every_motion(self):
        with self.scene() as s:
            s.model.toggle('e:3')
            s.root.finishMotion()
            self.toggle(s, 'e:3')
            self.assertGreater(s.root.property('closeShift'), 0)
            s.root.forceActiveFocus()
            QTest.keyClick(s.window, Qt.Key.Key_Down)
            self.assertEqual(s.root.property('closeShift'), 0)
            self.assertEqual(value(s.root, 'closingRows'), [])


TREE = """
import QtQuick
import Casa.Theme
import Casa.Controls as C
C.Tree {
    width: 300; height: 400
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: true
    model: [{id: "a", text: "A", children: [{id: "a1", text: "A1"}, {id: "a2", text: "A2"}]},
            {id: "b", text: "B", children: [{id: "b1", text: "B1"}]}, {id: "c", text: "C"}]
}
"""


class TreeMotionTests(unittest.TestCase):
    def rows(self, tree):
        view = tree.findChild(QObject, 'surfaceScroll')
        items = [i for i in view.property('contentItem').childItems() if i.property('text')]
        return {i.property('text'): i for i in items}

    def test_large_tree_keeps_only_a_screen_of_departing_rows(self):
        s = TableScene(False, TREE)
        try:
            tree = s.root
            tree.setProperty('model', [{'id': 'a', 'text': 'A', 'children': [
                {'id': str(i), 'text': str(i)} for i in range(300)]}, {'id': 'b', 'text': 'B'}])
            tree.toggle(0)
            s.wait()
            until(lambda: find(tree, 'branchMotion').property('row') < 0)
            tree.toggle(0)
            self.assertEqual(tree.property('count'), 2)
            self.assertEqual(tree.property('liftFrom'), 1)
            outgoing = value(tree, 'departing')
            self.assertLessEqual(len(outgoing), 3 + tree.height() / tree.property('rowHeight'))
            self.assertEqual(outgoing[-1]['node']['id'], 'b')
        finally:
            s.close()

    def test_expanding_and_folding_reuse_the_parent_and_other_visible_rows(self):
        scene = TableScene(False, TREE)
        try:
            tree = scene.root
            tree.setProperty("rowMotion", False)
            before = self.rows(tree)
            for count in (5, 3):
                tree.toggle(0)
                scene.wait()
                rows = self.rows(tree)
                self.assertEqual(len(rows), count)
                self.assertIs(before["A"], rows["A"])
                self.assertIs(before["B"], rows["B"])
        finally:
            scene.close()

    def test_immediate_reopen_reuses_children_and_preserves_the_open_sibling(self):
        scene = TableScene(False, TREE)
        try:
            tree = scene.root
            tree.setProperty('rowMotion', False)
            tree.setProperty('model', [
                {'id': 'a', 'text': 'A', 'children': [{'id': 'a1', 'text': 'A1', 'children': [
                    {'id': str(i), 'text': str(i)} for i in range(5)]}]},
                {'id': 'b', 'text': 'B', 'children': [{'id': 'b1', 'text': 'B1'}]}])
            tree.setProperty('expandedIds', ['a', 'b'])
            scene.wait()
            child = self.rows(tree)['B1']
            content = find(child, 'treeBranch')
            self.assertIsNotNone(content)
            first = None
            for position in (8, 3, 8):
                tree.toggle(1)
                scene.wait()
                rows = self.rows(tree)
                self.assertEqual(len(rows), position + 1)
                if position == 8:
                    children = {rows[str(i)] for i in range(5)}
                    if first is not None:
                        self.assertTrue(children == first, 'Reopening built new delegates')
                    first = children
                row = rows['B1']
                self.assertIs(row, child)
                self.assertIs(find(row, 'treeBranch'), content)
                self.assertEqual(row.property('index'), position)
            tree.setProperty('model', [{'id': 'b', 'text': 'New B',
                                        'children': [{'id': 'b1', 'text': 'New B1'}]}])
            scene.wait()
            self.assertEqual(set(self.rows(tree)), {'New B', 'New B1'})
        finally:
            scene.close()

    def test_immediate_rows_turn_the_arrow_then_trace_the_branch(self):
        scene = TableScene(False, TREE)
        try:
            tree = scene.root
            tree.setProperty('rowMotion', False)
            tree.toggle(0)
            self.assertEqual(tree.property('arriveFirst'), -1)                 # the rows at once
            clock = find(tree, 'branchMotion')
            self.assertEqual((clock.property('row'), clock.property('opening')), (0, True))
            until(lambda: clock.property('row') < 0)
            tree.toggle(0)
            self.assertEqual(tree.property('liftFrom'), -1)
            self.assertEqual((clock.property('row'), clock.property('opening')), (0, False))
            self.assertLessEqual(clock.property('phase'), 1)
            until(lambda: clock.property('row') < 0)
        finally:
            scene.close()

    def test_totals_change_without_replacing_the_branch(self):
        scene = TableScene(False, TREE)
        try:
            tree = scene.root
            tree.setProperty('amountsRight', True)
            first = self.rows(tree)['A']
            self.assertTrue(tree.setProperty('amountsById', {'a': '10'}))
            scene.wait()
            self.assertIs(first, self.rows(tree)['A'])
            self.assertEqual(first.property('amount'), '10')
        finally:
            scene.close()

    def test_the_children_of_an_opened_branch_grow_and_closing_lifts_the_rows_below(self):
        with messages() as warnings:
            s = TableScene(False, TREE)
            try:
                tree = s.root
                tree.toggle(0)
                self.assertEqual((tree.property('arriveFirst'), tree.property('arriveLast')), (1, 2))
                s.wait()
                rows = self.rows(tree)
                self.assertLess(rows['A1'].property('height'), tree.property('rowHeight'))
                branch = find(rows['A1'], 'treeBranch')
                self.assertEqual(branch.height(), rows['A1'].property('restHeight'))
                until(lambda: tree.property('unfold') == 1)
                s.wait()
                self.assertEqual(self.rows(tree)['A1'].property('height'), tree.property('rowHeight'))
                tree.toggle(0)
                self.assertEqual(tree.property('liftFrom'), 1)
                self.assertEqual(len(value(tree, 'departing')), 5)
                tree.setProperty('unfold', 0.875)
                # The decorative clock is independent from row heights. Reverse
                # at the fully open angle, with one eighth of the stem left.
                clock = find(tree, 'branchMotion')
                clock.setProperty('phase', 1.125)
                self.assertEqual(clock.property('angle'), 1)
                rows = self.rows(tree)
                self.assertAlmostEqual(rows['A1'].height(), tree.property('rowHeight') / 8, delta=0.5)
                self.assertAlmostEqual(find(rows['A'], 'treeBranch').property('revealed'), 0.375)
                self.assertEqual(find(rows['A1'], 'treeBranch').property('revealed'), 0)
                # a key ends it
                tree.forceActiveFocus()
                QTest.keyClick(s.window, Qt.Key.Key_Down)
                self.assertEqual(tree.property('unfold'), 1)
            finally:
                s.close()
        self.assertEqual(warnings, [])


if __name__ == '__main__':
    unittest.main()
