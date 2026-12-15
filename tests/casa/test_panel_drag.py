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
