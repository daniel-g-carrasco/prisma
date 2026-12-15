# SPDX-License-Identifier: GPL-3.0-or-later
"""The wheel moves all four controls, and only the side panel can overshoot."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPointF
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest

from . import _pointer
from ._surface_probe import scene, until

SCENE = """
import QtQuick
import QtQuick.Controls as QQC
import Casa.Controls as C
import Casa.Theme
Rectangle {
    width: 660; height: 360; color: Theme.colors.panel
    readonly property var names: Array.from({length: 32}, (_, i) => ({text: "Item " + (i + 1)}))
    C.PanelPage { id: panel; x: 8; y: 8; width: 314; height: 158
        Repeater { model: 20; C.Label { required property int index; text: "Panel " + (index + 1); height: 27 } }
    }
    C.ScrollPage { id: page; x: 336; y: 8; width: 314; height: 158
        Repeater { model: 20; C.Label { required property int index; text: "Page " + (index + 1); height: 27 } }
    }
    C.List { id: list; x: 8; y: 184; width: 314; height: 158; model: parent.names }
    C.Table { id: table; x: 336; y: 184; width: 314; height: 158
        columns: [{key: "text", title: "Record", width: 180}]; model: parent.names
    }
    property var views: [panel.flickable, page.flickable, list.view, table.view]
    function handler(i) { return views[i].QQC.ScrollBar.vertical.scrolling }
    function dragOvershoot(i) { return views[i].boundsBehavior === Flickable.DragAndOvershootBounds }
}
"""


def query(root, expression):
    code = QQmlExpression(QQmlEngine.contextForObject(root), root, expression)
    result, _ = code.evaluate()
    if code.hasError():
        raise AssertionError(code.error().toString())
    return result


class PanelReboundTests(unittest.TestCase):
    def test_only_the_side_panel_rebounds_and_reduced_motion_disables_it(self):
        for reduced in (False, True):
            with self.subTest(reduced=reduced):
                window, root, _engine, _component = scene(SCENE, {'theme': 'light', 'reducedMotion': reduced})
                try:
                    for i in range(4):
                        view = query(root, f'views[{i}]')
                        point = view.mapToScene(QPointF(30, 30)).toPoint()
                        until(lambda view=view: view.property('contentHeight') > view.height() > 0)
                        allowed = i == 0 and not reduced
                        self.assertEqual(query(root, f'dragOvershoot({i})'), allowed)
                        count = query(root, f'handler({i}).bounces')
                        _pointer.wheel(window, point, 1)
                        QTest.qWait(20)
                        self.assertEqual(query(root, f'handler({i}).bounces'), count + int(allowed))
                        _pointer.wheel(window, point, -1)
                        until(lambda view=view: view.property('contentY') > view.property('originY') + 1)
                finally:
                    window.close()
