# SPDX-License-Identifier: GPL-3.0-or-later
"""The border of a panel stays exactly under the point taken (Daniel 21/11/2026, a recording of Quotario: «in alcuni
casi, nel ridimensionamento, il puntatore non segue la linea (o al contrario)»): at every step of the gesture, forward,
back, past a limit and back again, the gap between the pointer and the border is 0 px, except at a limit, where the
border stops and starts again only when the pointer comes back over it; the pointer's sign is the resizing one for the
whole gesture. The left border (horizontal moves) and the bottom one (vertical moves), with the system's gestures in a
real window (CASA_COLLAUDO=1) and QTest's offscreen."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPoint, Qt, QUrl

from . import _pointer as gesture
from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'panel.qml'))
PANELS = [{'id': 'project', 'title': 'Synthetic tree', 'source': PAGE},
          {'id': 'checks', 'title': 'Synthetic description', 'source': PAGE}]


def wait(seconds=0.3):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


class BorderFollowsTests(WorkbenchFixture, unittest.TestCase):
    def open(self):
        _ctl, window, _ = self.make(extra_services={'panels': PANELS, 'layout_pins': {'checks_open': True}})
        # the whole window on its screen: a pointer sent past the screen's edge is held there by Windows, and its
        # events come with a false place (21/11/2026, a 1536 x 864 secondary screen)
        window.resize(1400, 900)
        if APP.platformName() != 'offscreen':
            area = window.screen().availableGeometry()
            window.resize(min(1400, area.width() - 40), min(900, area.height() - 80))
            window.setPosition(area.left() + 20, area.top() + 40)
        wait(1.5)
        return window

    def sweep(self, window, name, axis, path):
        """Drags the handle `name` along `path` (offsets from the point taken, on `axis`); returns, for each step, the
        pointer, the border (the handle's middle line plus the offset taken) and the cursor under the pointer."""
        items = {i.objectName(): i for i in walk(window.contentItem())}
        handle = items[name]

        def line():
            middle = handle.mapToScene(handle.boundingRect().center())
            return middle.x() if axis == 'x' else middle.y()
        centre = handle.mapToScene(handle.boundingRect().center()).toPoint()
        taken = centre + (QPoint(0, 1) if axis == 'x' else QPoint(1, 0))      # a little off the middle, as a hand does
        grip = (taken.x() if axis == 'x' else taken.y()) - line()
        gesture.press(window, taken)
        steps = []
        for offset in path:
            point = taken + (QPoint(offset, 0) if axis == 'x' else QPoint(0, offset))
            # inside the window: the limits come before its edges
            point = QPoint(max(8, min(window.width() - 8, point.x())), max(8, min(window.height() - 8, point.y())))
            gesture.move(window, point)
            wait(0.05)
            pointer = point.x() if axis == 'x' else point.y()
            steps.append((pointer, line() + grip, self.cursor(window)))
        gesture.release(window, point)
        wait()
        return steps

    def cursor(self, window):
        shape = window.cursor().shape()
        override = APP.overrideCursor()
        return override.shape() if override else shape

    def check(self, steps, sign):
        """At each step: the border under the pointer, or held at a limit (the furthest the border went that way) with
        the pointer past it."""
        low = min(border for _p, border, _c in steps)
        high = max(border for _p, border, _c in steps)
        gaps = []
        for pointer, border, _shape in steps:
            expected = min(high, max(low, pointer))
            gaps.append(round(border - expected, 1))
        worst = max(range(len(gaps)), key=lambda i: abs(gaps[i]))
        near = [(i, steps[i][0], round(steps[i][1], 1), gaps[i]) for i in range(max(0, worst - 4), min(len(steps), worst + 4))]
        self.assertLessEqual(abs(gaps[worst]), 0.5, f'gap between border and pointer, the worst step and its neighbours '
                             f'(step, pointer, border, gap): {near}; limits {round(low, 1)}, {round(high, 1)}')
        self.assertTrue(any(p < low - 20 for p, _b, _c in steps) and any(p > high + 20 for p, _b, _c in steps),
                        f'the gesture goes past both limits and comes back: pointer {min(p for p, _b, _c in steps)}-{max(p for p, _b, _c in steps)}, border {round(low)}-{round(high)}')
        shapes = [int(c.value) if hasattr(c, 'value') else int(c) for _p, _b, c in steps]
        self.assertEqual(set(shapes), {int(sign.value)}, f'the resizing sign at every step: {shapes}')
        return gaps

    def test_the_left_border(self):
        window = self.open()
        # past the right limit (the page's least width) and the left one (the panel's), inside the window
        out = list(range(20, 720, 20)) + list(range(700, -260, -25)) + list(range(-260, 41, 30))
        steps = self.sweep(window, 'leftResizeHandle', 'x', out)
        self.check(steps, Qt.CursorShape.SplitHCursor)

    def test_the_bottom_border(self):
        window = self.open()
        out = list(range(-15, -500, -15)) + list(range(-500, 260, 20)) + list(range(260, -41, -25))
        steps = self.sweep(window, 'bottomResizeHandle', 'y', out)
        self.check(steps, Qt.CursorShape.SplitVCursor)


    def test_the_next_gesture_starts_from_the_border_shown(self):
        """Past a limit the border stays there; the next gesture starts from where it is shown, not from the size asked
        beyond the limit (21/11/2026, Quotario's Description: dragged up past its largest size, then down, the border
        stood still until the pointer had made up the difference, then came away from it)."""
        window = self.open()
        self.sweep(window, 'bottomResizeHandle', 'y', list(range(-20, -600, -20)))
        steps = self.sweep(window, 'bottomResizeHandle', 'y', list(range(10, 160, 10)))
        self.check_follows(steps)
        self.sweep(window, 'leftResizeHandle', 'x', list(range(20, 900, 20)))
        steps = self.sweep(window, 'leftResizeHandle', 'x', list(range(-10, -120, -10)))
        self.check_follows(steps)

    def check_follows(self, steps):
        gaps = [round(border - pointer, 1) for pointer, border, _c in steps]
        self.assertLessEqual(max(abs(g) for g in gaps), 0.5, f'the border from the first step: {gaps}')


if __name__ == '__main__':
    unittest.main()
