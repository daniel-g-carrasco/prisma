# SPDX-License-Identifier: GPL-3.0-or-later
"""A section can outlive the page that registered its header."""
import unittest

from PySide6.QtCore import QMetaObject
from shiboken6 import delete

from ._surface_probe import scene


class Detach(unittest.TestCase):
    def test_keeper_loses_its_method_before_the_section(self):
        view, root, engine, _component = scene("""
import QtQuick
import Casa.Controls as C
Item {
    width: 420; height: 300
    property bool keepsHeads: true
    property int heads: 0
    function keepHead(section) { ++heads }
    property var dropHead: function(section) { --heads }
    function bodyShown(section) { return 1 }
    function detach() { keepsHeads = false }
    function reattach() { keepsHeads = true }
    function retire() { dropHead = undefined }
    C.Section { title: "Test"; framed: true; width: 320 }
    C.Dialog { bodyScrolls: false; Item { implicitHeight: 40 } }
}
""")
        warnings = []
        engine.warnings.connect(lambda errors: warnings.extend(e.toString() for e in errors))
        try:
            self.assertEqual(root.property("heads"), 1)
            QMetaObject.invokeMethod(root, "detach")
            self.assertEqual(root.property("heads"), 0)
            QMetaObject.invokeMethod(root, "reattach")
            self.assertEqual(root.property("heads"), 1)
            QMetaObject.invokeMethod(root, "retire")
        finally:
            view.close()
            delete(view)
            delete(engine)
        self.assertEqual(warnings, [])
