# SPDX-License-Identifier: GPL-3.0-or-later
"""«Later, if I am still there» is one component of the kit, Controls/Later.qml.

What an element asks for the next turn of the events must go with the element. A function given to Qt.callLater does
not: an anonymous one runs in a context already gone and Qt says «ReferenceError ... during delayed function
evaluation» (27/11/2026: a tooltip destroyed as a modal window came; the suite turned red now and then). Later is an
object of the element's own, and the kit's one Qt.callLater is in it, on its own signal: Qt skips that call, saying
nothing, once the object is gone. Three things are held here:

- what Later does: asked several times in a turn it runs once, and nothing runs or is said once its element is gone;
- its timing is Qt.callLater's, so what the kit did before Later is unchanged for whoever uses it;
- no other element of the kit leaves a call in Qt's queue: all of them moved to Later on 28/11/2026 (there were 31 in
  15 files), and a new one is refused with its place and the name of what to use.

What each family of the kit does with its own Later when it goes at once is held in tests/casa/test_later_life.py.
"""
import unittest
from pathlib import Path

import _ceilings
import _setup
from PySide6.QtCore import QMetaObject, qInstallMessageHandler
from PySide6.QtTest import QTest
from shiboken6 import delete

from ._surface_probe import scene

QML = Path(_setup.shared('gui.casa.controls').__file__).parent / 'qml/Casa'
USE = 'Later (Controls/Later.qml), a turn later that goes with its element'

SOURCE = '''import QtQuick; import Casa.Controls as C
Item { id: r; property int ran: 0; property var made: null; property string order: ""
  Component { id: maker
    Item { id: one; property alias later: later; function work() { r.ran += 1 }
      C.Later { id: later; onTriggered: one.work() } } }
  C.Later { id: first; onTriggered: r.note("a") }
  function note(what) { order = order ? order + " " + what : what }
  function second() { note("b") }
  function make() { made = maker.createObject(r) }
  function ask() { made.later.ask() }
  function mixed() { first.ask(); Qt.callLater(second); first.ask() }
}'''


class LaterTests(unittest.TestCase):
    def setUp(self):
        self.said = []
        previous = qInstallMessageHandler(lambda _kind, _context, text: self.said.append(text))
        self.addCleanup(qInstallMessageHandler, previous)
        self.scene = scene(SOURCE)          # kept whole: the root lives as long as its engine and component
        self.view, self.root = self.scene[:2]
        self.addCleanup(self.view.close)
        QMetaObject.invokeMethod(self.root, 'make')

    def test_asked_several_times_in_a_turn_it_runs_once(self):
        for _ in range(3):
            QMetaObject.invokeMethod(self.root, 'ask')
        self.assertEqual(self.root.property('ran'), 0, 'it runs a turn later, not at once')
        QTest.qWait(30)
        self.assertEqual(self.root.property('ran'), 1)

    def test_nothing_runs_and_nothing_is_said_once_the_element_is_gone(self):
        QMetaObject.invokeMethod(self.root, 'ask')
        delete(self.root.property('made'))
        QTest.qWait(30)
        self.assertEqual(self.root.property('ran'), 0)
        self.assertEqual(self.said, [])

    def test_its_timing_is_qt_call_laters_own(self):
        """Asked, then another call, then asked again: it runs once, in the same turn, at the place of its last ask."""
        QMetaObject.invokeMethod(self.root, 'mixed')
        self.assertEqual(self.root.property('order'), '')
        QTest.qWait(30)
        self.assertEqual(self.root.property('order'), 'b a')

    def test_no_other_element_of_the_kit_leaves_a_call_in_qts_queue(self):
        files = [path for path in sorted(QML.rglob('*.qml')) if path.name != 'Later.qml']
        queued = _ceilings.scan(QML, files, r'Qt\.callLater\(', USE)
        self.assertEqual(queued, [], "a call left in Qt's queue (Qt.callLater):\n" + "\n".join(queued))


if __name__ == '__main__':
    unittest.main()
