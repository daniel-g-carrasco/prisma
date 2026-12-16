# SPDX-License-Identifier: GPL-3.0-or-later
"""A panel that is not modal never stands over a modal window (Daniel 27/11/2026 on Quotario: with a revision note open,
the export's error window came under the note, which covered its title, while the veil darkened only the table): the
panel, the menu and the tooltip open when a modal window comes close; those opened over the window stay with it."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import Q_ARG, QMetaObject, QObject, qInstallMessageHandler
from PySide6.QtTest import QTest

from ._surface_probe import APP, scene

SOURCE = '''import QtQuick; import QtQuick.Templates as T; import Casa.Controls as C
Item { id: r; width: 900; height: 700
  C.Button { id: owner; objectName: "owner"; text: "Owner"; x: 40; y: 40 }
  C.Popup { id: panel; objectName: "panel"; parent: owner; closePolicy: T.Popup.NoAutoClose
            contentItem: Text { text: "a note" } }
  C.Menu { id: menu; objectName: "menu"; parent: owner; C.MenuItem { text: "Entry" } }
  C.ToolTip { id: tip; objectName: "tip"; parent: owner; text: "A tip"; delay: 0 }
  C.Dialog { id: dialog; objectName: "dialog"; parent: r; title: "Window"; rejectText: "Close"
      C.Button { id: inside; objectName: "inside"; text: "Inside" } }
  C.Popup { id: inner; objectName: "inner"; parent: inside; closePolicy: T.Popup.NoAutoClose
            contentItem: Text { text: "over the window" } }
  C.Dialog { id: second; objectName: "second"; parent: r; title: "Another"; rejectText: "Close" }
  function step(n) {
    if (n === 1) panel.open()
    if (n === 6) menu.popup(owner, 0, owner.height)
    if (n === 7) tip.open()
    if (n === 8) dialog.close()
    if (n === 2) dialog.open()
    if (n === 3) inner.open()
    if (n === 4) { dialog.close(); panel.open() }
    if (n === 5) second.open()
  }
}'''

# A tooltip made by a Loader, as a button's is: it can be destroyed in the very turn a modal window comes.
DYING = '''import QtQuick; import QtQuick.Templates as T; import Casa.Controls as C
Item { id: r; width: 900; height: 700
  property bool made: true
  C.Button { id: owner; objectName: "owner"; text: "Owner"; x: 40; y: 40 }
  Loader { id: maker; active: r.made
           sourceComponent: Item { property alias tip: tip
               C.ToolTip { id: tip; objectName: "dyingTip"; parent: owner; text: "A tip"; delay: 0 } } }
  C.Dialog { id: dialog; objectName: "dialog"; parent: r; title: "Window"; rejectText: "Close" }
  function step(n) {
    if (n === 1) maker.item.tip.open()
    if (n === 2) { dialog.open(); r.made = false }
  }
}'''


class PopupOrderTests(unittest.TestCase):
    def test_a_tooltip_destroyed_as_a_modal_window_comes_is_left_alone(self):
        """The check «is a modal window over me now?» comes a turn after the veil. Left in Qt's own queue
        (Qt.callLater) it reached a tooltip already destroyed: Qt said «attempted to evaluate a function in an invalid
        context» and on Linux the process fell (27/11/2026). It is a timer of the tooltip now, and dies with it."""
        said = []
        previous = qInstallMessageHandler(lambda _kind, _context, text: said.append(text))
        self.addCleanup(qInstallMessageHandler, previous)
        view, root, _engine, _component = scene(DYING)
        try:
            for n in (1, 2):
                QMetaObject.invokeMethod(root, 'step', Q_ARG('QVariant', n))
                QTest.qWait(150)                # a real turn of the events: the Loader's item is deleted later
                if n == 1:
                    self.assertTrue(root.findChild(QObject, 'dyingTip').property('visible'))
            self.assertIsNone(root.findChild(QObject, 'dyingTip'), 'the tooltip is gone with its Loader')
            self.assertTrue(root.findChild(QObject, 'dialog').property('visible'))
        finally:
            view.close()
        self.assertEqual([text for text in said if 'invalid context' in text or 'is not a function' in text], [])

    def test_panels_close_when_a_modal_window_comes_and_stay_over_their_own(self):
        view, root, _engine, _component = scene(SOURCE)
        try:
            def step(n):
                QMetaObject.invokeMethod(root, 'step', Q_ARG('QVariant', n))
                for _ in range(40):
                    APP.processEvents()

            def shown(name):
                return root.findChild(QObject, name).property('visible')

            # The three can no longer be shown together. Verify each one against the modal.
            for number, name in ((7, 'tip'), (6, 'menu'), (1, 'panel')):
                step(number)
                self.assertEqual([n for n in ('panel', 'menu', 'tip') if shown(n)], [name])
                step(2)
                self.assertTrue(shown('dialog'))
                self.assertFalse(any(shown(n) for n in ('panel', 'menu', 'tip')))
                if name != 'panel':
                    step(8)
            step(3)                         # opened over the window, with its veil already there: it stays
            for _ in range(20):
                APP.processEvents()
            self.assertTrue(shown('inner'))
            step(4)
            self.assertTrue(shown('panel'))
            step(5)                         # a second modal window, later: it closes again
            self.assertFalse(shown('panel'))
        finally:
            view.close()


if __name__ == '__main__':
    unittest.main()
