# SPDX-License-Identifier: GPL-3.0-or-later
"""Keyboard selection uses the visible row and restores focus to the combo."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from shiboken6 import delete

from ._surface_probe import scene, until

SOURCE = '''import QtQuick
import Casa.Controls as C
Item {
    width: 440; height: 320
    property Item region: combo
    property bool moreEditions: false
    C.Dialog {
        title: "Catalogue"
        acceptOnReturn: false
        Component.onCompleted: open()
        C.ComboBox {
            id: combo; width: 250
            searchable: true
            options: moreEditions ? editions.concat([{value: "piemonte-2025", label: "Piemonte 2025"}]) : editions
            readonly property var editions: [{value: "abruzzo", label: "Abruzzo"},
                                             {value: "calabria", label: "Calabria"},
                                             {value: "piemonte-2026", label: "Piemonte 2026"}]
            value: "abruzzo"
            emptyText: "Choose a region"
            property int choicesMade: 0
            onChosen: selected => { value = selected; choicesMade++ }
        }
    }
}'''


class ComboBoxTests(unittest.TestCase):
    def setUp(self):
        view, root, engine, self._component = scene(SOURCE)
        self.addCleanup(delete, engine)
        self.addCleanup(delete, view)
        self.view, self.root = view, root
        self.combo = root.property('region')

    def search_for(self, text):
        point = self.combo.mapToScene(QPointF(30, 14)).toPoint()
        QTest.mouseClick(self.view, Qt.MouseButton.LeftButton, pos=point)
        until(lambda: self.combo.property('listShown'))
        search = self.view.activeFocusItem()
        self.assertIsNotNone(search)
        self.assertEqual(search.property('text'), '')
        for letter in text:
            QTest.keyClick(self.view, letter)
        self.assertEqual(search.property('text'), text)

    def assert_highlighted_row(self, label):
        row = self.view.activeFocusItem()
        self.assertIsNotNone(row)
        self.assertTrue(row.property('highlighted'))
        self.assertEqual(row.property('text'), label)

    def assert_committed(self, value, label):
        QTest.keyClick(self.view, Qt.Key.Key_Return)
        until(lambda: not self.combo.property('listShown'))
        self.assertEqual(self.combo.property('choicesMade'), 1)
        self.assertEqual(self.combo.property('value'), value)
        self.assertEqual(self.combo.property('displayText'), label)
        self.assertIs(self.view.activeFocusItem(), self.combo)

    def test_first_open_filters_and_commits_the_highlighted_row(self):
        self.search_for('Piemonte')
        QTest.keyClick(self.view, Qt.Key.Key_Down)
        self.assert_highlighted_row('Piemonte 2026')
        self.assert_committed('piemonte-2026', 'Piemonte 2026')

    def test_refresh_keeps_an_empty_selection_until_the_first_choice(self):
        self.combo.setProperty('value', '')
        self.assertEqual(self.combo.property('displayText'), 'Choose a region')

        self.root.setProperty('moreEditions', True)
        self.search_for('Piemonte')
        self.assertEqual(self.combo.property('value'), '')
        self.assertEqual(self.combo.property('currentIndex'), -1)
        self.assertEqual(self.combo.property('displayText'), 'Choose a region')

        QTest.keyClick(self.view, Qt.Key.Key_Down)
        self.assert_highlighted_row('Piemonte 2026')
        self.assert_committed('piemonte-2026', 'Piemonte 2026')

    def test_empty_filter_then_reopen_and_choose_the_second_edition(self):
        self.root.setProperty('moreEditions', True)
        self.search_for('Zzz')
        QTest.keyClick(self.view, Qt.Key.Key_Down)
        QTest.keyClick(self.view, Qt.Key.Key_Return)
        self.assertEqual(self.combo.property('choicesMade'), 0)
        self.assertEqual(self.combo.property('value'), 'abruzzo')

        QTest.keyClick(self.view, Qt.Key.Key_Escape)
        until(lambda: not self.combo.property('listShown'))
        self.assertIs(self.view.activeFocusItem(), self.combo)
        self.search_for('Piem')
        QTest.keyClick(self.view, Qt.Key.Key_Down)
        self.assert_highlighted_row('Piemonte 2026')
        QTest.keyClick(self.view, Qt.Key.Key_Down)
        self.assert_highlighted_row('Piemonte 2025')
        self.assert_committed('piemonte-2025', 'Piemonte 2025')
