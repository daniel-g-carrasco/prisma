# SPDX-License-Identifier: GPL-3.0-or-later
"""Probe the rendered page in window coordinates, including motion of its ancestors."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QSignalSpy, QTest


def geometry(item):
    return item.mapRectToScene(item.boundingRect())


def check_drag(case, window, items, view, edge, *, cancel=False, fixed=True):
    handle = items[edge + 'ResizeHandle']
    panel = items['centralPanel']
    case.assertTrue(handle.isVisible())
    direction = {'left': QPoint(1, 0), 'right': QPoint(-1, 0), 'bottom': QPoint(0, -1)}[edge]
    start = geometry(handle).center().toPoint()
    before = geometry(view)
    inset = before.topLeft() - geometry(panel).topLeft()

    def content(frame):
        return frame.adjusted(inset.x(), inset.y(), -inset.x(), -inset.y())

    sizes = [QSignalSpy(view.widthChanged), QSignalSpy(view.heightChanged)]
    samples = []
    button, mods = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    QTest.mousePress(window, button, mods, start)
    for distance in (12, 24, 36, 20):
        point = start + direction * distance
        QTest.mouseMove(window, point)
        QTest.qWait(35)
        samples.append((point, geometry(handle).center().toPoint(), geometry(view), geometry(panel)))
    during = sum(spy.count() for spy in sizes)
    if cancel:
        handle.ungrabMouse()
        case.assertFalse(items['workspace'].property('resizing'))
    else:
        # The release can land beyond the last processed move.
        point = point + direction * 4
    QTest.mouseRelease(window, button, mods, point)
    QTest.qWait(100)
    case.assertLessEqual((geometry(handle).center().toPoint() - point).manhattanLength(), 1)
    for point, grip, rect, frame in samples:
        case.assertLessEqual((grip - point).manhattanLength(), 1)
        case.assertEqual(rect, before if fixed else content(frame))
    if fixed:
        case.assertEqual(during, 0)
        case.assertEqual(sum(spy.count() for spy in sizes), 1)
    case.assertEqual(geometry(view), content(geometry(panel)))
    case.assertNotEqual(geometry(view), before)
