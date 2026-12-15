# SPDX-License-Identifier: GPL-3.0-or-later
"""The cell's field opens with the text where the cell had it (Daniel 21/11/2026: on a long text, a double click to
select it, the words jumped: 4 px at the top, the text wrapped in the row's height and scrolled to the word). The first
line stays on the cell's line and at its inset, nothing scrolls, the field is as tall as the whole text. Real gestures
in the acceptance (_pointer)."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QObject, QPointF

from . import _pointer as gesture
from ._surface_probe import APP, class_name
from .table_fixtures import TableScene


def wait(seconds=0.4):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


class CellTextPlaceTests(unittest.TestCase):
    def test_the_text_stays_where_it_was(self):
        s = TableScene(False)
        try:
            s.root.findChild(QObject, 'dataViewport').setProperty('contentX', 0)
            s.wait()
            cell = s.cell(3, 1)
            label = next(i for i in walk(cell) if 'Text' in class_name(i) and i.property('text'))
            before = label.mapToScene(QPointF(0, 0))
            point = cell.mapToScene(cell.boundingRect().center()).toPoint()
            gesture.click(s.window, point)
            gesture.double_click(s.window, point)
            wait()
            editor = s.root.findChild(QObject, 'cellText')
            field = s.root.findChild(QObject, 'cellTextField')
            self.assertTrue(editor.property('visible'))
            first = field.mapToScene(QPointF(field.property('leftPadding'), field.property('topPadding')))
            self.assertAlmostEqual(first.x(), before.x(), delta=1, msg='the same inset')
            self.assertAlmostEqual(first.y(), before.y(), delta=1.5, msg='the same line')
            self.assertEqual(editor.property('contentY'), 0, 'nothing scrolled')
            self.assertGreaterEqual(editor.height() + 0.5, field.property('contentHeight'), 'the whole text in view')
        finally:
            s.close()


if __name__ == '__main__':
    unittest.main()
