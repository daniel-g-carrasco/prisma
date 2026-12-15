# SPDX-License-Identifier: GPL-3.0-or-later
"""The icons' group in Appearance (docs/30-icone.md): six icons drawn as the window draws them, and a choice that
shows at once in them and in the whole window (Daniel 22/11/2026)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import _setup  # noqa: F401 (the test settings and folders)

from ._surface_probe import APP, scene, until
from .shell_fixtures.workbench import WorkbenchFixture


class IconSettings(WorkbenchFixture, unittest.TestCase):
    def test_icon_provider_receives_the_device_pixel_size(self):
        scales = (1, 1.25, 1.5, 1.75, 2)
        if 'CASA_ICON_MULTISCREEN' not in os.environ:
            screens = [{'name': f'screen{i}', 'x': 1000 * i, 'y': 0, 'width': 1000, 'height': 800}
                       for i in range(len(scales))]
            with tempfile.TemporaryDirectory() as directory:
                (Path(directory) / 'screens.json').write_text(json.dumps({'screens': screens}), encoding='utf-8')
                env = dict(os.environ, CASA_ICON_MULTISCREEN='1', QT_SCALE_FACTOR='1',
                           QT_SCREEN_SCALE_FACTORS=';'.join(f'{screen["name"]}={scale}'
                                                           for screen, scale in zip(screens, scales, strict=True)),
                           PYTHONPATH=str(Path(__file__).resolve().parents[1]))
                # The shared bootstrap isolates the profile and selects plain offscreen. Stay offscreen with five screens.
                worker = ('import os, unittest, _setup; '
                          'os.environ["QT_QPA_PLATFORM"] = "offscreen:configfile=screens.json"; '
                          'unittest.main(module=None)')
                result = subprocess.run([sys.executable, '-c', worker, self.id()], cwd=directory, env=env,
                                        capture_output=True, text=True, timeout=30, check=False)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return

        view, root, engine, _component = scene(
            """import QtQuick
import Casa.Controls as C
Item {
    width: 140; height: 100
    C.Icon { x: 15.25; y: 19.75; width: 17.5; height: 21.25; name: "calculator" }
}""")
        self.addCleanup(view.close)
        icon = root.childItems()[0]
        raster = icon.childItems()[0]
        screens = sorted(APP.screens(), key=lambda screen: screen.name())
        self.assertEqual(len(screens), len(scales))
        for screen, ratio in zip(screens + screens[:1], (*scales, scales[0]), strict=True):
            with self.subTest(scale=ratio):
                view.setScreen(screen)
                view.setPosition(screen.geometry().topLeft())
                until(lambda ratio=ratio: icon.property('dpr') == ratio)
                self.assertEqual(view.effectiveDevicePixelRatio(), ratio)
                expected = (int(icon.width() * ratio + 0.5), int(icon.height() * ratio + 0.5))
                self.assertAlmostEqual(raster.property('paintedWidth') * ratio, expected[0])
                self.assertAlmostEqual(raster.property('paintedHeight') * ratio, expected[1])
                source = bytes(raster.property('source').toEncoded()).decode('ascii')
                identifier = source.removeprefix('image://casa/').rsplit('/', 1)[0]
                self.assertEqual(identifier.split('/')[-1], 'light' if ratio >= 1.5 else 'regular')
                key = (identifier, *expected)
                until(lambda key=key: key in engine._casa_icons._rendered)
                image, _size = engine._casa_icons._rendered[key]
                self.assertEqual((image.width(), image.height()), expected)
                point = raster.mapToScene(raster.boundingRect().topLeft()) * ratio
                self.assertAlmostEqual(point.x(), round(point.x()))
                self.assertAlmostEqual(point.y(), round(point.y()))

    def test_status_symbol_keeps_its_physical_size_through_a_resize(self):
        view, root, engine, _component = scene("""
