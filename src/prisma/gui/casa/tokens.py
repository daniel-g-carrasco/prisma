# SPDX-License-Identifier: GPL-3.0-or-later
"""Reactive QML projection of the existing design scales, colours and shipped fonts.

Each engine owns its theme. No Widgets palette, font or design scale is mutated.
Eight-digit CSS colours are converted to QColor's alpha-first order at this boundary.
"""
from __future__ import annotations

import gettext
import html
import math
import re
import sys
from pathlib import Path

from PySide6.QtCore import Property, QEasingCurve, QObject, Qt, Signal, Slot
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QPalette,
    QTextDocument,
)

from . import translator
from .row_extension import wrapped_preview
from .style import design, icons, theme_colors
from .style.theme import FONTS, SystemAccent, _font_families, mono_font_family


class _Plain:
    """A translate(text) function as a catalogue: no context, the English plural by the number."""
    def __init__(self, translate):
        self.gettext = translate

    def pgettext(self, context, message):
        return self.gettext(message)

    def ngettext(self, singular, plural, n):
        return self.gettext(singular if n == 1 else plural)


def _constants(cls):
    return {name: value for name, value in vars(cls).items() if name.isupper()}


def _qt_colors(value):
    if isinstance(value, dict):
        return {key: _qt_colors(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_qt_colors(item) for item in value]
    return theme_colors.qt_hex(value) if isinstance(value, str) and value.startswith('#') else value


class ThemeTokens(QObject):
    """The shared theme, configured atomically and notified once per real change."""

    changed = Signal()

    def __init__(self, options=None, parent=None, *, resources, translate, scales=None):
        super().__init__(parent)
        self._resources = resources
        self._translate = translate
        self._scales = scales or {}
        # a QCoreApplication is not enough: QGuiApplication.palette() on one ends the process with an access violation
        # (07/11/2026: a Quick test after a module that had made a QCoreApplication, 10 times out of 10), a clear error
        if not isinstance(QGuiApplication.instance(), QGuiApplication):
            raise RuntimeError('ThemeTokens requires a QGuiApplication, not '  # noqa: TRY004 (source API)
                               + type(QGuiApplication.instance()).__name__)
        self._options = {'theme': 'light', 'accent': 'indigo', 'backgrounds': 'meridiana', 'font': 'plex',
                             'textSize': 'medium', 'reducedMotion': False, 'edgeFades': 'shadow', 'density': 'normal',
                             # Daniel 21/11/2026: the animations of a change of phase (the tab's outline sliding, the
                             # pages and cards fading in and out), off by default; the same key in Meridiana
                             'phaseMotion': False, **icons.DEFAULTS}
        self._revision = 0
        self._veils = {}                                      # R586 (c), veil()
        self._system = SystemAccent.of(QGuiApplication.instance())
        self._system.changed.connect(self._system_changed)
        self._build()
        if options:
            self.configure(options)
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._system_changed)
        QGuiApplication.instance().paletteChanged.connect(self._system_changed)

    def _build(self):
        o = self._options
        self._dark = (QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
                      if o['theme'] == 'system' else o['theme'] == 'dark')
        # Quick does not replace the application palette: on Windows it remains the
        # live platform palette. Linux uses the portal reader and its change signal.
        system_accent = (QGuiApplication.palette().color(QPalette.ColorRole.Highlight).name()
                         if sys.platform == 'win32' else self._system.value)
        seed = theme_colors.seed_for(o['accent'], system_accent)
        tokens = theme_colors.derive(seed, self._dark, o['backgrounds']).tokens
        tokens['icon_duo'] = theme_colors.icon_duo(o['iconDuo'], self._dark)
        tokens['icon_ink'] = theme_colors.icon_ink(o['iconInk'], o['iconDuo'], self._dark, tokens['text'])
        self._colors = _qt_colors(tokens)
        self._maps = {name.lower(): _constants(getattr(design, name))
                      for name in ('Space', 'Radius', 'Type', 'Size', 'Line', 'Motion', 'Layout', 'Bar', 'Icon',
                                   'Stack', 'Highlight', 'Annotation')}
        for section, values in self._scales.items():
            if section in self._maps:
                if values.keys() - self._maps[section].keys():
                    raise ValueError('Unknown scale names in ' + section)
                self._maps[section].update(values)
        self._maps['icon'].update(STROKE=o['iconStroke'], LIGHT_FROM=icons.LIGHT_FROM, LIGHT_MIN_DPR=icons.LIGHT_MIN_DPR)   # docs/30-icone.md
        # the curves are names in design.Motion (it has no Qt): the Quick reads the numbers of its Easing.* (F4)
        for name, value in self._maps['motion'].items():
            if name.startswith('EASE'):
                self._maps['motion'][name] = QEasingCurve.Type[value].value
        # Read the current Widgets scale, subtract its offset and apply this engine's.
        delta = design.TEXT_SIZES[o['textSize']] - design.TEXT_SIZES[design.text_size()]
        for name in ('TINY', 'CAPTION', 'SMALL', 'BODY', 'TITLE', 'HEADING', 'DISPLAY', 'CONTROL', 'MICRO'):
            self._maps['type'][name] += delta
        self._maps['annotation']['LABEL_SIZE'] += delta
        self._maps['type']['SCALE'] = tuple(size + delta for size in design.Type.SCALE)
        self._text = {style.name: {'size': style.size + delta, 'weight': style.weight,
                                      'tone': style.tone, 'caps': style.caps} for style in design.Text.ALL}
        self._text['button'] = self._text['strong'].copy()
        if o['reducedMotion']:
            for name in ('FAST', 'QUICK', 'NORMAL', 'SLOW', 'CAREFUL', 'TYPING_MS', 'TYPING_MAX_MS'):
                self._maps['motion'][name] = 0
            for name in ('SETTLE', 'FADE'):
                self._maps['highlight'][name] = 0
        family, tight = _font_families(o['font'], self._resources)
        self._family = family or QGuiApplication.font().family()
        self._bar_family = tight or self._family
        self._mono_family = mono_font_family(self._resources.fonts)
        self._tokens = {k: v for k, v in self._colors.items() if isinstance(v, str)}
        self._tokens.update({'plan_' + k: v for k, v in self._colors['plan'].items()})
        self._tokens.update(body=self._text['body']['size'], title=self._text['title']['size'],
                            caption=self._text['caption']['size'], heading=self._text['heading']['size'],
                            control=design.Size.CONTROL, tab=design.Size.TAB, cardRadius=design.Radius.CARD,
                            radius=design.Radius.CONTROL, inset=design.Line.TEXT_INSET, gap=design.Space.M,
                            small=design.Space.XS, pad=design.Space.L, panelMin=design.Size.PANEL_MIN,
                            motion=self._maps['motion']['NORMAL'], hair=design.Line.HAIR, focus=design.Line.FOCUS)

    def _system_changed(self, *_args):
        if self._options['theme'] == 'system' or self._options['accent'] == 'system':
            before = self._colors
            self._build()
            if self._colors != before:
                self._revision += 1
                self.changed.emit()

    @Slot('QVariantMap')
    def configure(self, options):
        """Accept only known valid options; an invalid update leaves the theme intact."""
        options = dict(options)
        for old, new in (('text_size', 'textSize'), ('reduced_motion', 'reducedMotion')):
            if old in options:
                options[new] = options.pop(old)
        if 'dark' in options:
            if not isinstance(options['dark'], bool):
                raise ValueError('dark must be a boolean')
            options['theme'] = 'dark' if options.pop('dark') else 'light'
        unknown = options.keys() - self._options.keys()
        if unknown:
            raise ValueError(f'Unknown theme options: {sorted(unknown)}')
        next_options = self._options | options
        choices = {'theme': ('light', 'dark', 'system'), 'backgrounds': theme_colors.BACKGROUNDS,
                   'font': FONTS, 'textSize': design.TEXT_SIZES, 'edgeFades': ('dissolve', 'shadow'),
                   'density': design.Rows.DENSITIES, 'iconDuo': tuple(theme_colors.ICON_DUO),
                   'iconInk': theme_colors.ICON_INKS, 'iconStroke': icons.STROKES}
        for name, allowed in choices.items():
            if next_options[name] not in allowed:
                raise ValueError(f'Invalid {name}: {next_options[name]!r}')
        accent = next_options['accent']
        if not isinstance(accent, str) or (accent not in theme_colors.PRESETS and accent != 'system'
                                          and re.fullmatch(r'#[0-9a-fA-F]{6}', accent) is None):
            raise ValueError(f'Invalid accent: {accent!r}')
        for name in ('reducedMotion', 'phaseMotion'):
            if not isinstance(next_options[name], bool):
                raise ValueError(f'{name} must be a boolean')  # noqa: TRY004 (source validation API)
        if next_options == self._options:
            return
        self._options = next_options
        self._build()
        self._revision += 1
        self.changed.emit()

    # R586 (c): FrameTheme uses the strongest visible contribution for this owner, as the Quick overlay does.
    veiled = Signal(QObject)

    @Slot(QObject, QObject, QColor)
    def veil(self, window, source, colour):
        if window is None or source is None:
            return
        previous = self.veil_colour(window)
        if colour.alphaF() > 0:
            self._veils.setdefault(window, {})[source] = QColor(colour)
        elif window in self._veils:
            contributions = self._veils[window]
            contributions.pop(source, None)
            if not contributions:
                del self._veils[window]
        if self.veil_colour(window) != previous:
            self.veiled.emit(window)

    def veil_colour(self, window):
        """The current veil colour of this owner, or None when its overlay is clear."""
        return max(self._veils.get(window, {}).values(), key=QColor.alphaF, default=None)

    @Slot(str, str, bool, result='QVariantMap')
    def measureText(self, text, style='body', condensed=False):
        """Single-line advance and font metrics in logical pixels, with the style's caps."""
        if style not in self._text:
            raise ValueError(f'Unknown text style: {style!r}')
        spec = self._text[style]
        font = QFont(self._bar_family if condensed else self._family)
        font.setPixelSize(spec['size'])
        font.setWeight(QFont.Weight(spec['weight']))
        if spec['caps']:
            font.setCapitalization(QFont.Capitalization.AllUppercase)
            font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + design.Type.LETTER_SPACING)
        metrics = QFontMetricsF(font)
        return {'width': metrics.horizontalAdvance(text), 'height': metrics.height(),
                    'ascent': metrics.ascent(), 'descent': metrics.descent()}

    @Slot(str, float, str, bool, result='QVariantMap')
    def textBlockInk(self, text, width, style, condensed):
        """First/last line ink relative to the first baseline, using Qt's actual word wrapping.

        A descender on an intermediate line must not lower the last line's ink bounds.
        """
        from PySide6.QtGui import QPainterPath, QTextLayout, QTextOption
        spec = self._text[style]
        font = QFont(self._bar_family if condensed else self._family)
        font.setPixelSize(spec['size'])
        font.setWeight(QFont.Weight(spec['weight']))
        if spec['caps']:
            font.setCapitalization(QFont.Capitalization.AllUppercase)
            font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + design.Type.LETTER_SPACING)
        layout = QTextLayout(text.replace('\n', '\u2028'), font)
        option = QTextOption()
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        layout.setTextOption(option)
        layout.beginLayout()
        units = text.encode('utf-16-le')  # QTextLine indexes UTF-16 units, not Python's Unicode code points.
        lines, y = [], 0.0
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(max(1.0, width))
            start = line.textStart()
            part = units[2 * start:2 * (start + line.textLength())].decode('utf-16-le').strip()
            path = QPainterPath()
            path.addText(0, y, font, part)
            lines.append(path.boundingRect())
            y += line.height()
        layout.endLayout()
        return {'top': lines[0].top() if lines else 0.0, 'bottom': lines[-1].bottom() if lines else 0.0,
                    'firstBottom': lines[0].bottom() if lines else 0.0}

    @Slot(str, float, float, str, result='QVariantMap')
    def tooltipLayout(self, text, room_width, room_height, heading):
        from .style.popups import TIP_WIDTH
        width = max(1, min(TIP_WIDTH, int(room_width)))
        height = max(1, int(room_height))
        key = (text, heading, width, height, self._colors['text'], self._colors['card'])
        kept = getattr(self, '_tooltip_layouts', None)
        if kept is None:
            kept = self._tooltip_layouts = {}
        if key not in kept:
            if len(kept) >= 512:
                kept.clear()
            kept[key] = self._tooltip_layout(text, heading, width, height)
        return dict(kept[key])

    def _tooltip_layout(self, text, heading, width, height):
        from .style.popups import tip_html
        font = QFont(self._family)
        font.setPixelSize(self._text['body']['size'])
        document = QTextDocument()
        document.setDefaultFont(font)
        document.setDocumentMargin(0)
        across, down = 2 * design.Space.M, 2 * design.Space.S
        room = max(1, width - across)
        document.setTextWidth(room)

        def rich_lines(value):
            return html.escape(value).replace('\n', '<br/>')

        # Reserve the complete heading before budgeting body lines. Keep normal
        # command tips (including shortcuts and rich text) as the theme made them.
        head = ''
        available = height - down
        if heading:
            head = '<b>' + rich_lines(heading) + '</b>'
            document.setHtml(head)
            available -= math.ceil(document.size().height())
            if text:
                head += '<br/>'
        rich = tip_html(text, self._colors['text'], self._colors['card']) if text else ''
        document.setHtml(rich)
        lines = min(12, int(available / QFontMetricsF(font).lineSpacing()))
        if rich and (document.size().height() > available or document.lineCount() > lines):
            plain = document.toPlainText()
            # Fallback fonts (e.g. emoji) can be taller than a line of body text.
            while lines > 0:
                body, _ = wrapped_preview(plain, room, font, lines, words=True)
                rich = rich_lines(body)
                document.setHtml(rich)
                if document.size().height() <= available and document.lineCount() <= lines:
                    break
                lines -= 1
            else:
                rich = ''
        if head:
            rich = head + rich
            document.setHtml(rich)
        return {'html': rich, 'width': min(width, math.ceil(document.idealWidth()) + across),
                'height': min(height, math.ceil(document.size().height()) + down)}

    @Slot(str, str, result='QVariantMap')
    def countPill(self, level, text):
        from .style.status_pill import size_hint, tints
        font = QFont(self._family)
        font.setPixelSize(self._maps['annotation']['LABEL_SIZE'])
        font.setWeight(QFont.Weight(self._maps['annotation']['WEIGHT']))
        colours = {key: [c.name() for c in pair] for key, pair in tints(level, self._colors, self._dark).items()}
        return colours | {'width': size_hint(text, font, design.Size.CHIP, reserve='88').width()}

    @Slot(str, float, int, result='QVariantMap')
    def glyphAxis(self, text, size, weight):
        """Where a sign's ink stands, from the font's outline, in pixels from the pen's origin on the baseline: `axis`
        the middle of its lowest separate piece (the dot of «?» or «!»), `top` and `bottom` its ink's edges (R596:
        HelpMark centres the «?» by its dot and its ink, not by its advance and its line box)."""
        from PySide6.QtGui import QPainterPath
        font = QFont(self._family)
        font.setPixelSize(max(1, round(size)))
        font.setWeight(QFont.Weight(weight))
        path = QPainterPath()
        path.addText(0, 0, font, text)
        pieces = [polygon.boundingRect() for polygon in path.toSubpathPolygons() if polygon.size() > 2]
        if not pieces:
            return {'axis': QFontMetricsF(font).horizontalAdvance(text) / 2, 'top': 0.0, 'bottom': 0.0}
        lowest = max(pieces, key=lambda r: r.center().y())
        box = path.boundingRect()
        return {'axis': lowest.center().x(), 'top': box.top(), 'bottom': box.bottom()}

    @Slot(str, result=str)
    def translate(self, message):
        return self._translate(message)

    @Slot(str, str, int, result=str)
    def translateWith(self, message, disambiguation, n):
        """Theme.tr(text, context) and Theme.tr(one, many, n): the forms of qsTr (translator.py), on Casa's
        catalogue; the number takes the place of %n."""
        owner = getattr(self._translate, '__self__', None)
        catalogue = owner if isinstance(owner, gettext.NullTranslations) else _Plain(self._translate)
        text = translator.message(catalogue, message, disambiguation, n)
        return text.replace('%n', str(n)) if n >= 0 else text

    def set_translator(self, translate):
        """Replace this engine's Casa catalogue; app translations stay host-owned."""
        if not callable(translate):
            raise TypeError('translate must be callable')
        self._translate = translate
        self._revision += 1
        self.changed.emit()

    disabledText = Property(str, lambda self: theme_colors.faded_text(self._colors), notify=changed)
    colors = Property('QVariantMap', lambda self: self._colors, notify=changed)
    status = Property('QVariantMap', lambda self: dict(theme_colors.STATUS), constant=True)
    options = Property('QVariantMap', lambda self: dict(self._options), notify=changed)
    space = Property('QVariantMap', lambda self: self._maps['space'], notify=changed)
    radius = Property('QVariantMap', lambda self: self._maps['radius'], notify=changed)
    type = Property('QVariantMap', lambda self: self._maps['type'], notify=changed)
    size = Property('QVariantMap', lambda self: self._maps['size'], notify=changed)
    line = Property('QVariantMap', lambda self: self._maps['line'], notify=changed)
    motion = Property('QVariantMap', lambda self: self._maps['motion'], notify=changed)
    layout = Property('QVariantMap', lambda self: self._maps['layout'], notify=changed)
    bar = Property('QVariantMap', lambda self: self._maps['bar'], notify=changed)
    icon = Property('QVariantMap', lambda self: self._maps['icon'], notify=changed)
    stack = Property('QVariantMap', lambda self: self._maps['stack'], notify=changed)     # R616: design.Stack
    highlight = Property('QVariantMap', lambda self: self._maps['highlight'], notify=changed)   # R617: design.Highlight
    annotation = Property('QVariantMap', lambda self: self._maps['annotation'], notify=changed)
    text = Property('QVariantMap', lambda self: self._text, notify=changed)
    # R643: the drawings of the signs shared with the report (app/interface/north_sign.py): one source, no Qt
    tokens =Property('QVariantMap', lambda self: self._tokens, notify=changed)
    fontFamily = Property(str, lambda self: self._family, notify=changed)
    barFontFamily = Property(str, lambda self: self._bar_family, notify=changed)
    monoFontFamily = Property(str, lambda self: self._mono_family, constant=True)
    dark = Property(bool, lambda self: self._dark, notify=changed)
    reducedMotion = Property(bool, lambda self: self._options['reducedMotion'], notify=changed)
    # the change of phase animated: chosen in the appearance and never with the system's reduced motion
    phaseMotion = Property(bool, lambda self: self._options['phaseMotion'] and not self._options['reducedMotion'],
                           notify=changed)
    textSize = Property(str, lambda self: self._options['textSize'], notify=changed)
    # the density of the trees and lists (design.Rows), a choice of who uses the program
    density = Property(str, lambda self: self._options['density'], notify=changed)
    rowAir = Property(float, lambda self: getattr(design.Rows, self._options['density'].upper()), notify=changed)
    revision = Property(int, lambda self: self._revision, notify=changed)


def install_theme(engine, theme=None, *, resources, translate, scales=None) -> ThemeTokens:
    """Install before loading QML. Repeated installation keeps the engine's provider alive."""
    existing = getattr(engine, '_casa_theme_tokens', None)
    if existing is not None:
        if theme is not None and theme is not existing:
            if isinstance(theme, ThemeTokens):
                raise ValueError('This engine already owns a different theme')
            existing.configure(theme)
        return existing
    provider = theme if isinstance(theme, ThemeTokens) else ThemeTokens(theme, engine, resources=resources, translate=translate, scales=scales)
    owner = getattr(provider, '_installed_engine', None)
    if owner is not None and owner is not engine:
        raise ValueError('A theme provider belongs to one QML engine')
    provider._installed_engine = engine
    engine.addImportPath(str(Path(__file__).parent / 'qml'))
    engine.rootContext().setContextProperty('_casa_tokens', provider)
    # Context properties do not take ownership; retain even an externally owned provider.
    engine._casa_theme_tokens = provider
    return provider
