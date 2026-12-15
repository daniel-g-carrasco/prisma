# SPDX-License-Identifier: GPL-3.0-or-later
"""A surface that QML destroys leaves the window's Python objects alive.

PySide takes the object a function returns as a pointer for a child of the object asked (QQuickItem.window(): the
window becomes a child of the item). When QML destroys that item, PySide declares dead every Python reference to the
window's own children, the root item first, while the objects live: the next use raises «Internal C++ object already
deleted». The software compositor (RasterSurface) is made and destroyed with the delegates of every page, so it never
asks for its window: the window reaches it as the argument of windowChanged. Here a surface that has captured is
destroyed, and the root item taken before must still answer.

The same rule keeps alive the Python object of every meta-object the surface reads (item.metaObject(), to find the
signals that tell a change). An element made by QML has a meta-object of its own, freed with it: the Python object
left behind then answers for the next thing Qt builds at that address. The surface lets go of each one as soon as it
has read it: after a capture none of the elements' meta-objects has a Python object left (the watched rectangle
declares a property, so its meta-object is its own). A class's own meta-object (the plain Item beside it) is shared
by the whole process and is never let go."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]

PROBE = r'''
import os, sys, tempfile
from pathlib import Path
sys.path[:0] = [os.environ["PROBE_SRC"], os.environ["PROBE_TESTS"]]
import _setup
from PySide6.QtCore import QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from shiboken6 import isValid
app = QApplication.instance() or QApplication([])
controls = _setup.shared('gui.casa.controls')
resources = _setup.shared('gui.casa.resources')
view = QQuickView()
view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
controls.install_controls(view.engine(), dict(theme="light", reducedMotion=True),
                          resources=resources.Resources(Path(controls.__file__).parent), translate=str)
qml = """
import QtQuick
import Casa.Theme
import Casa.Controls as M
Rectangle {
  objectName: "root"; width: 600; height: 400; color: Theme.colors.panel
  property bool shown: true
  property bool captured: false
  Loader {
    anchors.fill: parent; active: parent.shown
    sourceComponent: M.Surface {
      onRasterReadyChanged: if (rasterReady) parent.parent.captured = true
      Rectangle { width: 100; height: 100; color: "red"; property int own: 1 }
      Item { width: 10; height: 10 }
    }
  }
}"""
with tempfile.NamedTemporaryFile("wb", suffix=".qml", delete=False) as f:
    f.write(qml.encode())
view.setSource(QUrl.fromLocalFile(f.name))
view.resize(600, 400); view.show()
root = view.rootObject()
if root is None:
    sys.exit("\n".join(error.toString() for error in view.errors()))
for _ in range(40):
    QTest.qWait(50)
    if root.property("captured"):
        break
print("captured", root.property("captured"))
import shiboken6
print("meta-objects kept", sorted(w.className() for w in shiboken6.getAllValidWrappers()
                                  if type(w).__name__ == "QMetaObject"
                                  and "_QML" in w.className()))   # a meta-object QML made for one element
import PySide6.QtQuick
print("class meta-object alive", isValid(PySide6.QtQuick.QQuickItem.staticMetaObject))
root.setProperty("shown", False)
QTest.qWait(300)
print("root alive", isValid(root))
view.close(); os.unlink(f.name)
'''


class SurfaceWindowTests(unittest.TestCase):
    def test_a_destroyed_surface_leaves_the_root_item_alive(self):
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR='1',
                   PROBE_SRC=str(TESTS.parent / 'src'), PROBE_TESTS=str(TESTS))
        done = subprocess.run([sys.executable, '-c', PROBE], env=env, capture_output=True, text=True, timeout=120,
                              cwd=str(TESTS), check=False)
        said = done.stdout.splitlines()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('captured True', said, 'the software surface took its picture: ' + done.stdout + done.stderr)
        self.assertIn('root alive True', said, done.stdout + done.stderr)
        self.assertIn('meta-objects kept []', said, 'the surface lets go of the meta-objects it reads: '
                      + done.stdout)
        # a plain Item's meta-object is its class's, one Python object for the whole process: never let go
        self.assertIn('class meta-object alive True', said, done.stdout)


if __name__ == '__main__':
    unittest.main()
