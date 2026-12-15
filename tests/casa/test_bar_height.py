# SPDX-License-Identifier: GPL-3.0-or-later
"""The bar keeps its height when it becomes small, and a group of one command stands large in the small form (Daniel
22/11/2026 on Quotario: «le icone piccole su due file fanno ridimensionare in altezza la barra degli strumenti»; «nelle
sezioni in cui c'è solo un'icona ci sta che sia vista più grande»). docs/28-barra-piccola.md, section 1 and 3."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPointF, QUrl

from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))
GROUPS = [{'title': 'Modo', 'commands': ['lock']}, {'title': 'Modifica', 'commands': ['undo', 'redo']},
          {'title': 'Vai', 'commands': ['back', 'up', 'down']},
          {'title': 'Responsive group with a long translated name', 'shortTitle': 'View',
           'commands': ['order', 'two', 'three'], 'small': {'span': 'order', 'labels': ['two', 'three']}}]


def wait(seconds=1.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def at(item):
    point = item.mapToScene(QPointF(0, 0))
    return round(point.x()), round(point.y())


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


class BarHeightTests(WorkbenchFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        Page, Command = self.module('pages').Page, self.module('commands').Command
        commands = [Command(key, key.title(), callback=lambda: None, icon=icon)
                    for key, icon in (('lock', 'lock'), ('undo', 'undo-2'), ('redo', 'redo-2'), ('back', 'arrow-left'),
                                      ('up', 'arrow-up'), ('down', 'arrow-down'), ('order', 'table'),
                                      ('two', 'layers'), ('three', 'layers'))]
        self.ctl, self.window, _ = self.make(pages=[Page('one', 'One', PAGE)], commands=commands,
                                             extra_services={'toolbar_groups': {'one': GROUPS}})
        self.window.resize(1200, 800)
        wait(1.5)
        self.header = next(i for i in walk(self.window.contentItem()) if i.objectName() == 'phaseBar')

    def form(self, mode):
        self.window.setProperty('toolbarMode', mode)
        wait()
        self.assertEqual(self.header.property('barMode'), mode)
        return {i.objectName(): i for i in walk(self.window.contentItem()) if i.objectName().startswith('tool_')
                and i.isVisible()}

    def below(self):
        return self.header.mapToItem(self.window.contentItem(), QPointF(0, self.header.height())).y()

    def test_the_two_rows_stand_in_the_height_of_the_words(self):
        """The small form as tall as the words under the icons, the content under the bar where it was; the forms of
        one row keep their own height (Daniel 22/11/2026: «non dovevi aumentare l'altezza delle altre barre»)."""
        seen = {}
        for mode in ('under', 'small', 'icons', 'under', 'small'):
            self.form(mode)
            seen.setdefault(mode, set()).add((self.header.height(), self.below()))
        self.assertEqual(seen['under'], seen['small'])
        self.assertEqual(len(seen['under']), 1)
        self.assertLess(next(iter(seen['icons']))[0], next(iter(seen['under']))[0])
        self.form('small')
        square = self.header.property('smallSize')
        self.assertGreaterEqual(square, 24)                             # WCAG 2.2, 2.5.8
        self.assertLessEqual(2 * square + 2, self.header.property('toolsHeight'))

    def test_a_group_of_one_command_is_large_in_the_small_form(self):
        tools = self.form('small')
        rows = self.header.property('toolsHeight')
        lock, undo, redo = tools['tool_lock'], tools['tool_undo'], tools['tool_redo']
        self.assertEqual(lock.height(), rows)                           # the height of the two rows
        self.assertEqual(lock.property('mode'), 'icons')                # the icon of the icons alone
        self.assertGreater(lock.width(), undo.width())
        self.assertEqual(undo.property('mode'), 'small')                # two: one column of two, from the top
        self.assertEqual(at(undo)[0], at(redo)[0])
        self.assertLess(at(undo)[1], at(redo)[1])
        self.assertLess(undo.height() * 2, rows)
        back, up, down = (at(tools[f'tool_{key}']) for key in ('back', 'up', 'down'))
        self.assertEqual(back[0], up[0])                                # three: two columns, the third on top
        self.assertGreater(down[0], back[0])
        self.assertEqual(down[1], back[1])

    def test_span_and_named_pair_use_command_width_for_the_title(self):
        buttons = self.form('small')
        order, two, three = (buttons['tool_' + key] for key in ('order', 'two', 'three'))
        self.assertEqual(order.height(), self.header.property('toolsHeight'))
        self.assertEqual(at(two)[0], at(three)[0])
        self.assertEqual(at(two)[1], at(order)[1])
        self.assertGreater(at(three)[1], at(two)[1])
        self.assertEqual(two.width(), three.width())
        self.assertTrue(two.property('inlineLabel'))
        for name in ('phaseFaceIcon', 'phaseFaceLabel'):
            children = [next(i for i in walk(button) if i.objectName() == name) for button in (two, three)]
            self.assertEqual(at(children[0])[0], at(children[1])[0])
        caption = next(i for i in walk(self.window.contentItem())
                       if i.objectName() == 'phaseTitle_order' and i.isVisible())
        self.assertEqual(caption.property('text'), 'View')
        self.assertEqual(caption.width(), order.width() + 2 + two.width())

if __name__ == '__main__':
    unittest.main()
