# SPDX-License-Identifier: GPL-3.0-or-later
"""The expander of a tree table: the hand where a click opens or closes, the sensitive area the arrow's box with the
same margin on each side, and two quick clicks that never cover the first cell with its text (Daniel 27/11/2026 on
Quotario's bill: over the arrow the pointer stayed an arrow; «dopo averlo aperto chiuso un po' di volte sparisce il
pallino»). Real Quick scene, offscreen."""
import unittest
from contextlib import contextmanager

import _setup  # noqa: F401
from PySide6.QtCore import QObject, QPointF, Qt
from PySide6.QtTest import QSignalSpy, QTest

from ._surface_probe import APP, class_name, scene
from .table_fixtures import TableScene, arrow_of
from .test_core import messages

TREES = {
    'Tree': 'C.Tree { width: 400; height: 300; expandedIds: ["a"];'
            ' model: [{id: "a", text: "A", children: [{id: "a1", text: "A1"}]}, {id: "b", text: "B"}] }',
    'TotalsTree': 'C.TotalsTree { width: 400; height: 300; expandedIds: ["a"];'
                  ' model: [{id: "a", text: "A", children: [{id: "a1", text: "A1"}]}, {id: "b", text: "B"}] }',
}


class TableExpanderTests(unittest.TestCase):
    @contextmanager
    def scene(self):
        with messages() as warnings:
            scene = TableScene()
            try:
                yield scene
            finally:
                scene.close()
        self.assertEqual(warnings, [])

    def hand_at(self, s, cell, x, y):
        QTest.mouseMove(s.window, cell.mapToScene(QPointF(x, y)).toPoint())
        s.app.processEvents()
        return s.root.findChild(QObject, 'dataPointer').property('cursorShape') == Qt.CursorShape.PointingHandCursor

    def test_the_area_is_the_arrow_with_equal_margins_as_tall_as_the_row(self):
        with self.scene() as s:
            cell = s.cell(0, 0)
            arrow = arrow_of(cell)
            margin = cell.property('expanderMargin')
            self.assertGreater(margin, 0)
            left, right = cell.property('expanderLeft'), cell.property('expanderRight')
            self.assertEqual(arrow.x() - left, right - (arrow.x() + arrow.width()))
            self.assertEqual(arrow.x() - left, margin)
            self.assertLessEqual(right, cell.width())
            toggle = QSignalSpy(s.root.toggleRequested)
            for x, y, inside in ((left + 1, 1, True), (right - 1, cell.height() - 1, True),
                                 (left - 1, cell.height() / 2, False), (right + 1, cell.height() / 2, False)):
                before = toggle.count()
                QTest.mouseClick(s.window, Qt.MouseButton.LeftButton, pos=cell.mapToScene(QPointF(x, y)).toPoint())
                s.wait()
                cell = s.cell(0, 0)
                self.assertEqual(toggle.count() - before, 1 if inside else 0, (x, y))

    def test_the_hand_shows_over_the_arrow_only(self):
        with self.scene() as s:
            cell = s.cell(0, 0)
            left, right = cell.property('expanderLeft'), cell.property('expanderRight')
            middle = cell.height() / 2
            self.assertTrue(self.hand_at(s, cell, (left + right) / 2, middle))
            self.assertTrue(self.hand_at(s, cell, left + 1, 1))
            self.assertFalse(self.hand_at(s, cell, left - 1, middle))
            self.assertFalse(self.hand_at(s, s.cell(0, 1), 20, middle))
            s.model.toggle('e:0')
            s.wait()
            measure = s.cell(1, 0)                         # a measure line: no arrow, no hand
            self.assertIsNone(arrow_of(measure))
            self.assertFalse(self.hand_at(s, measure, (left + right) / 2, middle))
            self.assertTrue(self.hand_at(s, s.cell(0, 0), (left + right) / 2, middle))
            QTest.mouseMove(s.window, s.cell(0, 1).mapToScene(QPointF(20, middle)).toPoint())
            s.app.processEvents()
            # the cell's text open, or rows carried: the pointer does not change
            s.state.choose('e:0', 0)
            s.state.set_column('description')
            s.call('inlineCurrent')
            self.assertTrue(s.root.property('editing'))
            self.assertFalse(self.hand_at(s, s.cell(0, 0), (left + right) / 2, middle))
            s.call('closeText')
            s.root.setProperty('dragKeys', ['e:2'])
            self.assertFalse(self.hand_at(s, s.cell(0, 0), (left + right) / 2, middle))
            s.root.setProperty('dragKeys', [])

    def test_quick_clicks_on_the_arrow_never_cover_the_first_cell(self):
        with self.scene() as s:
            toggle = QSignalSpy(s.root.toggleRequested)
            for key, row in (('e:0', 0), ('e:0', 0), ('e:2', 2), ('e:0', 0)):
                cell = s.cell(row, 0)
                arrow = arrow_of(cell)
                point = cell.mapToScene(QPointF(arrow.x() + arrow.width() / 2, cell.height() / 2)).toPoint()
                QTest.mouseMove(s.window, point)
                before = toggle.count()
                QTest.mouseDClick(s.window, Qt.MouseButton.LeftButton, pos=point)
                s.wait()
                self.assertEqual(toggle.count() - before, 2, key)          # two clicks: open and close
                self.assertFalse(s.root.property('editing'), key)
                self.assertTrue(arrow_of(s.cell(row, 0)).isVisible(), key)
            # a double click on the text still opens it
            label = s.cell(0, 1).property('textItem')
            QTest.mouseDClick(s.window, Qt.MouseButton.LeftButton,
                              pos=label.mapToScene(QPointF(4, label.height() / 2)).toPoint())
            self.assertTrue(s.root.property('editing'))

    def test_the_trees_show_the_hand_over_their_arrows(self):
        """The panel's trees (Quotario's Categories) open a row from their arrow as well."""
        from PySide6.QtCore import QPoint
        for name, source in TREES.items():
            view, root, _engine, _component = scene('import QtQuick; import Casa.Controls as C; ' + source)
            try:
                arrows = [item for item in _descendants(root) if class_name(item).startswith('Chevron')
                          and item.isVisible() and item.parentItem().isVisible() and item.parentItem().opacity() > 0]
                self.assertEqual(len(arrows), 1, name)            # "a" opens; "a1" and "b" do not
                arrow = arrows[0]
                QTest.mouseMove(view, arrow.mapToScene(QPointF(arrow.width() / 2, arrow.height() / 2)).toPoint())
                APP.processEvents()
                self.assertEqual(view.cursor().shape(), Qt.CursorShape.PointingHandCursor, name)
                # the same row, on its name: the plain pointer
                QTest.mouseMove(view, QPoint(int(root.width()) - 40, 2 + int(arrow.mapToScene(QPointF(0, 0)).y())))
                APP.processEvents()
                self.assertNotEqual(view.cursor().shape(), Qt.CursorShape.PointingHandCursor, name)
            finally:
                view.close()


def _descendants(item):
    pending = [item]
    while pending:
        here = pending.pop()
        yield here
        pending.extend(here.childItems())


if __name__ == '__main__':
    unittest.main()
