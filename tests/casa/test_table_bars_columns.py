# SPDX-License-Identifier: GPL-3.0-or-later
"""The DataTable's scroll bars (there, GNOME's three states) and its column edge (it follows the pointer, in time)."""
import json
import os
import statistics
import subprocess
import sys
import time
import unittest
from pathlib import Path

import _setup  # noqa: F401
from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from ._surface_probe import until
from .table_fixtures import TableScene

TESTS = Path(__file__).resolve().parents[1]


def luminance(color):
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * channel(color.red()) + 0.7152 * channel(color.green()) + 0.0722 * channel(color.blue())


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def named(root, name):
    stack = [root]
    while stack:
        item = stack.pop()
        if item.objectName() == name:
            return item
        stack.extend(item.childItems())
    return None


def thumb_of(bar):
    return bar.property('contentItem')


def scene_box(item):
    p = item.mapToScene(QPointF(0, 0))
    return p.x(), p.y(), item.width(), item.height()


class ScrollBarsOfTheTable(unittest.TestCase):
    def bars(self, s):
        return s.root.findChild(QObject, 'dataVerticalBar'), s.root.findChild(QObject, 'dataHorizontalBar')

    def measure(self, s, bar):
        """The thumb's colour in the window against the ground beside it, and its width across the bar."""
        image = s.window.grabWindow()
        ratio = image.width() / s.window.width()
        x, y, w, h = scene_box(thumb_of(bar))
        vertical = bar.property('orientation') == Qt.Orientation.Vertical
        cx, cy = x + w / 2, y + h / 2
        inside = image.pixelColor(int(cx * ratio), int(cy * ratio))
        if vertical:
            beside = image.pixelColor(int((x - 3) * ratio), int(cy * ratio))
        else:
            beside = image.pixelColor(int(cx * ratio), int((y - 3) * ratio))
        return inside, beside, (w if vertical else h)

    def test_a_table_that_scrolls_has_both_bars_visible_in_both_themes(self):
        for theme in ('light', 'dark'):
            with self.subTest(theme=theme):
                s = TableScene(False, options={'theme': theme})
                try:
                    s.root.setWidth(700)
                    s.wait()
                    vertical, horizontal = self.bars(s)
                    view = s.root.property('view')
                    for bar, along in ((vertical, view.height()), (horizontal, view.width())):
                        self.assertTrue(bar.isVisible())
                        self.assertLess(bar.property('size'), 1)
                        length = bar.height() if bar is vertical else bar.width()
                        self.assertAlmostEqual(length, along, delta=1, msg='the bar runs along the whole view')
                        if bar is horizontal:
                            # under the rows, not over the last one (Daniel 20/11/2026)
                            foot = view.mapToScene(QPointF(0, view.height())).y()
                            self.assertGreaterEqual(bar.mapToScene(QPointF(0, 0)).y(), foot - 0.5)
                        inside, beside, across = self.measure(s, bar)
                        self.assertGreaterEqual(across, 4, 'the thumb has a width')
                        self.assertGreaterEqual(contrast(inside, beside), 1.3, (theme, inside.name(), beside.name()))
                finally:
                    s.close()

    def test_gnome_states_thin_wide_with_its_lane_dragged(self):
        s = TableScene(False)
        try:
            vertical, _ = self.bars(s)
            lane = next(c for c in vertical.findChildren(QObject) if c.objectName() == 'scrollLane')
            rest = self.measure(s, vertical)
            self.assertEqual(rest[2], 4)
            self.assertEqual(lane.property('opacity'), 0, 'no lane at rest')
            x, y, w, h = scene_box(thumb_of(vertical))
            QTest.mouseMove(s.window, QPoint(int(x + w / 2), int(y + h + 40)))
            until(lambda: thumb_of(vertical).width() == 8 and lane.property('opacity') == 1)
            s.wait()
            self.assertTrue(vertical.property('hovered'))
            self.assertEqual(self.measure(s, vertical)[2], 8, 'wider under the pointer')
            self.assertEqual(lane.property('opacity'), 1, 'and the whole lane shows')
            self.assertAlmostEqual(lane.height(), vertical.property('availableHeight'), delta=1)
            x, y, w, h = scene_box(thumb_of(vertical))
            grip = QPoint(int(x + w / 2), int(y + h / 2))
            QTest.mouseMove(s.window, grip)
            s.wait()
            hovered = self.measure(s, vertical)[0]
            QTest.mousePress(s.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, grip)
            s.wait()
            self.assertTrue(vertical.property('pressed'))
            dragged = self.measure(s, vertical)[0]
            self.assertGreater(contrast(dragged, rest[1]), contrast(hovered, rest[1]), 'darker while dragged')
            self.assertGreater(contrast(hovered, rest[1]), contrast(rest[0], rest[1]), 'darker under the pointer')
            QTest.mouseRelease(s.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, grip)
            QTest.mouseMove(s.window, QPoint(200, 300))
            until(lambda: thumb_of(vertical).width() == 4 and lane.property('opacity') == 0)
            s.wait()
            self.assertEqual(self.measure(s, vertical)[2], 4, 'thin again')
            self.assertEqual(lane.property('opacity'), 0)
        finally:
            s.close()


