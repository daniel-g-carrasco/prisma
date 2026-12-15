# SPDX-License-Identifier: GPL-3.0-or-later
"""Moving a column by its title (Daniel 21/11/2026, «spostare le colonne trascinandone il titolo, fatto semplice e
visibile»), with the system's gestures in a real window (CASA_COLLAUDO=1) and QTest's offscreen: past the drag distance
the title follows the pointer as a small label, a sharp line in the accent shows where it will land and the other
columns stay put; the release moves it, and the order is kept with the widths (capture); Esc or a release out of the
table leave everything as it was; a fixed column does not move and no line lands beside it; near an edge the table
scrolls. CASA_COLUMN_PHOTO names a photo taken during the drag."""
import os
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPoint, QPointF, Qt

from . import _pointer as gesture
from .table_fixtures import TableScene, columns


def named(root, name):
    stack = [root]
    while stack:
        item = stack.pop()
        if item.objectName() == name:
            return item
        stack.extend(item.childItems())
    return None

# the table narrower and lower than its window: room out of it for the pointer
SCENE = """
import QtQuick
import Casa.Controls as C
Item {
    width: 1280; height: 800
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: table.rasterReady
    C.DataTable { id: table; objectName: "dragTable"; width: 1000; height: 640; reducedMotion: true
        model: fixtureModel; columns: fixtureColumns; state: fixtureState }
}
"""


