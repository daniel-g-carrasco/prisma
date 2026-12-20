# SPDX-License-Identifier: GPL-3.0-or-later
"""A table in a section of a panel's page (M.AccordionPage, Daniel 18/12/2026) is as tall as its rows: the page
scrolls, never the table (R601). DataTable.fitRows."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtQuick import QQuickItem

from ._surface_probe import APP, scene, until
from .test_card_rows import turn


def walk(item):
    found = [item]
    for child in item.childItems():
        found.extend(walk(child))
    return found


class TableFitRows(unittest.TestCase):
    def test_the_table_is_as_tall_as_its_rows_and_the_page_scrolls(self):
        view, root, self.engine, self.component = scene("""import QtQuick
import Casa.Controls as C
Item { id: r; width: 700; height: 320; property bool dataTableFixture: true
    property var fixtureModel; property var fixtureColumns; property var fixtureState
    // the fixture's 600 rows as tall as they are would be laid all before the scene is ready: fit once filtered
    property bool fit: false
    C.ScrollPage { id: page; objectName: "page"; anchors.fill: parent
        C.DataTable { objectName: "table"; width: page.availableWidth; height: fitRows ? implicitHeight : 280
            fitRows: r.fit
            reducedMotion: true; model: r.fixtureModel; columns: r.fixtureColumns; state: r.fixtureState }
        Rectangle { width: 10; height: 200; color: "#ccc" }
    }
}""")
        self.addCleanup(view.close)
        model = root._table_fixture[0]
        model.reset_rows(query='Entry e:59')
        turn(.2)
        root.setProperty('fit', True)
        table = root.findChild(QQuickItem, 'table')
        page = root.findChild(QQuickItem, 'page')
        rows = next(i for i in walk(table) if i.objectName() == 'dataViewport')
        bar = next(i for i in walk(table) if i.objectName() == 'dataHorizontalBar')
        count = model.rowCount()
        self.assertEqual(count, 11)

        def expected():
            return table.property('headerHeight') + count * table.property('rowHeight') + (bar.height() if bar.isVisible() else 0)
        # the height follows the rows a turn after they are laid
        until(lambda: abs(table.height() - expected()) <= 2)
        turn(.2)
        self.assertAlmostEqual(table.height(), expected(), delta=2)
        self.assertAlmostEqual(rows.height(), rows.property('contentHeight'), delta=1)
        self.assertFalse(rows.property('interactive'))
        self.assertGreater(page.property('contentHeight'), page.height())
        # the wheel over the table scrolls the page
        point = table.mapToScene(QPointF(table.width() / 2, table.height() / 2)).toPoint()
        before = page.property('contentY')
        for _ in range(3):
            event = QWheelEvent(QPointF(point), QPointF(view.mapToGlobal(point)), QPoint(), QPoint(0, -120),
                                Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
            APP.sendEvent(view, event)
            turn(.15)
        self.assertGreater(page.property('contentY'), before)
        self.assertEqual(rows.property('contentY'), 0)


if __name__ == '__main__':
    unittest.main()