import QtQuick
import Casa.Shell as S
Item {
    width: 200; height: 100
    S.StatusButton { x: 20.25; y: 38.5; width: 30; height: 30; iconName: "panel-bottom" }
}""")
        self.addCleanup(view.close)
        button = root.childItems()[0]
        face = button.property('contentItem')
        icon = next(item for item in face.childItems() if item.property('name') == 'panel-bottom')
        raster = icon.childItems()[0]
        # Other scenes may already have loaded this URL into Qt's shared image cache.
        self.assertTrue(raster.setProperty('cache', False))
        ratio = view.devicePixelRatio()
        target = round(16 * ratio)
        rendered = engine._casa_icons._rendered

        def check_raster():
            source = bytes(raster.property('source').toEncoded()).decode('ascii')
            identifier = source.removeprefix('image://casa/').rsplit('/', 1)[0]
            self.assertTrue(identifier.startswith('panel-bottom/'))
            key = (identifier, target, target)
            until(lambda: key in rendered, timeout=10)
            self.assertEqual(round(raster.width() * ratio), target)
            self.assertEqual(round(raster.height() * ratio), target)
            point = raster.mapToScene(raster.boundingRect().topLeft()) * ratio
            self.assertAlmostEqual(point.x(), round(point.x()))
            self.assertAlmostEqual(point.y(), round(point.y()))
            return key

        check_raster()
        cached = set(rendered)
        button.setHeight(22)
        button.setX(171.5)
        view.resize(242, 112)
        # Tint the same icon differently so the resized button must request a new raster.
        button.setProperty('seen', False)
        self.assertNotIn(check_raster(), cached)

    def test_the_group_shows_six_icons_that_follow_each_choice_at_once(self):
        ctl, window, _ = self.make()
        ctl.show_view('settings')
        until(lambda: self.find(window, 'settingsIconsPreview') is not None, timeout=10)
        self.assertIsNotNone(self.find(window, 'settingsIcons'))
        icons = [item for item in self.find(window, 'settingsIconsPreview').childItems() if item.property('name')]
        self.assertEqual(len(icons), 6)
        first = icons[0]
        for ink in ('soft', 'full'):
            for duo in ('neutral', 'warm'):
                appearance = dict(ctl.settings.values['appearance'], iconInk=ink, iconDuo=duo)
                before = (first.property('color').name(), first.property('duo').name())
                ctl.settings.set_value('appearance', appearance)
                after = (first.property('color').name(), first.property('duo').name())
                with self.subTest(ink=ink, duo=duo):
                    self.assertTrue(all(icon.property('name') for icon in icons))
                    if (ink, duo) != ('soft', 'neutral'):
                        self.assertNotEqual(before, after, 'the change shows at once, without a new page')
        self.assertEqual(first.property('weight'), 'light' if window.devicePixelRatio() >= 1.5 else 'regular')
        for stroke in ('regular', 'auto', 'light'):
            ctl.settings.set_value('appearance', dict(ctl.settings.values['appearance'], iconStroke=stroke))
            expected = ('light' if window.devicePixelRatio() >= 1.5
                        and (stroke == 'light' or (stroke == 'auto' and first.width() >= 24)) else 'regular')
            with self.subTest(stroke=stroke):
                self.assertEqual([icon.property('weight') for icon in icons], [expected] * 6)


    def test_the_icons_of_the_phase_bar_take_the_soft_stroke(self):
        # Daniel 23/11/2026: the bar's commands and the buttons draw their icons in icon_ink, not in the text's colour
        from PySide6.QtGui import QColor

        from casa._surface_matrix import walk
        _ctl, window, theme = self.make()
        until(lambda: self.find(window, 'phaseBar') is not None, timeout=10)
        ink, text = (QColor(theme.property('colors')[k]) for k in ('icon_ink', 'text'))
        icons = [item for item in walk(self.find(window, 'phaseBar'))
                 if item.property('weight') is not None and item.property('name') and item.isEnabled()]
        self.assertTrue(icons, 'the bar shows icons')
        for item in icons:
            with self.subTest(icon=item.property('name')):
                self.assertEqual(item.property('color').name(), ink.name())
                self.assertNotEqual(item.property('color').name(), text.name())


if __name__ == '__main__':
    unittest.main()
