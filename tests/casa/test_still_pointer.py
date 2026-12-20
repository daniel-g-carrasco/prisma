# SPDX-License-Identifier: GPL-3.0-or-later
"""The pointer's shape and the hover follow what lies under a pointer that does not move (Daniel 18/12/2026 on
Quotario's bill: over a row's arrow the hand, «dopo il clic, anche restando fermo, torna la freccia normale»; in the
Categories it stayed a hand).

Every case leaves the pointer where it is and changes what lies under it: a click, the wheel, a branch that opens
with its motion, another page. The window's pointer and the hover must be the ones a move would give. Offscreen, Qt
events sent to the test window only."""
import time
import unittest
from contextlib import closing

import _setup
from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest

from ._surface_probe import APP, class_name, scene
from .table_fixtures import TableScene, arrow_of
from .test_drag_grip import center, named

HAND, ARROW = Qt.CursorShape.PointingHandCursor, Qt.CursorShape.ArrowCursor


def pump(ms):
    deadline = time.monotonic() + ms / 1000
    while time.monotonic() < deadline:
        APP.processEvents()


def wheel(window, point, notches):
    """One notch of a mouse wheel, its time apart from the last (the kit's wheel clock, wheel_clock.py)."""
    wheel.clock = getattr(wheel, 'clock', 0) + 1000
    event = QWheelEvent(QPointF(point), QPointF(window.mapToGlobal(point)), QPoint(0, 0), QPoint(0, 120 * notches),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
    event.setTimestamp(wheel.clock)
    APP.sendEvent(window, event)


def arrow_point(cell):
    left, right = cell.property('expanderLeft'), cell.property('expanderRight')
    return cell.mapToScene(QPointF((left + right) / 2, cell.height() / 2)).toPoint()


class StillPointerTests(unittest.TestCase):
    def shape(self, window):
        return window.cursor().shape()

    def clicks(self, window, point, shape, times=3):
        """Press and release where the pointer is, never moving it: the shape stays the one under it."""
        QTest.mouseMove(window, point)
        pump(30)
        self.assertEqual(self.shape(window), shape, 'before')
        for turn in range(times):
            QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=point)
            pump(400)
            self.assertEqual(self.shape(window), shape, turn)

    def test_a_click_keeps_the_shape_under_the_pointer(self):
        """Every control that holds the pointer during a gesture (dragGrip.track) gives it back to what lies under it."""
        cases = {
            'table-arrow': None,
            'column-edge': None,
            'split-divider': 'C.SplitCards { width: 500; height: 480; C.Card { objectName: "first" } C.Card {} }',
            'dialog-carry': 'C.Dialog { objectName: "box"; title: "Test"; visible: true; implicitWidth: 350;'
                            ' Item { implicitHeight: 140 } }',
            'dialog-edge': 'C.Dialog { objectName: "box"; title: "Test"; visible: true; implicitWidth: 350;'
                           ' Item { implicitHeight: 140 } }',
            'tree-arrow': 'C.Tree { width: 400; height: 300; model: [{id: "a", text: "A",'
                          ' children: [{id: "a1", text: "A1"}]}, {id: "b", text: "B"}] }',
        }
        for case, content in cases.items():
            with self.subTest(case=case):
                if content is None:
                    s = TableScene()
                    try:
                        if case == 'table-arrow':
                            self.clicks(s.window, arrow_point(s.cell(0, 0)), HAND)
                        else:
                            edge = named(s.root, 'columnEdge-code')
                            self.clicks(s.window, edge.mapToScene(QPointF(2, 12)).toPoint(), Qt.CursorShape.SplitHCursor)
                    finally:
                        s.close()
                    continue
                window, root, _engine, _component = scene(
                    'import QtQuick\nimport Casa.Controls as C\nItem { width: 900; height: 600; ' + content + ' }')
                with closing(window):
                    pump(100)
                    if case == 'split-divider':
                        self.clicks(window, center(named(window.contentItem(), 'splitDivider0')), Qt.CursorShape.SplitVCursor)
                    elif case == 'dialog-carry':
                        self.clicks(window, center(named(window.contentItem(), 'dialogCarry')), Qt.CursorShape.SizeAllCursor)
                    elif case == 'dialog-edge':
                        self.clicks(window, center(named(window.contentItem(), 'dialogGripRight')), Qt.CursorShape.SizeHorCursor)
                    else:
                        arrow = next(item for item in _descendants(root)
                                     if class_name(item).startswith('Chevron') and item.isVisible()
                                     and item.parentItem().isVisible() and item.parentItem().opacity() > 0)
                        self.clicks(window, arrow.mapToScene(QPointF(arrow.width() / 2, arrow.height() / 2)).toPoint(),
                                    HAND, times=2)

    def test_the_wheel_brings_the_shape_of_the_new_row(self):
        s = TableScene()
        try:
            s.model.toggle('e:0')
            s.wait()
            pointer = s.root.findChild(QObject, 'dataPointer')
            point = arrow_point(s.cell(0, 0))
            QTest.mouseMove(s.window, point)
            pump(30)
            self.assertEqual(self.shape(s.window), HAND)
            for notches, shape in ((-1, ARROW), (1, HAND), (-1, ARROW)):
                wheel(s.window, point, notches)
                pump(400)
                self.assertEqual(self.shape(s.window), shape, notches)
                self.assertEqual(pointer.property('overExpander'), shape == HAND, notches)
        finally:
            s.close()

    def test_a_branch_that_opens_with_its_motion_moves_the_shape(self):
        s = TableScene()
        try:
            s.root.setProperty('reducedMotion', False)
            s.wait()
            pointer = s.root.findChild(QObject, 'dataPointer')
            point = arrow_point(s.cell(3, 0))
            QTest.mouseMove(s.window, point)
            pump(30)
            self.assertEqual(self.shape(s.window), HAND)
            for expanded, shape in ((False, ARROW), (True, HAND)):
                # e:1 opens above the pointer: its two measures push e:3 away and bring a measure (no arrow) under it
                s.call('toggleAt', 'e:1', 1, expanded)
                pump(700)
                s.wait()
                self.assertEqual(arrow_of(s.cell(3, 0)) is not None, shape == HAND, expanded)
                self.assertEqual(self.shape(s.window), shape, expanded)
                self.assertEqual(pointer.property('overExpander'), shape == HAND, expanded)
        finally:
            s.close()

    def test_another_page_brings_its_own_shape_and_hover(self):
        window, root, _engine, _component = scene(
            'import QtQuick\nimport QtQuick.Layouts\nimport Casa.Controls as C\n'
            'Item { width: 600; height: 400; property int page: 0\n'
            ' StackLayout { anchors.fill: parent; currentIndex: parent.page\n'
            '  Item { C.Label { text: "first" } }\n'
            '  Item { C.Button { objectName: "pageButton"; x: 40; y: 40; text: "Second" }\n'
            '         Item { x: 300; y: 40; width: 60; height: 30; C.MarkArea { objectName: "pageMark" } } } } }')
        with closing(window):
            pump(100)
            for name, shape, hovered in (('pageButton', ARROW, 'hovered'), ('pageMark', HAND, 'hovered')):
                with self.subTest(case=name):
                    root.setProperty('page', 0)
                    pump(100)
                    item = named(window.contentItem(), name)
                    QTest.mouseMove(window, center(item))
                    pump(60)
                    root.setProperty('page', 1)
                    pump(200)
                    self.assertTrue(item.property(hovered), name)
                    self.assertEqual(self.shape(window), shape, name)


class OneOwnerTests(unittest.TestCase):
    def test_only_qt_quick_gives_the_window_its_shape(self):
        """Qt Quick remembers the item it gave the window's shape to and gives it again only when that item changes:
        a shape set on the window from outside stays wrong under a pointer that does not move. Items set it, through
        cursorShape, a HoverHandler or QQuickItem.setCursor; the window and the application never."""
        import re
        from pathlib import Path
        gui = Path(_setup.shared('gui.casa.controls').__file__).parents[1]
        forbidden = re.compile(r'setOverrideCursor|\bwindow\w*(\(\))?\.(un)?setCursor\(|\bWindow\.window\.cursor')
        found = [f'{path.relative_to(gui)}:{number}' for path in sorted(gui.rglob('*'))
                 if path.suffix in ('.py', '.qml')
                 for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1)
                 if forbidden.search(line)]
        self.assertEqual(found, [])


def _descendants(item):
    pending = [item]
    while pending:
        here = pending.pop()
        yield here
        pending.extend(here.childItems())


if __name__ == '__main__':
    unittest.main()
