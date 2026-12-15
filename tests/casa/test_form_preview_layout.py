# SPDX-License-Identifier: GPL-3.0-or-later
"""The form stays beside the preview while both fit; either column can contain a taller control."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QObject
from PySide6.QtTest import QTest
from shiboken6 import delete

from ._surface_probe import APP, scene


class FormPreviewLayoutTests(unittest.TestCase):
    def test_wide_and_narrow_form_use_the_same_content(self):
        view, root, engine, _component = scene("""import QtQuick
import Casa.Dialogs
Item { width: 900; height: 800
    FormPreviewLayout { objectName: "layout"; width: parent.width
        form: Item { implicitHeight: 180 }
        preview: Item { implicitHeight: 260 }
    }
}""")
        try:
            layout = root.findChild(QObject, "layout")
            form = root.findChild(QObject, "dialogFormColumn")
            preview = root.findChild(QObject, "dialogPreviewColumn")
            for width in (800, 480, 900):
                root.setWidth(width)
                QTest.qWait(20)
                if width == 480:
                    self.assertGreaterEqual(preview.y(), form.y() + form.height())
                    self.assertEqual(preview.x(), form.x())
                else:
                    self.assertGreaterEqual(preview.x(), form.x() + form.width())
                    self.assertEqual(preview.y(), form.y())
                self.assertLessEqual(preview.x() + preview.width(), layout.width() + 1)
        finally:
            view.close()
            delete(view)
            delete(engine)
            APP.processEvents()
