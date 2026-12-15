# SPDX-License-Identifier: GPL-3.0-or-later
"""The optional context title precedes the sections and takes no space when absent."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QObject

from ._surface_probe import scene, until


class PanelContextTests(unittest.TestCase):
    def test_title_precedes_the_body_and_wraps_at_the_panel_width(self):
        view, page, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
C.PanelPage { width: 140; height: 200
    Rectangle { objectName: "body"; width: parent.width; height: 30 }
}""")
        self.addCleanup(view.close)
        body = page.findChild(QObject, 'body')
        self.assertEqual(body.y(), 0)
        page.setProperty('contextTitle', 'A selection with a long descriptive name')
        until(lambda: body.y() > 0)
        title = page.findChild(QObject, 'panelContextTitle')
        self.assertGreater(title.property('lineCount'), 1)
        self.assertEqual(title.width(), page.width())
        self.assertGreaterEqual(body.y(), title.height())
        page.setProperty('contextTitle', '')
        until(lambda: body.y() == 0)
