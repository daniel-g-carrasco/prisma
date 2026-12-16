# SPDX-License-Identifier: GPL-3.0-or-later
"""The data page's compact form (docs/27, rule 11: every list of names and values uses the DataSheet, also in a low
tile or a narrow panel): one column, no group titles, no page margins, the value near its name (never past
Theme.size.READING from it)."""
import unittest

import _setup
from PySide6.QtCore import QPoint

from . import _pointer as gesture
from ._surface_probe import APP, class_name, scene, until

SOURCE = """
import QtQuick
import Casa.Controls as C
Item {
    width: %(width)d; height: 300
    C.DataSheet {
        objectName: "sheet"; anchors.fill: parent; compact: true
        rows: [{label: "Voci", kind: "number", value: "128"}, {label: "Data", kind: "date", value: "14/02/2025"},
               {label: "Firmato", kind: "bool", value: true}]
    }
}
"""


def items(item, name):
    found = [item] if item.objectName() == name else []
    for child in item.childItems():
        found += items(child, name)
    return found


class CompactSheet(unittest.TestCase):
    def open(self, width):
        view, root, engine, component = scene(SOURCE % {'width': width})
        self.addCleanup(view.close)
        self.keep = (view, root, engine, component)
        until(lambda: items(root, 'dataRow'))
        APP.processEvents()
        return root

    def test_one_column_no_titles_no_margins(self):
        root = self.open(1200)
        sheet = items(root, 'sheet')[0]
        self.assertEqual(sheet.property('columns'), 1, 'one column even where two would fit')
        self.assertFalse([t for t in items(root, 'dataGroupTitle') if t.isVisible()], 'no group title')
        tile = items(root, 'dataTile')[0]
        self.assertEqual(tile.mapToItem(sheet, 0, 0).y(), 0, 'no page margin above')
        self.assertEqual(len(items(root, 'dataRow')), 3, 'rows alone are one group')

    def test_the_value_stays_near_its_name(self):
        root = self.open(1200)
        tile = items(root, 'dataTile')[0]
        self.assertLessEqual(tile.width(), 440, 'at most Theme.size.READING wide')
        for row in items(root, 'dataRow'):
            name, value = items(row, 'dataName')[0], items(row, 'dataValue')[0]
            gap = value.mapToItem(row, 0, 0).x() + value.width() - name.mapToItem(row, 0, 0).x()
            self.assertLessEqual(gap, 440, 'the value is not pushed to the far edge')

    def test_narrow_panel(self):
        root = self.open(240)
        tile = items(root, 'dataTile')[0]
        self.assertEqual(tile.mapToItem(items(root, 'sheet')[0], 0, 0).x(), 0, 'no side margin in a narrow panel')
        self.assertLessEqual(tile.width(), 240)

    def test_embedded_sheet_uses_both_card_margins_with_and_without_scrolling(self):
        source = """import QtQuick
import Casa.Controls as C
C.Card {
    id: card; width: 530; height: 220
    property int rowCount: 2
    C.DataSheet {
        anchors.fill: parent; embedded: true
        groups: [{ title: "Attributes", rows: Array.from({length: card.rowCount},
                  (_, i) => ({label: "Row " + i, value: "Value"})) }]
    }
}"""
        view, card, _engine, _component = scene(source)
        self.addCleanup(view.close)
        sheet = items(card, 'dataSheet')[0]
        bar = next(child for child in sheet.childItems() if 'ScrollBar' in class_name(child))
        for count in (2, 30, 2):
            card.setProperty('rowCount', count)
            until(lambda count=count: bar.isVisible() == (count > 2))
            tile = items(sheet, 'dataTile')[0]
            title = items(sheet, 'dataGroupTitle')[0]
            margin = tile.mapToItem(card, 0, 0).x()
            self.assertEqual(title.mapToItem(card, 0, 0).x(), margin)
            self.assertEqual(card.width() - tile.mapToItem(card, tile.width(), 0).x(), margin)
            self.assertEqual(card.width() - title.mapToItem(card, title.width(), 0).x(), margin)
            # The reading column is capped. The scrollbar keeps its own lane at the sheet's edge.
            self.assertEqual(bar.width(), sheet.property('lane'))
            self.assertEqual(bar.mapToItem(sheet, 0, 0).x(), sheet.width() - bar.width())
            self.assertLessEqual(tile.mapToItem(sheet, tile.width(), 0).x(),
                                 bar.x() - _setup.shared('gui.casa.style.design').Layout.PAD)
            self.assertEqual(bar.mapToItem(card, bar.width(), 0).x(), card.width() - sheet.mapToItem(card, 0, 0).x())
            if bar.isVisible():
                separator = next(child for child in items(sheet, 'dataRow')[1].parentItem().childItems()
                                 if class_name(child).startswith('QQuickRectangle'))
                self.assertEqual(separator.mapToItem(card, 0, 0).x(), margin)
                self.assertEqual(card.width() - separator.mapToItem(card, separator.width(), 0).x(), margin)
                lane = bar.mapToScene(bar.boundingRect().center()).toPoint()
                gesture.wheel(view, lane)
                until(lambda: sheet.property('contentY') > 0)
                thumb = bar.property('contentItem')
                start = thumb.mapToScene(thumb.boundingRect().center()).toPoint()
                scrolled = sheet.property('contentY')
                gesture.press(view, start)
                gesture.move(view, start + QPoint(0, 30))
                gesture.release(view, start + QPoint(0, 30))
                until(lambda scrolled=scrolled: sheet.property('contentY') > scrolled)


if __name__ == "__main__":
    unittest.main()
