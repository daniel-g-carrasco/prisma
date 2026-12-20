# SPDX-License-Identifier: GPL-3.0-or-later
"""The thumb shares the air inside a card margin, at DPR 1 and 2."""
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

import _setup

TESTS = Path(__file__).resolve().parents[1]

PROBE = r'''
import json, os, sys, tempfile
from pathlib import Path
sys.path[:0] = [os.environ["PROBE_SRC"], os.environ["PROBE_TESTS"]]
import _setup
from PySide6.QtCore import QObject, QPointF, QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
app = QApplication.instance() or QApplication([])
controls = _setup.shared('gui.casa.controls')
resources = _setup.shared('gui.casa.resources')
def install_controls(engine, options):
    return controls.install_controls(engine, options, resources=resources.Resources(Path(controls.__file__).parent), translate=str)
def pump(ms): QTest.qWait(ms)

view = QQuickView()
install_controls(view.engine(), dict(theme="light", reducedMotion=True))
qml = """
import QtQuick
import Casa.Theme
import Casa.Controls as M
Rectangle { width: 400; height: 300; color: Theme.colors.panel
  M.PanelPage { objectName: "page"; x: 12; y: 12; width: 300; height: 276
    Repeater { model: 40; Rectangle { width: parent.width; height: 20; color: Theme.colors.field } } } }"""
with tempfile.NamedTemporaryFile("wb", suffix=".qml", delete=False) as f:
    f.write(qml.encode())
view.setSource(QUrl.fromLocalFile(f.name))
view.show(); pump(300)
page = view.rootObject().findChild(QObject, "page")
bar = next(c for c in page.childItems() if "ScrollBar" in _setup.shared("gui.casa.surface").class_name(c))
thumb = next(c for c in bar.childItems() if c.width() > 0)
at = thumb.mapToItem(bar, QPointF(0, 0)).x()
print(json.dumps(dict(left=at, thumb=thumb.width(), right=bar.width() - at - thumb.width(),
                      ratio=view.devicePixelRatio())))
view.close(); os.unlink(f.name)
'''


def placed(scale: str) -> dict:
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR=scale,
               PROBE_SRC=str(TESTS.parent / 'src'), PROBE_TESTS=str(TESTS))
    done = subprocess.run([sys.executable, '-c', PROBE], env=env, capture_output=True, text=True, timeout=120,
                          cwd=str(TESTS), check=False)
    lines = [line for line in done.stdout.splitlines() if line.startswith('{')]
    if not lines:
        raise AssertionError(done.stdout + done.stderr)
    if done.returncode:
        raise AssertionError(done.stdout + done.stderr)
    return json.loads(lines[-1])


