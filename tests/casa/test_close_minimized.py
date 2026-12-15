# SPDX-License-Identifier: GPL-3.0-or-later
"""A minimized window closed from the taskbar (27/11/2026, Daniel on Quotario and Meridiana: with unsaved changes the
closing was stopped but no question came, the window stayed minimized): with changes the window comes back as it was
before (normal or maximized) and asks «Save changes?»; Cancel, also inside «Save as», keeps the document and its
changes; a second close while the question is open asks nothing more; without changes it closes at once, minimized."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QObject, Qt

from ._surface_probe import APP
from .shell_fixtures.services import Documents
from .shell_fixtures.workbench import WorkbenchFixture

MINIMIZED, MAXIMIZED = Qt.WindowState.WindowMinimized, Qt.WindowState.WindowMaximized


def wait(seconds=0.5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class CloseMinimizedTests(WorkbenchFixture, unittest.TestCase):
    def window_with(self, docs, before=Qt.WindowState.WindowNoState):
        ctl, window, _ = self.make(service=docs)
        window.resize(1000, 700)
        window.setWindowStates(before)
        wait()
        ctl.files.request('open', 'synthetic.doc')
        wait(0.2)
        # the taskbar minimizes with the system's states; a platform may drop the maximized bit (offscreen, X11)
        window.setWindowStates(MINIMIZED)
        wait(0.2)
        self.assertTrue(window.windowStates() & MINIMIZED)
        asked = []
        ctl.closeAsked.connect(lambda: asked.append(True))
        return ctl, window, asked

    def dirty(self, ctl, docs):
        docs.dirty = True
        ctl.files.changed.emit()

    def question(self, window):
        return window.findChild(QObject, 'closeDialog')

    def test_changes_bring_the_window_back_as_it_was_and_ask(self):
        for before in (Qt.WindowState.WindowNoState, MAXIMIZED):
            with self.subTest(before=before):
                docs = Documents()
                ctl, window, asked = self.window_with(docs, before)
                self.dirty(ctl, docs)
                window.close()                       # WM_CLOSE from the taskbar comes as this close of the window
                wait()
                self.assertFalse(ctl.isClosed)
                self.assertFalse(window.windowStates() & MINIMIZED, 'the window comes back')
                self.assertEqual(bool(window.windowStates() & MAXIMIZED), before == MAXIMIZED, 'as it was before')
                self.assertTrue(self.question(window).property('visible'), 'the question comes')
                self.assertEqual(asked, [True])
                window.close()                       # a second close while the question is open
                wait()
                self.assertEqual(asked, [True], 'no second question')
                self.assertTrue(self.question(window).property('visible'))
                self.assertEqual(ctl.dialogs.current, 'close')
                ctl.resolve_close('cancel')
                wait()
                self.assertFalse(ctl.isClosed, 'Cancel keeps the window')
                self.assertTrue(docs.dirty, 'and the changes')
                self.assertFalse(self.question(window).property('visible'))

    def test_cancel_inside_save_as_keeps_the_changes(self):
        docs = Documents()
        docs.picker = lambda operation: (operation, 'Save as', '', ['All files (*)'])
        ctl, window, asked = self.window_with(docs)
        self.dirty(ctl, docs)
        chosen = []
        ctl.files.fileDialogRequested.connect(lambda *args: chosen.append(args))
        window.close()
        wait()
        self.assertTrue(self.question(window).property('visible'))
        ctl.scaffold.closing.answer('save')          # «Save» of the question, as CloseDialog sends it
        wait()
        self.assertEqual(len(chosen), 1, '«Save as» opens')
        window.setWindowStates(MINIMIZED)
        wait(0.2)
        window.close()                               # closed again while «Save as» is open
        wait()
        self.assertFalse(window.windowStates() & MINIMIZED, 'the window comes back to its «Save as»')
        self.assertEqual(asked, [True], 'no second question over «Save as»')
        ctl.files.cancelFileDialog()
        wait()
        self.assertFalse(ctl.isClosed, 'Cancel in «Save as» keeps the window')
        self.assertTrue(docs.dirty, 'and the changes')
        self.assertEqual(docs.value, 'opensynthetic.doc')
        self.assertNotIn('save', [call[0] for call in docs.calls])
        self.assertEqual(ctl.dialogs.current, '', 'the question of the closing is over')
        window.close()
        wait()
        self.assertEqual(asked, [True, True], 'the next close asks again')
        self.assertTrue(self.question(window).property('visible'))
        docs.outcome = 'success'
        ctl.resolve_close('discard')
        self.assertTrue(ctl.isClosed)

    def test_without_changes_it_closes_minimized(self):
        for before in (Qt.WindowState.WindowNoState, MAXIMIZED):
            with self.subTest(before=before):
                docs = Documents()
                ctl, window, asked = self.window_with(docs, before)
                states = []
                window.windowStateChanged.connect(lambda _state, w=window, log=states: log.append(w.windowStates()))
                window.close()
                wait()
                self.assertTrue(ctl.isClosed, 'closes at once')
                self.assertEqual(asked, [])
                self.assertFalse([s for s in states if not s & MINIMIZED], 'the window does not come back')


if __name__ == '__main__':
    unittest.main()
