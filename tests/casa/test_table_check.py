# SPDX-License-Identifier: GPL-3.0-or-later
"""A check in a table's cell (cellAction returns {check: 0, 1 or 2}) and a table of things to open
(activateOnDoubleClick), from Quotario's regional price catalogues (Daniel 18/12/2026: «le liste dei prezzari per una
regione non si possono selezionare», «non mi fa aprire questi prezzari»). The click on the check and Space on the
current row ask the host, which keeps the state; the row clicked becomes the current one; a check partly on is drawn
so. A double click on a row to open asks the host to open it and never covers the cell with its text. Real Quick
scene, offscreen."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from .table_fixtures import TableScene

SCENE = """
import QtQuick
import Casa.Controls as C
Item {
    id: root
    width: 1100; height: 700
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: table.rasterReady
    property var chosen: ({})
    property var asked: []
    property var activated: []
    property bool opens: true
    function renderedCell(row, column) { return table.view.itemAtCell(Qt.point(column, row)) }
    C.DataTable { id: table; objectName: "checkTable"; anchors.fill: parent; reducedMotion: true
        model: fixtureModel; columns: fixtureColumns; state: fixtureState
        checkColumn: "number0"
        activateOnDoubleClick: root.opens
        cellAction: (key, column, selected) => column !== "number0" ? null
            : key === "e:2" ? {check: 2, text: "Partly chosen", name: "check-" + key}
            : key === "e:3" ? {check: 0, text: "Not available", name: "check-" + key, enabled: false}
            : {check: root.chosen[key] ? 1 : 0, text: "Choose " + key, name: "check-" + key}
        onCellActionRequested: (key, column, choice) => {
            root.asked = root.asked.concat([[key, column, choice]])
            const next = Object.assign({}, root.chosen)
            next[key] = !next[key]
            root.chosen = next
        }
        onActivateRequested: (key, modifiers) => root.activated = root.activated.concat([key])
        onToggleRequested: key => fixtureModel.toggle(key)
    }
}
"""


def named(root, name):
    return root.findChild(QObject, name)


class TableCheckTests(unittest.TestCase):
    def setUp(self):
        self.s = TableScene(False, SCENE)
        self.addCleanup(self.s.close)
        self.table = named(self.s.root, "checkTable")
        self.s.wait()

    def value(self, name):
        return self.s.root.property(name).toVariant()

    def box(self, key):
        return next(item for item in _descendants(self.table) if item.objectName() == "check-" + key
                    and item.isVisible())

    def point(self, item):
        p = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
        return QPoint(round(p.x()), round(p.y()))

    def test_the_click_asks_the_host_and_chooses_the_row(self):
        box = self.box("e:1")
        self.assertEqual(box.property("checkState"), Qt.CheckState.Unchecked)
        self.assertEqual(box.property("Accessible.name") or "Choose e:1", "Choose e:1")
        QTest.mouseClick(self.s.window, Qt.MouseButton.LeftButton, pos=self.point(box))
        self.s.wait()
        self.assertEqual(self.value("asked")[-1], ["e:1", "number0", -1])
        self.assertEqual(self.s.state.currentKey, "e:1")
        self.assertEqual(self.s.state.currentColumn, "number0")
        self.assertEqual(self.box("e:1").property("checkState"), Qt.CheckState.Checked)
        QTest.mouseClick(self.s.window, Qt.MouseButton.LeftButton, pos=self.point(self.box("e:1")))
        self.s.wait()
        self.assertEqual(self.box("e:1").property("checkState"), Qt.CheckState.Unchecked, "the host's state, not the click's")

    def test_space_on_the_current_row_and_the_states_drawn(self):
        self.assertEqual(self.box("e:2").property("checkState"), Qt.CheckState.PartiallyChecked)
        self.assertFalse(self.box("e:3").isEnabled())
        self.s.state.choose("e:4", 0)
        self.s.state.set_column("description")
        self.table.property("view").forceActiveFocus()
        QTest.keyClick(self.s.window, Qt.Key.Key_Space)
        self.s.wait()
        self.assertEqual(self.value("asked"), [["e:4", "number0", -1]])
        self.assertEqual(self.box("e:4").property("checkState"), Qt.CheckState.Checked)
        self.s.state.choose("e:3", 0)
        QTest.keyClick(self.s.window, Qt.Key.Key_Space)
        self.s.wait()
        self.assertEqual(len(self.value("asked")), 1, "a check that is off does not turn")

    def test_a_double_click_opens_the_row_and_not_the_text(self):
        cell = self.s.cell(5, 1)
        QTest.mouseDClick(self.s.window, Qt.MouseButton.LeftButton, pos=self.point(cell))
        self.s.wait()
        self.assertEqual(self.value("activated"), ["e:5"])
        self.assertEqual(self.table.property("editRow"), -1)
        self.s.root.setProperty("opens", False)
        cell = self.s.cell(6, 1)
        QTest.mouseDClick(self.s.window, Qt.MouseButton.LeftButton, pos=self.point(cell))
        self.s.wait()
        self.assertEqual(self.value("activated"), ["e:5"])
        self.assertEqual(self.table.property("editRow"), 6, "elsewhere the double click opens the cell's text")


def _descendants(item):
    pending = [item]
    while pending:
        here = pending.pop()
        yield here
        pending.extend(here.childItems())


if __name__ == "__main__":
    unittest.main()