class ScrollBarContract(unittest.TestCase):
    def test_every_scrollbar_declares_the_casa_control(self):
        # The attached property can come from Qt Controls or Templates. The
        # object on its right must come from Casa, in a host or the gallery too.
        attached = re.compile(r"\bScrollBar\.(?:vertical|horizontal)\s*:\s*(\w+(?:\.\w+)?)\s*\{")
        files = list((_setup.ROOT / 'src').rglob('*.qml'))
        files.extend((_setup.ROOT / 'tools/gallery').rglob('*.qml'))
        found = []
        for path in files:
            text = path.read_text(encoding='utf-8')
            casa_aliases = set(re.findall(r"^import Casa\.Controls as (\w+)", text, re.MULTILINE))
            for match in attached.finditer(text):
                value = match[1]
                found.append(path)
                with self.subTest(path=path, control=value):
                    if '.' in value:
                        self.assertIn(value, {alias + '.ScrollBar' for alias in casa_aliases})
                    else:
                        self.assertEqual(value, 'ScrollBar')
                        self.assertTrue(path.with_name('ScrollBar.qml').is_file())
                block = text[match.end():text.index('}', match.end())]
                with self.subTest(path=path):
                    self.assertNotRegex(block, r"\b(?:background|contentItem|padding)\s*:")
        self.assertGreaterEqual(len(found), 16)

    def test_panel_gutter_and_shared_scrollbar_in_both_themes(self):
        from PySide6.QtQuick import QQuickItem

        from ._geometry import bounds, margins
        from ._pointer import pump
        from ._surface_probe import scene

        source = """
import QtQuick
import QtQuick.Templates as T
import Casa.Controls as C
import Casa.Theme
C.Card {
    id: card
    width: 420; height: 300; title: "Deliverables"
    bodyMargin: C.ControlMetrics.cardMargin
    property color ink: Theme.colors.text
    C.PanelPage {
        id: page
        objectName: "panel"
        anchors.fill: parent
        Repeater {
            model: 20
            Rectangle { width: page.availableWidth; height: Theme.size.CONTROL; color: Theme.colors.field }
        }
    }
    Flickable {
        id: horizontalView
        anchors.left: parent.left; anchors.bottom: parent.bottom
        width: 160; height: Theme.size.SCROLLBAR; contentWidth: 350
        T.ScrollBar.horizontal: C.ScrollBar { objectName: "horizontal"; fades: false }
    }
}
"""
        design = _setup.shared('gui.casa.style.design')
        card_margin = design.Space.L + design.Line.HAIR
        for theme in ('light', 'dark'):
            view, card, _engine, _component = scene(source, {'theme': theme, 'reducedMotion': True})
            try:
                panel = card.findChild(QQuickItem, 'panel')
                horizontal = card.findChild(QQuickItem, 'horizontal')
                bar = next(item for item in panel.childItems() if item.property('appearance') is not None)
                thumb = bar.property('contentItem')
                track = bar.findChild(QQuickItem, 'scrollLane')
                pump(200)
                with self.subTest(theme=theme):
                    left, _top, right, bottom = margins(bounds(card), bounds(panel))
                    title = card.property('headRow').childItems()[0]
                    self.assertEqual((left, right, bottom), (card_margin,) * 3)
                    # the title's bar: its box a control high, the body the bars' margin under it
                    self.assertEqual(title.height(), design.Size.CONTROL)
                    self.assertEqual(bounds(panel)[1] - bounds(title)[3], card.property('headInset'))
                    view_port = panel.property('contentItem')
                    rows = view_port.property('contentItem').childItems()[0]
                    self.assertEqual(bounds(bar)[0], bounds(rows)[2])
                    self.assertEqual(bar.width(), card_margin, 'the lane fits the full margin of the card')
                    self.assertEqual(panel.property('spacing'), design.Space.S)
                    self.assertEqual(bounds(rows)[1], bounds(panel)[1])
                    panel.setProperty('contentY', view_port.property('contentHeight') - view_port.height())
                    pump(120)
                    self.assertAlmostEqual(bounds(rows)[3], bounds(panel)[3], delta=.5)
                    panel.setProperty('contentY', 0)
                    pump(120)
                    for control in (bar, horizontal):
                        grip = control.property('contentItem')
                        self.assertEqual(grip.property('color').getRgb()[:3], card.property('ink').getRgb()[:3])
                        self.assertAlmostEqual(grip.property('color').alphaF(), .2, delta=.005)
                        self.assertEqual(grip.property('radius'), design.Space.XS / 2)
                    # Exercise the pressed state in the margin. The table
                    # tests send pointer events through the same component.
                    self.assertTrue(bar.setProperty('pressed', True))
                    pump(60)
                    self.assertEqual(track.opacity(), 1)
                    self.assertAlmostEqual(track.property('color').alphaF(), .1, delta=.005)
                    self.assertAlmostEqual(thumb.property('color').alphaF(), .6, delta=.005)
                    self.assertEqual(thumb.width(), design.Space.M)
                    self.assertGreaterEqual(bounds(thumb)[0] - bounds(rows)[2], 2 * design.Line.HAIR)
                    self.assertGreaterEqual(bounds(card)[2] - bounds(thumb)[2], design.Line.HAIR)
                    self.assertTrue(bar.setProperty('pressed', False))
                    pump(60)
                    self.assertEqual(track.opacity(), 0)
                    self.assertEqual(thumb.width(), design.Space.XS)
            finally:
                view.close()


class ThumbCentredInTheAir(unittest.TestCase):
    design = _setup.shared("gui.casa.style.design")
    HAIR = design.Line.HAIR

    def test_scale_two_the_same_air_on_both_sides(self):
        got = placed('2')
        self.assertEqual(got['ratio'], 2)
        air_content, air_line = got['left'], got['right'] - self.HAIR
        self.assertAlmostEqual(air_content, air_line, delta=.01, msg=got)

    def test_scale_one_on_whole_pixels(self):
        got = placed('1')
        design = self.design
        self.assertEqual(got['ratio'], 1)
        self.assertEqual(got['thumb'], design.Space.XS)
        card_margin = design.Space.L + design.Line.HAIR
        self.assertEqual(got['left'] + got['thumb'] + got['right'], card_margin)
        # If needed, keep the extra rounding pixel on the content side.
        air, extra = divmod(card_margin - design.Space.XS - self.HAIR, 2)
        self.assertEqual((got['left'], got['right'] - self.HAIR), (air + extra, air))


if __name__ == '__main__':
    unittest.main()
