# SPDX-License-Identifier: GPL-3.0-or-later
"""The DataTable's hook for a host that cuts and pastes (clipboardActions): without it the table only copies, as
before; with it Ctrl+X, Ctrl+V and two entries of the row menu ask the host, which owns the change, with the current
row, the column, the row mode, and the rows chosen."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QObject, QPoint, QPointF, Qt

from . import _pointer as gesture
from ._surface_probe import until
from .table_fixtures import KEYS, TableScene
from .test_table_selection import named, shown

CTRL = Qt.KeyboardModifier.ControlModifier

SCENE = """
import QtQuick
import Casa.Controls as C
Item {
    width: 1280; height: 800
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: table.rasterReady
    property var calls: []
    function renderedCell(row, column) { return table.view.itemAtCell(Qt.point(column, row)) }
    function say(what, key, column, mode, keys) { calls = calls.concat([[what, key, column, mode, (keys || []).length]]) }
    function withHost() {
        table.clipboardActions = {
            cutRowsText: "Cut the rows", pasteText: "Paste here",
            marked: () => false, clear: () => false,
            canCut: (key, column, mode, keys) => true,
            cut: (key, column, mode, keys) => say("cut", key, column, mode, keys),
            canPaste: (key, column, mode) => false,
            paste: (key, column, mode, keys) => say("paste", key, column, mode, keys)
        }
    }
    C.DataTable { id: table; objectName: "clipTable"; width: 1000; height: 640; reducedMotion: true
        model: fixtureModel; columns: fixtureColumns; state: fixtureState
        editable: () => true
        onCopyRequested: (keys, columns, mode) => say("copy", keys[0], columns.length, mode, keys) }
}
"""


class TableClipboardTests(unittest.TestCase):
    def setUp(self):
        self.s = TableScene(False, SCENE)
        self.addCleanup(self.s.close)
        self.t = named(self.s.root, 'clipTable')
        self.s.wait()

    def point(self, row, column=1):
        cell = self.s.cell(row, column)
        p = cell.mapToScene(QPointF(cell.width() / 2, cell.height() / 2))
        return QPoint(round(p.x()), round(p.y()))

    def calls(self):
        got = self.s.root.property('calls')
        return [list(row) for row in (got.toVariant() if hasattr(got, 'toVariant') else got)]

    def open_menu(self, row):
        gesture.click(self.s.window, self.point(row), Qt.MouseButton.RightButton)
        menu = self.t.findChild(QObject, 'dataContextMenu')
        until(lambda: menu.property('shown') == 1)
        self.s.wait()

    def test_without_a_host_the_table_only_copies(self):
        gesture.click(self.s.window, self.point(2))
        gesture.key(self.s.window, Qt.Key.Key_X, CTRL)
        gesture.key(self.s.window, Qt.Key.Key_V, CTRL)
        self.s.wait()
        self.assertEqual(self.calls(), [])
        self.open_menu(2)
        self.assertIsNotNone(shown(self.s.window, 'contextCopyWithHeaders'))
        self.assertIsNone(shown(self.s.window, 'contextCut'))
        self.assertIsNone(shown(self.s.window, 'contextPaste'))

    def test_copy_cell_is_explicit(self):
        self.s.call('withHost')
        self.open_menu(2)
        item = shown(self.s.window, 'contextCopyCell')
        gesture.click(self.s.window, item.mapToScene(item.boundingRect().center()).toPoint())
        self.s.wait()
        self.assertEqual(self.calls(), [['copy', 'e:2', 1, 'cell', 1]])

    def test_clipboard_shortcuts_always_take_rows(self):
        self.assertTrue(self.s.call('withHost'))
        gesture.click(self.s.window, self.point(2))                      # one row, a column that is not the rows' own
        self.s.wait()
        gesture.key(self.s.window, Qt.Key.Key_X, CTRL)
        gesture.key(self.s.window, Qt.Key.Key_V, CTRL)
        self.s.wait()
        self.assertEqual(self.calls(), [['cut', 'e:2', KEYS[1], 'rows', 1], ['paste', 'e:2', KEYS[1], 'rows', 1]])
        for row, count in ((2, 1), (3, 2)):
            if count == 2:
                gesture.click(self.s.window, self.point(row), modifiers=CTRL)
            gesture.key(self.s.window, Qt.Key.Key_C, CTRL)
            self.s.wait()
            self.assertEqual(self.calls()[-1], ['copy', 'e:2', len(self.t.property('columnMeta').toVariant()), 'rows', count])
        gesture.click(self.s.window, self.point(2))
        gesture.click(self.s.window, self.point(4), modifiers=CTRL)      # two rows: whole rows, whatever the column
        self.s.wait()
        gesture.key(self.s.window, Qt.Key.Key_X, CTRL)
        self.s.wait()
        self.assertEqual(self.calls()[-1], ['cut', 'e:4', KEYS[1], 'rows', 2])
        self.open_menu(4)
        cut, paste = shown(self.s.window, 'contextCut'), shown(self.s.window, 'contextPaste')
        self.assertEqual((cut.property('text'), cut.property('enabled')), ('Cut the rows', True))
        self.assertEqual((paste.property('text'), paste.property('enabled')), ('Paste here', False),
                         'off while the host has nothing to paste')


if __name__ == '__main__':
    unittest.main()
