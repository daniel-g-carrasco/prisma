# SPDX-License-Identifier: GPL-3.0-or-later
"""What an element of the kit asks for a turn later goes with it, one family of the kit at a time.

Each scene makes its elements, has them ask what they ask for a turn later in use (a popup's frame takes its items, a
table lays its numeric widths, a Loader makes its item again, a field follows its cursor, the window restores its
arrangement), deletes them at once, as when a window, a view or a Loader lets them go before the next turn, and then
turns the events for real (QTest.qWait: processEvents leaves the deferred deletions alone). Nothing asked may run, and
Qt must say nothing: a call left in Qt's queue (Qt.callLater) reached an element already gone and Qt said «attempted
to evaluate a function in an invalid context»; on Linux a tooltip took the process down (27/11/2026). Since 28/11/2026
every element of the kit uses Later (Controls/Later.qml, tests/casa/test_later.py), a timer of its own.
"""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import Q_ARG, QMetaObject, qInstallMessageHandler
from PySide6.QtTest import QTest
from shiboken6 import delete

from ._surface_probe import scene
from .shell_fixtures.workbench import WorkbenchFixture

# what Qt says when a call reaches an element that is gone, or half gone
GONE = ('invalid context', 'is not a function', 'TypeError', 'ReferenceError', 'Cannot read property')

POPUPS = '''import QtQuick; import Casa.Controls as C
Item { id: r; width: 900; height: 700
  property int ran: 0
  property bool pendingClose: false
  Flickable { id: flick; width: 300; height: 200; contentHeight: 900 }
  Component { id: popup; C.Popup { objectName: "dying"; width: 160; height: 80; contentItem: C.Label { text: "Synthetic" } } }
  Component { id: menu; C.Menu { objectName: "dying"; C.MenuItem { text: "Entry" } } }
  Component { id: dialog; C.Dialog { objectName: "dying"; title: "Window"; rejectText: "Close" } }
  Component { id: note; C.NotePopup { objectName: "dying"; title: "Note"; flicks: [flick]; onClosed: r.ran += 1 } }
  function churn() {
    for (const maker of [popup, menu]) maker.createObject(r).open()
    const modal = dialog.createObject(r)
    modal.open()
    modal.close()              // an open confirmation would immediately reject the note
    const pending = note.createObject(r)
    pending.open()
    flick.contentY = 40          // the note closes a turn later
    r.pendingClose = pending.visible
  }
}'''

TABLE = '''import QtQuick; import Casa.Controls as C
Item { id: r; width: 900; height: 700
  Component { id: table; C.DataTable { objectName: "dying"; width: 600; height: 400; reducedMotion: true } }
  function churn() {
    const made = table.createObject(r)
    made.numericSamples = ({amount: "123 456,00"})     // the numeric widths a turn later
    made.font.pixelSize = made.font.pixelSize + 1
  }
}'''

LOADERS = '''import QtQuick; import Casa.Controls as C
Item { id: r; width: 400; height: 300
  property int made: 0
  Component { id: body; Item { Component.onCompleted: r.made += 1 } }
  Component { id: whole; C.WholeLoader { objectName: "dying"; sourceComponent: body } }
  Component { id: phase; C.PhaseLoader { objectName: "dying"; sourceComponent: body } }
  function churn() {
    for (const maker of [whole, phase]) {
      const loader = maker.createObject(r)
      loader.shown = false; loader.shown = true       // made again a turn later, if it failed
      loader.remakeSoon()                             // let go of, and made again a turn later
    }
  }
}'''

TEXT = '''import QtQuick; import Casa.Controls as C
Item { id: r; width: 600; height: 400
  property int edited: 0
  Flickable { id: flick; width: 300; height: 200; contentHeight: 900 }
  Component { id: field; C.GrowingField { objectName: "dying"; width: 300; onTextEdited: r.edited += 1 } }
  Component { id: rows; C.KeyedRows { objectName: "dying" } }
  Component { id: menu; C.TextMenu { objectName: "dying"; actions: C.TextActions {} } }
  Component { id: page; C.ScrollPage { objectName: "dying"; width: 300; height: 200 } }
  function churn() {
    const f = field.createObject(r); f.area.forceActiveFocus(); f.area.text = "a line"     // follow, and textEdited
    rows.createObject(r).rows = [{key: "a"}, {key: "b"}]                                    // synced a turn later
    const m = menu.createObject(r); m.open(); m.close()                                     // the menu's end
    page.createObject(r).keepHeads = true                                                   // its heads measured
  }
}'''


class LaterLifeTests(WorkbenchFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.said = []
        previous = qInstallMessageHandler(lambda _kind, _context, text: self.said.append(text))
        self.addCleanup(qInstallMessageHandler, previous)

    def gone(self):
        return [text for text in self.said if any(sign in text for sign in GONE)]

    def churn(self, source):
        """The scene's elements ask, are deleted before the next turn, and the events turn for real."""
        self.scene = scene(source)          # kept whole: the root lives as long as its engine and component
        view, root = self.scene[:2]
        self.addCleanup(view.close)
        QMetaObject.invokeMethod(root, 'churn')
        dying = [child for child in root.children() if child.objectName() == 'dying']
        self.assertTrue(dying, 'the scene made what it deletes')
        for child in dying:
            delete(child)
        QTest.qWait(100)
        return root

    def test_popups_menus_windows_and_notes(self):
        root = self.churn(POPUPS)
        self.assertTrue(root.property('pendingClose'))
        self.assertEqual(root.property('ran'), 0, 'the note was closed by nothing that came after it')
        self.assertEqual(self.gone(), [])

    def test_a_table(self):
        self.churn(TABLE)
        self.assertEqual(self.gone(), [])

    def test_the_loaders_of_pages_and_phases(self):
        root = self.churn(LOADERS)
        self.assertLessEqual(root.property('made'), 2, 'nothing is made again once the Loader is gone')
        self.assertEqual(self.gone(), [])

    def test_fields_rows_text_actions_and_held_heads(self):
        root = self.churn(TEXT)
        self.assertEqual(root.property('edited'), 0)
        self.assertEqual(self.gone(), [])

    def test_the_window_of_the_shell(self):
        """The workspace's first arrangement and a restore asked before it both wait for the first turn."""
        controller, window, _theme = self.make(shown=False)
        QMetaObject.invokeMethod(window, 'restoreLayout', Q_ARG('QVariant', None))
        self.windows.remove(made := next(w for w in self.windows if w[3] is window))
        controller.close()
        delete(window)
        self.addCleanup(lambda: (delete(made[1]), delete(made[0])))
        QTest.qWait(100)
        self.assertEqual(self.gone(), [])


if __name__ == '__main__':
    unittest.main()
