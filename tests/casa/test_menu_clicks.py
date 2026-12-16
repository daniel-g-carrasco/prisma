# SPDX-License-Identifier: GPL-3.0-or-later
"""Real pointer events on the kit's menus and lists (Daniel 21/11/2026: «non funziona nessuna voce dei menu a comparsa»):
a click on an entry of the Alt menu bar, of a split button and of a context menu runs its command and closes the menu;
the wheel scrolls a list inside a Dialog and inside a Popup."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QMetaObject, QObject, QPoint, QPointF, Qt, QUrl

from . import _pointer as gesture
from ._surface_probe import APP, class_name, until
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture


def items(window):
    # never the window's root item: its wrapper from parentItem() is taken as Python's and deleted with it
    pending = [window.contentItem()]
    while pending:
        item = pending.pop()
        yield item
        pending.extend(item.childItems())


# The wrappers of the items found are kept until the test ends: a temporary wrapper of a QML item, collected by
# Python, took its C++ item with it (a menu found through its button «already deleted» at the next line)
KEEP = []


def named(window, name):
    """The item shown with that name (the bar has hidden copies of its buttons, for measuring)."""
    found = [item for item in items(window) if item.objectName() == name]
    KEEP.extend(found)
    return next((item for item in found if item.isVisible()), found[0] if found else None)


def owned(owner, name):
    """A popup: a QObject child of the item that declares it, outside the tree of items until it opens."""
    KEEP.append(owner)
    found = owner.findChild(QObject, name)
    KEEP.append(found)
    return found


def shown(menu):
    try:
        return bool(menu() and menu().property('visible') and menu().property('shown') >= 1)
    except RuntimeError:
        return False


def hidden(menu):
    try:
        return not menu().property('visible')
    except RuntimeError:
        return False


def centre(item):
    return item.mapToScene(item.boundingRect().center()).toPoint()


def settle(frames=20):
    for _ in range(frames):
        APP.processEvents()


def wait(seconds):
    """The arrangement after a resize and the bar rebuilt by it come after their timers."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class MenuClickTests(WorkbenchFixture, unittest.TestCase):
    def tearDown(self):
        super().tearDown()
        KEEP.clear()

    def open(self, **extra):
        Page = self.module('pages').Page
        Command = self.module('commands').Command
        pages = [Page('first', 'First', QUrl.fromLocalFile(str(FIXTURES / 'menus_page.qml'))),
                 Page('second', 'Second', QUrl.fromLocalFile(str(FIXTURES / 'page.qml')))]
        commands = [Command('count', 'Count', 'Ctrl+K', callback=lambda: self.calls.append('count'), icon='list-plus',
                            more=['other']),
                    Command('other', 'Other', callback=lambda: self.calls.append('other'), icon='search')]
        services = {'menus': [{'title': 'File', 'commands': ['count', 'other'], 'mnemonic': 'F'}],
                    'toolbar_groups': {key: [{'title': 'Tools', 'commands': ['count']}] for key in ('first', 'second')},
                    **extra}
        ctl, window, _theme = self.make(pages=pages, commands=commands, extra_services=services)
        window.resize(1200, 800)
        until(lambda: named(window, 'menusPage') is not None, timeout=10)
        wait(2)
        return ctl, window

    def click(self, window, item, button=Qt.MouseButton.LeftButton):
        point = centre(item)
        gesture.move(window, point)
        settle(3)
        gesture.click(window, point, button)
        settle()

    def entry(self, menu, text):
        return next(i for i in popup_items(menu) if i.property('text') == text and i.property('caption') is not None)

    def test_menu_and_popup_fade_at_their_final_position(self):
        _ctl, window = self.open()
        page = named(window, 'menusPage')
        for name in ('fixtureContext', 'fixtureListPopup'):
            popup = owned(page, name)
            for _ in range(2):
                self.check_fade(popup)

    def check_fade(self, popup):
        popup.open()
        self.assertEqual(popup.property('shown'), 0)
        content, frame = popup.property('contentItem'), popup.property('background')
        def geometry():
            return [(item.mapToScene(QPointF()), item.size()) for item in (content, frame)]
        initial = geometry()
        frames = []
        def record():
            frames.append((popup.property('shown'), geometry()))
        popup.shownChanged.connect(record)
        try:
            until(lambda: shown(lambda: popup))
        finally:
            popup.shownChanged.disconnect(record)
        self.assertTrue(all(bounds == initial for _, bounds in frames))
        values = [value for value, _ in frames]
        self.assertEqual(values, sorted(values))
        self.assertEqual(geometry(), initial)
        self.assertEqual(popup.property('opacity'), 1)
        popup.close()
        self.assertFalse(popup.property('visible'))

    def test_alt_menu_entry_click_runs_and_closes(self):
        _ctl, window = self.open()
        window.setProperty('menuOpen', True)
        until(lambda: named(window, 'mainMenu_0').height() > 0 and named(window, 'altMenuBar').opacity() == 1, timeout=10)
        self.click(window, named(window, 'mainMenu_0'))
        menu = lambda: owned(named(window, 'mainMenu_0'), 'mainMenuPopup_0')
        until(lambda: shown(menu), timeout=10)
        self.click(window, self.entry(menu(), 'Count'))
        until(lambda: hidden(menu), timeout=5)
        self.assertEqual(self.calls, ['count'])

    def test_alt_menu_bar_lays_the_page_out_once(self):
        """The Alt bar takes its room in one step and comes by its opacity: the page under it is laid out once when it
        opens and once when it closes, never at every frame (Daniel 21/11/2026: «molto scattosa e lenta»)."""
        _ctl, window = self.open()
        workspace, bar = named(window, 'workspace'), named(window, 'altMenuBar')
        heights = []
        workspace.heightChanged.connect(lambda: heights.append(workspace.height()))
        window.setProperty('menuOpen', True)
        wait(1)
        self.assertEqual(bar.opacity(), 1)
        self.assertLessEqual(len(heights), 1, f'the page laid out at every frame of the opening: {heights}')
        heights.clear()
        window.setProperty('menuOpen', False)
        wait(1)
        self.assertFalse(bar.isVisible())
        self.assertLessEqual(len(heights), 1, f'the page laid out at every frame of the closing: {heights}')

    def test_split_button_entry_click_runs_and_closes(self):
        _ctl, window = self.open()
        arrow = named(window, 'tool_countArrow')
        self.assertIsNotNone(arrow)
        point = centre(arrow)
        gesture.move(window, point)
        settle(3)
        gesture.press(window, point)
        settle()
        gesture.release(window, point)
        menu = lambda: owned(named(window, 'tool_count'), 'tool_countMenu')
        until(lambda: shown(menu), timeout=5)
        self.click(window, self.entry(menu(), 'Other'))
        until(lambda: hidden(menu), timeout=5)
        self.assertEqual(self.calls, ['other'])

    def test_context_menu_entry_click_runs_and_closes(self):
        _ctl, window = self.open()
        page = named(window, 'menusPage')
        self.click(window, named(window, 'contextArea'), Qt.MouseButton.RightButton)
        menu = owned(page, 'fixtureContext')
        until(lambda: menu.property('visible') and menu.property('shown') >= 1, timeout=5)
        self.click(window, self.entry(menu, 'Pick'))
        until(lambda: not menu.property('visible'), timeout=5)
        self.assertEqual(page.property('picked'), 1)

    def test_context_menu_keys(self):
        """Down and Enter choose the first entry; Esc closes the menu without choosing."""
        _ctl, window = self.open()
        page = named(window, 'menusPage')
        menu = lambda: owned(page, 'fixtureContext')
        self.click(window, named(window, 'contextArea'), Qt.MouseButton.RightButton)
        until(lambda: shown(menu), timeout=5)
        gesture.key(window, Qt.Key.Key_Escape)
        until(lambda: hidden(menu), timeout=5)
        self.assertEqual(page.property('picked'), 0)
        self.click(window, named(window, 'contextArea'), Qt.MouseButton.RightButton)
        until(lambda: shown(menu), timeout=5)
        gesture.key(window, Qt.Key.Key_Down)
        settle()
        gesture.key(window, Qt.Key.Key_Return)
        until(lambda: hidden(menu), timeout=5)
        self.assertEqual(page.property('picked'), 1)

    def test_combo_box_choice_click(self):
        _ctl, window = self.open()
        combo = named(window, 'menusCombo')
        self.click(window, combo)
        popup = lambda: next(o for o in combo.findChildren(QObject) if 'ComboList' in class_name(o))
        until(lambda: popup().property('opened'), timeout=5)
        settle(10)
        row = next(i for i in popup_items(popup()) if i.property('text') == 'Two' and i.isVisible())
        self.click(window, row)
        until(lambda: not popup().property('visible'), timeout=5)
        self.assertEqual(combo.property('currentIndex'), 1)

    def test_text_menu_entry_click(self):
        """The text's own menu (right button on a field): «Select all» answers the click."""
        _ctl, window = self.open()
        field = named(window, 'menusField')
        self.click(window, field, Qt.MouseButton.RightButton)
        menu = lambda: owned(field, 'textContextMenu')
        until(lambda: shown(menu), timeout=5)
        entry = next(i for i in popup_items(menu()) if i.property('caption') in ('Select all', 'Seleziona tutto')
                     and i.isVisible() and i.property('enabled'))
        self.click(window, entry)
        until(lambda: hidden(menu), timeout=5)
        self.assertEqual(field.property('selectedText'), 'Synthetic words')

    def wheel(self, window, item):
        view = next(i for i in items_of(item) if i.objectName() == 'surfaceScroll')
        until(lambda: view.property('contentHeight') > view.height() > 0, timeout=5)
        point = QPointF(centre(item))
        before = view.property('contentY')
        for _ in range(3):
            gesture.wheel(window, point.toPoint(), -1)
            settle(5)
        until(lambda: view.property('contentY') > before + 10, timeout=5)

    def test_wheel_scrolls_a_list_in_a_popup(self):
        _ctl, window = self.open()
        page = named(window, 'menusPage')
        QMetaObject.invokeMethod(page, 'openList')
        popup = owned(page, 'fixtureListPopup')
        until(lambda: popup.property('opened'), timeout=5)
        settle()
        listing = next(i for i in popup_items(popup) if i.objectName() == 'popupList')
        self.wheel(window, listing)
        # the scroll bar dragged by its handle
        view = next(i for i in items_of(listing) if i.objectName() == 'surfaceScroll')
        bar = next(i for i in items_of(listing) if 'ScrollBar' in class_name(i))
        KEEP.extend((view, bar))
        before = view.property('contentY')
        handle = bar.property('contentItem')
        start = handle.mapToScene(handle.boundingRect().center()).toPoint()
        gesture.move(window, start)
        settle(3)
        gesture.press(window, start)
        for step in range(1, 9):
            gesture.move(window, start + QPoint(0, step * 10))
            settle(2)
        gesture.release(window, start + QPoint(0, 80))
        settle()
        self.assertGreater(view.property('contentY'), before + 20, 'the dragged bar scrolls the list')

    def test_wheel_scrolls_a_list_in_a_dialog(self):
        ctl, window = self.open()
        source = QUrl.fromLocalFile(str(FIXTURES / 'list_dialog.qml')).toString()
        ctl.dialogs.register('list', lambda: {'title': 'List', 'source': source})
        ctl.dialogs.open('list')
        dialog = window.findChild(QObject, 'fileDialogOverlay')
        find = lambda: next((i for i in popup_items(dialog) if i.objectName() == 'dialogList'), None)
        until(lambda: dialog.property('opened') and find() is not None and find().isVisible(), timeout=10)
        settle(30)
        self.wheel(window, find())
        # a button of the dialog answers the click
        close = next(i for i in popup_items(dialog) if i.objectName() == 'dialogReject')
        KEEP.append(close)
        self.click(window, close)
        until(lambda: not dialog.property('visible'), timeout=5)


def popup_items(popup):
    """What a popup shows: its frame (which may hold the content) and its content, wherever it stands."""
    for key in ('background', 'contentItem', 'header', 'footer'):
        root = popup.property(key)
        if root is not None:
            yield from items_of(root)


def items_of(root):
    pending = [root]
    while pending:
        item = pending.pop()
        yield item
        pending.extend(item.childItems())


if __name__ == '__main__':
    unittest.main()
