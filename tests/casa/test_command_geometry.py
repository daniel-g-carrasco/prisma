# SPDX-License-Identifier: GPL-3.0-or-later
"""The closed sides of a flush table, row tools and the card's compact commands."""
import unittest

import _setup

from ._command_geometry import command_records, scene_box, shadow_records
from ._geometry import visible
from ._surface_probe import scene
from .test_card_rows import turn


class CommandGeometry(unittest.TestCase):
    def test_commands_and_shadows(self):
        view, root, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
C.Card { width: 520; height: 260; title: "Test"; closable: true; flush: true
    tools: C.Button { objectName: "copy"; compact: true; flat: true; iconName: "copy" }
    C.Table { anchors.fill: parent; currentIndex: 6; cellName: "cell"
        columns: [{key:"a", title:"Source", chars:36}]
        model: Array.from({length: 24}, () => ({a:"Long text ".repeat(20)}))
        rowTools: C.Button { objectName: "action"; compact: true; flat: true; iconName: "copy" }
    }
}""")
        self.addCleanup(view.close)
        turn()
        rows = next(i for i in visible(root) if i.objectName() == 'tableView')
        rows.setProperty('contentY', 140)
        turn()
        items = {i.objectName(): i for i in visible(root)}
        design = _setup.shared('gui.casa.style.design')
        checks = list(shadow_records(view, rows, items['topUndershoot'], items['bottomUndershoot']))
        # the cross is a thing of the title bar, a control high (ControlMetrics.headBar, Daniel 18/12/2026)
        for name, side in (('cardClose', design.Size.CONTROL), ('copy', design.Size.CHIP), ('action', design.Size.CHIP)):
            checks.extend(command_records(view, items[name], side))
        self.assertEqual([r for r in checks if not r['ok']], [])
        self.assertLess(scene_box(items['cell6-0'])[2], scene_box(items['action'])[0])

    def test_compact_view_command_matches_the_status_bar(self):
        view, button, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
C.ToolButton { objectName: "viewAction"; compact: true; iconName: "settings" }
""")
        self.addCleanup(view.close)
        turn()
        design = _setup.shared('gui.casa.style.design')
        checks = list(command_records(view, button, design.Size.CONTROL))
        self.assertEqual([r for r in checks if not r['ok']], [])
