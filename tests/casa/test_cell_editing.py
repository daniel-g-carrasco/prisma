# SPDX-License-Identifier: GPL-3.0-or-later
"""Writing in a cell of the DataTable (21/11/2026, Quotario modifying a bill: «l'editor in cella è in sola lettura»), by
real gestures: a double click on an editable cell opens the field, the keys write, Enter commits, Esc cancels, Tab
commits and goes to the next editable cell, the host refuses a value with its reason; other columns stay read-only."""
import time
import unittest
from pathlib import Path

import _setup  # noqa: F401
from PySide6.QtCore import QObject, QPoint, Qt
from PySide6.QtTest import QTest

from ._surface_probe import APP
from .table_fixtures import KEYS, TableScene

SOURCE = (Path(__file__).with_name('table_scene.qml').read_text(encoding='utf8').replace(
    '    property string copied: ""',
    '''    property string copied: ""
    property var edits: []
    editable: (key, column) => column === "{first}" || column === "{second}"
    commitEdit: (key, column, text) => text === "refused" ? "Not a valid value" : ""
    onCellEdited: (key, column, text) => edits = edits.concat([column + "=" + text])'''.replace(
        '{first}', KEYS[1]).replace('{second}', KEYS[2])))


def wait(seconds=0.4):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class CellEditingTests(unittest.TestCase):
    def open_cell(self, s, column):
        cell = s.cell(3, column)
        point = cell.mapToScene(cell.boundingRect().center()).toPoint()
        QTest.mouseClick(s.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        QTest.mouseDClick(s.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        wait()
        return s.root.findChild(QObject, 'cellText')

    def type(self, s, text):
        QTest.keyClick(s.window, Qt.Key_A, Qt.ControlModifier)
        for letter in text:                      # keyClicks wants a widget: one key at a time on the window
            QTest.keyClick(s.window, letter)
        wait(0.2)

    def test_clicking_another_row_saves_once_without_moving_focus_back(self):
        s = TableScene(False, source=SOURCE)
        try:
            self.open_cell(s, 1)
            QTest.keyClick(s.window, Qt.Key_A, Qt.ControlModifier)
            QTest.keyClick(s.window, 'x')
            cell = s.cell(4, 1)
            point = cell.mapToScene(cell.boundingRect().center()).toPoint()
            QTest.mouseClick(s.window, Qt.LeftButton, pos=point)
            wait()
            self.assertEqual(s.root.property('edits').toVariant(), [f'{KEYS[1]}=x'])
            self.assertEqual(s.root.property('currentRow'), 4)
        finally:
            s.close()

    def test_scrolling_the_edited_cell_away_commits_once(self):
        s = TableScene(False, source=SOURCE)
        try:
            self.open_cell(s, 1)
            self.type(s, 'wheel')
            cell = s.cell(4, 1)
            point = cell.mapToScene(cell.boundingRect().center()).toPoint()
            QTest.wheelEvent(s.window, point, QPoint(0, -360))
            wait()
            self.assertEqual(s.root.property('edits').toVariant(), [f'{KEYS[1]}=wheel'])
        finally:
            s.close()

    def test_write_commit_cancel_refuse_and_tab(self):
        s = TableScene(False, source=SOURCE)
        try:
            editor = self.open_cell(s, 1)
            self.assertTrue(editor.property('visible') and editor.property('editing'), 'an editable cell opens to write')
            self.type(s, 'new words')
            QTest.keyClick(s.window, Qt.Key.Key_Return)
            wait()
            self.assertFalse(editor.property('visible'))
            self.assertEqual(s.root.property('edits').toVariant(), [f'{KEYS[1]}=new words'], 'Enter commits')
            editor = self.open_cell(s, 1)
            self.type(s, 'dropped')
            QTest.keyClick(s.window, Qt.Key.Key_Escape)
            wait()
            self.assertFalse(editor.property('visible'))
            self.assertEqual(len(s.root.property('edits').toVariant()), 1, 'Esc cancels')
            editor = self.open_cell(s, 1)
            self.type(s, 'refused')
            QTest.keyClick(s.window, Qt.Key.Key_Return)
            wait()
            self.assertTrue(editor.property('visible'), 'a value refused keeps the field open')
            self.assertEqual(editor.property('reason'), 'Not a valid value')
            self.type(s, 'good')
            QTest.keyClick(s.window, Qt.Key.Key_Tab)
            wait()
            self.assertEqual(s.root.property('edits').toVariant()[-1], f'{KEYS[1]}=good')
            self.assertTrue(editor.property('visible') and editor.property('editing'), 'Tab goes to the next editable cell')
            self.assertEqual(s.root.property('editColumn'), 2)
            QTest.keyClick(s.window, Qt.Key.Key_Escape)
            wait()
            editor = self.open_cell(s, 0)
            self.assertTrue(editor.property('visible'))
            self.assertFalse(editor.property('editing'), 'a column not declared stays read-only')
        finally:
            s.close()


if __name__ == '__main__':
    unittest.main()
