# SPDX-License-Identifier: GPL-3.0-or-later
"""The data page, the summary and the bar of small buttons in the real Workbench, clicked (docs/27-pagine-di-dati.md,
docs/28-barra-piccola.md). A scene of tools/collaudo_scheda.py: on the graphics card it runs in a visible window."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPoint, QPointF, Qt, QUrl
from PySide6.QtTest import QTest

from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture


def wait(seconds=1.2):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class PagesAndSmallBar(WorkbenchFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        Page, Command = self.module('pages').Page, self.module('commands').Command
        pages = [Page('data', 'Dati generali', QUrl.fromLocalFile(str(FIXTURES / 'data_page.qml'))),
                 Page('summary', 'Riepilogo', QUrl.fromLocalFile(str(FIXTURES / 'summary_page.qml')))]
        icons = ['undo-2', 'redo-2', 'eraser', 'search', 'layers', 'settings', 'info', 'printer', 'folder-open',
                 'list-checks', 'sticky-note', 'play', 'ruler', 'move', 'map', 'table']
        def call(key):
            return lambda: self.calls.append(key)
        commands = [Command(f'c{i}', f'Comando {i}', f'Ctrl+{i}' if i < 10 else '', callback=call(f'c{i}'), icon=icon)
                    for i, icon in enumerate(icons)]
        commands.append(Command('pick', 'Scegli', 'S', callback=call('pick'), icon='mouse-pointer-2', more=['c12', 'c13']))
        keys = [c.id for c in commands]
        groups = [{'title': 'Disegna', 'commands': ['pick', 'c0', 'c1']}]
        groups += [{'title': f'Gruppo {g}', 'commands': [keys[(3 * g + k) % 16] for k in range(5)]} for g in range(1, 10)]
        self.ctl, self.window, _ = self.make(pages=pages, commands=commands,
                                             extra_services={'toolbar_groups': {'data': groups, 'summary': groups}})
        self.window.resize(1600, 1000)
        wait()

    def item(self, name):
        # the bar keeps a row of groups for each page: the one shown
        from ._surface_matrix import walk
        found = next((i for i in walk(self.window.contentItem()) if i.objectName() == name and i.isVisible()
                      and i.opacity() > 0.5 and (not i.parentItem() or i.parentItem().opacity() > 0.5)), None)
        self.assertIsNotNone(found, name)
        return found

    def click(self, item, dx=None, press_only=False):
        at = item.mapToItem(self.window.contentItem(), QPointF(item.width() / 2 if dx is None else dx, item.height() / 2))
        point = QPoint(round(at.x()), round(at.y()))
        QTest.mouseMove(self.window, point)
        wait(0.2)
        if press_only:
            # a menu that opens at the press, as QToolButton's arrow: checked while the button is held
            QTest.mousePress(self.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        else:
            QTest.mouseClick(self.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        wait(0.6)
        return point

    def release(self, point):
        QTest.mouseRelease(self.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        wait(0.3)

    def test_data_page_two_columns_then_one(self):
        self.ctl.select_page('data')
        wait()
        self.assertEqual(self.item('fixtureDataSheet').property('columns'), 2)
        self.window.resize(900, 800)
        wait(2)
        self.assertEqual(self.item('fixtureDataSheet').property('columns'), 1)

    def test_summary_order_and_levels_by_click(self):
        self.ctl.select_page('summary')
        wait()
        tree = self.item('totalsTree')
        self.click(self.item('totalsByAmount'))
        self.assertTrue(tree.property('sortByAmount'))
        self.click(self.item('totalsLevels'), 12)
        self.assertEqual(tree.property('shownLevels'), 1)
        self.assertEqual(tree.property('count'), 3)

    def test_small_buttons_clicked_their_menus_and_more(self):
        self.ctl.select_page('summary')
        self.window.setProperty('toolbarMode', 'small')
        wait(1.5)
        button = self.item('tool_c3')
        self.assertEqual((round(button.width()), round(button.height())), (24, 24))
        self.assertIn('Ctrl+3', button.property('shownTip'))
        self.click(button)
        self.assertIn('c3', self.calls)
        split = self.item('tool_pick')
        held = self.click(split, split.width() - 4, press_only=True)
        self.assertTrue(split.property('menuOpened'))
        self.release(held)
        QTest.keyClick(self.window, Qt.Key.Key_Escape)
        wait(0.5)
        self.window.resize(800, 800)
        wait(2.5)
        header = self.item('phaseBar')
        self.assertLess(header.property('smallShown'), 10)
        held = self.click(self.item('phaseMoreButton'), press_only=True)
        self.assertTrue(self.item('phaseMore').property('menuOpened'))
        self.release(held)
        QTest.keyClick(self.window, Qt.Key.Key_Escape)
        wait(0.5)
        self.window.setProperty('toolbarMode', 'under')
        wait(1.5)
        self.assertEqual(header.property('barMode'), 'small')


if __name__ == '__main__':
    unittest.main()
