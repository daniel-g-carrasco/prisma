# SPDX-License-Identifier: GPL-3.0-or-later
"""A command with two states in the bar reads lit and off at a glance (Daniel 21/11/2026, Quotario's filters as buttons
with their sign): in both themes and in the bar's three forms the lit button's ground stands apart from an off one's."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QUrl

from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))


def wait(seconds=1.5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def ground(image, item, scale):
    """The mean colour of the button's ground: a band along its top, above the sign and the words."""
    corner = item.mapToScene(item.boundingRect().topLeft())
    x0, y0 = int((corner.x() + 3) * scale), int((corner.y() + 2) * scale)
    x1, y1 = int((corner.x() + item.width() - 3) * scale), int((corner.y() + 4) * scale)
    pixels = [image.pixelColor(x, y) for x in range(x0, x1) for y in range(y0, y1)]
    return [sum(getattr(p, c)() for p in pixels) / len(pixels) for c in ('red', 'green', 'blue')]


class CheckedCommandTests(WorkbenchFixture, unittest.TestCase):
    def test_lit_and_off_apart_in_both_themes_and_three_forms(self):
        Page, Command = self.module('pages').Page, self.module('commands').Command
        for theme in ('light', 'dark'):
            commands = [Command('lit', 'Only the analyses', callback=lambda: None, icon='calculator', checked=True,
                                label='Analyses'),
                        Command('off', 'Only the unused', callback=lambda: None, icon='unlink', label='Unused')]
            _ctl, window, _ = self.make(pages=[Page('one', 'One', PAGE)], commands=commands, options={'theme': theme},
                                        extra_services={'toolbar_groups': {'one': [{'title': 'Filters',
                                                                                     'commands': ['lit', 'off']}]}})
            window.resize(1200, 800)
            for mode in ('under', 'beside', 'icons'):
                with self.subTest(theme=theme, mode=mode):
                    window.setProperty('toolbarMode', mode)
                    wait()
                    items = {i.objectName(): i for i in walk(window.contentItem()) if i.isVisible()}
                    image = window.grabWindow()
                    scale = image.width() / window.width()
                    lit, off = ground(image, items['tool_lit'], scale), ground(image, items['tool_off'], scale)
                    distance = max(abs(a - b) for a, b in zip(lit, off, strict=True))
                    self.assertGreaterEqual(distance, 12, f'lit {lit} and off {off} look alike')


    def test_a_sign_for_each_state(self):
        """A switch as Read only/Edit: Command.icon_on and icon_off, the bar's sign following the state live
        (21/11/2026, Quotario's switch with the padlock closed and open)."""
        Page, Command = self.module('pages').Page, self.module('commands').Command
        switch = Command('edit', 'Edit', callback=lambda: None, icon='lock', icon_off='lock', icon_on='lock-open',
                         label='Edit')
        _ctl, window, _ = self.make(pages=[Page('one', 'One', PAGE)], commands=[switch],
                                    extra_services={'toolbar_groups': {'one': [{'title': 'File', 'commands': ['edit']}]}})
        window.resize(1200, 800)
        wait()

        def sign():
            return next(i for i in walk(window.contentItem()) if i.objectName() == 'tool_edit').property('iconName')
        self.assertEqual(sign(), 'lock', 'read only: the padlock closed')
        switch.set_state(checked=True)
        wait(0.5)
        self.assertEqual(sign(), 'lock-open', 'edit: the padlock open')
        switch.set_state(checked=False)
        wait(0.5)
        self.assertEqual(sign(), 'lock')


if __name__ == '__main__':
    unittest.main()
