# SPDX-License-Identifier: GPL-3.0-or-later
"""The modal and its owner's veil share visible progress without delaying input."""
import json
import os
import sys
import unittest
from pathlib import Path

import _setup
from PySide6.QtCore import QMetaObject, QObject, QPointF, Qt, QUrl
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from shiboken6 import delete

from ._surface_probe import APP, capture, scene, until
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

SOURCE = '''import QtQuick
import Casa.Controls as C
import Casa.Theme
Rectangle {
    width: 440; height: 320; color: Theme.colors.window
    property bool stacked: false
    property var current: stacked ? second : first
    property Item editor: input
    function showFirst() { first.open() }
    function showSecond() { stacked = true; second.open() }
    function hideFirst() { first.close() }
    function hideSecond() { second.close(); stacked = false }
    C.TextField { id: before; focus: true }
    C.Dialog {
        id: first; title: "First"; acceptOnReturn: false
        C.TextField { id: input; focus: true; width: 200 }
    }
    C.Popup { id: second; modal: true; focus: true; centered: true; width: 120; height: 80; z: first.z + 1 }
}'''


def distance(left, right):
    return max(abs(a-b) for a, b in zip(left.getRgb()[:3], right.getRgb()[:3], strict=True))


def record_pixels(mode, entering, leaving):
    folder = os.environ.get('CASA_MODAL_PIXELS')
    if folder:
        data = {'entering': [[progress, *[pixel.name() for pixel in pair]] for progress, pair in entering.items()],
                'leaving': [[pixel.name() for pixel in pair] for pair in leaving]}
        with (Path(folder) / f'{mode}.json').open('x', encoding='utf8') as output:
            json.dump(data, output, indent=2)


