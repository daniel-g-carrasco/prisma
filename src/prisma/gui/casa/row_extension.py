# SPDX-License-Identifier: GPL-3.0-or-later
"""Quick row heights: lazy natural measurements and local transient heights."""
import time

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QObject,
    QVariantAnimation,
    Signal,
    Slot,
)
from PySide6.QtGui import QFont, QFontMetricsF, QTextLayout, QTextOption

from .style.design import Motion
from .surface import release_when_destroyed

CELL_LINES = 14
# Bound shaping and cache keys even for a single paragraph with no breaks.
PREVIEW_CHARS = 8192


def wrapped_preview(text, width, font, lines, *, words=False):
    """Measure and paint the same prefix. QTextLine offsets are UTF-16, even in Python."""
    width = max(1, width)
    layout = QTextLayout(text.replace('\n', '\u2028'), font)
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    layout.setTextOption(option)
    layout.beginLayout()
    height = 0
    try:
        for index in range(lines):
            line = layout.createLine()
            if not line.isValid():
                return text, height
            line.setLineWidth(width)
            end = line.textStart() + line.textLength()
            # QQuickText ignores the empty line after a terminal newline.
            if index and not line.textLength():
                return text, height
            height += line.height()
        if not layout.createLine().isValid():
            return text, height
        units = text.encode('utf-16-le')
        if end == len(units) // 2:
            return text, height
        start = line.textStart()
        metrics = QFontMetricsF(font)
        while end > start:
            tail = units[2*start:2*end].decode('utf-16-le').rstrip()
            if metrics.horizontalAdvance(tail + '…') <= width:
                break
            end = layout.previousCursorPosition(end)
        # Trim only the last line: blank lines before it are real positions
        # in the editor. Moving the ellipsis to a full previous line can wrap it.
        prefix = units[:2*start].decode('utf-16-le')
        result = prefix + units[2*start:2*end].decode('utf-16-le').rstrip()
        if words and result and not result[-1].isspace() and not text[len(result):len(result)+1].isspace():
            # A single long token still gets a grapheme-safe cut.
            split = result.rsplit(None, 1)
            if len(split) == 2:
                result = split[0]
        return result + '…', height
    finally:
        layout.endLayout()


class RowExtension(QObject):
    changed = Signal()
    finished = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        release_when_destroyed(self)
        self.natural = {}
        self.heights = {}
        self.targets = {}
        self.starts = {}
        self.slow = False
        self._growing = False
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(Motion.FAST)
        self.animation.setEasingCurve(QEasingCurve.Type[Motion.EASE])
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.valueChanged.connect(self._frame)
        self.animation.finished.connect(self.finish)

    @property
    def running(self):
        return self.animation.state() == QVariantAnimation.State.Running

    busy = Property(bool, lambda self: self.running, notify=changed)
    heightsMap = Property('QVariantMap', lambda self: self.heights, notify=changed)

    @Slot('QVariantMap', 'QVariantMap', bool, float)
    def startTransition(self, starts, targets, reduced, cost):
        self.transition(starts, targets, reduced, cost)

    @Slot('QVariantMap', 'QVariantMap')
    def grow(self, starts, targets):
        # Manual disclosure, unlike reflow, must not inherit a previous frame's cost.
        self.transition(starts, targets, growing=True)

    @Slot()
    def invalidate(self):
        self.finish()
        self.natural.clear()
        self.heights.clear()
        self.targets.clear()
        self.starts.clear()
        self.changed.emit()

    @Slot('QStringList')
    def discard(self, keys):
        """Drop transitions for changed rows. Text measurements are keyed by their actual contents."""
        changed = False
        for key in keys:
            changed |= self.heights.pop(key, None) is not None
            self.starts.pop(key, None)
            self.targets.pop(key, None)
        if changed:
            self.changed.emit()

    def transition(self, starts, targets, reduced=False, cost_ms=0, *, growing=False):
        self.animation.stop()
        self._growing = growing
        self.starts = starts if growing else {key: self.heights.get(key, value) for key, value in starts.items()}
        self.targets = targets.copy()
        if reduced or (not growing and (self.slow or cost_ms > 16)) or self.starts == self.targets:
            self.finish()
        else:
            self.animation.start()
            # the first frame already has the start heights: a row that comes is not drawn whole before it grows.
            # Not timed: that layout makes the new rows' cells, which the change costs with or without the motion
            self.heights = {k: self.starts.get(k, v) for k, v in self.targets.items()}
            self.changed.emit()

    def _frame(self, progress):
        start = time.perf_counter()
        self.heights = {k: self.starts.get(k, v) + (v-self.starts.get(k, v))*progress for k, v in self.targets.items()}
        self.changed.emit()
        if not self._growing and (time.perf_counter()-start)*1000 > 16:
            self.slow = True
            self.finish()

    @Slot()
    def finish(self):
        self.animation.stop()
        self.heights = self.targets.copy()
        self.changed.emit()
        self.finished.emit()

    @Slot(float)
    def observe_cost(self, milliseconds):
        if milliseconds > 16:
            self.slow = True
            self.finish()

    def _preview(self, text, width, font, dpr):
        prefix = text[:PREVIEW_CHARS]
        key = (prefix, font.toString(), dpr, round(width, 2))
        if key not in self.natural:
            if len(self.natural) >= 1024:
                self.natural.clear()
            preview, height = wrapped_preview(prefix, width, font, CELL_LINES)
            if preview != prefix:
                # The ellipsis can change the fallback font and line heights of the whole run.
                _, height = wrapped_preview(preview, width, font, CELL_LINES)
            self.natural[key] = preview, height
        return self.natural[key]

    @Slot(str, float, QFont, float, result=str)
    def preview(self, text, width, font, dpr):
        return self._preview(text, width, font, dpr)[0]

    @Slot(str, float, QFont, float, result=float)
    def measure(self, text, width, font, dpr):
        return self._preview(text, width, font, dpr)[1] + 8
