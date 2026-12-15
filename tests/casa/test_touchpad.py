# SPDX-License-Identifier: GPL-3.0-or-later
"""Real Qt delivery to Casa, with the platform selected before the scene is built."""
import unittest
from unittest.mock import patch

import _setup
from PySide6.QtCore import QCoreApplication, QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest

from ._surface_probe import scene, until
from .table_fixtures import TableScene
from .test_panel_rebound import query

clock = _setup.shared('gui.casa.wheel_clock')
SCENE = """
import QtQuick
import QtQuick.Controls as QQC
import Casa.Controls as C
Item {
    width: 660; height: 240
    C.List { id: list; width: 220; height: parent.height
        model: Array.from({length: 100}, (_, i) => String(i)) }
    Flickable { id: plain; x: 220; width: 220; height: parent.height
        contentHeight: 3000; contentWidth: 2000
        Component.onCompleted: C.ControlMetrics.watchTouchpad(this)
    }
    TableView { id: table; x: 440; width: 220; height: parent.height
        model: 100; delegate: Item { implicitWidth: 240; implicitHeight: 30 }
        QQC.ScrollBar.vertical: C.ScrollBar { parent: table.parent; detachedView: table; fades: false; x: 640 }
    }
    property var views: [list.view, plain, table]
    readonly property real notch: C.ControlMetrics.wheelNotch
}
"""
Phase = Qt.ScrollPhase


def send(window, x, timestamp, pixels=0, angle=0, phase=Phase.ScrollUpdate, across=0):
    point = QPointF(x, 100)
    event = QWheelEvent(point, window.mapToGlobal(point), QPoint(-across, -pixels),
                        QPoint(-across * 12, -angle), Qt.NoButton, Qt.NoModifier, phase, False,
                        Qt.MouseEventSynthesizedBySystem if phase != Phase.NoScrollPhase else Qt.MouseEventNotSynthesized)
    event.setTimestamp(timestamp)
    QCoreApplication.sendEvent(window, event)


class TouchpadTests(unittest.TestCase):
    def make(self, linux=True, reduced=True):
        self.enterContext(patch.object(clock, 'LINUX', linux))
        window, root, engine, component = scene(SCENE, {'theme': 'light', 'reducedMotion': reduced})
        self.addCleanup(window.close)
        self.keep = engine, component
        return window, root

    def test_linux_list_bare_view_and_detached_table(self):
        window, root = self.make()
        for index in range(3):
            x = 100 + 220 * index
            view = query(root, f'views[{index}]')
            until(lambda view=view: view.property('contentHeight') > 300)
            send(window, x, 100, phase=Phase.ScrollBegin)
            send(window, x, 110, 7, 84)
            send(window, x, 115, 0, 4)
            send(window, x, 120, 9, 108)
            send(window, x, 140, phase=Phase.ScrollEnd)
            self.assertEqual(view.property('contentY'), 40, index)

    def test_data_table_with_the_bar_above_the_cells(self):
        self.enterContext(patch.object(clock, 'LINUX', True))
        table = TableScene(options={'reducedMotion': True})
        try:
            before = query(table.root, 'view.contentY')
            send(table.window, 145, 110, 16, 192)
            self.assertEqual(query(table.root, 'view.contentY') - before, 40)
        finally:
            table.close()

    def test_mouse_and_windows(self):
        for linux in (True, False):
            with self.subTest(linux=linux):
                window, root = self.make(linux)
                send(window, 100, 100, angle=120, phase=Phase.NoScrollPhase)
                self.assertEqual(query(root, 'list.view.contentY'), root.property('notch'))
                # A non-synthesized mouse detent may also carry pixels on Wayland.
                send(window, 100, 110, 10, 120, phase=Phase.NoScrollPhase)
                self.assertEqual(query(root, 'list.view.contentY'), root.property('notch') + 10)
                if not linux:
                    send(window, 100, 120, 10, 120)
                    self.assertEqual(query(root, 'list.view.contentY'), root.property('notch') + 20)
                window.close()

    def test_coast_and_interruption(self):
        window, root = self.make(reduced=False)
        send(window, 100, 100, 8, 96)
        send(window, 100, 150, 8, 96)
        send(window, 100, 200, phase=Phase.ScrollEnd)
        self.assertAlmostEqual(query(root, 'list.view.QQC.ScrollBar.vertical.scrolling.going'), 140)
        until(lambda: query(root, 'list.view.contentY') > 45)
        before = query(root, 'list.view.contentY')
        send(window, 100, 300, 4, 48)
        send(window, 100, 560, phase=Phase.ScrollEnd)
        QTest.qWait(60)
        self.assertAlmostEqual(query(root, 'list.view.contentY'), before + 10, delta=1)

    def test_pixel_only_stream_without_phases(self):
        window, root = self.make(reduced=False)
        send(window, 100, 100, 4, phase=Phase.NoScrollPhase)
        send(window, 100, 150, 6, phase=Phase.NoScrollPhase)
        self.assertEqual(query(root, 'list.view.contentY'), 25)
        until(lambda: query(root, 'list.view.contentY') > 26)

    def test_horizontal_and_system_momentum(self):
        window, root = self.make(reduced=False)
        send(window, 300, 100, across=12)
        send(window, 300, 120, across=4, phase=Phase.ScrollMomentum)
        send(window, 300, 145, phase=Phase.ScrollEnd)
        QTest.qWait(60)
        self.assertEqual(query(root, 'plain.contentX'), 40)
