# SPDX-License-Identifier: GPL-3.0-or-later
"""The accessibility factory reads a class once, not every object, and still knows a table.

Qt asks the factory for every object that has no interface yet, once for each class of the object, its own first:
1,804 elements of a page were 7,634 calls, and each read the object's whole chain of classes again (Quotario,
04/12/2026: up to 61 ms on opening the Price list, 3,921 calls). What a class name answers is kept. Held here:

- elements of classes already seen cost no reading of their classes;
- a DataTable, a DataTable with something added and a component made of a DataTable are tables, whatever was asked
  before them; the Surface a DataTable is made of and a button are not, whatever was asked before them.
"""
import unittest

import _setup
from PySide6.QtGui import QAccessible

from ._surface_probe import scene

accessibility = _setup.shared('gui.casa.table_accessibility')

SOURCE = '''import QtQuick; import Casa.Controls as C
Item { id: r; width: 900; height: 700; property bool dataTableFixture: true
  property var fixtureModel; property var fixtureColumns; property var fixtureState
  component Made: C.DataTable {}
  C.DataTable { objectName: "plain"; width: 280; height: 300; reducedMotion: true
                model: r.fixtureModel; columns: r.fixtureColumns; state: r.fixtureState }
  C.DataTable { objectName: "added"; property int more: 1; x: 300; width: 280; height: 300; reducedMotion: true
                model: r.fixtureModel; columns: r.fixtureColumns; state: r.fixtureState }
  Made { objectName: "made"; x: 600; width: 280; height: 300; reducedMotion: true
         model: r.fixtureModel; columns: r.fixtureColumns; state: r.fixtureState }
  C.Surface { objectName: "surface"; y: 320; width: 100; height: 40 }
  Column { y: 380
    Repeater { model: 6; C.Button { objectName: "first" + index; text: "First " + index } }
    Repeater { model: 6; C.Button { objectName: "second" + index; text: "Second " + index } } }
}'''
TABLES, OTHERS = ('plain', 'added', 'made'), ('surface', 'first0', 'second0')


def items(item):
    yield item
    for child in item.childItems():
        yield from items(child)


class TableAccessibilityClassesTests(unittest.TestCase):
    def setUp(self):
        self.scene = scene(SOURCE)          # kept whole: the root lives as long as its engine and component
        self.view, self.root = self.scene[:2]
        self.addCleanup(self.view.close)
        self.named = {item.objectName(): item for item in items(self.root) if item.objectName()}
        self.reads = []
        original = accessibility.class_names
        accessibility.class_names = lambda obj: self.reads.append(1) or original(obj)
        self.addCleanup(setattr, accessibility, 'class_names', original)

    def ask(self, prefix):
        """Qt asked for the interface of every element under the buttons whose name begins with prefix."""
        asked = 0
        for name, button in self.named.items():
            if name.startswith(prefix):
                for item in items(button):
                    QAccessible.queryAccessibleInterface(item)
                    asked += 1
        return asked

    def is_table(self, name):
        interface = QAccessible.queryAccessibleInterface(self.named[name])
        return isinstance(interface, accessibility.AccessibleTable) and interface.role() == QAccessible.Role.Table

    def test_elements_of_classes_already_seen_cost_no_reading(self):
        self.assertGreater(self.ask('first'), 12, 'the buttons are made of several elements')
        seen = len(self.reads)
        self.assertGreater(seen, 0)
        asked = self.ask('second')
        self.assertEqual(len(self.reads), seen, f'{asked} elements of classes already seen had their classes read again')

    def test_tables_are_tables_after_the_other_elements(self):
        for name in OTHERS:
            self.assertFalse(self.is_table(name), name)
        for name in TABLES:
            self.assertTrue(self.is_table(name), name)

    def test_the_other_elements_are_not_tables_after_the_tables(self):
        for name in TABLES:
            self.assertTrue(self.is_table(name), name)
        for name in OTHERS:
            self.assertFalse(self.is_table(name), name)
        rows = QAccessible.queryAccessibleInterface(self.named['made']).childCount()
        self.assertEqual(rows, self.root.property('fixtureModel').rowCount())


if __name__ == '__main__':
    unittest.main()
