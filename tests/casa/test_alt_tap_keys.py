# SPDX-License-Identifier: GPL-3.0-or-later
"""The row of the menus opens with Alt pressed and let go alone, never after a combination (Daniel's Quotario,
21/11/2026: Alt+Down moved the item, and the row of the menus opened when Alt was let go). With the system's keys in a
real window (CASA_COLLAUDO=1) and QTest's offscreen: Alt+Down and Alt and a letter that are shortcuts (Qt's map of
shortcuts takes them before the window), Alt+Up that is no shortcut, then Alt alone."""
import unittest

import _setup
from PySide6.QtCore import Qt, QUrl
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtQuick import QQuickView

from . import _pointer as gesture
from ._surface_probe import show_on_test_screen, until
from .shell_fixtures.workbench import WorkbenchFixture

ALT = Qt.KeyboardModifier.AltModifier
SCENE = b"""
import QtQuick
Item { id: root
    width: 480; height: 320
    property int moved: 0
    property int marked: 0
    Shortcut { sequence: "Alt+Down"; onActivated: root.moved++ }
    Shortcut { sequence: "Alt+M"; onActivated: root.marked++ }
    Rectangle { anchors.fill: parent; color: "#f4f1e8"; focus: true }
}
"""


class AltTapKeysTests(unittest.TestCase):
    def setUp(self):
        self.engine = QQmlEngine()
        self.component = QQmlComponent(self.engine)
        self.component.setData(SCENE, QUrl())
        root = self.component.create()
        self.assertIsNotNone(root, [e.toString() for e in self.component.errors()])
        self.window = QQuickView(self.engine, None)
        self.window.setContent(QUrl(), self.component, root)
        self.window.resize(480, 320)
        self.taps = []
        self.tap = _setup.shared('gui.casa.alt').AltTap(self.window)
        self.tap.tapped.connect(lambda: self.taps.append(True))
        show_on_test_screen(self.window)
        until(self.window.isExposed)
        self.window.requestActivate()
        until(lambda: self.window.isActive())
        gesture.pump(200)
        self.addCleanup(self.close)

    def close(self):
        self.tap.deleteLater()
        self.window.close()
        self.window.deleteLater()
        gesture.pump(100)

    def test_a_combination_never_opens_the_menus_alt_alone_does(self):
        gesture.key(self.window, Qt.Key.Key_Down, ALT)
        gesture.pump(200)
        self.assertEqual(self.window.rootObject().property('moved'), 1, 'Alt+Down did its command')
        self.assertEqual(self.taps, [], 'Alt+Down: the row of the menus stays closed')
        gesture.key(self.window, 'm', ALT)
        gesture.pump(200)
        self.assertEqual(self.window.rootObject().property('marked'), 1, 'Alt and the letter of a command')
        self.assertEqual(self.taps, [], 'Alt+M: closed')
        gesture.key(self.window, Qt.Key.Key_Up, ALT)
        gesture.pump(200)
        self.assertEqual(self.taps, [], 'Alt+Up, no shortcut: closed')
        gesture.key(self.window, Qt.Key.Key_Alt)
        gesture.pump(200)
        self.assertEqual(self.taps, [True], 'Alt alone: the row of the menus opens')


if __name__ == '__main__':
    unittest.main()


class WorkbenchAltTests(WorkbenchFixture, unittest.TestCase):
    """The whole window of the kit, with a command on Alt+Down as Quotario's «Move down»: the workbench's own handler
    of Alt (Workbench.qml, altPressed and altReleased) never sees the Down a shortcut takes, so it must not open the
    row of the menus at the release either (21/11/2026, Quotario on the graphics card)."""

    def test_alt_down_runs_its_command_and_leaves_the_menus_closed(self):
        Command = self.module('commands').Command
        _controller, window, _theme = self.make(commands=[
            Command('move_down', 'Move down', 'Alt+Down', True, False, lambda: self.calls.append('down'))])
        window.requestActivate()
        until(window.isActive)
        gesture.pump(300)
        self.assertFalse(window.property('menuOpen'))
        gesture.key(window, Qt.Key.Key_Down, ALT)
        gesture.pump(400)
        self.assertEqual(self.calls, ['down'], 'Alt+Down did its command')
        self.assertFalse(window.property('menuOpen'), 'Alt+Down: the row of the menus stays closed')
        gesture.key(window, Qt.Key.Key_Alt)
        gesture.pump(400)
        self.assertTrue(window.property('menuOpen'), 'Alt alone: the row of the menus opens')
