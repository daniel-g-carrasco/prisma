# SPDX-License-Identifier: GPL-3.0-or-later
"""One rule for the edges of a panel (Daniel 21/11/2026, Quotario's Categories: «grossi problemi ad avere margini
simmetrici e armonizzati»; ControlMetrics.qml, «The edges»): the choice, the button, the lit row of the tree stand on
the body's two lines; the amounts end as far in from the right line as the text starts... the bar scrolls in the
card's margin, never over the rows. Measured on a real Workbench panel; the photos when CASA_EDGE_PHOTOS names a folder."""
import os
import time
import unittest
from pathlib import Path

import _setup  # noqa: F401
from PySide6.QtCore import QUrl

from ._surface_probe import APP, class_name
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))


def wait(seconds=1.5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def left(item):
    return round(item.mapToScene(item.boundingRect().topLeft()).x(), 1)


def right(item):
    return round(item.mapToScene(item.boundingRect().topRight()).x(), 1)


class PanelEdgeTests(WorkbenchFixture, unittest.TestCase):
    def measure(self, theme):
        panels = [{'id': 'project', 'title': 'Synthetic categories', 'zone': 'left',
                   'source': QUrl.fromLocalFile(str(FIXTURES / 'panel_tree.qml'))}]
        _ctl, window, _ = self.make(extra_services={'panels': panels}, options={'theme': theme})
        window.resize(1400, 900)
        # the cards settle after the arrangement's timer: a photo before shows them squeezed
        wait(6 if os.environ.get('CASA_EDGE_PHOTOS') else 1.5)
        items = list(walk(window.contentItem()))
        named = {i.objectName(): i for i in items if i.objectName()}
        panel, tree = named['leftPanel'], named['edgeTree']
        margin = panel.property('bodyMargin')
        body = (left(panel) + margin, right(panel) - margin)
        lit = next(i for i in walk(tree) if i.property('highlighted') is True)
        ground = lit.property('background')
        def text(root, value):
            return [i for i in walk(root) if 'Label' in class_name(i) and i.property('text') == value]
        figures = text(lit, '351.667,83')
        words = text(lit, 'All the categories')
        bar = next(i for i in walk(tree) if 'ScrollBar' in class_name(i) and i.isVisible())
        photos = os.environ.get('CASA_EDGE_PHOTOS')
        if photos:
            Path(photos).mkdir(parents=True, exist_ok=True)
            image = window.grabWindow()
            scale = image.width() / window.width()
            image.copy(int(left(panel) * scale), 0, int(panel.width() * scale), int(window.height() * scale)).save(
                str(Path(photos) / f'pannello-{"chiaro" if theme == "light" else "scuro"}.png'))
        return {'body': body, 'combo': left(named['edgeCombo']), 'button': right(named['edgeButton']),
                'ground': (left(ground), right(ground)), 'figures': right(figures[0]) if figures else None,
                'words': left(words[0]) if words else None, 'bar': (left(bar), right(bar)), 'panel': right(panel)}

    def test_one_line_left_and_right(self):
        for theme in ('light', 'dark'):
            with self.subTest(theme=theme):
                m = self.measure(theme)
                self.assertAlmostEqual(m['combo'], m['body'][0], delta=1, msg=f'the choice on the left line: {m}')
                self.assertAlmostEqual(m['button'], m['body'][1], delta=1, msg=f'the button on the right line: {m}')
                self.assertAlmostEqual(m['ground'][0], m['body'][0], delta=1, msg=f'the lit row on the left line: {m}')
                self.assertAlmostEqual(m['ground'][1], m['body'][1], delta=1, msg=f'the lit row on the right line: {m}')
                self.assertGreaterEqual(m['bar'][0], m['body'][1], f'the bar in the margin, past the rows: {m}')
                self.assertLessEqual(m['bar'][1], m['panel'], f'the bar inside the card: {m}')
                lead = m['words'] - m['body'][0]
                trail = m['body'][1] - m['figures']
                self.assertGreater(trail, 0, f'the amounts end inside the right line: {m}')
                self.assertLessEqual(trail, lead, f'the amounts end no farther in than the words start: {m}')


if __name__ == '__main__':
    unittest.main()
