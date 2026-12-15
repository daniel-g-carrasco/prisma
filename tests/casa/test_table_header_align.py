# SPDX-License-Identifier: GPL-3.0-or-later
"""The DataTable's headings stand over their columns (Daniel 21/11/2026, Quotario: «iffa» for «Tariffa» with the table
scrolled all the way to the left): at no scroll the first title is whole, after a resize of the window, of a column and
a scroll there and back, at three scales of the screen."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

import _setup  # noqa: F401

TESTS = Path(__file__).resolve().parents[1]

PROBE = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
import _setup  # noqa
from casa.table_fixtures import TableScene, KEYS
from casa._surface_probe import APP

def named(root, name):
    stack = [root]
    while stack:
        item = stack.pop()
        if item.objectName() == name:
            return item
        stack.extend(item.childItems())

s = TableScene(False)
out = []
def measure(step):
    s.wait()
    for _ in range(10):
        APP.processEvents()
    header, rows = named(s.root, 'dataHeader'), named(s.root, 'dataViewport')
    headings = header.childItems()[0]
    first = headings.childItems()[0]
    title = next(i for i in first.childItems() if i.property('text') is not None)
    cell = min((i for i in rows.property('contentItem').childItems() if i.isVisible() and i.height() > 0),
               key=lambda i: (i.x(), i.y()))
    out.append({'step': step, 'origin': rows.property('originX'), 'contentX': rows.property('contentX'),
                'heading': round(first.mapToScene(first.boundingRect().topLeft()).x(), 1),
                'cell': round(cell.mapToScene(cell.boundingRect().topLeft()).x(), 1),
                'title': round(title.mapToScene(title.boundingRect().topLeft()).x(), 1),
                'table': round(s.root.mapToScene(s.root.boundingRect().topLeft()).x(), 1)})
measure('start')
s.window.resize(700, 600); measure('narrow')
rows = named(s.root, 'dataViewport')
rows.setProperty('contentX', rows.property('contentWidth')); measure('scrolled right')
s.columns.resize(KEYS[1], 420); measure('column wider')
s.window.resize(1280, 800); measure('wide again')
rows.setProperty('contentX', rows.property('originX')); measure('back to the left')
s.columns.resize(KEYS[0], 40); s.columns.resize(KEYS[0], 160); measure('first column resized')
rows.setProperty('contentX', rows.property('contentWidth')); measure('scrolled right again')
s.columns.resize(KEYS[0], 400); s.columns.set_visible(KEYS[2], False); s.model.beginResetModel(); s.model.endResetModel()
measure('left columns changed while scrolled')
rows.setProperty('contentX', rows.property('originX')); measure('to the left after the change')
# Quotario (21/11/2026, on the Dell): a column narrowed by restoring the columns while the table is scrolled
rows.setProperty('contentX', 600); measure('scrolled for the restore')
state = s.columns.capture()
for column in state['columns']:
    if column['key'] == KEYS[1]:
        column['preferred'] = 230
s.columns.restore(state); measure('narrowed by a restore while scrolled')
rows.setProperty('contentX', rows.property('originX')); measure('to the left after the restore')
rows.setProperty('contentX', 0); measure('contentX 0 after the restore')
print('RESULT ' + json.dumps(out))
s.close()
'''


class HeaderAlignmentTests(unittest.TestCase):
    def test_first_title_whole_and_headings_over_their_columns(self):
        for scale in ('1', '1.5', '2'):
            env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR=scale)
            run = subprocess.run([sys.executable, '-c', PROBE, str(TESTS)], env=env, cwd=TESTS, capture_output=True,
                                 text=True, timeout=120, check=False)
            line = next((x for x in run.stdout.splitlines() if x.startswith('RESULT ')), None)
            self.assertIsNotNone(line, run.stdout + run.stderr)
            for state in json.loads(line[7:]):
                with self.subTest(scale=scale, step=state['step']):
                    self.assertAlmostEqual(state['heading'], state['cell'], delta=0.6,
                                           msg=f'the heading stands over its column: {state}')
                    if state['step'] in ('start', 'narrow', 'back to the left', 'first column resized', 'to the left after the change',
                                         'to the left after the restore'):
                        self.assertGreaterEqual(state['title'], state['table'], f'the first title is whole: {state}')


if __name__ == '__main__':
    unittest.main()
