# SPDX-License-Identifier: GPL-3.0-or-later
"""On the graphics card only (tools/collaudo_scheda.py): a real window with the kit's theme, its frame photographed from
the screen in the three backgrounds, light and dark, into CASA_FRAME_PHOTOS. Offscreen it is skipped: there is no
frame to see. The colours of the bar are checked on the photo against the theme's window ground (Windows 11)."""
import os
import sys
import time
import unittest
from pathlib import Path

import _setup
from PySide6.QtGui import QColor, QGuiApplication

from ._surface_probe import APP
from .shell_fixtures.workbench import WorkbenchFixture


def wait(seconds=1.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


@unittest.skipIf(QGuiApplication.platformName() == 'offscreen' or sys.platform != 'win32', 'a real frame on Windows')
class FrameThemeLiveTests(WorkbenchFixture, unittest.TestCase):
    def test_the_bar_takes_the_ground_of_each_background(self):
        _ctl, window, theme = self.make(extra_services={})
        frame = _setup.shared('gui.casa.window_frame')
        keeper = frame.FrameTheme(theme, window)
        window.resize(900, 600)
        window.setPosition(160, 160)          # the bar inside the screen, under nothing
        wait(1.0)
        caption = window.geometry().y() - window.frameGeometry().y()
        self.assertGreater(caption, 10, 'a native frame with its title bar')
        folder = os.environ.get('CASA_FRAME_PHOTOS')
        misses = []
        for background in ('meridiana', 'tinted', 'grey'):
            for mode in ('light', 'dark'):
                theme.configure({'theme': mode, 'backgrounds': background})
                window.requestActivate()
                wait(1.2)
                outer = window.frameGeometry()
                shot = window.screen().grabWindow(0, outer.x(), outer.y(), outer.width(), outer.height())
                if folder:
                    Path(folder).mkdir(parents=True, exist_ok=True)
                    shot.save(str(Path(folder) / f'cornice-{background}-{"chiaro" if mode == "light" else "scuro"}.png'))
                image = shot.toImage()
                scale = image.width() / max(1, outer.width())
                bar = image.pixelColor(image.width() // 2, int(caption * scale / 2))
                ground = QColor(theme.colors['window'])
                if max(abs(bar.red() - ground.red()), abs(bar.green() - ground.green()), abs(bar.blue() - ground.blue())) > 6:
                    misses.append((background, mode, bar.name(), ground.name()))
        keeper.deleteLater()
        self.assertEqual(misses, [], 'the bar in the ground of its background')


if __name__ == '__main__':
    unittest.main()
