# SPDX-License-Identifier: GPL-3.0-or-later
"""The kit's icons (docs/30-icone.md): Phosphor Duotone only, the second layer in the theme's one colour."""
import json
import re
import unittest
from pathlib import Path
from unittest.mock import patch

import _setup
from PySide6.QtCore import QByteArray
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

resources = _setup.shared('gui.casa.resources')
icons = _setup.shared('gui.casa.style.icons')
theme_colors = _setup.shared('gui.casa.style.theme_colors')
CASA = Path(resources.__file__).parent
FOLDER = CASA / 'data/icons/phosphor'


def over(fg, bg, alpha):
    """The colour of `fg` at `alpha` over `bg`."""
    a, b = QColor(fg), QColor(bg)
    return '#' + ''.join(f'{round(alpha * x + (1 - alpha) * y):02x}'
                         for x, y in zip((a.red(), a.green(), a.blue()), (b.red(), b.green(), b.blue())))


def render_icon(kit, name, weight, side):
    image = QImage(side, side, QImage.Format.Format_ARGB32)
    image.fill(0)
    data = icons.svg(name, kit, QColor('black'), QColor('transparent'), weight)
    with QPainter(image) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        QSvgRenderer(QByteArray(data)).render(painter)
    return image


class Icons(unittest.TestCase):
    def test_changing_the_ink_does_not_read_the_drawing_again(self):
        kit = resources.Resources(CASA)
        with patch.object(Path, 'read_bytes', autospec=True, side_effect=Path.read_bytes) as reads:
            first = icons.svg('book-open', kit, QColor('black'), QColor('grey'), 'light')
            reads.reset_mock()
            second = icons.svg('book-open', kit, QColor('red'), QColor('grey'), 'light')
        self.assertNotEqual(first, second)
        reads.assert_not_called()

    def test_format_ink_cap_height_at_use_sizes(self):
        kit = resources.Resources(CASA)
        for weight, scales in (
            ('regular', ((16, 6), (18, 6), (22, 8), (24, 8))),
            ('light', ((32, 10), (36, 11), (44, 14), (48, 15))),
        ):
            for side, expected in scales:
                for key in resources.FORMAT_LABELS:
                    with self.subTest(format=key, pixels=side):
                        image = render_icon(kit, f'file-{key}', weight, side)
                        # Ignore the sheet above and any descender below the capital band.
                        # For PVsyst measure only the prefix in capitals, P and V.
                        width = (side * 2 + 4) // 5 if key == 'pvsyst' else side
                        top, bottom = {16: (8, 14), 18: (9, 15), 22: (11, 19), 24: (12, 20),
                                       32: (16, 27), 36: (18, 30), 44: (22, 37), 48: (24, 40)}[side]
                        rows = [y for y in range(top, bottom)
                                if any(image.pixelColor(x, y).alpha() >= 51 for x in range(width))]
                        self.assertTrue(rows)
                        self.assertEqual(rows[-1] - rows[0] + 1, expected)

    def test_every_declared_icon_is_a_phosphor_duotone_drawing(self):
        kit = resources.Resources(CASA)
        for name, drawing in resources.ICONS.items():
            with self.subTest(name=name):
                path = kit.icon(name)
                folder = FOLDER.parent / 'formats' if drawing in resources.FORMAT_DRAWINGS else FOLDER
                self.assertEqual(path, folder / f'{drawing}-duotone.svg')
                text = path.read_text(encoding='utf8')
                self.assertTrue(text.startswith('<svg') and 'viewBox="0 0 256 256"' in text, name)
                self.assertIn('fill="currentColor"', text)
                self.assertEqual(text.count('opacity="0.2"'), 1, 'one second layer, as in Phosphor Duotone')
        with self.assertRaises(FileNotFoundError):
            kit.icon('mouse-pointer-3')

    def test_only_the_declared_drawings_and_the_licence_are_in_the_kit(self):
        files = {p.name for p in FOLDER.iterdir()}
        self.assertEqual(files, {f'{d}-{w}.svg' for d in resources.DRAWINGS - resources.FORMAT_DRAWINGS for w in ('duotone', 'light')} | {'LICENSE'})
        self.assertIn('Copyright (c) 2023 Phosphor Icons', (FOLDER / 'LICENSE').read_text(encoding='utf8'))
        self.assertEqual(sorted(p.name for p in (CASA / 'data/icons').iterdir()), ['formats', 'phosphor'])
        self.assertEqual({p.name for p in (FOLDER.parent / 'formats').iterdir()},
                         {f'{d}-{w}.svg' for d in resources.FORMAT_DRAWINGS for w in ('duotone', 'light')})

    def test_every_icon_is_valid_in_every_stroke_ink_and_second_colour(self):
        # Daniel 22/11/2026: every combination of the Icons group draws, no exception for a single icon
        kit = resources.Resources(CASA)
        t = theme_colors.derive(theme_colors.seed_for('indigo'), False, 'meridiana').tokens
        for drawing in sorted(resources.DRAWINGS):
            for weight in ('regular', 'light'):
                for ink in theme_colors.ICON_INKS:
                    for choice in theme_colors.ICON_DUO:
                        color = QColor(theme_colors.icon_ink(ink, choice, False, t['text']))
                        duo = QColor(theme_colors.qt_hex(theme_colors.icon_duo(choice, False)))
                        text = icons.svg(drawing, kit, color, duo, weight)
                        with self.subTest(drawing=drawing, weight=weight, ink=ink, choice=choice):
                            self.assertEqual(text.count(b'opacity="0.3"'), 1, 'one second layer')
                            self.assertNotIn(b'currentColor', text)
                            self.assertTrue(QSvgRenderer(QByteArray(text)).isValid())
            light = icons.drawing(drawing, kit, 'light')
            self.assertNotEqual(light, icons.drawing(drawing, kit), drawing)
            self.assertIn(b'</svg>', light)

    def test_book_open_ink_is_centered_in_both_weights(self):
        kit = resources.Resources(CASA)
        for weight in ('regular', 'light'):
            with self.subTest(weight=weight):
                image = render_icon(kit, 'book-open', weight, 48)
                rows = [y for y in range(image.height())
                        if any(image.pixelColor(x, y).alpha() >= 128 for x in range(image.width()))]
                self.assertAlmostEqual((rows[0] + rows[-1] + 1) / 2, 24, delta=0.5)

    def test_the_second_layer_takes_the_theme_colour(self):
        kit = resources.Resources(CASA)
        for choice in theme_colors.ICON_DUO:
            for dark in (False, True):
                duo = QColor(theme_colors.qt_hex(theme_colors.icon_duo(choice, dark)))
                text = icons.svg('settings', kit, QColor('#123456'), duo).decode()
                self.assertIn(f'fill="{theme_colors.ICON_DUO[choice]["dark" if dark else "light"]}" opacity="0.3"', text)
                self.assertNotIn('currentColor', text)
                self.assertNotIn('opacity="0.2"', text)
                self.assertIn('#123456', text)

    def test_both_second_colours_are_soft_and_keep_the_stroke_readable(self):
        # the layer stands apart from every background (1.2:1, Neutral «un po' meno distinto dal colore di sfondo»), the
        # stroke stays readable over it (4.5:1)
        for backgrounds in theme_colors.BACKGROUNDS:
            for dark in (False, True):
                t = theme_colors.derive(theme_colors.seed_for('indigo'), dark, backgrounds).tokens
                for choice, tones in theme_colors.ICON_DUO.items():
                    for surface in ('window', 'panel', 'view', 'card'):
                        layer = over(tones['dark' if dark else 'light'], t[surface], theme_colors.ICON_DUO_OPACITY)
                        with self.subTest(backgrounds=backgrounds, dark=dark, choice=choice, surface=surface):
                            self.assertGreaterEqual(theme_colors.contrast(layer, t[surface]), 1.2)
                            self.assertLess(theme_colors.contrast(layer, t[surface]), 2.0, 'soft, not a second ink')
                            self.assertGreaterEqual(theme_colors.contrast(t['text'], layer), 4.5)

    def test_the_soft_stroke_is_readable_and_apart_from_the_disabled_grey(self):
        # the stroke (iconInk) at 4.5:1 or more on every background and over its own second layer, 2.5:1 from the
        # disabled grey; "full" is the text, "soft" the default
        self.assertEqual(theme_colors.ICON_INKS[0], 'soft')
        for backgrounds in theme_colors.BACKGROUNDS:
            for dark in (False, True):
                t = theme_colors.derive(theme_colors.seed_for('indigo'), dark, backgrounds).tokens
                for choice in theme_colors.ICON_DUO:
                    self.assertEqual(theme_colors.icon_ink('full', choice, dark, t['text']), t['text'])
                    ink = theme_colors.icon_ink('soft', choice, dark, t['text'])
                    duo = theme_colors.ICON_DUO[choice]['dark' if dark else 'light']
                    for surface in ('window', 'panel', 'view', 'card'):
                        with self.subTest(backgrounds=backgrounds, dark=dark, choice=choice, surface=surface):
                            self.assertGreaterEqual(theme_colors.contrast(ink, t[surface]), 4.5)
                            layer = over(duo, t[surface], theme_colors.ICON_DUO_OPACITY)
                            self.assertGreaterEqual(theme_colors.contrast(ink, layer), 4.5)
                    self.assertGreaterEqual(theme_colors.contrast(ink, theme_colors.faded_text(t)), 2.5)

    def test_the_defaults_are_the_thin_stroke_and_the_greys_of_sheet_r02(self):
        # Daniel 22/11/2026: Light everywhere; warm grey in the light theme, neutral grey in the dark theme
        self.assertEqual(icons.DEFAULTS, {'iconStroke': 'light', 'iconInk': 'soft', 'iconDuo': 'neutral'})
        self.assertEqual(theme_colors.ICON_INK['neutral'], {'light': '#544f48', 'dark': '#c9c9c9'})
        self.assertEqual(theme_colors.ICON_DUO['neutral'], {'light': '#b0a99e', 'dark': '#626262'})
        self.assertEqual(theme_colors.ICON_DUO_OPACITY, 0.3)
        tokens = _setup.shared('gui.casa.tokens')
        scaffold = _setup.shared('gui.casa.scaffold')
        for module in (tokens, scaffold):
            text = Path(module.__file__).read_text(encoding='utf8')
            self.assertNotIn("'iconStroke': '", text, 'the defaults come from icons.DEFAULTS only')

    def test_no_control_paints_its_icons_in_the_text_colour(self):
        # Daniel 23/11/2026 (the worker of Meridiana): every icon of the kit takes the soft stroke, Theme.colors.icon_ink
        # (Icon's own colour), the buttons and the bar's commands too, also when on or pressed
        for path in CASA.rglob('*.qml'):
            text = path.read_text(encoding='utf8')
            for block in re.findall(r'\bIcon \{[^{}]*\}', text):
                with self.subTest(file=path.name):
                    self.assertNotIn('Theme.colors.text', block)

    def test_no_lucide_left(self):
        root = CASA.parents[3]
        for path in [*CASA.rglob('*.py'), *CASA.rglob('*.json'), *CASA.rglob('*.toml')]:
            self.assertNotIn('lucide', path.read_text(encoding='utf8').lower(), path)
        for path in CASA.rglob('*.qml'):
            code = [line for line in path.read_text(encoding='utf8').splitlines() if not line.lstrip().startswith('//')]
            self.assertNotIn('lucide', '\n'.join(code).lower(), path)
        inventory = json.loads((root / 'kit-sources.json').read_text(encoding='utf8'))['casa_provenance']['files']
        self.assertFalse([r['file'] for r in inventory if re.search('lucide', r['file'] + r['origin']['file'], re.IGNORECASE)])
        # the line in About is the app's: tests/test_sample.py in the model


if __name__ == '__main__':
    unittest.main()
