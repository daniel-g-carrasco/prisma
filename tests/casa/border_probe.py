# SPDX-License-Identifier: GPL-3.0-or-later
"""A measure, not a test (21/11/2026, Daniel's recording of Quotario): the bottom border of a panel over a table of
50,000 rows, moved fast, with the pointer and the border at every frame. Run from tests/, on the graphics card:

    CASA_BORDER_PROBE=<report.json> python tools/collaudo_scheda.py --scenes casa.border_probe --allow-primary
"""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPoint, QUrl

from . import _pointer as gesture
from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture
from .test_border_follows import PANELS, wait, walk


class FastBorderProbe(WorkbenchFixture, unittest.TestCase):
    """A measure (CASA_BORDER_PROBE names the report): the bottom border over a table of 50,000 rows, moved fast (a
    move every 8 ms), the pointer and the border at every frame."""
    def test_probe(self):
        import json
        import os
        target = os.environ.get('CASA_BORDER_PROBE')
        if not target:
            self.skipTest('a measure, asked by CASA_BORDER_PROBE')
        from PySide6.QtGui import QCursor
        from PySide6.QtTest import QTest

        from .table_fixtures import SyntheticModel, columns
        Page = self.module('pages').Page
        model = SyntheticModel(True)
        layout = self.module('columns').ColumnsController()
        layout.configure(columns())
        state = self.module('table_state').TableState()
        _ctl, window, _ = self.make(pages=[Page('one', 'One', QUrl.fromLocalFile(str(FIXTURES / 'table_page.qml')))],
                                    extra_services={'panels': PANELS, 'layout_pins': {'checks_open': True}},
                                    context={'fixtureModel': model, 'fixtureColumns': layout, 'fixtureState': state})
        window.resize(1400, 900)
        wait(2.5)
        handle = next(i for i in walk(window.contentItem()) if i.objectName() == 'bottomResizeHandle')
        workspace = next(i for i in walk(window.contentItem()) if i.objectName() == 'workspace')
        taken = handle.mapToScene(handle.boundingRect().center()).toPoint()
        grip = taken.y() - handle.mapToScene(handle.boundingRect().center()).y()
        pointer = [taken.y()]
        frames = []
        window.frameSwapped.connect(lambda: frames.append((time.perf_counter(), pointer[0],
            round(handle.mapToScene(handle.boundingRect().center()).y() + grip, 1), workspace.property('holdContent'))))
        gesture.press(window, taken)
        path = list(range(-4, -320, -4)) + list(range(-320, 200, 4)) + list(range(200, -1, -4))
        for offset in path:
            point = taken + QPoint(0, offset)
            pointer[0] = point.y()
            if gesture.REAL:
                QCursor.setPos(window.screen(), window.mapToGlobal(point))
            else:
                QTest.mouseMove(window, point)
            gesture.pump(8)
        gesture.pump(300)
        gesture.release(window, taken)
        lags = [abs(p - b) for _t, p, b, _h in frames]
        with open(target, 'w', encoding='utf8') as file:
            json.dump({'platform': APP.platformName(), 'frames': len(frames), 'max_gap': max(lags),
                       'median_gap': sorted(lags)[len(lags) // 2], 'held': any(h for *_x, h in frames),
                       'rows': frames}, file)
