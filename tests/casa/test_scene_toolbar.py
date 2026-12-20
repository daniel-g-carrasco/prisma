# SPDX-License-Identifier: GPL-3.0-or-later
"""The scene controls share their host's command state and stay usable in a narrow view."""

import unittest

from PySide6.QtCore import QObject, Qt
from PySide6.QtTest import QTest

from ._surface_probe import scene


class SceneToolbarTest(unittest.TestCase):
    def test_strip_and_north(self):
        view, root, _engine, _component = scene("""
import QtQuick
import Casa.Scene
Item {
    width: 240; height: 100
    property int calls: 0
    QtObject {
        id: home
        property string currentIcon: "house"
        property string text: "Home"
        property string shortcut: "Home"
        property bool enabled: true
        property bool checked: false
        function trigger() { calls++; checked = true }
    }
    SceneToolbar {
        width: 80
        actions: [{name:"home",command:home}, null, {name:"fit",command:home}, {name:"pin",command:home}]
    }
    NorthSign { objectName: "north"; x: 120; north: 45; onClicked: north = 0 }
}""")
        self.addCleanup(view.close)
        strip = root.findChild(QObject, "sceneToolbarScroll")
        self.assertGreater(strip.property("contentWidth"), strip.width())
        def items(item):
            yield item
            for child in item.childItems():
                yield from items(child)

        controls = {item.objectName(): item for item in items(root)}
        for name in ("home", "north"):
            item = controls[name]
            QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=item.mapToScene(item.boundingRect().center()).toPoint())
        self.assertEqual(root.property("calls"), 1)
        self.assertTrue(controls["home"].property("active"))
        self.assertFalse(root.findChild(QObject, "north").property("turned"))
