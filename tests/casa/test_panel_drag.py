# SPDX-License-Identifier: GPL-3.0-or-later
"""Dragging the border of a panel lays the page out once for each turn of the events (Daniel 21/11/2026: in Meridiana
the borders are jerky in every phase): the pointer gives several moves in a frame, the page follows the last one."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest

from ._surface_probe import APP
from ._viewport_drag import check_drag
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PANEL = QUrl.fromLocalFile(str(FIXTURES / 'panel.qml'))


def wait(seconds=1.5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


class PanelDragTests(WorkbenchFixture, unittest.TestCase):
    def test_only_viewports_stay_in_place_until_release_or_cancel(self):
        panels = [{'id': key, 'title': key, 'source': PANEL} for key in ('project', 'properties', 'checks')]
        ctl, window, _ = self.make(extra_services={'panels': panels, 'layout_pins': {'checks_open': True}},
                                   window_size=(1600, 1000))
        self.assertTrue(window.setProperty('viewportPages', ['first']))
        QTest.qWait(600)
        items = {i.objectName(): i for i in walk(window.contentItem())}
        page = items['page_first'].property('item')
        for edge in ('left', 'right', 'bottom'):
            with self.subTest(edge=edge):
                check_drag(self, window, items, page, edge)
        check_drag(self, window, items, page, 'left', cancel=True)
        width = page.width()
        window.resize(window.width() + 40, window.height())
        QTest.qWait(100)
        self.assertEqual(page.width(), width + 40)
        self.assertTrue(ctl.select_page('second'))
        QTest.qWait(600)
        check_drag(self, window, items, items['page_second'].property('item'), 'left', fixed=False)

    def test_one_layout_for_many_moves(self):
        panels = [{'id': 'project', 'title': 'Synthetic tree', 'source': PANEL}]
        _ctl, window, _ = self.make(extra_services={'panels': panels})
        window.resize(1400, 900)
        wait()
        items = {i.objectName(): i for i in walk(window.contentItem())}
        handle, central, workspace = items['leftResizeHandle'], items['centralPanel'], items['workspace']
        page = next(i for i in walk(central) if i.objectName().startswith('page_') and i.isVisible())
        page_widths = []
        page.widthChanged.connect(lambda: page_widths.append(page.width()))
        widths = []
        central.widthChanged.connect(lambda: widths.append(central.width()))
        start = handle.mapToScene(handle.boundingRect().center()).toPoint()
        before = workspace.property('leftExtent')
        QTest.mousePress(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
        # the moves sent one after the other with no turn of the events between them, as a fast pointer in a frame
        for step in range(1, 11):
            point = QPointF(start + QPoint(step * 6, 0))
            APP.sendEvent(window, QMouseEvent(QEvent.Type.MouseMove, point, QPointF(window.mapToGlobal(point.toPoint())),
                                              Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton,
                                              Qt.KeyboardModifier.NoModifier))
        APP.processEvents()
        moved = list(widths)
        QTest.mouseRelease(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start + QPoint(60, 0))
        wait(0.5)
        self.assertLessEqual(len(moved), 2, f'ten moves in one turn laid the page out {len(moved)} times')
        # Meridiana d338e66f: while the edge is held the page keeps its size, laid out once at the release
        self.assertLessEqual(len(page_widths), 1, f'the page followed the drag: {page_widths}')
        self.assertAlmostEqual(workspace.property('leftExtent'), before + 60, delta=1, msg='the border at the last move')


if __name__ == '__main__':
    unittest.main()
