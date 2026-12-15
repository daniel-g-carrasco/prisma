# SPDX-License-Identifier: GPL-3.0-or-later
"""What one step of a dragged panel border costs, outside the graphics card: the time from the new width to the frame
laid out, and the Python functions QML calls on the way, by name. Run from tests/:

    python -m casa.drag_profile            # offscreen: the main thread's work alone
    CASA_COLLAUDO=1 python -m casa.drag_profile

A tool of the investigation of 21/11/2026 (Daniel: the content must follow the border live); kept to measure again."""
import cProfile
import io
import json
import pstats
import statistics
import sys
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QUrl

from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PANEL = QUrl.fromLocalFile(str(FIXTURES / 'panel.qml'))


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


class Probe(WorkbenchFixture):
    def run(self, page, context, steps=40, flush=False, keep_mask=True):
        Page = self.module('pages').Page
        _ctl, window, _ = self.make(pages=[Page('one', 'One', QUrl.fromLocalFile(str(FIXTURES / page)), flush=flush)],
                                    extra_services={'panels': [{'id': 'project', 'title': 'Synthetic', 'source': PANEL}]},
                                    context=context)
        if flush:
            center = next(i for i in walk(window.contentItem()) if i.objectName() == 'centralPanel')
            # Compare the same content with only the texture policy changed.
            center.setProperty('keepMaskOnResize', keep_mask)
        window.resize(1600, 900)
        end = time.monotonic() + 2.5
        while time.monotonic() < end:
            APP.processEvents()
        workspace = next(i for i in walk(window.contentItem()) if i.objectName() == 'workspace')
        frames = []
        window.frameSwapped.connect(lambda: frames.append(time.perf_counter()))
        workspace.setProperty('resizing', True)
        start = workspace.property('leftExtent')
        times = []
        profile = cProfile.Profile()
        for step in range(1, steps + 1):
            count = len(frames)
            began = time.perf_counter()
            profile.enable()
            workspace.setProperty('leftExtent', start + step * 4)
            window.update()
            deadline = time.monotonic() + 2
            while len(frames) == count and time.monotonic() < deadline:
                APP.processEvents()
            profile.disable()
            if len(frames) == count:
                raise RuntimeError(f"No rendered frame at drag step {step}")
            times.append((time.perf_counter() - began) * 1000)
        # the release: what waited for it (heights, wrapped texts) is done here, once
        count = len(frames)
        began = time.perf_counter()
        workspace.setProperty('resizing', False)
        window.update()
        deadline = time.monotonic() + 5
        while len(frames) == count and time.monotonic() < deadline:
            APP.processEvents()
        release = (time.perf_counter() - began) * 1000
        out = io.StringIO()
        stats = pstats.Stats(profile, stream=out).sort_stats('cumulative')
        rows = []
        for (filename, line, name), (cc, nc, tt, ct, _callers) in stats.stats.items():
            if 'casa' in filename.replace('\\', '/') or 'tests' in filename.replace('\\', '/'):
                rows.append({'name': name, 'file': filename.rsplit('\\', 1)[-1].rsplit('/', 1)[-1], 'line': line,
                             'calls_per_step': round(nc / steps, 1), 'ms_per_step': round(ct * 1000 / steps, 2)})
        rows.sort(key=lambda r: -r['ms_per_step'])
        return {'renderer': window.rendererInterface().graphicsApi().name, 'steps': steps,
                'median_ms': round(statistics.median(times), 1), 'max_ms': round(max(times), 1),
                'release_ms': round(release, 1),
                'python_ms_per_step': round(sum(r['ms_per_step'] for r in rows if r['name'] != '<lambda>'), 2),
                'python': rows[:12]}


def main():
    """argv[1]: the report; argv[2]: light or table (one window a process: a second one did not show in time)."""
    from .table_fixtures import SyntheticModel, columns
    which = sys.argv[2] if len(sys.argv) > 2 else 'light'
    probe = Probe()
    probe.setUp()
    try:
        if which == 'light':
            result = probe.run('page.qml', {})
        else:
            model = SyntheticModel(True)
            layout = probe.module('columns').ColumnsController()
            layout.configure(columns())
            state = probe.module('table_state').TableState()
            result = probe.run('flush_table_page.qml' if which == 'flush-table' else 'table_page.qml',
                               {'fixtureModel': model, 'fixtureColumns': layout, 'fixtureState': state},
                               flush=which == 'flush-table', keep_mask='no-mask' not in sys.argv)
    finally:
        probe.tearDown()
    result = {'platform': APP.platformName(), 'page': which, 'keep_mask': 'no-mask' not in sys.argv, **result}
    print(json.dumps(result, indent=1))
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'w', encoding='utf8') as file:
            file.write(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()


class DragProfileTests(unittest.TestCase):
    """The profile as a scene of the acceptance: CASA_DRAG_PROFILE names the folder of the two reports."""
    def test_profile(self):
        import os
        folder = os.environ.get('CASA_DRAG_PROFILE')
        if not folder:
            self.skipTest('a measure, asked by CASA_DRAG_PROFILE')
        from .table_fixtures import SyntheticModel, columns
        for which in ('light', 'table'):
            probe = Probe()
            probe.setUp()
            try:
                if which == 'light':
                    result = probe.run('page.qml', {})
                else:
                    model = SyntheticModel(True)
                    layout = probe.module('columns').ColumnsController()
                    layout.configure(columns())
                    state = probe.module('table_state').TableState()
                    result = probe.run('table_page.qml', {'fixtureModel': model, 'fixtureColumns': layout,
                                                          'fixtureState': state})
            finally:
                probe.tearDown()
            result = {'platform': APP.platformName(), 'page': which, 'keep_mask': 'no-mask' not in sys.argv, **result}
            with open(f'{folder}/profilo-{which}.json', 'w', encoding='utf8') as file:
                file.write(json.dumps(result, indent=1))
