# SPDX-License-Identifier: GPL-3.0-or-later
"""The kit's rows move (the proposals of 09/12/2026 chosen by Daniel on 10/12/2026), from the gesture, offscreen.

Every motion: the result is there at the first frame, a press or a key ends it at once, «less motion» and a change
larger than the rows in view make it immediate."""
import time
import unittest
from contextlib import contextmanager

from PySide6.QtCore import QObject, QPointF, Qt
from PySide6.QtQml import QJSValue
from PySide6.QtTest import QTest

from ._surface_probe import until
from .table_fixtures import TableScene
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

    def heights(self, s, first, last):
        return [s.cell(r, 0).property('height') for r in range(first, last + 1)]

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
            s.root.toggleRequested.emit('e:1')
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
            s.root.toggleRequested.emit('e:1')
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
            s.root.toggleRequested.emit('e:1')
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
            s.root.toggleRequested.emit('e:1')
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
            s.root.toggleRequested.emit('e:3')
            # the rows below are already in their places in the model, drawn where they were
            shift = s.root.property('closeShift')
            self.assertGreater(shift, 0)
            self.assertEqual(s.root.property('closeFrom'), 4)
            self.assertEqual(len(value(s.root, 'closingRows')), len(s.model.children['e:3']))
            until(lambda: s.root.property('closeShift') == 0)
            self.assertEqual(value(s.root, 'closingRows'), [])
            s.wait()
            self.assertEqual(s.cell(4, 0).property('y'), before - shift)

    def test_rows_pasted_grow_together_under_the_row_chosen(self):
        """Proposal 9: a paste inserts its rows under the row chosen (the host's clipboardActions), and they grow
        together; inserted out of view they are there at once."""
        from PySide6.QtCore import QModelIndex
        with self.scene() as s:
            pasted = ['e:2/p:0', 'e:2/p:1', 'e:2/p:2']

            def paste(row):
                s.model.beginInsertRows(QModelIndex(), row, row + len(pasted) - 1)
                s.model.keys[row:row] = pasted
                s.model.lookup = {k: i for i, k in enumerate(s.model.keys)}
                s.model.endInsertRows()
            paste(3)
            self.assertEqual((s.root.property('growFirst'), s.root.property('growLast')), (3, 5))
            heights = value(s.root, 'rowHeights')
            self.assertEqual([heights[k] for k in pasted], [0, 0, 0])
            until(lambda: not s.root.property('extension').property('busy'))
            s.wait()
            self.assertEqual(self.heights(s, 3, 5), [s.root.property('rowHeight')] * 3)
            # far below the view
            pasted = ['e:500/p:0']
            paste(s.model.rowForKey('e:500') + 1)
            self.assertFalse(s.root.property('extension').property('busy'))

    def test_less_motion_and_a_long_change_are_immediate(self):
        with self.scene() as s:
            s.root.setProperty('reducedMotion', True)
            s.root.toggleRequested.emit('e:1')
            self.assertFalse(s.root.property('extension').property('busy'))
            self.assertEqual(s.root.property('growFirst'), -1)
            s.root.setProperty('reducedMotion', False)
            # entry 0 has 300 rows: more than the rows in view
            s.root.toggleRequested.emit('e:0')
            self.assertFalse(s.root.property('extension').property('busy'))
            s.root.toggleRequested.emit('e:0')
            self.assertEqual(s.root.property('closeShift'), 0)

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
            s.root.toggleRequested.emit('e:3')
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
