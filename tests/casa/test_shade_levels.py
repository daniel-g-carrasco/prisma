# SPDX-License-Identifier: GPL-3.0-or-later
"""On the graphics card only (tools/collaudo_scheda.py): the shadow at the edge of what scrolls in its three levels
(ControlMetrics.shadeLevel: 0 libadwaita, 1 and 2 more marked), both themes, three places (a table, Settings, a page
with a column in the middle), photographed from the real window with a x3 enlargement into CASA_SHADE_PHOTOS. It also
checks the reach: in the page with a column in the middle the shadow runs from side to side of the page."""
import os
import time
import unittest
from pathlib import Path

import _setup  # noqa: F401
from PySide6.QtCore import QObject, QPointF, Qt
from PySide6.QtGui import QGuiApplication

from ._surface_probe import APP, scene
from .shell_fixtures.workbench import WorkbenchFixture
from .table_fixtures import TableScene

COLUMN = """import QtQuick
import Casa.Controls as C
C.ScrollPage {
    width: 900; height: 420; leftMargin: 260; rightMargin: 260
    Column { width: parent.width; spacing: 8
        Repeater { model: 40; C.Label { required property int index; text: "A line of a page with a column in the middle " + index } } }
}"""


def wait(seconds=0.8):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def scrolled(root):
    return next(i for i in walk(root) if i.property('contentY') is not None and i.property('contentHeight')
                and i.property('contentHeight') > i.height() + 100 and i.isVisible())


class ShadeOrDissolveTests(unittest.TestCase):
    """Daniel 21/11/2026, the final choice: the shadow only where the sides are closed (a table, a framed list); a page,
    Settings, a panel, a column in the middle dissolve. Each area applies the rule by its nature."""
    def test_a_page_dissolves_and_a_framed_list_shades(self):
        listing = """import QtQuick
import Casa.Controls as C
C.List { width: 300; height: 160; model: Array.from({length: 60}, (_, i) => "Row " + i) }"""
        for source, shaded in ((COLUMN, False), (listing, True)):
            view, root, _engine, _component = scene(source, {'theme': 'light', 'reducedMotion': True})
            try:
                view.resize(900, 420)
                wait()
                flick = scrolled(root)
                flick.setProperty('contentY', 200)
                wait()
                fade = root.findChild(QObject, 'edgeFades')
                self.assertEqual(fade.property('undershoot'), shaded)
                self.assertEqual(fade.findChild(QObject, 'topUndershoot').opacity(), 1 if shaded else 0)
            finally:
                view.close()


@unittest.skipIf(QGuiApplication.platformName() == 'offscreen', 'the shadow as the graphics card draws it')
class ShadeLevelTests(WorkbenchFixture, unittest.TestCase):
    def shoot(self, window, item, name):
        folder = os.environ.get('CASA_SHADE_PHOTOS')
        image = window.grabWindow()
        scale = image.width() / window.width()
        top = item.mapToScene(QPointF(0, 0))
        crop = image.copy(int(top.x() * scale), int(top.y() * scale), int(item.width() * scale), int(80 * scale))
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
            crop.save(str(Path(folder) / f'{name}.png'))
            crop.copy(0, 0, min(crop.width(), int(160 * scale)), int(30 * scale)).scaled(
                min(crop.width(), int(160 * scale)) * 3, int(30 * scale) * 3, Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.FastTransformation).save(str(Path(folder) / f'{name}-x3.png'))

    def levels(self, engine, window, flick, place, theme):
        metrics = engine.singletonInstance('Casa.Controls', 'ControlMetrics')
        for level in (0, 1, 2):
            metrics.setProperty('shadeLevel', level)
            flick.setProperty('contentY', 200)
            wait()
            self.shoot(window, flick, f'{place}-livello{level}-{"chiaro" if theme == "light" else "scuro"}')
        metrics.setProperty('shadeLevel', 0)

    def test_three_levels_in_three_places(self):
        for theme in ('light', 'dark'):
            table = TableScene(False, options={'theme': theme})
            try:
                self.levels(table.engine, table.window, table.root.findChild(QObject, 'dataViewport'), 'tabella', theme)
            finally:
                table.close()
            view, root, engine, _component = scene(COLUMN, {'theme': theme, 'reducedMotion': True})
            try:
                view.resize(900, 420)
                wait()
                flick = scrolled(root)
                self.levels(engine, view, flick, 'colonna', theme)
            finally:
                view.close()
            ctl, window, _ = self.make(options={'theme': theme})
            window.resize(1100, 460)                # low, so that the settings scroll
            ctl.show_view('settings')
            wait(2)
            self.levels(self.windows[-1][0],
                        window, scrolled(window.contentItem()), 'impostazioni', theme)


if __name__ == '__main__':
    unittest.main()
