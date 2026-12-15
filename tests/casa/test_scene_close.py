# SPDX-License-Identifier: GPL-3.0-or-later
"""A test scene closed with a popup still waiting to be deleted leaves nothing that falls later.

The scene's root is made apart from its window, so a popup the scene asked to delete (destroy(), deferred) can be
deleted after the window: at the first real turn of the events of a later test, and the process falls
(~QQuickPopup -> setParentItem -> derefWindow). The tests turn the events with processEvents(), which does not
run deferred deletions, so nothing showed until a test called QTest.qWait: on 27/11/2026 the Qt suite fell there,
always after test_surface_life. The scene's window (SceneView) runs the pending deletions in close(). Here, in a
process of its own: a popup opened and destroyed, the scene closed and let go, then a real turn of the events."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]

PROBE = r'''
import gc, os, sys
sys.path[:0] = [os.environ["PROBE_TESTS"]]
import _setup
from PySide6.QtCore import QMetaObject
from PySide6.QtTest import QTest
from casa._surface_probe import APP, scene
SOURCE = """import QtQuick
import Casa.Controls as C
Item {
    width: 400; height: 300
    property var made: null
    Component { id: maker; C.Popup { width: 200; height: 100; C.Label { text: "Synthetic" } } }
    function churn() { made = maker.createObject(this); made.open(); made.destroy(); made = null }
}"""
view, root, _engine, _component = scene(SOURCE)
QMetaObject.invokeMethod(root, "churn")
for _ in range(20):
    APP.processEvents()
view.close()
del view, root, _engine, _component
gc.collect()
print("scene gone", flush=True)
QTest.qWait(100)
print("survived", flush=True)
'''


class SceneCloseTests(unittest.TestCase):
    def test_a_popup_waiting_to_be_deleted_does_not_outlive_the_scene(self):
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR='1', PROBE_TESTS=str(TESTS))
        done = subprocess.run([sys.executable, '-c', PROBE], env=env, capture_output=True, text=True, timeout=120,
                              cwd=str(TESTS), check=False)
        self.assertEqual((done.returncode, done.stdout.split()), (0, ['scene', 'gone', 'survived']),
                         done.stdout + done.stderr[-600:])


if __name__ == '__main__':
    unittest.main()