class ColumnDragTests(unittest.TestCase):
    def setUp(self):
        self.s = TableScene(False, SCENE)
        self.addCleanup(self.s.close)
        self.t = named(self.s.root, 'dragTable')
        layout = columns()
        layout[0].fixed = True              # the first column fixed, as one with the arrow that opens a row
        self.s.columns.configure(layout)
        self.s.wait()

    def keys(self):
        return [c['key'] for c in self.s.columns.items]

    def heading(self, key):
        return named(self.t, 'columnEdge-' + key).parentItem()

    def point(self, key, at=0.5):
        h = self.heading(key)
        p = h.mapToScene(QPointF(h.width() * at, h.height() / 2))
        return QPoint(round(p.x()), round(p.y()))

    def edge(self, key, at=1.0):
        h = self.heading(key)
        return h.mapToScene(QPointF(h.width() * at, 0)).x()

    def drag(self, key, to, steps=6):
        start = self.point(key)
        gesture.press(self.s.window, start)
        for i in range(1, steps + 1):
            gesture.move(self.s.window, QPoint(start.x() + (to.x() - start.x()) * i // steps,
                                               start.y() + (to.y() - start.y()) * i // steps))
            self.s.wait()

    def test_the_label_follows_the_line_shows_the_place_and_the_release_moves(self):
        before = self.keys()
        key, past = before[2], before[4]
        lefts = {k: self.edge(k, 0) for k in before}
        target = QPoint(round(self.edge(past)) - 3, self.point(key).y())
        self.drag(key, target)
        label, line = named(self.t, 'columnDragLabel'), named(self.t, 'columnDropLine')
        self.assertTrue(label.isVisible(), 'the title follows the pointer')
        middle = label.mapToScene(QPointF(label.width() / 2, 0)).x()
        self.assertAlmostEqual(middle, target.x(), delta=2, msg='the label at the pointer')
        self.assertLess(label.property('opacity'), 1, 'half seen through')
        self.assertTrue(line.isVisible(), 'the line where it will land')
        self.assertAlmostEqual(line.mapToScene(QPointF(line.width() / 2, 0)).x(), self.edge(past), delta=2,
                               msg='the line at the edge between the two columns it will go between')
        self.assertEqual(line.property('color'), self.s.tokens.property('colors')['accent'])
        self.assertEqual({k: self.edge(k, 0) for k in before}, lefts, 'the other columns stay put while dragged')
        self.assertLess(self.heading(key).property('opacity'), 1, 'the column carried, faded in its place')
        if os.environ.get('CASA_COLUMN_PHOTO'):
            self.s.window.grabWindow().save(os.environ['CASA_COLUMN_PHOTO'])
        gesture.release(self.s.window, target)
        self.s.wait()
        expected = [k for k in before if k != key]
        expected.insert(expected.index(past) + 1, key)
        self.assertEqual(self.keys(), expected)
        self.assertFalse(label.isVisible())
        self.assertEqual([c['key'] for c in self.s.columns.capture()['columns'] if c['visible']], expected,
                         'the order kept as the widths are')
        self.assertEqual(self.t.property('sortKey'), '', 'a drag is not a click on the title')

    def test_esc_and_a_release_out_of_the_table_cancel(self):
        before = self.keys()
        key = before[3]
        self.drag(key, QPoint(round(self.edge(before[5])) - 3, self.point(key).y()))
        gesture.key(self.s.window, Qt.Key.Key_Escape)
        self.s.wait()
        self.assertFalse(named(self.t, 'columnDragLabel').isVisible(), 'Esc: the label goes')
        gesture.release(self.s.window, self.point(before[5]))
        self.s.wait()
        self.assertEqual(self.keys(), before, 'Esc: the order as it was')
        self.assertEqual(self.t.property('sortKey'), '', 'Esc: not a click either')
        # past the table's right edge, in the window (the table is narrower than it)
        out = QPoint(round(self.t.mapToScene(QPointF(self.t.width(), 0)).x()) + 120, self.point(key).y())
        self.drag(key, out)
        self.assertFalse(named(self.t, 'columnDropLine').isVisible(), 'out of the table: no place to land')
        gesture.release(self.s.window, out)
        self.s.wait()
        self.assertEqual(self.keys(), before, 'released out of the table: the order as it was')
        self.assertFalse(named(self.t, 'columnDropLine').isVisible())

    def test_a_fixed_column_stays_and_none_lands_beside_it(self):
        before = self.keys()
        self.drag(before[0], QPoint(round(self.edge(before[2])), self.point(before[0]).y()))
        self.assertFalse(named(self.t, 'columnDragLabel').isVisible(), 'the fixed column is not carried')
        gesture.release(self.s.window, self.point(before[2]))
        self.s.wait()
        key = before[3]
        self.drag(key, QPoint(round(self.edge(before[0], 0)) + 2, self.point(key).y()))
        line = named(self.t, 'columnDropLine')
        self.assertAlmostEqual(line.mapToScene(QPointF(line.width() / 2, 0)).x(), self.edge(before[0]), delta=2,
                               msg='the line after the fixed column, never before it')
        gesture.release(self.s.window, QPoint(round(self.edge(before[0], 0)) + 2, self.point(key).y()))
        self.s.wait()
        got = self.keys()
        self.assertEqual(got[0], before[0], 'the fixed column first')
        self.assertEqual(got[1], key)

    def test_near_the_edge_the_table_scrolls(self):
        self.t.setWidth(560)
        self.s.wait()
        view = self.t.property('view')
        self.assertEqual(view.property('contentX'), 0)
        key = self.keys()[1]
        right = QPoint(round(self.t.mapToScene(QPointF(self.t.width() - 6, 0)).x()), self.point(key).y())
        self.drag(key, right)
        gesture.pump(400) if gesture.REAL else [self.s.wait() for _ in range(8)]
        self.assertGreater(view.property('contentX'), 0, 'the table scrolls under the label')
        gesture.key(self.s.window, Qt.Key.Key_Escape)
        gesture.release(self.s.window, right)
        self.s.wait()


    def test_a_release_out_of_the_window_cancels(self):
        """Released past the window, on the screen (21/11/2026: on a screen smaller than the window the pointer was held
        at the screen's edge and its events came with a false place; here the window and the point are on the screen)."""
        window = self.s.window
        area = window.screen().availableGeometry()
        window.resize(min(window.width(), area.width() - 40), min(window.height(), area.height() - 200))
        window.setPosition(area.left() + 20, area.top() + 20)
        self.s.wait()
        before = self.keys()
        key = before[3]
        out = QPoint(self.point(key).x() + 150, window.height() + 80)
        if gesture.REAL and not area.contains(window.mapToGlobal(out)):
            self.skipTest('no room under the window on this screen')
        self.drag(key, out)
        gesture.release(self.s.window, out)
        self.s.wait()
        self.assertEqual(self.keys(), before, 'released out of the window: the order as it was')


if __name__ == '__main__':
    unittest.main()
