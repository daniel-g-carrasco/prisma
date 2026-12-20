# SPDX-License-Identifier: GPL-3.0-or-later
"""Drag through another control and past the window, without losing the action."""
import unittest
from contextlib import closing

import _setup
from PySide6.QtCore import QPoint, QPointF, Qt, QUrl
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest

from ._surface_probe import APP, scene
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture
from .table_fixtures import TableScene


def named(item, name):
    if item.objectName() == name:
        return item
    for child in item.childItems():
        match = named(child, name)
        if match is not None:
            return match


class ForeignControl(QQuickItem):
    entered = False

    def hoverEnterEvent(self, event):
        self.entered = True
        super().hoverEnterEvent(event)


def center(item):
    return item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()


class DragTests(WorkbenchFixture, unittest.TestCase):
    def exercise(self, window, start, step, cursor, value, vertical=False, warmup=False):
        # A foreign hover target at the second stop, installed above the scene.
        target = ForeignControl(window.contentItem())
        target.setZ(1e8)
        target.setPosition(start + step * 2 - QPoint(10, 10))
        target.setWidth(20)
        target.setHeight(20)
        target.setAcceptHoverEvents(True)
        target.setCursor(Qt.ForbiddenCursor)
        QTest.mouseMove(window, start)
        QTest.mousePress(window, Qt.LeftButton, pos=start)
        point = start
        try:
            # TableView decides between carrying rows and panning only after movement.
            if not warmup or cursor == Qt.IBeamCursor:
                self.assertEqual(window.cursor().shape(), cursor, start)
            if warmup:
                for fraction in (0.25, 0.5, 0.75):
                    QTest.mouseMove(window, start + step * fraction)
                    QTest.qWait(25)
            last = value()
            for i in (1, 2, 3):
                point = start + step * i
                if i == 3:
                    if cursor == Qt.IBeamCursor:
                        point.setX(window.width() + 20)
                    elif vertical:
                        point.setX(-20)
                    else:
                        point.setY(-20)
                QTest.mouseMove(window, point)
                QTest.qWait(35)
                self.assertNotEqual(value(), last, (i, point))
                self.assertFalse(target.entered)
                last = value()
                self.assertEqual(window.cursor().shape(), cursor, (i, point))
        finally:
            QTest.mouseRelease(window, Qt.LeftButton, pos=point)
        QTest.mouseMove(window, start + step * 2)
        APP.processEvents()
        self.assertEqual(window.cursor().shape(), Qt.ForbiddenCursor)
        self.assertTrue(target.entered)
        target.setParentItem(None)

    def test_lost_grab_releases_the_cursor(self):
        s = TableScene()
        try:
            edge = named(s.root, 'columnEdge-code')
            start = edge.mapToScene(QPointF(2, 12)).toPoint()
            QTest.mouseMove(s.window, start)
            QTest.mousePress(s.window, Qt.LeftButton, pos=start)
            point = start + QPoint(40, 100)
            try:
                self.assertEqual(s.window.cursor().shape(), Qt.SplitHCursor)
                edge.ungrabMouse()
                QTest.mouseMove(s.window, point)
                s.wait()
                self.assertFalse(s.root.property('resizingColumn'))
                self.assertNotEqual(s.window.cursor().shape(), Qt.SplitHCursor)
            finally:
                QTest.mouseRelease(s.window, Qt.LeftButton, pos=point)
        finally:
            s.close()

    def test_table(self):
        for case in ('column-width', 'column-order', 'row-order', 'scrollbar', 'pan'):
            with self.subTest(case=case):
                s = TableScene()
                try:
                    edge = named(s.root, 'columnEdge-code')
                    header = named(s.root, 'dataHeader')
                    if case == 'column-width':
                        self.exercise(s.window, edge.mapToScene(QPointF(2, 12)).toPoint(), QPoint(30, 42),
                                      Qt.SplitHCursor, edge.parentItem().width)
                    elif case == 'column-order':
                        self.exercise(s.window, center(edge.parentItem()), QPoint(34, 48), Qt.SizeAllCursor,
                                      lambda header=header: header.property('dragX'))
                    elif case == 'scrollbar':
                        bar = named(s.root, 'dataVerticalBar')
                        self.exercise(s.window, center(bar.property('contentItem')), QPoint(-25, 30),
                                      Qt.ArrowCursor, lambda bar=bar: bar.property('position'), vertical=True)
                    elif case == 'row-order':
                        s.root.setProperty('rowsMovable', True)
                        self.exercise(s.window, center(s.cell(3, 1)), QPoint(40, 35), Qt.ArrowCursor,
                                      lambda s=s: s.root.property('dragY'))
                    else:
                        view = named(s.root, 'dataViewport')
                        self.exercise(s.window, center(s.cell(10, 1)), QPoint(6, -55), Qt.SizeAllCursor,
                                      lambda view=view: view.property('contentY'), vertical=True, warmup=True)
                finally:
                    s.close()

    def test_controls(self):
        for case in ('splitDivider0', 'slider', 'preview', 'dialogCarry', 'dialogGripRight', 'text'):
            with self.subTest(case=case):
                content = {
                    'splitDivider0': 'C.SplitCards { width: 500; height: 480; C.Card { objectName: "first" } C.Card {} }',
                    'slider': 'C.Slider { objectName: "slider"; x: 30; y: 30; width: 300 }',
                    'preview': '',
                    'text': 'C.ReadableText { objectName: "text"; width: 400; height: 40; dragSelects: true; text: "abcdefghijklmnopqrstuvwxyz0123456789" }',
                }.get(case, 'C.Dialog { objectName: "box"; title: "Test"; visible: true; implicitWidth: 350; Item { implicitHeight: 140 } }')
                window, root, _engine, _component = scene(
                    'import QtQuick\nimport Casa.Controls as C\nItem { width: 900; height: 600; ' + content + ' }')
                with closing(window):
                    QTest.qWait(100)
                    item = named(window.contentItem(), case)
                    if case == 'splitDivider0':
                        self.exercise(window, center(item), QPoint(30, 25), Qt.SplitVCursor,
                                      named(root, 'first').height, vertical=True)
                    elif case == 'slider':
                        self.exercise(window, center(item.property('handle')), QPoint(45, 50), Qt.ArrowCursor,
                                      lambda item=item: item.property('value'))
                    elif case == 'preview':
                        preview = _setup.shared('gui.casa.preview_drag').PreviewDragItem(root)
                        preview.setWidth(45)
                        preview.setHeight(40)
                        moves = []
                        preview.rotationMoved.connect(lambda x, y, moves=moves: moves.append(x))
                        self.exercise(window, center(preview), QPoint(50, 50), Qt.ClosedHandCursor, lambda moves=moves: len(moves))
                    elif case == 'text':
                        self.exercise(window, QPoint(10, 10), QPoint(40, 1), Qt.IBeamCursor,
                                      lambda item=item: item.property('selectionEnd'), vertical=False, warmup=True)
                    else:
                        self.assertIsNotNone(item)
                        self.exercise(window, center(item), QPoint(25, 38),
                                      Qt.SizeAllCursor if case == 'dialogCarry' else Qt.SizeHorCursor,
                                      lambda item=item: center(item).x())

    def test_panels(self):
        panel = QUrl.fromLocalFile(str(FIXTURES / 'panel.qml'))
        for case in ('leftResizeHandle', 'projectTitleDrag', 'sliceHandle', 'projectGroupTabsGrip', 'floating'):
            with self.subTest(case=case):
                layout = {'panels': ['project', 'checks'], 'open': {'project': True, 'checks': True}}
                if case in ('sliceHandle', 'projectGroupTabsGrip'):
                    layout['zones'] = {'project': 'left', 'checks': 'left'}
                    if case == 'sliceHandle':
                        layout['stacks'] = {'left': ['project', 'checks']}
                if case == 'floating':
                    layout['zones'] = {'project': 'floating'}
                _, window, _ = self.make(extra_services={
                    'panels': [{'id': key, 'title': key, 'source': panel} for key in layout['panels']],
                    'workspaces': {'first': layout}})
                window.resize(1500, 900)
                QTest.qWait(550)
                workspace = self.find(window, 'workspace')
                item = self.find(window, case)
                if case == 'floating':
                    card = self.find(window, 'leftPanel')
                    self.exercise(window, card.mapToScene(QPointF(card.width() - 5, card.height() - 5)).toPoint(),
                                  QPoint(23, 24), Qt.SizeFDiagCursor, card.width)
                elif case == 'sliceHandle':
                    self.exercise(window, center(item), QPoint(22, 24), Qt.SplitVCursor,
                                  lambda item=item: center(item).y(), vertical=True)
                elif case == 'leftResizeHandle':
                    self.exercise(window, center(item), QPoint(24, 21), Qt.SplitHCursor, item.x)
                else:
                    start = item.mapToScene(QPointF(15, item.height() / 2)).toPoint()
                    self.exercise(window, start, QPoint(32, 45), Qt.SizeAllCursor,
                                  lambda workspace=workspace: workspace.property('dragAt').x())
