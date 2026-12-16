# SPDX-License-Identifier: GPL-3.0-or-later
"""Row actions and compact figures brought over from the checks and summary."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPoint, Qt

from . import _pointer as gesture
from ._surface_matrix import walk
from ._surface_probe import scene, until

SOURCE = """import QtQuick
import Casa.Controls as C
Item {
    width: 580; height: 360
    property int tapped: -1
    property int menuIndex: -1
    property bool cleared: false
    C.Table {
        width: parent.width; height: 230; rowName: "check"
        columns: [{key:"level", title:"Level", icon:"mark"}, {key:"name", title:"Name"}]
        model: [{level:"Warning", name:"Roof", mark:"symbol:warn", note:"Check slope"},
                {level:"OK", name:"Site", mark:"symbol:ok"}]
        detailOf: row => row.note || ""
        rowTools: C.Button { objectName:"inspect"; text: parent?.rowData?.name || "" }
        rowMenu: C.Menu { C.MenuItem { text:"Open" } }
        onRowTapped: index => parent.tapped = index
        onRowMenuRequested: index => parent.menuIndex = index
        onBackgroundTapped: parent.cleared = true
    }
    C.InfoGroup {
        objectName:"summary"; y: 242; width: parent.width; height: 100
        columns: [{figure:0, unit:"kW", caption:"Power", alarm:"Check input"},
                  {title:"Totals",rows:[{label:"Count",value:"2"}]}]
    }
}"""


class Details(unittest.TestCase):
    def setUp(self):
        self.view, self.root, self.engine, self.component = scene(SOURCE)
        self.addCleanup(self.view.close)

    def shown(self, name):
        return next((i for i in walk(self.root) if i.isVisible() and i.objectName() == name), None)

    def test_cells_commands_and_background(self):
        first, second = self.shown('check0'), self.shown('check1')
        self.assertGreater(first.height(), second.height())
        self.assertIsNotNone(self.shown('rowIcon'))
        self.assertEqual(self.shown('rowDetail').property('text'), 'Check slope')
        gesture.click(self.view, first.mapToScene(first.boundingRect().center()).toPoint())
        until(lambda: self.shown('inspect') is not None)
        self.assertEqual(self.root.property('tapped'), 0)
        self.assertFalse(self.root.property('cleared'))
        self.assertEqual(self.shown('inspect').property('text'), 'Roof')
        gesture.click(self.view, QPoint(100, 210))
        self.assertTrue(self.root.property('cleared'))
        gesture.click(self.view, second.mapToScene(second.boundingRect().center()).toPoint(),
                      Qt.MouseButton.RightButton)
        until(lambda: self.root.property('menuIndex') == 1)
        gesture.key(self.view, Qt.Key.Key_Escape)

    def test_alarm_replaces_caption_in_two_lines(self):
        summary = self.shown('summary')
        self.assertEqual(self.shown('info-figure-value').property('text'), '0')
        self.assertEqual(self.shown('info-figure-unit').property('text'), 'kW')
        self.assertIsNotNone(self.shown('info-figure-caption'))
        self.assertIsNotNone(self.shown('info-figure-alarm'))
        summary.setHeight(summary.property('figureLine') + summary.property('rowHeight'))
        self.assertIsNone(self.shown('info-figure-caption'))
        self.assertIsNotNone(self.shown('info-figure-alarm'))
