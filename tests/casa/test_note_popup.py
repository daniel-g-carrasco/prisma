# SPDX-License-Identifier: GPL-3.0-or-later
"""NotePopup: a note hung from a thing of the window, its text kept whatever closes it (Daniel 27/11/2026 on Quotario's
revision note), but Esc, which throws the changes away; Return confirms, Shift+Return breaks the line, the button that
opens it closes it (Daniel 18/12/2026). Real Quick scene, offscreen."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import Q_ARG, QMetaObject, QObject, QPointF, Qt
from PySide6.QtTest import QSignalSpy, QTest

from ._surface_probe import APP, scene

SOURCE = '''import QtQuick; import Casa.Controls as C
Item { id: r; width: 900; height: 700
  property string last: ""
  property int triggered: -1
  property int toggledClicks: 0
  C.Button { id: owner; objectName: "owner"; text: "Note"; x: 300; y: 60 }
  C.Button { id: toggle; objectName: "toggle"; text: "Notes"; x: 40; y: 120
      onClicked: { if (note.toggled()) r.toggledClicks++; else note.openOn(owner, "first") } }
  C.TextField { id: other; objectName: "other"; x: 40; y: 600; width: 200 }
  Flickable { id: list; objectName: "list"; x: 600; y: 300; width: 200; height: 100; contentHeight: 400 }
  C.NotePopup { id: note; objectName: "note"; title: "Revision note"; placeholderText: "Write a note"
      flicks: [list]
      toggles: [toggle]
      actions: [{text: "Delete note", iconName: "trash"}, {text: "All notes", iconName: "sticky-note"}]
      onCommitted: (before, after) => r.last = before + "|" + after
      onActionTriggered: index => r.triggered = index }
  C.Dialog { id: dialog; objectName: "dialog"; parent: r; title: "Window"; rejectText: "Close" }
  C.Button { id: bar; objectName: "bar"; text: "Menu"; x: 40; y: 300 }
  C.Menu { id: barMenu; objectName: "barMenu"; parent: bar; C.MenuItem { text: "Entry" } }
  function openNote(text) { note.openOn(owner, text) }
  function takeFocus() { other.forceActiveFocus() }
  function showDialog() { dialog.open() }
  function scroll() { list.contentY = 30 }
  function showMenu() { barMenu.popup(bar, 0, bar.height) }
}'''


class NotePopupTests(unittest.TestCase):
    def setUp(self):
        self.view, self.root, self._engine, self._component = scene(SOURCE)
        self.addCleanup(self.close_scene)
        self.note = self.root.findChild(QObject, 'note')
        self.spy = QSignalSpy(self.note.committed)

    def close_scene(self):
        from shiboken6 import delete
        self.view.close()
        delete(self.view)          # QML first, while its engine is alive (as TableScene.close)
        delete(self._engine)
        APP.processEvents()

    def pump(self, n=40):
        for _ in range(n):
            APP.processEvents()

    def call(self, name, *args):
        QMetaObject.invokeMethod(self.root, name, *[Q_ARG('QVariant', a) for a in args])
        self.pump()

    def open(self, text='first'):
        self.call('openNote', text)
        self.assertTrue(self.note.property('opened'))

    def type(self, text):
        for character in text:
            QTest.keyClick(self.view, character)
        self.pump(5)

    def find(self, name):
        """In the window's items: the note's lie in Qt's overlay, not under the scene's root."""
        pending = [self.view.contentItem()]
        while pending:
            item = pending.pop()
            if item.objectName() == name:
                return item
            pending.extend(item.childItems())
        return None

    def field_text(self):
        return self.find('notePopupText').property('text')

    def test_it_opens_on_its_item_with_the_pointer_on_it(self):
        self.open('first')
        self.assertEqual(self.field_text(), 'first')
        owner = self.root.findChild(QObject, 'owner')
        pointer = self.find('popupPointer')
        tip = pointer.mapToScene(QPointF(pointer.width() / 2, pointer.height() / 2))
        middle = owner.mapToScene(QPointF(owner.width() / 2, owner.height()))
        self.assertAlmostEqual(tip.x(), middle.x(), delta=1)
        self.assertGreater(tip.y(), middle.y())                 # under the item, the pointer up to it

    def test_compact_the_actions_as_icons_in_the_titles_row(self):
        """Daniel 27/11/2026: «spostiamo questi due simboli là in alto senza descrizione», «il più compatto possibile»."""
        self.open('short')
        title, field = self.find('notePopupTitle'), self.find('notePopupText')
        actions = [self.find('notePopupAction-0'), self.find('notePopupAction-1')]
        self.assertIsNone(self.find('notePopupFoot'))
        for button in actions:
            self.assertEqual(button.property('text'), '')                   # the icon alone
            self.assertTrue(button.property('tip'))                         # its words in the tooltip
            self.assertGreaterEqual(min(button.width(), button.height()), 27)   # the kit's icon button
            middle = button.mapToScene(QPointF(0, button.height() / 2)).y()
            self.assertAlmostEqual(middle, title.mapToScene(QPointF(0, title.height() / 2)).y(), delta=1)
            self.assertLess(button.mapToScene(QPointF(0, 0)).y(), field.mapToScene(QPointF(0, 0)).y())
        one_line = field.height()
        self.assertLessEqual(one_line, 40)                                  # a short text: one line
        popup_width = self.find('notePopupHead').width()
        self.type(' and a much longer line of text that wraps over the width of the note twice over at least')
        self.pump()
        self.assertGreater(field.height(), one_line)                       # it grows with the text
        self.assertGreaterEqual(self.find('notePopupHead').width(), popup_width)
        self.assertLessEqual(self.find('notePopupHead').width(), 320)

    def test_whatever_closes_it_keeps_the_text_once(self):
        for close in ('return', 'ctrl_return', 'focus', 'dialog', 'scroll', 'outside', 'menu'):
            with self.subTest(close=close):
                self.open('first')
                self.type(' more')
                if close == 'return':
                    QTest.keyClick(self.view, Qt.Key.Key_Return)
                elif close == 'ctrl_return':
                    QTest.keyClick(self.view, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
                elif close == 'focus':
                    self.call('takeFocus')
                elif close == 'dialog':
                    self.call('showDialog')
                elif close == 'scroll':
                    self.call('scroll')
                elif close == 'menu':                   # a menu of the window opened from the keys (no click)
                    self.call('showMenu')
                else:
                    QTest.mouseClick(self.view, Qt.MouseButton.LeftButton, pos=self.view.contentItem().mapToScene(
                        QPointF(850, 650)).toPoint())
                self.pump()
                self.assertFalse(self.note.property('opened'), close)
                self.assertEqual(self.root.property('last'), 'first|first more', close)
                if close == 'dialog':
                    self.root.findChild(QObject, 'dialog').close()
                    self.pump()
                if close == 'menu':
                    self.root.findChild(QObject, 'barMenu').close()
                    self.pump()
                if close == 'scroll':
                    self.root.findChild(QObject, 'list').setProperty('contentY', 0)
                    self.pump()
                self.root.setProperty('last', '')
        # closed without a change: nothing told
        before = self.spy.count()
        self.open('same')
        QTest.keyClick(self.view, Qt.Key.Key_Escape)
        self.pump()
        self.assertEqual(self.spy.count(), before)

    def test_escape_throws_the_changes_away(self):
        """Esc: the text as it opened, nothing told; a new note (empty) is not made."""
        for before in ('first', ''):
            with self.subTest(before=before):
                count = self.spy.count()
                self.open(before)
                self.type(' more')
                QTest.keyClick(self.view, Qt.Key.Key_Escape)
                self.pump()
                self.assertFalse(self.note.property('opened'))
                self.assertEqual(self.spy.count(), count)
                self.assertEqual(self.note.property('text'), before)
                self.assertEqual(self.root.property('last'), '')
        # Esc from an action's button, the text's focus elsewhere in the note
        self.open('first')
        self.type('!')
        self.find('notePopupAction-0').forceActiveFocus()
        QTest.keyClick(self.view, Qt.Key.Key_Escape)
        self.pump()
        self.assertFalse(self.note.property('opened'))
        self.assertEqual(self.root.property('last'), '')

    def test_the_button_that_opens_it_closes_it(self):
        toggle = self.root.findChild(QObject, 'toggle')
        point = toggle.mapToScene(QPointF(toggle.width() / 2, toggle.height() / 2)).toPoint()
        QTest.mouseClick(self.view, Qt.MouseButton.LeftButton, pos=point)
        self.pump()
        self.assertTrue(self.note.property('opened'))
        self.type(' kept')
        QTest.mouseClick(self.view, Qt.MouseButton.LeftButton, pos=point)
        self.pump()
        self.assertFalse(self.note.property('opened'))              # closed, not opened again by the same click
        self.assertEqual(self.root.property('toggledClicks'), 1)
        self.assertEqual(self.root.property('last'), 'first|first kept')   # as a click outside: kept
        QTest.mouseClick(self.view, Qt.MouseButton.LeftButton, pos=point)
        self.pump()
        self.assertTrue(self.note.property('opened'))               # closed: the next click opens it
        self.assertEqual(self.root.property('toggledClicks'), 1)

    def test_shift_return_breaks_the_line_and_the_typing_undoes_and_redoes(self):
        self.open('')
        self.type('ab')
        QTest.keyClick(self.view, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
        self.type('c')
        self.assertEqual(self.field_text(), 'ab\nc')
        self.assertTrue(self.note.property('opened'))
        QTest.keyClick(self.view, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.pump(5)
        self.assertNotEqual(self.field_text(), 'ab\nc')
        undone = self.field_text()
        QTest.keyClick(self.view, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
        self.pump(5)
        self.assertEqual(self.field_text(), 'ab\nc', undone)

    def test_the_texts_own_menu_keeps_it_open(self):
        self.open('first')
        QTest.keyClick(self.view, Qt.Key.Key_F10, Qt.KeyboardModifier.ShiftModifier)
        self.pump()
        self.assertTrue(self.note.property('opened'))
        QTest.keyClick(self.view, Qt.Key.Key_Escape)
        self.pump()
        self.assertTrue(self.note.property('opened'))
        QTest.keyClick(self.view, Qt.Key.Key_Escape)
        self.pump()
        self.assertFalse(self.note.property('opened'))

    def test_an_action_closes_it_first_keeping_the_text(self):
        self.open('first')
        self.type('!')
        button = self.find('notePopupAction-1')
        point = button.mapToScene(QPointF(button.width() / 2, button.height() / 2)).toPoint()
        QTest.mouseClick(self.view, Qt.MouseButton.LeftButton, pos=point)
        self.pump()
        self.assertFalse(self.note.property('opened'))
        self.assertEqual(self.root.property('last'), 'first|first!')
        self.assertEqual(self.root.property('triggered'), 1)


if __name__ == '__main__':
    unittest.main()
