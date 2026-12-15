# SPDX-License-Identifier: GPL-3.0-or-later
"""File and Settings keep long labels inside their hovered rows as the window changes width."""
import unittest
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtQml import QQmlExpression, qmlContext
from PySide6.QtTest import QTest

from ._surface_matrix import walk
from ._surface_probe import until
from .shell_fixtures.services import Documents
from .shell_fixtures.workbench import WorkbenchFixture


class ClickableRows(WorkbenchFixture, unittest.TestCase):
    def assert_centered(self, window, row, labels):
        point = row.mapToScene(row.boundingRect().center()).toPoint()
        QTest.mouseMove(window, point)
        until(lambda: row.property('hovered'))
        for label in labels:
            bounds = row.mapRectFromItem(label, label.boundingRect())
            self.assertTrue(row.boundingRect().adjusted(-0.5, -0.5, 0.5, 0.5).contains(bounds))
            self.assertAlmostEqual(bounds.center().y(), row.boundingRect().center().y(), delta=1)
            elide = QQmlExpression(qmlContext(label), label, 'Number(elide)').evaluate()[0]
            self.assertEqual(Qt.TextElideMode.ElideMiddle.value, elide)
        return point

    def test_file_rows_and_settings_choices_in_the_real_window(self):
        controller, window, _ = self.make(service=Documents(), window_size=(1450, 800))
        self.check_window(controller, window)

    def check_window(self, controller, window):
        name = 'begin-' + 'long-synthetic-name-' * 5 + 'end.quo'
        path = str(Path('folder') / ('begin-' + 'directory-' * 10 + 'end') / name)
        controller.files.set_recent([{'title': name, 'path': path}])
        controller.show_view('file')
        controller.scaffold.filePage.selectSection('open')
        until(lambda: self.find(window, 'fileRecent_0') is not None)
        row = self.find(window, 'fileRecent_0')
        name_item, detail = (next(x for x in walk(row) if x.objectName() == n)
                             for n in ('listRowTitle', 'listRowDetail'))
        self.assertEqual((row.property('tip'), detail.property('copyText'), name_item.property('copyText')),
                         (path, path, name))
        sizes = []
        for width in (1450, 810, 1450):
            window.resize(width, 800)
            QTest.qWait(120)
            self.assert_centered(window, row, (name_item, detail))
            self.assertLessEqual(name_item.x() + name_item.width(), detail.x())
            sizes.append((name_item.width(), detail.width()))
            if width == 810:
                self.assertTrue(name_item.property('truncated') and detail.property('truncated'))
        self.assertGreater(min(a - b for a, b in zip(sizes[0], sizes[1])), 0)
        self.assertEqual(sizes[0], sizes[2])

        controller.show_settings('appearance')
        until(lambda: self.find(window, 'setting_theme') is not None)
        QTest.qWait(200)
        nav = self.find(window, 'fileNav_appearance')
        self.assert_centered(window, nav, [next(x for x in walk(nav) if x.objectName() == 'listRowTitle')])
        box = self.find(window, 'setting_theme')
        choice = 'begin-' + 'long-synthetic-choice-' * 16 + 'end'
        box.setProperty('options', [{'value': box.property('value'), 'label': choice}])
        until(lambda: box.property('displayText') == choice)
        self.assertIn(choice, box.property('shownTip'))
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=box.mapToScene(box.boundingRect().center()).toPoint())
        def entry():
            return next((x for x in walk(window.contentItem()) if x.objectName() == 'menuText'
                         and x.isVisible() and x.property('text') == choice), None)
        until(lambda: entry() is not None)
        label = entry()
        option = label.parentItem().parentItem()
        self.assert_centered(window, option, [label])
        self.assertTrue(label.property('truncated'))
        self.assertEqual(option.property('tip'), choice)
