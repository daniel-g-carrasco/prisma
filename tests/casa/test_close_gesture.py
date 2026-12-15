# SPDX-License-Identifier: GPL-3.0-or-later
"""A window with changes asks «Save changes?» when it is closed (the cross, Alt+F4: both reach the window's closing),
and each answer goes to the end with real clicks: Save saves and closes, Don't save closes, Cancel keeps the window
(21/11/2026: the question never came, CloseDialog listened to a signal the backend does not send)."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QObject, Qt
from PySide6.QtTest import QTest

from ._surface_probe import APP
from .shell_fixtures.services import Documents
from .shell_fixtures.workbench import WorkbenchFixture
from .test_menu_clicks import KEEP, popup_items


def wait(seconds=1.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class CloseGestureTests(WorkbenchFixture, unittest.TestCase):
    def tearDown(self):
        super().tearDown()
        KEEP.clear()

    def press(self, window, dialog, name, text=None):
        button = next(i for i in popup_items(dialog) if i.isVisible() and (i.objectName() == name if name
                                                                         else i.property('text') == text))
        KEEP.append(button)
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                         button.mapToScene(button.boundingRect().center()).toPoint())
        wait()

    def test_the_three_answers_to_the_end(self):
        for choice in ('cancel', 'discard', 'save'):
            with self.subTest(choice=choice):
                docs = Documents()
                ctl, window, _ = self.make(service=docs)
                window.resize(1000, 700)
                wait()
                ctl.files.request('open', 'synthetic.doc')
                wait(0.5)
                docs.dirty = True
                ctl.files.changed.emit()
                window.close()                              # the cross and Alt+F4 come as this close of the window
                wait()
                dialog = window.findChild(QObject, 'closeDialog')
                KEEP.append(dialog)
                self.assertTrue(dialog.property('visible'), 'the question comes')
                self.assertFalse(ctl.isClosed)
                if choice == 'cancel':
                    self.press(window, dialog, 'dialogReject')
                    self.assertFalse(dialog.property('visible'))
                    self.assertFalse(ctl.isClosed, 'Cancel keeps the window and the changes')
                    self.assertTrue(docs.dirty)
                elif choice == 'discard':
                    self.press(window, dialog, None, text=dialog.property('actions').toVariant()[0]['text'])
                    self.assertTrue(ctl.isClosed, "Don't save closes")
                    self.assertTrue(docs.dirty, 'without saving')
                else:
                    self.press(window, dialog, 'dialogAccept')
                    wait()
                    self.assertIn('save', [call[0] for call in docs.calls])
                    self.assertTrue(ctl.isClosed, 'Save saves and closes')


if __name__ == '__main__':
    unittest.main()
