# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure the live faces of commands and cards, including the painted ink."""
import unittest
from pathlib import Path

import _setup
from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtTest import QTest

from . import _pointer
from ._geometry import ink, measure
from ._surface_probe import until
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

design = _setup.shared('gui.casa.style.design')
controls = _setup.shared('gui.casa.controls')
resources = _setup.shared('gui.casa.resources')


class GeometryTests(WorkbenchFixture, unittest.TestCase):
    def test_every_button_drawing_is_centred_at_both_scales(self):
        provider = controls.IconProvider(resources=resources.Resources(Path(resources.__file__).parent))
        for scale, stroke in ((1, 'regular'), (2, 'light')):
            for name in sorted(set(resources.ICONS) | {'control:close', 'control:chevron-down',
                                                      'control:chevron-right', 'sign:check'}):
                for size in {design.Icon.CONTROL, design.Icon.BAR, design.Icon.TILE}:
                    side = size * scale
                    with self.subTest(name=name, side=side):
                        image = provider.requestImage(f'{name}/black/light/on//%2344444444/{stroke}',
                                                      QSize(), QSize(side, side))
                        dx, dy = ink(image)
                        self.assertLessEqual(max(abs(dx - side / 2), abs(dy - side / 2)), .5)

    def test_panel_direction_is_in_the_drawing(self):
        provider = controls.IconProvider(resources=resources.Resources(Path(resources.__file__).parent))
        for side in (design.Icon.CONTROL, 2 * design.Icon.CONTROL):
            left, right = [provider.requestImage('panel-' + name, QSize(), QSize(side, side))
                           for name in ('left', 'right')]
            self.assertNotEqual(left, right)
            self.assertEqual(left.flipped(Qt.Orientation.Horizontal), right)

    def test_toolbar_cards_and_status(self):
        page = self.module('pages').Page
        command = self.module('commands').Command
        source = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))
        keys = ['lock', 'undo', 'redo']
        commands = [command(key, key.title(), callback=lambda: None, icon=icon)
                    for key, icon in zip(keys, ('lock', 'undo-2', 'redo-2'), strict=True)]
        groups = [{'title': 'Edit', 'commands': keys[:1]}, {'title': 'Changes', 'commands': keys[1:]}]
        services = {'toolbar_groups': {'one': groups}, 'summary': lambda: 'Ready',
                    'panels': [{'id': 'project', 'title': 'Tree', 'zone': 'left',
                                'source': QUrl.fromLocalFile(str(FIXTURES / 'panel_tree.qml'))}],
                    'workspaces': {'one': {'panels': ['project']}, 'two': {'panels': []}}}
        ctl, window, _ = self.make(pages=[page('one', 'First', source), page('two', 'Second', source)],
                                   commands=commands, extra_services=services, window_size=(1400, 850))
        window.setProperty('toolbarMode', 'small')
        _pointer.pump(800)
        records = measure(window, design)
        self.assertTrue({'status', 'ink', 'group', 'button', 'bar-thing', 'card', 'phase'} <=
                        {r['kind'] for r in records})
        for row in records:
            with self.subTest(element=row['name'], kind=row['kind']):
                self.assertTrue(row['ok'], row)
        left = self.find(window, 'statusPanelLeft')
        self.assertTrue(left.property('seen'))
        point = left.mapToScene(left.boundingRect().center()).toPoint()
        QTest.mouseClick(window, Qt.LeftButton, pos=point)
        until(lambda: not left.property('seen'))
        self.assertTrue(left.isVisible())
        self.assertFalse(left.property('active'))
        ctl.select_page('two')
        until(lambda: not left.isVisible())
