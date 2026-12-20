# SPDX-License-Identifier: GPL-3.0-or-later
"""Text and date gestures through the shared field."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from ._surface_probe import APP, scene, until
from .test_data_sheet_compact import items


class InlineFieldTests(unittest.TestCase):
    def test_calendar_and_escape(self):
        view, root, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
Item {
    width: 520; height: 440
    C.FormRow {
        width: parent.width; label: "Date"; labelWidth: C.ControlMetrics.labelColumn(width)
        C.InlineField {
            objectName: "date"; width: parent.width
            dateFormat: "dd/MM/yyyy"; value: "16/12/2026"
            onSubmitted: draft => { value = draft; reset() }
        }
    }
}""")
        self.addCleanup(view.close)

        def click(name):
            until(lambda: items(view.contentItem(), name))
            item = items(view.contentItem(), name)[0]
            QTest.mouseClick(view, Qt.LeftButton, pos=item.mapToScene(item.boundingRect().center()).toPoint())
            APP.processEvents()

        field = items(root, 'date')[0]
        click('date')
        QTest.keyClick(view, Qt.Key_1)
        self.assertNotEqual(field.property('text'), field.property('value'))
        QTest.keyClick(view, Qt.Key_Escape)
        self.assertFalse(field.hasActiveFocus())
        self.assertEqual(field.property('text'), '16/12/2026')
        click('date:calendar')
        click('calendarNext')
        click('calendarDay12')
        self.assertEqual(field.property('value'), '12/01/2027')
