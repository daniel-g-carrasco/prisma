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
    def test_drag_a_wide_table_inside_a_side_panel(self):
        window, root, _engine, _component = scene("""
import QtQuick
import Casa.Controls as C
C.PanelPage {
    width: 360; height: 240
    property alias rows: table.view
    Item { height: 360 }
    C.Table { id: table; width: 320; height: 160; selectOnPress: false
        columns: [{key: "text", title: "Record", minWidth: 560}]
        model: [{text: "First"}, {text: "Second"}]
    }
}
""", {'theme': 'light', 'reducedMotion': True})
        try:
            rows = query(root, 'rows')
            until(lambda: rows.property('contentWidth') > rows.width() > 0)
            root.setProperty('contentY', query(root, 'flickable.contentHeight - flickable.height'))
            _pointer.pump(100)
            before = root.property('contentY')
            start = rows.mapToScene(QPointF(rows.width() - 35, 18)).toPoint()
            self.assertTrue(root.boundingRect().contains(start))
            _pointer.press(window, start)
            for i in range(1, 13):
                end = start - QPointF(i * 12, 0).toPoint()
                _pointer.move(window, end)
                _pointer.pump(12)
            _pointer.release(window, end)
            until(lambda: rows.property('contentX') > 50)
            self.assertEqual(root.property('contentY'), before)
        finally:
            window.close()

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
