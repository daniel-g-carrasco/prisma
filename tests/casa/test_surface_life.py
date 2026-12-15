# SPDX-License-Identifier: GPL-3.0-or-later
"""A popup whose children change just before it is destroyed: the surface's later adoption finds it gone and says
nothing (Quotario 21/11/2026: a TypeError of Surface.adoptSiblings in the logs)."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QMetaObject, qInstallMessageHandler

from ._surface_probe import APP, scene

SOURCE = """import QtQuick
import Casa.Controls as C
Item {
    width: 400; height: 300
    property var made: null
    Component { id: maker; C.Popup { width: 200; height: 100; C.Label { text: "Synthetic" } } }
    function churn() {
        made = maker.createObject(this); made.open()
        Qt.createQmlObject('import QtQuick; Item {}', made.background.parent)
        made.destroy(); made = null
    }
}"""


class SurfaceLifeTests(unittest.TestCase):
    def test_no_adoption_after_the_end(self):
        messages = []
        previous = qInstallMessageHandler(lambda _kind, _context, text: messages.append(text))
        try:
            view, root, _engine, _component = scene(SOURCE)
            for _ in range(5):
                QMetaObject.invokeMethod(root, 'churn')
                for _ in range(20):
                    APP.processEvents()
            view.close()
        finally:
            qInstallMessageHandler(previous)
        self.assertEqual([m for m in messages if 'adoptSiblings' in m or 'TypeError' in m], [])


if __name__ == '__main__':
    unittest.main()
