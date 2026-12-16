# SPDX-License-Identifier: GPL-3.0-or-later
"""One independent popup per window, with the system pointer in the screen acceptance."""
import unittest

from PySide6.QtCore import QMetaObject, QObject, Qt
from shiboken6 import delete

from . import _pointer as gesture
from ._surface_probe import APP, scene, until

SCENE = '''import QtQuick
import Casa.Controls as C
Item {
    width: 580; height: 360
    property int commands: 0
    C.SplitButton {
        id: split; objectName: "split"; x: 80; y: 40; width: 240; height: 60
        text: "Sun map"; tip: "Show the sun map"; menu: panel
        onClicked: commands++
    }
    C.Popup {
        id: panel; objectName: "panel"; parent: split; y: split.height
        readonly property int count: 1
        function itemAt(index) { return entry }
        property QtObject entry: QtObject { readonly property bool enabled: true; function triggered() {} }
        contentItem: Text { text: "Options" }
    }
    C.Button { objectName: "custom"; x: 360; y: 40; text: "Panels"; contextActions: menu }
    C.Menu { id: menu; objectName: "choices"; C.MenuItem { text: "Choose" } }
    C.ToolTip { id: hint; objectName: "hint"; text: "Help"; delay: 0 }
    C.Dialog { objectName: "second"; title: "Next"; rejectText: "No" }
    C.Dialog { id: dialog; objectName: "question"; title: "Confirmation"; rejectText: "No" }
}'''


class Popups(unittest.TestCase):
    def setUp(self):
        self.view, self.root, self.engine, self.component = scene(SCENE)
        self.addCleanup(self.release_view)

    def release_view(self):
        self.view.close()
        delete(self.view)
        delete(self.component)
        delete(self.engine)
        APP.processEvents()

    def control(self, name):
        return self.root.findChild(QObject, name)

    def click(self, name, button):
        target = self.control(name)
        point = target.mapToScene(target.boundingRect().center()).toPoint()
        gesture.click(self.view, point, button)

    def only(self, name):
        gesture.pump(150)
        visible = [obj.objectName() for obj in self.root.findChildren(QObject)
                   if obj.objectName() in ('panel', 'textContextMenu', 'choices', 'hint', 'question', 'second', 'controlTip')
                   and obj.property('visible')]
        self.assertEqual(visible, [name] if name else [])

    def test_right_click_never_opens_the_action_panel(self):
        for face in ('splitCommand', 'splitArrow'):
            self.click(face, Qt.MouseButton.RightButton)
            self.only('textContextMenu')
            gesture.key(self.view, Qt.Key.Key_Escape)
            self.only(None)
        self.assertEqual(self.root.property('commands'), 0)
        self.click('splitArrow', Qt.MouseButton.LeftButton)
        self.only('panel')
        self.click('splitCommand', Qt.MouseButton.RightButton)
        self.only('textContextMenu')
        gesture.key(self.view, Qt.Key.Key_Escape)
        self.click('splitCommand', Qt.MouseButton.LeftButton)
        until(lambda: self.root.property('commands') == 1)
        self.only(None)

    def test_a_buttons_own_context_menu_replaces_the_description(self):
        self.click('custom', Qt.MouseButton.RightButton)
        self.only('choices')
        gesture.key(self.view, Qt.Key.Key_Escape)
        self.only(None)

    def test_a_panel_menu_tooltip_and_dialog_share_one_place(self):
        def show(name):
            self.assertTrue(QMetaObject.invokeMethod(self.control(name), 'open'))
        show('hint')
        self.only('hint')
        show('choices')
        self.only('choices')
        show('hint')
        self.only('choices')
        show('panel')
        self.only('panel')
        show('choices')
        self.only('choices')
        show('question')
        self.only('question')
        show('second')
        self.only('second')
        gesture.key(self.view, Qt.Key.Key_Escape)
        self.only(None)
