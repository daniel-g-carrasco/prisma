# SPDX-License-Identifier: GPL-3.0-or-later
"""Writing in a cell of the DataTable (21/11/2026, Quotario modifying a bill: «l'editor in cella è in sola lettura»), by
real gestures: a double click on an editable cell opens the field, the keys write, Enter commits, Esc cancels, Tab
commits and goes to the next editable cell, the host refuses a value with its reason; other columns stay read-only."""
import time
import unittest
from pathlib import Path

import _setup
from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QTextDocument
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

    def test_tooltip_reserves_the_heading_and_stops_at_words_even_in_a_small_window(self):
        scene = TableScene()
        self.addCleanup(scene.close)
        heading = 'Top <A> \u203a Chapter \u203a Section\nWBS 42'
        tools = _setup.shared('gui.casa.table_text').TableText()
        for size in ((240, 156), (1280, 800)):
            for text in ('sample words ' * 3200, 'W' * 40000, '👩‍💻' * 14000, 'line\n' * 8000):
                with self.subTest(size=size, prefix=text[:8]):
                    layout = scene.tokens.tooltipLayout(tools.tooltip(text), *size, heading)
                    doc = QTextDocument()
                    doc.setDocumentMargin(0)
                    doc.setDefaultFont(scene.root.property('font'))
                    doc.setHtml(layout['html'])
                    self.assertLessEqual(layout['width'], min(size[0], 340))
                    self.assertLessEqual(layout['height'], size[1])
                    plain = doc.toPlainText()
                    self.assertTrue(plain.startswith(heading + '\n'), plain[:60])
                    self.assertTrue(plain.endswith('…'), plain[-20:])
                    self.assertNotIn('\ufffd', plain)
                    if text.startswith('sample'):
                        self.assertTrue(plain.endswith(('sample…', 'words…')), plain[-20:])
                    if text.startswith('👩'):
                        self.assertTrue(plain.endswith('👩‍💻…'), plain[-20:])

    def test_extended_preview_reuse_and_scrollable_edit_without_losing_the_tail(self):
        s = TableScene(False, source=SOURCE)
        self.addCleanup(s.close)
        s.root.setProperty('wholeText', True)
        field = s.root.findChild(QObject, 'cellTextField')
        editor = s.root.findChild(QObject, 'cellText')
        view = s.root.property('view')
        for text in ('long words ' * 3700, 'W' * 40000, 'line\n' * 8000, '👩‍💻' * 14000):
            with self.subTest(prefix=text[:8]):
                s.model.text = lambda key, value=text: value if key == 'e:0' else 'short'
                s.model.reset_rows()
                s.wait()
                cell = s.cell(0, 1)
                height = cell.height()
                label = cell.property('textItem')
                self.assertTrue(label.property('text').endswith('…'))
                self.assertLessEqual(label.property('lineCount'), 14)
                # Fallback glyphs (especially emoji) can be taller than the primary font.
                self.assertAlmostEqual(height, label.property('contentHeight') + 2 * label.y(), delta=1)
                for row in (450, 0):
                    s.call('jump', row)
                    s.wait()
                self.assertEqual(s.cell(0, 1).height(), height)
                # Reproduce the white field: the row starts far above the visible area.
                offset = int(height * 0.74)
                view.setProperty('contentY', offset)
                s.wait()
                point = s.cell(0, 1).mapToScene(QPointF(26, offset + 28)).toPoint()
                QTest.mouseClick(s.window, Qt.LeftButton, pos=point)
                QTest.mouseDClick(s.window, Qt.LeftButton, pos=point)
                s.wait()
                self.assertEqual(s.state.selectedKeys, ['e:0'])
                self.assertEqual(field.property('text'), text)
                self.assertFalse(field.property('selectedText'))
                self.assertLessEqual(editor.height(), view.height() / 2)
                self.assertGreaterEqual(editor.y(), view.y())
                self.assertLessEqual(editor.y() + editor.height(), view.y() + view.height())
                self.assertLessEqual(editor.width(), s.cell(0, 1).width())
                cursor = field.mapToScene(field.property('cursorRectangle').center())
                self.assertAlmostEqual(cursor.y(), point.y(), delta=10)
                self.assertAlmostEqual(cursor.x(), point.x(), delta=14)
                QTest.keyClick(s.window, Qt.Key_End, Qt.ControlModifier)
                s.wait()
                self.assertGreater(editor.property('contentY'), offset)
                self.assertEqual(field.property('cursorPosition'), field.property('length'))
                QTest.keyClick(s.window, 'z')
                QTest.keyClick(s.window, Qt.Key_Escape)
                self.assertFalse(editor.isVisible())
                self.assertEqual(s.root.property('edits').toVariant(), [])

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

    def test_scrolling_keeps_the_draft_until_one_explicit_commit(self):
        s = TableScene(False, source=SOURCE)
        try:
            editor = self.open_cell(s, 1)
            self.type(s, 'wheel')
            cell = s.cell(4, 1)
            point = cell.mapToScene(cell.boundingRect().center()).toPoint()
            QTest.wheelEvent(s.window, point, QPoint(0, -360))
            wait()
            self.assertGreater(s.root.property('view').property('contentY'), 0)
            self.assertEqual(s.root.property('edits').toVariant(), [])
            self.assertTrue(editor.property('visible') and editor.property('editing'))
            self.assertEqual(editor.property('text'), 'wheel')
            self.assertEqual(s.root.property('editKey'), 'e:3')
            QTest.keyClick(s.window, Qt.Key.Key_Return)
            wait()
            self.assertFalse(editor.property('visible'))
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
