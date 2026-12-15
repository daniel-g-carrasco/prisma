# SPDX-License-Identifier: GPL-3.0-or-later
"""A message with its own actions besides Close (Daniel 27/11/2026, Quotario: an output that could not be written said
«try again, or save with another name» and offered neither): the host's actions stand on the window's row of buttons,
at the left of Close; one closes the message and runs. A message without actions keeps Close alone."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest

from ._surface_probe import APP, class_name
from .shell_fixtures.workbench import WorkbenchFixture


def wait(seconds=0.4):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class MessageActionsTests(WorkbenchFixture, unittest.TestCase):
    def buttons(self, window):
        """The buttons shown on the window's row (the dialog is Qt's popup, its buttons lie in the overlay); the
        window's frame aside."""
        from ._surface_matrix import walk
        return [item for item in walk(window.contentItem()) if item.isVisible()
                and class_name(item).startswith('Button') and item.property('text')
                and not item.objectName().startswith('frame_')]

    def test_actions_beside_close_run_once_and_close_the_message(self):
        ctl, window, _ = self.make()
        window.resize(1000, 700)
        ran = []
        actions = [{'text': 'Try again', 'run': lambda: ran.append('again')},
                   {'text': 'Save as…', 'run': lambda: ran.append('save as')}]
        content = {'title': 'The PDF could not be exported', 'message': 'The file is open in another program.',
                   'actions': actions}
        ctl.dialogs.register('message', lambda: dict(content))
        ctl.dialogs.open('message')
        wait()
        found = self.buttons(window)
        texts = [item.property('text') for item in found]
        self.assertIn('Try again', texts)
        self.assertIn('Save as…', texts)
        close = next(item for item in found if item.objectName() == 'dialogReject')
        again = next(item for item in found if item.property('text') == 'Try again')
        self.assertLess(again.mapToScene(QPointF(0, 0)).x(), close.mapToScene(QPointF(0, 0)).x())
        QTest.mouseClick(window, Qt.MouseButton.LeftButton,
                         pos=again.mapToScene(QPointF(again.width() / 2, again.height() / 2)).toPoint())
        wait()
        self.assertEqual(ran, ['again'])
        self.assertEqual(ctl.dialogs.current, '')
        # a message without actions: Close alone
        content.pop('actions')
        ctl.dialogs.open('message')
        wait()
        texts = [item.property('text') for item in self.buttons(window)]
        self.assertNotIn('Try again', texts)
        self.assertNotIn('Save as…', texts)
        self.assertTrue(any(item.objectName() == 'dialogReject' for item in self.buttons(window)))


if __name__ == '__main__':
    unittest.main()
