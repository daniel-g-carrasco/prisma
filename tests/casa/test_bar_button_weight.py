# SPDX-License-Identifier: GPL-3.0-or-later
"""What a toolbar button makes before it is used: its tooltip and the split button's menu come at their first use.

The bar of a window has some 120 buttons; made with each of them, the tooltips and the menus were half of the cost of
a plain button and three quarters of a split one (laptop, 27/11/2026: 1.84 and 10.1 ms a button). The limits below
count the objects a button makes, not milliseconds, so they hold on any machine. What the person sees does not
change: the tooltip waits the same delay and opens in the same place the first time as later, the button has its
accessible name and description before any tooltip exists, the menu opens at the first click."""
import time
import unittest

from PySide6.QtCore import QObject, QPoint, Qt
from PySide6.QtGui import QAccessible
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from . import _pointer as gesture
from . import test_commands as _commands
from ._surface_probe import until
from .shell_fixtures.workbench import WorkbenchFixture

APP = QApplication.instance() or QApplication([])
# the objects a button makes before the pointer comes, measured on 27/11/2026 with Qt 6.12 (before: 53 and 222)
PLAIN_MOST, SPLIT_MOST = 40, 80


def objects(item):
    """The QObjects under `item`: its items, recursively, and every QObject child of each."""
    return len(item.findChildren(QObject)) + 1 + sum(objects(i) for i in item.childItems() if i.parent() is not item)


