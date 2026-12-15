# SPDX-License-Identifier: GPL-3.0-or-later
"""services['bottom_span']: how far the bottom panel runs, with the real Workbench and synthetic panels."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import Q_ARG, Q_RETURN_ARG, QMetaObject, QRectF, QUrl

from ._surface_probe import APP, until
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'panel.qml'))
PANELS = [{'id': 'project', 'title': 'Synthetic tree', 'source': PAGE},
          {'id': 'checks', 'title': 'Synthetic description', 'source': PAGE}]


def box(item):
    return round(item.x()), round(item.y()), round(item.width()), round(item.height())


class BottomSpanTests(WorkbenchFixture, unittest.TestCase):
    def open(self, span=None, size=(1600, 1000)):
        extra = {'panels': PANELS, 'layout_pins': {'checks_open': True}}
        if span is not None:
            extra['bottom_span'] = span
        ctl, window, _ = self.make(extra_services=extra)
        self.window = window
        self.resize(*size)
        return ctl, window

    def resize(self, width, height):
        self.window.resize(width, height)
        workspace = self.find(self.window, 'workspace')
        # the arrangement follows the size after its timer, the cards after the settle animation
        until(lambda: self.settled(), timeout=10)
        return workspace

    def settled(self):
        APP.processEvents()
        workspace = self.find(self.window, 'workspace')
        left, checks = self.find(self.window, 'leftPanel'), self.find(self.window, 'checksPanel')
        if workspace.property('settling') or not (left.isVisible() and checks.isVisible()):
            return False
        before = (box(left), box(checks))
        for _ in range(5):
            APP.processEvents()
        return before == (box(left), box(checks)) and checks.height() > 0

    def preview(self, zone, anchor):
        workspace = self.find(self.window, 'workspace')
        value = QMetaObject.invokeMethod(workspace, 'previewRect', Q_RETURN_ARG('QVariant'),
                                         Q_ARG('QVariant', {'zone': zone, 'anchor': anchor, 'where': 'tab'}))
        rect = value.toRectF() if hasattr(value, 'toRectF') else QRectF(value)
        return round(rect.x()), round(rect.y()), round(rect.width()), round(rect.height())

    def handle(self, zone):
        return box(self.find(self.window, zone + 'ResizeHandle'))

    def test_wide_is_the_default_as_meridiana(self):
        ctl, window = self.open()
        self.assertEqual(ctl.scaffold.property('bottomSpan'), 'wide')
        workspace = self.find(window, 'workspace')
        left, checks = box(self.find(window, 'leftPanel')), box(self.find(window, 'checksPanel'))
        self.assertEqual(checks[0], 0, 'the bottom panel starts under the left one')
        self.assertLess(left[1] + left[3], checks[1], 'the left panel ends above the bottom one')
        self.assertLess(left[1] + left[3], round(workspace.height()))
        self.assertEqual(self.handle('bottom')[0], 0)
        self.assertEqual(self.handle('bottom')[2], checks[2])
        self.assertEqual(self.handle('left')[3], left[3])
        self.assertEqual(self.preview('bottom', 'checks'), checks)
        self.assertEqual(self.preview('left', 'project'), left)

    def test_center_runs_the_left_panel_to_the_foot(self):
        ctl, window = self.open('center')
        self.assertEqual(ctl.scaffold.property('bottomSpan'), 'center')
        workspace = self.find(window, 'workspace')
        left, checks = box(self.find(window, 'leftPanel')), box(self.find(window, 'checksPanel'))
        self.assertEqual(left[1] + left[3], round(workspace.height()), 'the left panel reaches the foot')
        self.assertGreater(checks[0], left[0] + left[2], 'the bottom panel starts right of the left one')
        self.assertEqual(checks[1] + checks[3], round(workspace.height()))
        self.assertEqual(self.handle('bottom')[0], checks[0], 'the bottom handle is as wide as the bottom panel')
        self.assertEqual(self.handle('bottom')[2], checks[2])
        self.assertEqual(self.handle('left')[3], left[3], 'the left handle runs to the foot')
        # the drop zones are laid out by the same geometry
        self.assertEqual(self.preview('bottom', 'checks'), checks)
        self.assertEqual(self.preview('left', 'project'), left)

    def test_center_in_a_narrow_window_and_back(self):
        _ctl, window = self.open('center')
        workspace = self.resize(900, 1000)
        project = self.find(window, 'leftPanel')
        until(lambda: project.property('zone') == 'right', timeout=10)
        until(self.settled_bottom, timeout=10)
        checks = box(self.find(window, 'checksPanel'))
        self.assertEqual(checks[0], 0, 'with nothing on the left the bottom starts at the left edge')
        self.resize(1600, 1000)
        until(lambda: project.property('zone') == 'left', timeout=10)
        until(self.settled, timeout=10)
        left = box(project)
        self.assertEqual(left[1] + left[3], round(workspace.height()))
        self.assertGreater(box(self.find(window, 'checksPanel'))[0], left[0] + left[2])

    def settled_bottom(self):
        APP.processEvents()
        workspace, checks = self.find(self.window, 'workspace'), self.find(self.window, 'checksPanel')
        before = box(checks)
        for _ in range(5):
            APP.processEvents()
        return not workspace.property('settling') and before == box(checks)

    def test_center_in_a_low_window_the_bottom_panel_gives_way_first(self):
        """1100 x 700 (Quotario, 20/11/2026): the Description stood higher than the bill. With «center» the centre keeps
        at least 60 % of the height; the bottom panel takes the rest, down to Theme.size.PANEL_MIN."""
        _ctl, window = self.open('center', size=(1100, 700))
        workspace = self.find(window, 'workspace')
        checks = box(self.find(window, 'checksPanel'))
        height = round(workspace.height())
        self.assertLessEqual(checks[3], round(height * 0.4), 'the bottom panel gave way')
        self.assertGreater(height - checks[3], checks[3], 'the centre is higher than the bottom panel')
        self.assertGreaterEqual(checks[3], 120, 'never less than Theme.size.PANEL_MIN')
        self.resize(1600, 1000)
        self.assertEqual(box(self.find(window, 'checksPanel'))[3], 230, 'in a tall window the panel keeps its extent')

    def test_wide_in_a_low_window_as_meridiana(self):
        _ctl, window = self.open(size=(1100, 700))
        self.assertEqual(box(self.find(window, 'checksPanel'))[3], 230, 'wide: the panel keeps its extent (Meridiana)')

    def test_center_survives_the_saved_layout(self):
        ctl, window = self.open('center')
        workspace = self.find(window, 'workspace')
        before = (box(self.find(window, 'leftPanel')), box(self.find(window, 'checksPanel')))
        state = ctl.capture_layout()
        workspace.setProperty('leftExtent', 200)
        workspace.setProperty('bottomExtent', 400)
        until(lambda: self.settled() and box(self.find(window, 'leftPanel'))[2] == 200, timeout=10)
        # the offscreen screen is smaller than the window: its geometry would be brought inside it
        del state['geometry']
        ctl.restore_layout(state)
        until(lambda: self.settled() and box(self.find(window, 'leftPanel')) == before[0], timeout=10)
        self.assertEqual(box(self.find(window, 'checksPanel')), before[1])

    def test_unknown_value_is_an_error_at_start(self):
        shell = self.module('shell')
        with self.assertRaises(ValueError):
            shell.ShellController(services={'bottom_span': 'everywhere'})


if __name__ == '__main__':
    unittest.main()
