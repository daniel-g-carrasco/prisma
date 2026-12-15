# SPDX-License-Identifier: GPL-3.0-or-later
"""On the graphics card only (tools/collaudo_scheda.py): the left panel's border dragged with the system's pointer over
a page with the table of 50,000 rows (Large) and over a light page, the frames' times measured on the real window
(Meridiana d338e66f: 100-135 ms a frame before, 26-35 after, Dell 4K). The figures go into CASA_DRAG_REPORT."""
import itertools
import json
import os
import re
import statistics
import time
import unittest
from pathlib import Path

import _setup  # noqa: F401
from PySide6.QtCore import QPoint, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication

from . import _pointer as gesture
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PANEL = QUrl.fromLocalFile(str(FIXTURES / 'panel.qml'))


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


@unittest.skipIf(not gesture.REAL, 'the frames of the real window, with the system pointer')
class PanelDragFrameTests(WorkbenchFixture, unittest.TestCase):
    def measure(self, page, context):
        Page = self.module('pages').Page
        _ctl, window, _ = self.make(pages=[Page('one', 'One', QUrl.fromLocalFile(str(FIXTURES / page)))],
                                    extra_services={'panels': [{'id': 'project', 'title': 'Synthetic', 'source': PANEL}]},
                                    context=context)
        window.resize(1600, 900)
        gesture.pump(2500)
        handle = next(i for i in walk(window.contentItem()) if i.objectName() == 'leftResizeHandle')
        start = handle.mapToScene(handle.boundingRect().center()).toPoint()
        stamps, timing = [], []
        window.frameSwapped.connect(lambda: stamps.append(time.perf_counter()))
        # QSG_RENDER_TIMING=1 in the acceptance's environment: Qt says for each frame where its time went
        previous = qInstallMessageHandler(lambda _kind, _context, text: timing.append(text))
        marks = {}
        began = time.perf_counter()
        gesture.press(window, start)
        marks['press_ms'] = round((time.perf_counter() - began) * 1000)
        stamps.clear()
        timing.clear()
        for step in range(1, 61):
            began = time.perf_counter()
            gesture.move(window, start + QPoint(step * 4, 0))
            if step <= 3:
                marks[f'move{step}_ms'] = round((time.perf_counter() - began) * 1000)
        workspace = next(i for i in walk(window.contentItem()) if i.objectName() == 'workspace')
        held = bool(workspace.property('holdContent'))
        costs = workspace.property('stepCosts')
        costs = list(costs.toVariant() if hasattr(costs, 'toVariant') else costs)
        began = time.perf_counter()
        gesture.release(window, start + QPoint(240, 0))
        marks['release_ms'] = round((time.perf_counter() - began) * 1000)
        qInstallMessageHandler(previous)
        parts = {}
        for line in timing:
            for name, value in re.findall(r'(polish|sync|render|swap|animations)=(\d+)', line):
                parts.setdefault(name, []).append(int(value))
        steps = [(b - a) * 1000 for a, b in itertools.pairwise(stamps)]
        return {'frames': len(stamps), 'median_ms': round(statistics.median(steps), 1) if steps else None,
                'max_ms': round(max(steps), 1) if steps else None,
                'marks': marks, 'long_frames_at': [i for i, step in enumerate(steps) if step > 200],
                'held_at_the_end': held,
                # the cost of a step (from the new size to its frame drawn): the frames' gaps follow the hand
                'step_median_ms': round(statistics.median(costs), 1) if costs else None,
                'step_max_ms': max(costs) if costs else None, 'steps': costs[:40],
                'parts_median_ms': {k: statistics.median(v) for k, v in parts.items()},
                'parts_max_ms': {k: max(v) for k, v in parts.items()}}

    def test_drag_over_a_large_table_and_a_light_page(self):
        from .table_fixtures import SyntheticModel, columns
        model = SyntheticModel(True)
        layout = self.module('columns').ColumnsController()
        layout.configure(columns())
        state = self.module('table_state').TableState()
        table = self.measure('table_page.qml', {'fixtureModel': model, 'fixtureColumns': layout, 'fixtureState': state})
        light = self.measure('page.qml', {})
        screen = QGuiApplication.primaryScreen()
        report = {'screen': screen.name(), 'scale': screen.devicePixelRatio(), 'table_50000_rows': table, 'light': light}
        if os.environ.get('CASA_DRAG_REPORT'):
            Path(os.environ['CASA_DRAG_REPORT']).write_text(json.dumps(report, indent=2), encoding='utf8')
        print(json.dumps(report))
        # Daniel 21/11/2026: the content follows live; a step within two frames over the large table, within one or
        # two over a light page (the gaps between frames are the hand's, not the work's)
        self.assertFalse(table['held_at_the_end'], f'the content stayed live over the table: {table}')
        self.assertLessEqual(table['step_median_ms'], 33, f'a step over the table: {table}')
        self.assertLessEqual(light['step_median_ms'], 20, f'a step over a light page: {light}')


if __name__ == '__main__':
    unittest.main()