class ButtonWeightTests(WorkbenchFixture, unittest.TestCase):
    registry = _commands.CommandTests.registry
    make_commands = _commands.CommandTests.make_commands

    def test_a_button_makes_no_tooltip_and_no_menu_before_its_use(self):
        _ctl, window, _theme = self.make_commands()
        plain = self.find(window, 'tool_move_down')
        split = self.find(window, 'tool_copy')
        self.assertIsNone(plain.findChild(QObject, 'commandTip_tool_move_down'))
        self.assertIsNone(split.property('menu'))
        self.assertLessEqual(objects(plain), PLAIN_MOST)
        self.assertLessEqual(objects(split), SPLIT_MOST)

    def test_name_and_description_are_there_before_any_tooltip(self):
        _ctl, window, _theme = self.make_commands()
        # Qt's accessibility on for this test only: left on, it changes what the next tests' tables answer
        self.addCleanup(QAccessible.setActive, QAccessible.isActive())
        QAccessible.setActive(True)
        plain = self.find(window, 'tool_move_down')
        self.assertIsNone(plain.findChild(QObject, 'commandTip_tool_move_down'))
        face = QAccessible.queryAccessibleInterface(plain)
        self.assertEqual(face.text(QAccessible.Text.Name), 'Sposta giù')
        self.assertEqual(face.text(QAccessible.Text.Description), 'Sposta giù (Alt+Down)')

    def test_the_first_tooltip_waits_and_stands_as_the_next_ones(self):
        _ctl, window, _theme = self.make_commands()
        button = self.find(window, 'tool_move_down')
        point = button.mapToScene(button.boundingRect().center()).toPoint()
        out = QPoint(20, window.height() - 20)
        seen = []
        for _ in range(2):
            gesture.move(window, out)
            gesture.pump(300)
            start = time.monotonic()
            gesture.move(window, point)
            until(lambda: (tip := button.findChild(QObject, 'commandTip_tool_move_down')) is not None
                  and tip.property('opened'))
            tip = button.findChild(QObject, 'commandTip_tool_move_down')
            seen.append((time.monotonic() - start, tip.property('x'), tip.property('y'), tip.property('text')))
        (first, *at_first), (second, *at_second) = seen
        self.assertGreaterEqual(first, 0.6, 'the first tooltip waits the delay too')
        self.assertLess(abs(first - second), 0.25)
        self.assertEqual(at_first, at_second, 'the same place and text the first time as the second')

    def test_a_phase_bar_is_built_at_its_phase_first_showing_and_kept(self):
        Page = self.module('pages').Page
        page = _commands.PAGE
        services = {'toolbar_groups': {'first': [{'title': 'Modifica', 'commands': ['copy', 'whole']}],
                                       'second': [{'title': 'Sposta', 'commands': ['move_down', 'excel']}]}}
        ctl, window, _theme = self.make(commands=self.registry(), pages=[Page('first', 'Computo', page),
                                                                        Page('second', 'Prezzi', page)],
                                        extra_services=services)

        def bar(phase):
            return next((item for item in _commands.walk(window.contentItem())
                         if item.objectName() == 'phaseBar_' + phase), None)
        self.assertTrue(bar('first').property('active'))
        button = self.find(window, 'tool_copy')
        self.assertIsNotNone(button)
        ctl.set_page_shown('second', False)
        ctl.set_page_shown('second', True)
        APP.processEvents()
        self.assertIs(self.find(window, 'tool_copy'), button, 'a conditional tab must not rebuild another bar')
        self.assertFalse(bar('second').property('active'), 'the bar of a phase not shown is not built')
        self.assertIsNone(self.find(window, 'tool_move_down'))
        self.assertTrue(ctl.select_page('second'))
        until(lambda: self.find(window, 'tool_move_down') is not None)
        self.assertTrue(ctl.select_page('first'))
        APP.processEvents()
        self.assertTrue(bar('second').property('active'), 'built, it stays')
        other = self.find(window, 'tool_move_down')
        enabled = []
        other.enabledChanged.connect(lambda: enabled.append(other.isEnabled()))
        ctl.command('move_down').set_state(enabled=False)
        self.assertEqual(enabled, [])
        old = other.width()
        changes = []
        other.widthChanged.connect(lambda: changes.append(other.width()))
        for mode in ('icons', 'under', 'small'):
            window.setProperty('toolbarMode', mode)
            APP.processEvents()
        self.assertEqual(changes, [], 'an inactive toolbar must not follow the current layout')
        self.assertEqual(other.width(), old)
        self.assertTrue(ctl.select_page('second'))
        APP.processEvents()
        self.assertEqual(other.property('mode'), 'small')
        self.assertFalse(other.isEnabled())

    def test_leaving_a_compact_bar_does_not_resize_the_outgoing_buttons(self):
        Page = self.module('pages').Page
        groups = {'long': [{'title': 'Edit', 'commands': ['copy', 'whole', 'move_down']} for _ in range(10)],
                  'short': [{'title': 'File', 'commands': ['excel']}]}
        pages = [Page(key, key, _commands.PAGE) for key in groups]
        ctl, window, _theme = self.make(commands=self.registry(), pages=pages,
                                        extra_services={'toolbar_groups': groups})
        window.setProperty('toolbarMode', 'under')
        window.resize(900, 800)
        APP.processEvents()
        button = self.find(window, 'tool_move_down')
        self.assertEqual(button.property('mode'), 'small')
        changes = []
        button.heightChanged.connect(lambda: changes.append(button.height()))
        ctl.select_page('short')
        APP.processEvents()
        self.assertEqual(self.find(window, 'tool_excel').property('mode'), 'under')
        self.assertEqual(changes, [])

    def test_the_split_menu_opens_at_the_first_click_with_the_commands_state(self):
        ctl, window, _theme = self.make_commands()
        split = self.find(window, 'tool_copy')
        arrow = self.find(window, 'tool_copyArrow')
        ctl.command('copy_heads').set_state(enabled=False, reason=_commands.EDIT_FIRST)   # before the menu exists
        self.assertIsNone(split.property('menu'))
        gesture.click(window, arrow.mapToScene(arrow.boundingRect().center()).toPoint())
        until(lambda: split.property('menuOpened'))
        entry = self.find(window, 'phaseMenu_copy_heads')
        self.assertIsNotNone(entry)
        self.assertFalse(entry.property('enabled'))
        self.assertEqual(entry.property('shortcutText'), _commands.EDIT_FIRST)


    def test_keys_of_a_phase_never_shown_and_of_a_menu_never_opened(self):
        Page = self.module('pages').Page
        page = _commands.PAGE
        services = {'toolbar_groups': {'first': [{'title': 'Modifica', 'commands': ['copy']}],
                                       'second': [{'title': 'Sposta', 'commands': ['move_down', 'whole']}]}}
        _ctl, window, _theme = self.make(commands=self.registry(), pages=[Page('first', 'Computo', page),
                                                                         Page('second', 'Prezzi', page)],
                                         extra_services=services)
        self.assertIsNone(self.find(window, 'tool_whole'), 'the bar of the second phase is not built')
        self.assertIsNone(self.find(window, 'tool_copy').property('menu'), 'the menu of the split button is not made')
        QTest.keyClick(window, Qt.Key.Key_T, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        QTest.keyClick(window, Qt.Key.Key_Down, Qt.KeyboardModifier.AltModifier)
        APP.processEvents()
        self.assertEqual(self.calls, ['whole', 'down'])

    def test_the_split_menu_opens_at_the_first_key(self):
        _ctl, window, _theme = self.make_commands()
        split = self.find(window, 'tool_copy')
        arrow = self.find(window, 'tool_copyArrow')
        self.assertIsNone(split.property('menu'))
        arrow.forceActiveFocus()
        QTest.keyClick(window, Qt.Key.Key_Space)
        until(lambda: split.property('menuOpened'))
        self.assertIsNotNone(self.find(window, 'phaseMenu_copy_heads'))


if __name__ == '__main__':
    unittest.main()
