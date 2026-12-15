# SPDX-License-Identifier: GPL-3.0-or-later
"""A field's «?» (TextField.helpKey) opens the help in Meridiana's bubble beside the field, with the text the host gives
in services['help'] (Daniel 21/11/2026: the help of Quotario's search)."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QUrl
from PySide6.QtTest import QSignalSpy

from . import _pointer as gesture
from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture
from .test_menu_clicks import KEEP, popup_items

TEXT = 'Write words of the code or of the description. Example: cable 3x2.5'


def wait(seconds=1.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


class FieldHelpTests(WorkbenchFixture, unittest.TestCase):
    def tearDown(self):
        super().tearDown()
        KEEP.clear()

    def test_the_mark_opens_the_text_in_a_narrow_field_with_an_elided_placeholder(self):
        Page = self.module('pages').Page
        _ctl, window, _ = self.make(pages=[Page('one', 'One', QUrl.fromLocalFile(str(FIXTURES / 'help_page.qml')))],
                                    extra_services={'help': {'search': {'text': TEXT, 'tip': 'How to search'}}})
        window.resize(1000, 700)
        wait(1.5)
        items = {i.objectName(): i for i in walk(window.contentItem()) if i.isVisible()}
        field, mark = items['searchField'], items['fieldHelp']
        self.assertGreaterEqual(field.property('rightPadding'), mark.width(), 'the words stop before the «?»')
        field.setProperty('placeholderText', 'Find tariff or description')
        wait(0.2)
        placeholder = next(item for item in field.childItems() if item.property('text') == field.property('placeholderText'))
        self.assertFalse(placeholder.property('truncated'))
        field.setWidth(88)
        wait(0.2)
        self.assertLessEqual(placeholder.x() + placeholder.width(), mark.x())
        self.assertTrue(placeholder.property('truncated'))
        self.assertTrue(mark.isVisible() and mark.isEnabled())
        corner = mark.mapToScene(mark.boundingRect().center()).toPoint()
        gesture.click(window, corner)
        wait()
        # the bubble from the Help singleton (a search of the mark's children took the window with it at the end)
        bubble = self.windows[-1][0].singletonInstance('Casa.Controls', 'Help').property('bubble')
        KEEP.append(bubble)
        self.assertTrue(bubble.property('visible'))
        inside = list(popup_items(bubble))
        KEEP.extend(inside)
        shown = next(i for i in inside if i.objectName() == 'helpBubbleText')
        self.assertEqual(shown.property('text'), TEXT)
        self.assertGreaterEqual(bubble.property('x') + 0, 0)


    def test_selecting_a_grouped_example_replaces_the_search_query(self):
        Page = self.module('pages').Page
        groups = [
            {'examples': [{'example': 'cable', 'meaning': 'Contains cable'}]},
            {'title': 'Size', 'examples': [{'example': 'duct 20', 'meaning': 'Contains both words'}]},
        ]
        _ctl, window, theme = self.make(
            pages=[Page('one', 'One', QUrl.fromLocalFile(str(FIXTURES / 'help_page.qml')))],
            extra_services={'help': {'search': {'groups': groups, 'exampleNote': 'English field names: code, unit'}}},
            window_size=(1000, 700),
        )
        wait(0.3)
        field = self.find(window, 'searchField')
        mark = self.find(window, 'fieldHelp')
        field.setProperty('text', 'previous query')
        gesture.click(window, mark.mapToScene(mark.boundingRect().center()).toPoint())
        wait(0.3)
        help_control = self.windows[-1][0].singletonInstance('Casa.Controls', 'Help')
        bubble = help_control.property('bubble')
        self.assertIsNotNone(bubble, 'an entry with groups alone opens the bubble')
        KEEP.append(bubble)
        inside = list(popup_items(bubble))
        KEEP.extend(inside)
        note = next(item for item in inside if item.objectName() == 'helpExampleNote')
        self.assertEqual(note.property('text'), 'English field names: code, unit')
        example = next(item for item in inside if item.objectName() == 'helpExample' and item.property('text') == 'duct 20')
        self.assertEqual(theme.property('monoFontFamily'), 'IBM Plex Mono')

        edited = QSignalSpy(field.textEdited)
        gesture.click(window, example.mapToScene(example.boundingRect().center()).toPoint())
        wait(0.3)
        self.assertEqual(field.property('text'), 'duct 20')
        self.assertEqual(edited.count(), 1)
        self.assertTrue(field.property('activeFocus'))
        self.assertIsNone(help_control.property('bubble'))


if __name__ == '__main__':
    unittest.main()