EDGE = r'''
import json, os, sys
sys.path[:0] = [os.environ["PROBE_TESTS"]]
import _setup
from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from casa.table_fixtures import TableScene
from casa.test_table_bars_columns import named
s = TableScene(False)
s.root.setWidth(700)
s.wait()
view = s.root.property('view')
view.setProperty('contentX', 120)
s.wait()
def width(key):
    return next(c['width'] for c in s.columns.items if c['key'] == key)
key = sys.argv[1]
heading = named(s.root, 'columnEdge-' + key).parentItem()
def edge_x():
    return heading.mapToScene(QPointF(heading.width(), 0)).x()
start = round(edge_x()) - 1
y = int(heading.mapToScene(QPointF(0, heading.height() / 2)).y())
before = width(key)
minimum = next(c['minimum'] for c in s.columns.allColumns if c['key'] == key)
left = heading.mapToScene(QPointF(0, 0)).x()
QTest.mousePress(s.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(start, y))
offsets, gaps = [7, 19, 37, 52, 30, -15, -60, 25], []
for dx in offsets:
    QTest.mouseMove(s.window, QPoint(start + dx, y))
    s.wait()
    # under the pointer, or at the column's least width while the pointer is past it
    gaps.append(edge_x() - max(start + dx + 1, left + minimum))
after = width(key)
QTest.mouseRelease(s.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(start + offsets[-1], y))
s.wait()
print(json.dumps({'before': before, 'after': after, 'moved': offsets[-1], 'gaps': gaps,
                  'contentX': view.property('contentX')}))
s.close()
'''


def dragged(key, scale):
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR=scale, PROBE_TESTS=str(TESTS))
    done = subprocess.run([sys.executable, '-c', EDGE, key], env=env, capture_output=True, text=True, timeout=180,
                          cwd=str(TESTS), check=False)
    lines = [line for line in done.stdout.splitlines() if line.startswith('{')]
    if done.returncode or not lines:
        raise AssertionError(done.stdout + done.stderr)
    return json.loads(lines[-1])


class ColumnEdgeFollowsThePointer(unittest.TestCase):
    """Daniel 20/11/2026: «il bordo della colonna non segue il movimento del mouse»."""
    def test_drag_by_n_pixels_changes_the_width_by_n_at_three_scales_scrolled(self):
        for scale in ('1', '1.25', '2'):
            for key in ('number1', 'description'):
                with self.subTest(scale=scale, key=key):
                    got = dragged(key, scale)
                    self.assertGreater(got['contentX'], 0, 'the header was scrolled sideways')
                    self.assertAlmostEqual(got['after'] - got['before'], got['moved'], delta=1, msg=got)
                    for gap in got['gaps']:
                        self.assertLessEqual(abs(gap), 1, got)

    def test_past_the_minimum_it_stops_and_starts_again_from_the_right_point(self):
        s = TableScene(False)
        try:
            key = 'number1'
            heading = named(s.root, 'columnEdge-' + key).parentItem()
            start = round(heading.mapToScene(QPointF(heading.width(), 0)).x()) - 1
            minimum = next(c['minimum'] for c in s.columns.allColumns if c['key'] == key)
            left = heading.mapToScene(QPointF(0, 0)).x()
            y = int(heading.mapToScene(QPointF(0, heading.height() / 2)).y())
            QTest.mousePress(s.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(start, y))
            QTest.mouseMove(s.window, QPoint(round(left), y))
            s.wait()
            self.assertEqual(next(c['width'] for c in s.columns.items if c['key'] == key), minimum)
            back = round(left + minimum + 30)
            QTest.mouseMove(s.window, QPoint(back - 1, y))
            s.wait()
            self.assertAlmostEqual(heading.mapToScene(QPointF(heading.width(), 0)).x(), back, delta=1)
            QTest.mouseRelease(s.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(back - 1, y))
        finally:
            s.close()


class ColumnResizeInAFrame(unittest.TestCase):
    """One step of a column drag within a frame (16 ms): the layout's cost, measured without a screen; what the
    graphics card adds is to be checked on it. Before: about 150 ms, the columns menu made again at every step."""
    def test_one_step_within_16_ms(self):
        for large in (False, True):
            for whole in (False, True):
                with self.subTest(large=large, whole=whole):
                    s = TableScene(large)
                    try:
                        if large:
                            s.model.reset_rows(expanded=True)
                            s.wait()
                        s.root.setProperty('wholeText', whole)
                        s.root.setProperty('resizingColumn', True)
                        s.wait()
                        base = next(c['width'] for c in s.columns.items if c['key'] == 'number0')
                        view, steps = s.root.property('view'), []
                        # five steps first: the first ones of a table build what the next ones reuse
                        for i in range(1, 6):
                            s.columns.resize('number0', base - i)
                            view.forceLayout()
                            s.wait()
                        for i in range(1, 21):
                            began = time.perf_counter()
                            s.columns.resize('number0', base + 3 * i)
                            view.forceLayout()      # the rows laid out at the new width, not yet painted
                            steps.append((time.perf_counter() - began) * 1000)
                            s.wait()
                        s.root.setProperty('resizingColumn', False)
                        s.wait()
                        self.assertLessEqual(statistics.median(steps), 16, [round(x, 1) for x in steps])
                    finally:
                        s.close()


if __name__ == '__main__':
    unittest.main()
