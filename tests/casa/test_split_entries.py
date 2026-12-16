# SPDX-License-Identifier: GPL-3.0-or-later
"""Only a menu with a usable command enables the arrow."""
import unittest

import _setup  # noqa: F401
from PySide6.QtQuick import QQuickItem

from ._surface_probe import scene


class SplitEntries(unittest.TestCase):
    def test_plain_panel_empty_disabled_hidden_and_actionable_menu(self):
        view, root, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
Column {
    width: 340; height: 260
    C.SplitButton { objectName: "panel"; menu: QtObject { property bool enabled: true; property bool visible: false } }
    C.SplitButton { objectName: "empty" }
    C.SplitButton { objectName: "disabled"; model: [{text:"Save",enabled:false}] }
    C.SplitButton { objectName: "hidden"; model: [{text:"Save",shown:false}] }
    C.SplitButton { objectName: "active"; model: [{text:"Save"}] }
}""")
        self.addCleanup(view.close)
        for key in ('panel', 'empty', 'disabled', 'hidden', 'active'):
            arrow = root.findChild(QQuickItem, key + 'Arrow')
            self.assertEqual(arrow.isEnabled(), key == 'active', key)
