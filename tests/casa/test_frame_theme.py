# SPDX-License-Identifier: GPL-3.0-or-later
"""The system's title bar follows the background chosen (Daniel 21/11/2026, «come ora in Meridiana»): the calls to DWM,
with the attribute and the colour right at the opening and at every change of theme and background, on the main
window and on a dialog; nothing on Linux (the frame is the system's). Without Windows the bar is not seen: the calls
are recorded. On the graphics card: tools/collaudo_scheda.py and a look at the window's frame."""
import unittest
from types import SimpleNamespace
from unittest import mock

import _setup
from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QColor, QWindow

from ._surface_probe import APP

frame = _setup.shared('gui.casa.window_frame')


class Recorder:
    def __init__(self):
        self.calls = []

    def DwmSetWindowAttribute(self, hwnd, attribute, value, size):
        self.calls.append((int(attribute), int(value._obj.value)))
        return 0


class FrameThemeTests(unittest.TestCase):
    def setUp(self):
        controls = _setup.shared('gui.casa.controls')
        resources = _setup.shared('gui.casa.resources')
        from pathlib import Path

        from PySide6.QtQml import QQmlEngine
        self.engine = QQmlEngine()
        self.theme = controls.install_controls(self.engine, {'theme': 'light', 'backgrounds': 'meridiana'},
                                               resources=resources.Resources(Path(controls.__file__).parent),
                                               translate=str)
        self.window, self.dialog = QWindow(), QWindow()
        self.dialog.setFlag(Qt.WindowType.Dialog)
        self.recorder = Recorder()

    def tearDown(self):
        self.window.destroy()
        self.dialog.destroy()

    def colours(self):
        return {a: v for a, v in self.recorder.calls}

    def test_every_change_of_theme_and_background_reaches_the_bar(self):
        dwm = mock.Mock(dwmapi=self.recorder)
        windows = [self.window, self.dialog]
        with mock.patch.object(frame.sys, 'platform', 'win32'), mock.patch.object(frame.ctypes, 'windll', dwm, create=True), \
                mock.patch.object(frame.QGuiApplication, 'topLevelWindows', return_value=windows):
            keeper = frame.FrameTheme(self.theme)
            seen = []
            for theme, background in (('dark', 'meridiana'), ('light', 'grey'), ('dark', 'tinted'), ('light', 'meridiana')):
                self.recorder.calls.clear()
                self.theme.configure({'theme': theme, 'backgrounds': background})
                APP.processEvents()
                expected = frame._colorref(QColor(self.theme.colors['window']))
                text = frame._colorref(QColor(self.theme.colors['text']))
                with self.subTest(theme=theme, background=background):
                    got = self.recorder.calls
                    self.assertIn((frame.DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if theme == 'dark' else 0), got)
                    self.assertIn((frame.DWMWA_CAPTION_COLOR, expected), got)
                    self.assertIn((frame.DWMWA_BORDER_COLOR, expected), got)
                    self.assertIn((frame.DWMWA_TEXT_COLOR, text), got)
                    self.assertEqual(sum(1 for a, _ in got if a == frame.DWMWA_CAPTION_COLOR), 2,
                                     'the main window and the dialog')
                seen.append(expected)
            self.assertEqual(len(set(seen)), 4, 'each background and theme its own bar')
            keeper.deleteLater()

    def test_nothing_on_linux(self):
        with mock.patch.object(frame.sys, 'platform', 'linux'):
            self.assertFalse(frame.set_dark_frame(self.window, True))
            self.assertFalse(frame.set_frame_colours(self.window, frame.frame_colours(self.theme.colors)))

    def test_modal_updates_only_its_native_owner_at_each_strength(self):
        first, second = QObject(), QObject()
        set_colours = mock.Mock()
        with (mock.patch.object(frame.sys, 'platform', 'win32'),
              mock.patch.object(frame.sys, 'getwindowsversion', return_value=SimpleNamespace(build=22000), create=True),
              mock.patch.object(frame.QGuiApplication, 'platformName', return_value='windows'),
              mock.patch.object(frame, 'set_frame_colours', set_colours)):
            keeper = frame.FrameTheme(self.theme, self.engine)
            set_colours.reset_mock()
            half, full, clear = QColor(0, 0, 0, 20), QColor(0, 0, 0, 40), QColor(0, 0, 0, 0)
            self.theme.veil(self.window, first, half)
            self.theme.veil(self.window, first, full)
            self.theme.veil(self.window, second, half)
            self.theme.veil(self.window, first, clear)
            self.theme.veil(self.window, second, clear)
            self.assertEqual(set_colours.call_args_list, [
                mock.call(self.window, frame.frame_colours(self.theme.colors, color))
                for color in (half, full, half, None)
            ])
            self.assertEqual(keeper.colours(self.dialog), frame.frame_colours(self.theme.colors))


if __name__ == '__main__':
    unittest.main()
