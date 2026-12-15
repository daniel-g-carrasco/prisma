# SPDX-License-Identifier: GPL-3.0-or-later
"""The animations of a change of phase, a setting of the appearance (Daniel 21/11/2026: «vorrei togliere le animazioni
tra il passaggio dalle fasi... un'impostazione per attivarle e disattivarle»): off by default, the new phase whole from
its first frame (no tab outline sliding, no page fading in or out); on, as before; with the system's reduced motion they
stay off. Saved with the appearance (key phaseMotion, the same as Meridiana's)."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QUrl

from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def wait(seconds=1.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class PhaseMotionTests(WorkbenchFixture, unittest.TestCase):
    def open(self):
        Page = self.module('pages').Page
        ctl, window, theme = self.make(pages=[Page('one', 'One', PAGE), Page('two', 'Two', PAGE)])
        window.resize(1200, 700)
        wait(1.5)
        return ctl, window, theme

    def change(self, ctl, window):
        """Records, frame by frame, the new page's opacity and the outline's place until the change is over."""
        items = {i.objectName(): i for i in walk(window.contentItem())}
        page, outline = items['page_two'], items['phaseOutline']
        seen = []
        window.frameSwapped.connect(lambda: seen.append((page.opacity(), outline.property('tx'))))
        self.assertTrue(ctl.select_page('two'))
        first = (page.opacity(), outline.property('tx'), window.property('leavingPhase'))
        wait(1.2)
        return first, seen, (page.opacity(), outline.property('tx'))

    def test_off_by_default_the_change_is_immediate(self):
        ctl, window, theme = self.open()
        self.assertFalse(theme.property('phaseMotion'))
        self.assertFalse(ctl.scaffold.property('preferences').property('values')['phaseMotion'])
        first, seen, last = self.change(ctl, window)
        self.assertEqual(first[0], 1, 'the new page whole at once')
        self.assertEqual(first[1], last[1], 'the outline at the new tab at once')
        self.assertEqual(first[2], '', 'nothing leaving')
        self.assertTrue(all(state == last for state in seen), f'no frame in between: {seen[:5]}')

    def test_on_animates_as_before_and_reduced_motion_wins(self):
        ctl, window, theme = self.open()
        ctl.scaffold.property('preferences').setValue('phaseMotion', True)
        wait(0.3)
        self.assertTrue(theme.property('phaseMotion'), 'the setting reaches the theme at once')
        self.assertTrue(ctl.settings.values['appearance']['phaseMotion'], 'saved with the appearance')
        first, seen, last = self.change(ctl, window)
        self.assertEqual(first[2], 'one', 'the old phase leaves')
        self.assertLess(first[0], 1, 'the new page fades in')
        self.assertTrue(any(state != last for state in seen), 'frames in between')
        theme.configure({'reducedMotion': True})
        self.assertFalse(theme.property('phaseMotion'), 'reduced motion keeps them off')





class SettingPhotoTests(PhaseMotionTests):
    """The setting in the appearance's page, photographed (CASA_SETTINGS_PHOTO names the file), light and dark."""
    test_off_by_default_the_change_is_immediate = None
    test_on_animates_as_before_and_reduced_motion_wins = None

    def test_photo(self):
        import os
        target = os.environ.get('CASA_SETTINGS_PHOTO')
        if not target:
            self.skipTest('a photo, asked by CASA_SETTINGS_PHOTO')
        for theme_name in ('light', 'dark'):
            ctl, window, theme = self.open()
            theme.configure({'theme': theme_name})
            ctl.show_view('settings')
            wait(2.5)
            for item in walk(window.contentItem()):     # the switches are in «Additional settings», closed
                if item.property('_open') is False:
                    item.setProperty('_open', True)
            wait(1.0)
            for item in walk(window.contentItem()):
                tall = (item.property('contentHeight') or 0) > item.height() + 20
                if item.isVisible() and item.property('contentY') is not None and tall:
                    item.setProperty('contentY', item.property('contentHeight') - item.height())
            wait(1.0)
            window.grabWindow().save(target.replace('.png', f'-{"chiaro" if theme_name == "light" else "scuro"}.png'))


if __name__ == "__main__":
    unittest.main()
