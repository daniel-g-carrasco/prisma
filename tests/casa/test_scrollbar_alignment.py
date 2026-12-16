# SPDX-License-Identifier: GPL-3.0-or-later
"""The thumb shares the air inside a card margin, at DPR 1 and 2."""
import json
import os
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
        self.assertEqual(got['left'] + got['thumb'] + got['right'], design.Layout.PAD)
        # With an odd number of free pixels, keep the extra pixel on the content side.
        air, extra = divmod(design.Layout.PAD - design.Space.XS - self.HAIR, 2)
        self.assertEqual((got['left'], got['right'] - self.HAIR), (air + extra, air))


if __name__ == '__main__':
    unittest.main()
