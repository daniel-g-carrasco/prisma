# SPDX-License-Identifier: GPL-3.0-or-later
"""The window comes to rest after rows are dragged (12/12/2026, Quotario on the Dell 4K: after a drop in the bill the
window drew 60 frames a second and its thread kept a core full until it was closed; an Undo, a click or minutes did not
stop it). The drop changed the bill and the bill reset the tables of the prices, on a page not shown, with no room: the
saved row of each could never be placed, and each try forced layouts that asked for another at once
(DataTable.settleRestore). Offscreen, with QTest's pointer: a table whose drop moves its rows and resets a second table
with no room, as a page not shown. A short while after the release no frame is drawn, neither table is laid out again
and the window's thread waits idle; once the second table has its room, its saved row is placed."""
import time
import unittest

import _setup
from PySide6.QtCore import QEventLoop, QPoint, QPointF, QTimer

from . import _pointer as gesture
from ._surface_probe import until
from .table_fixtures import SyntheticModel, TableScene, columns
from .test_core import messages

SCENE = """
import QtQuick
import Casa.Controls as C
Item {
    width: 1280; height: 800
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    property var otherModel: null
    property var otherColumns: null
    property var otherState: null
    readonly property bool rasterReady: shown.rasterReady
    function renderedCell(row, column) { return shown.view.itemAtCell(Qt.point(column, row)) }
    C.DataTable { id: shown; objectName: "shownTable"; width: 1000; height: 640; rowsMovable: true
        model: fixtureModel; columns: fixtureColumns; state: fixtureState
        // the host moves the rows, and the change reaches a table of another page (Quotario: the prices of the bill)
        onRowsMoveRequested: (keys, before, group) => { fixtureModel.move(keys, before); otherModel.sortRows("code", "ascending") } }
    // a table of a page not shown: no room
    C.DataTable { objectName: "roomlessTable"; y: 640; width: 1000; height: 0; visible: false
        model: parent.otherModel; columns: parent.otherColumns; state: parent.otherState }
}
"""


def named(root, name):
    return next(item for item in root.childItems() if item.objectName() == name)


class TableRestTests(unittest.TestCase):
    def rest(self, s, tables, seconds):
        """Frames drawn, layouts of the tables and the share of the window thread's time over `seconds` of waiting
        for events as an idle window waits (QEventLoop sleeps while nothing comes)."""
        frames = []

        def swapped():
            frames.append(True)
        s.window.frameSwapped.connect(swapped)
        layouts = [table.property('polishCount') for table in tables]
        loop = QEventLoop()
        QTimer.singleShot(round(seconds * 1000), loop.quit)
        cpu, start = time.thread_time(), time.perf_counter()
        loop.exec()
        busy = (time.thread_time() - cpu) / (time.perf_counter() - start)
        s.window.frameSwapped.disconnect(swapped)
        return len(frames), [table.property('polishCount') - before for table, before in zip(tables, layouts)], busy

    def point(self, s, row):
        cell = s.cell(row, 1)
        p = cell.mapToScene(QPointF(cell.width() / 2, cell.height() * 0.3))
        return QPoint(round(p.x()), round(p.y()))

    def test_a_drop_that_resets_a_table_without_room_leaves_the_window_at_rest(self):
        other = SyntheticModel()
        other_columns = _setup.shared('gui.casa.columns').ColumnsController()
        other_columns.configure(columns())
        other_state = _setup.shared('gui.casa.table_state').TableState()
        with messages() as warnings:
            s = TableScene(False, SCENE)
            try:
                for name, value in (('otherModel', other), ('otherColumns', other_columns), ('otherState', other_state)):
                    s.root.setProperty(name, value)
                shown, roomless = named(s.root, 'shownTable'), named(s.root, 'roomlessTable')
                s.wait()
                self.rest(s, [shown, roomless], 0.3)       # the last frames of the opening
                self.assertEqual(self.rest(s, [shown, roomless], 0.3)[0:2], (0, [0, 0]), 'at rest before the drag')
                start, end = self.point(s, 2), self.point(s, 9)
                gesture.press(s.window, start)
                for i in range(1, 9):
                    gesture.move(s.window, QPoint(start.x(), start.y() + (end.y() - start.y()) * i // 8))
                    s.wait()
                gesture.release(s.window, end)
                self.assertGreater(s.model.rowForKey('e:2'), 2, 'the row dropped further down')
                self.assertEqual(roomless.property('restoreRow'), 0, 'the other table saved its row')
                self.rest(s, [shown, roomless], 0.5)       # the drop's own motion ends
                frames, layouts, busy = self.rest(s, [shown, roomless], 0.6)
                self.assertEqual(frames, 0, 'no frame drawn at rest')
                self.assertEqual(layouts, [0, 0], 'no table laid out again at rest')
                self.assertLess(busy, 0.25, f'the window thread waits idle ({busy:.0%} of the time busy)')
                # its room given, the other table places its saved row
                roomless.setProperty('visible', True)
                roomless.setProperty('height', 160)
                until(lambda: roomless.property('restoreRow') == -1)
                self.assertEqual(roomless.property('view').property('topRow'), other.rowForKey('e:0'))
            finally:
                s.close()
        self.assertEqual(warnings, [])


if __name__ == '__main__':
    unittest.main()