class ModalVeilTests(unittest.TestCase):
    def open_scene(self, reduced_motion=False):
        view, root, engine, component = scene(SOURCE, {'theme': 'light', 'reducedMotion': reduced_motion})
        self.addCleanup(APP.processEvents)
        self.addCleanup(delete, engine)
        self.addCleanup(delete, component)
        self.addCleanup(delete, view)
        return view, root, engine._casa_theme_tokens

    def invoke(self, root, name):
        self.assertTrue(QMetaObject.invokeMethod(root, name))

    def test_first_open_fades_and_receives_keys_before_it_is_opaque(self):
        view, root, theme = self.open_scene()
        self.invoke(root, 'showFirst')
        popup = root.property('current')
        self.assertEqual(popup.property('opacity'), 0)
        self.assertTrue(popup.property('opened'))
        QTest.keyClick(view, 'A')
        self.assertEqual(root.property('editor').property('text'), 'A')

        samples = []
        def opacity_changed():
            veil = theme.veil_colour(view)
            progress = popup.property('opacity')
            if veil is not None:
                samples.append((progress, veil.alphaF()))
        theme.veiled.connect(opacity_changed, Qt.ConnectionType.QueuedConnection)
        until(lambda: popup.property('opacity') == 1)
        self.assertTrue(any(0 < progress < 1 for progress, _alpha in samples), samples)
        full = theme.veil_colour(view).alphaF()
        for progress, alpha in samples:
            self.assertAlmostEqual(alpha, full * progress, delta=0.005)

        self.invoke(root, 'hideFirst')
        self.assertIsNone(theme.veil_colour(view))
        self.invoke(root, 'showFirst')
        self.invoke(root, 'hideFirst')
        self.invoke(root, 'showFirst')
        until(lambda: popup.property('opacity') == 1)
        self.assertAlmostEqual(theme.veil_colour(view).alphaF(), full, delta=0.005)
        self.invoke(root, 'hideFirst')
        self.invoke(root, 'showFirst')
        self.assertEqual(popup.property('opacity'), 0)
        theme.configure({'reducedMotion': True})
        self.assertEqual(popup.property('opacity'), 1)
        self.assertAlmostEqual(theme.veil_colour(view).alphaF(), full, delta=0.005)
        self.invoke(root, 'hideFirst')
        self.assertIsNone(theme.veil_colour(view))

    def test_reduced_motion_and_overlapping_dialogs_share_one_veil(self):
        view, root, theme = self.open_scene(reduced_motion=True)
        base = capture(view.contentItem()).pixelColor(420, 300)
        self.invoke(root, 'showFirst')
        self.assertEqual(root.property('current').property('opacity'), 1)
        once = capture(view.contentItem()).pixelColor(420, 300)
        expected = _setup.shared('gui.casa.window_frame').veiled(base, theme.veil_colour(view))
        self.assertNotEqual(base, once)
        self.assertLessEqual(max(abs(once.getRgb()[i] - expected.getRgb()[i]) for i in range(3)), 1)
        self.invoke(root, 'showSecond')
        self.assertEqual(root.property('current').property('opacity'), 1)
        self.assertEqual(capture(view.contentItem()).pixelColor(420, 300), once)
        self.invoke(root, 'hideFirst')
        self.assertEqual(capture(view.contentItem()).pixelColor(420, 300), once)
        QTest.keyClick(view, Qt.Key.Key_Escape)
        self.assertIsNone(theme.veil_colour(view))
        self.assertEqual(capture(view.contentItem()).pixelColor(420, 300), QColor(base))

    @unittest.skipUnless(sys.platform == 'win32' and APP.platformName() == 'windows'
                         and sys.getwindowsversion().build >= 22000, 'a real native Windows 11 frame')
    def test_native_windows_caption_follows_the_owner(self):
        view, root, theme = self.open_scene()
        frame = _setup.shared('gui.casa.window_frame')
        keeper = frame.FrameTheme(theme, view)
        self.assertTrue(frame.set_frame_colours(view, keeper.colours(view)))
        outer = view.frameGeometry()
        caption = view.geometry().y() - outer.y()
        self.assertGreater(caption, 10)
        screen = view.screen()
        self.assertEqual(screen.name(), os.environ.get('CASA_TEST_SCREEN', screen.name()))
        self.assertTrue(screen.geometry().contains(outer))

        def pixels():
            origin = screen.geometry().topLeft()
            x, y = outer.x() - origin.x(), outer.y() - origin.y()
            body = view.geometry().topLeft() - origin
            return tuple(screen.grabWindow(0, at_x, at_y, 1, 1).toImage().pixelColor(0, 0)
                         for at_x, at_y in ((x + outer.width() // 4, y + caption // 2), (body.x() + 420, body.y() + 300)))

        base = keeper.colours(view)['ground']
        until(lambda: all(distance(pixel, base) < 7 for pixel in pixels()))
        self.invoke(root, 'showFirst')
        popup = root.property('current')
        seen = {}

        def entering():
            progress = popup.property('opacity')
            if progress not in seen:
                seen[progress] = pixels()
            return progress == 1

        until(entering)
        shaded = keeper.colours(view)['ground']
        self.assertGreater(distance(base, shaded), 10)
        for index in (0, 1):
            samples = [pair[index] for pair in seen.values()]
            self.assertTrue(any(distance(sample, base) > 3 and distance(sample, shaded) > 3
                                for sample in samples), [sample.name() for sample in samples])
        until(lambda: all(distance(pixel, shaded) < 7 for pixel in pixels()))
        self.invoke(root, 'hideFirst')
        closing = []

        def restored():
            pair = pixels()
            if not closing or pair != closing[-1]:
                closing.append(pair)
            return all(distance(pixel, base) < 7 for pixel in pair)

        until(restored)
        record_pixels('native', seen, closing)


class ModalDialogLayerTests(WorkbenchFixture, unittest.TestCase):
    def test_file_dialog_veils_the_casa_title(self):
        ctl, window, theme = self.make(mode='casa', options={'theme': 'light'}, window_size=(900, 600))
        source = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))
        ctl.dialogs.register('editor', lambda: {'title': 'Synthetic editor', 'source': source})
        title_control = self.find(window, 'frame_close')
        point = title_control.mapToScene(QPointF(0, title_control.height() / 2))

        def pixels():
            image = window.grabWindow()
            scale = image.width() / window.width()
            return (image.pixelColor(round(24 * scale), round(point.y() * scale)),
                    image.pixelColor(round((window.width() - 12) * scale), round((window.height() - 12) * scale)))

        before = pixels()
        self.assertTrue(ctl.dialogs.open('editor'))
        dialog = window.findChild(QObject, 'fileDialogOverlay')
        self.assertTrue(dialog.property('opened'))
        seen = {}

        def entering():
            progress = dialog.property('opacity')
            if progress not in seen:
                seen[progress] = pixels()
            return progress == 1

        until(entering)
        veil = theme.veil_colour(window)
        self.assertIsNotNone(veil)
        blend = _setup.shared('gui.casa.window_frame').veiled
        after = pixels()
        for index, (base, actual) in enumerate(zip(before, after, strict=True)):
            shaded = blend(base, veil)
            self.assertGreater(distance(actual, base), 10)
            self.assertLessEqual(distance(actual, shaded), 1)
            self.assertTrue(any(distance(pair[index], base) > 3 and distance(pair[index], shaded) > 3
                                for pair in seen.values()))
        ctl.dialogs.dismiss()
        self.assertFalse(dialog.property('visible'))
        self.assertIsNone(theme.veil_colour(window))
        closing = pixels()
        self.assertEqual(closing, before)
        record_pixels('casa', seen, [closing])
