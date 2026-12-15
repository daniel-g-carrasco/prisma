# SPDX-License-Identifier: GPL-3.0-or-later
"""ListDetailDialog: a set of things all in a list, the one chosen whole beside it; the search, the count and a «…» menu
of the rare actions over them; Close alone at the foot (Daniel 27/11/2026 on Quotario's notes: «tutte le note ben
intabellate», never one at a time from a drop-down, not the buttons «ammucchiati in basso a sinistra»). Offscreen."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import Q_ARG, Q_RETURN_ARG, QMetaObject, QPointF, Qt
from PySide6.QtTest import QTest

from ._surface_probe import APP, class_name, scene

SOURCE = '''import QtQuick; import Casa.Controls as C
Item { id: r; width: 1200; height: 800
  property string searched: ""
  property int triggered: -1
  C.ListDetailDialog { id: d; objectName: "dialog"; parent: r; title: "Notes"; rejectText: "Close"
      searchPlaceholder: "Search the notes"; countText: "3"; moreTip: "More"
      moreActions: [{text: "Load notes…"}, {text: "Save a new revision…"}, {separator: true},
                    {text: "Remove all notes…", danger: true}]
      onSearchEdited: text => r.searched = text
      onMoreTriggered: index => r.triggered = index
      list: C.Table { objectName: "notesTable"
          columns: [{key: "n", title: "N.", chars: 4, weight: 0}, {key: "text", title: "Note", weight: 3}]
          model: [{n: "1", text: "First"}, {n: "2", text: "Second"}, {n: "3", text: "Third"}] }
      detail: C.TextArea { objectName: "noteText"; text: "First" } }
  function show() { d.open() }
}'''


class ListDetailDialogTests(unittest.TestCase):
    def setUp(self):
        self.view, self.root, self._engine, self._component = scene(SOURCE)
        self.addCleanup(self.close_scene)
        QMetaObject.invokeMethod(self.root, 'show')
        self.pump(60)

    def close_scene(self):
        from shiboken6 import delete
        self.view.close()
        delete(self.view)
        delete(self._engine)
        APP.processEvents()

    def pump(self, n=40):
        for _ in range(n):
            APP.processEvents()

    def find(self, name):
        pending = [self.view.contentItem()]
        while pending:
            item = pending.pop()
            if item.objectName() == name:
                return item
            pending.extend(item.childItems())
        return None

    def at(self, item):
        return item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()

    def test_search_and_menu_above_list_beside_detail_close_alone_below(self):
        search, more, table, detail = (self.find(n) for n in ('listDetailSearch', 'listDetailMore', 'notesTable',
                                                               'noteText'))
        self.assertTrue(all(x is not None and x.isVisible() for x in (search, more, table, detail)))
        self.assertEqual(self.find('listDetailCount').property('text'), '3')
        def top(item):
            return item.mapToScene(QPointF(0, 0)).y()

        def left(item):
            return item.mapToScene(QPointF(0, 0)).x()

        self.assertLess(top(search), top(table))
        self.assertAlmostEqual(top(more), top(search), delta=search.height())
        self.assertLess(left(table) + table.width(), left(detail) + 1)    # the list at the left, the detail at the right
        self.assertGreater(table.width(), detail.width())
        self.assertGreater(table.height(), 300)
        buttons = [i for i in self.all_items() if i.isVisible() and class_name(i).startswith('Button')
                   and i.property('text')]
        self.assertEqual([b.property('text') for b in buttons], ['Close'])
        self.assertGreater(top(buttons[0]), top(table) + table.height() - 1)

    def all_items(self):
        pending, found = [self.view.contentItem()], []
        while pending:
            item = pending.pop()
            found.append(item)
            pending.extend(item.childItems())
        return found

    def test_a_column_of_weight_zero_keeps_its_least_width(self):
        """A short column (a number) stays as wide as its `chars`, the rest goes to the others (Daniel 27/11/2026: in
        the notes' window N. and Tariff were wide and the note cut after twenty characters)."""
        table = self.find('notesTable')
        widths = table.property('widths').toVariant() if hasattr(table.property('widths'), 'toVariant')             else table.property('widths')
        least = QMetaObject.invokeMethod(table, '_minWidth', Q_RETURN_ARG('QVariant'), Q_ARG('QVariant', {'chars': 4}))
        self.assertAlmostEqual(widths[0], least, delta=0.5)
        self.assertGreater(widths[1], 4 * widths[0])

    def test_the_list_is_framed_with_round_corners(self):
        """Daniel 27/11/2026: «ci può stare anche tabella semplice in questo caso, però i suoi vertici devono essere
        arrotondati»: the list the app gives the window stands in its own round outline, whatever the app wrote."""
        table = self.find('notesTable')
        self.assertTrue(table.property('framed'))
        self.assertTrue(table.property('rounded'))

    def test_ctrl_f_searches_and_the_menu_triggers(self):
        QTest.keyClick(self.view, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
        self.pump()
        self.assertTrue(self.find('listDetailSearch').hasActiveFocus())
        for character in 'Sec':
            QTest.keyClick(self.view, character)
        self.pump()
        self.assertEqual(self.root.property('searched'), 'Sec')
        QTest.mouseClick(self.view, Qt.MouseButton.LeftButton, pos=self.at(self.find('listDetailMore')))
        self.pump(60)
        entry = self.find('listDetailMore-3')
        self.assertIsNotNone(entry)
        self.assertTrue(entry.property('danger'))
        QTest.mouseClick(self.view, Qt.MouseButton.LeftButton, pos=self.at(entry))
        self.pump(60)
        self.assertEqual(self.root.property('triggered'), 3)


if __name__ == '__main__':
    unittest.main()
