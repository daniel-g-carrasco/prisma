# SPDX-License-Identifier: GPL-3.0-or-later
"""The DataTable's order shown on its column with the kit's full arrow (Daniel 21/11/2026: «non compare la freccettina
verso il basso o verso l'alto quando si riordina»), and the two variants of headerFeedback, photographed side by side
when CASA_SORT_PHOTOS names a folder."""
import os
import time
import unittest
from pathlib import Path

import _setup  # noqa: F401
from PySide6.QtCore import QPoint
from PySide6.QtTest import QTest

from ._surface_probe import APP
from .table_fixtures import KEYS, TableScene


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def wait(seconds=0.4):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class SortArrowTests(unittest.TestCase):
    def arrows(self, s):
        return [i for i in walk(s.root) if i.objectName() == 'sortArrow' and i.isVisible()]

    def test_arrow_follows_the_order(self):
        for theme in ('light', 'dark'):
            s = TableScene(False, options={'theme': theme})
            try:
                self.assertEqual(self.arrows(s), [], 'no order, no arrow')
                for order, direction in (('ascending', 'up'), ('descending', 'down')):
                    s.call('requestSort', KEYS[2])
                    s.wait()
                    wait()
                    self.assertEqual(s.root.property('sortOrder'), order)
                    shown = self.arrows(s)
                    self.assertEqual(len(shown), 1, 'one arrow, on the ordered column')
                    self.assertEqual(shown[0].property('direction'), direction)
                    heading = shown[0].parentItem()
                    self.assertEqual(heading.property('modelData')['key'], KEYS[2])
                    text = next(i for i in walk(heading) if i.objectName() == 'headingText')
                    self.assertLessEqual(text.x() + text.width(), shown[0].x(), 'the title ends before the arrow')
                self.photograph(s, theme)
                s.call('requestSort', KEYS[2])
                s.wait()
                wait()
                self.assertEqual(self.arrows(s), [], 'the third click takes the order away')
            finally:
                s.close()

    def photograph(self, s, theme):
        folder = os.environ.get('CASA_SORT_PHOTOS')
        if not folder:
            return
        Path(folder).mkdir(parents=True, exist_ok=True)
        header = next(i for i in walk(s.root) if i.objectName() == 'dataHeader')
        name = 'chiaro' if theme == 'light' else 'scuro'
        for feedback in (False, True):
            s.root.setProperty('headerFeedback', feedback)
            heading = next(i for i in walk(header) if i.property('modelData') and i.property('modelData')['key'] == KEYS[4])
            point = heading.mapToScene(heading.boundingRect().center()).toPoint()
            QTest.mouseMove(s.window, point + QPoint(1, 0))
            QTest.mouseMove(s.window, point)
            wait()
            # the software compositor draws the table again when asked (DataTable.redraw)
            s.call('redraw')
            s.wait()
            wait()
            image = s.window.grabWindow()
            scale = image.width() / s.window.width()
            image.copy(0, 0, int(900 * scale), int((header.height() + 3 * 30) * scale)).save(
                str(Path(folder) / f'intestazione-{"con" if feedback else "senza"}-{name}.png'))


if __name__ == '__main__':
    unittest.main()
