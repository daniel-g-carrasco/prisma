# SPDX-License-Identifier: GPL-3.0-or-later
"""The right button opens the menu of what is under it, once (19/12/2026: in Meridiana the right button on the «Name»
field of the Properties opened no menu, in no field).

Qt 6.12 synthesizes the QContextMenuEvent that C.ContextMenu waits for only while no 2D item lives in a 3D scene: one
such item anywhere in the process (a View3D with an Item in a Node, as Meridiana's and Prisma's 3D views) and
QQuickWindow::event returns before the synthesis, in every window. ContextTap opens the menu itself: the window
receives no QContextMenuEvent for these clicks (a right-button TapHandler makes Qt skip it), so every menu here is
opened by ContextTap alone. Each opens its own menu and no other, and only the topmost of nested items answers (a
copyable figure inside the InfoGroup's slot with its description menu). Where QtQuick3D is installed the same clicks
are made again after a 3D scene with a 2D item is made in the process (the defect itself).

A static guard too: in the kit, every item that holds a C.ContextMenu.menu has its ContextTap."""
import re
import unittest

import _setup
from PySide6.QtCore import QEvent, QObject, Qt, QUrl
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtTest import QTest

from ._surface_probe import APP, scene, until

CONTROLS = _setup.ROOT / 'src' / _setup.PACKAGE / 'gui/casa/qml/Casa'

SOURCE = """import QtQuick
import Casa.Controls as C
Item {
    width: 640; height: 520
    property int rowMenuIndex: -1
    property int rowMenuAsked: 0
    C.TextField { objectName: "field"; x: 10; y: 10; width: 260; text: "Alpha beta" }
    C.NumberField { objectName: "number"; x: 290; y: 10; width: 160; value: 12 }
    C.TextArea { objectName: "area"; x: 10; y: 60; width: 260; height: 60; text: "Gamma delta" }
    C.CopyLabel { objectName: "label"; x: 290; y: 60; width: 160; text: "Epsilon" }
    C.Table { objectName: "values"; x: 10; y: 140; width: 300; height: 120; rowName: "value"
        columns: [{key:"a", title:"Name"}, {key:"b", title:"Value"}]
        model: [{a:"Roof", b:"12"}, {a:"Site", b:"7"}] }
    C.Table { objectName: "rows"; x: 330; y: 140; width: 300; height: 120; rowName: "row"
        columns: [{key:"a", title:"Name"}]
        model: [{a:"Roof"}, {a:"Site"}]
        rowMenu: C.Menu { objectName: "rowMenu"; C.MenuItem { text: "Open" } }
        onRowMenuRequested: index => { parent.rowMenuIndex = index; ++parent.rowMenuAsked } }
    C.InfoGroup { objectName: "summary"; x: 10; y: 290; width: 400; height: 100
        columns: [{figure: 4, unit: "kW", caption: "Power"}] }
}"""

SUBSCENE = (b'import QtQuick\nimport QtQuick3D\nWindow { width: 120; height: 120; visible: false\n'
            b'    View3D { anchors.fill: parent; Node { Rectangle { width: 10; height: 10 } } } }')


def descendants(item):
    pending = [item]
    while pending:
        node = pending.pop()
        yield node
        pending.extend(node.childItems())


class ContextEvents(QObject):
    """Counts the QContextMenuEvents a window receives."""
    def __init__(self, window):
        super().__init__(window)
        self.count = 0
        window.installEventFilter(self)

    def eventFilter(self, _watched, event):
        if event.type() == QEvent.Type.ContextMenu:
            self.count += 1
        return False


class ContextTap(unittest.TestCase):
    def setUp(self):
        self.view, self.root, self.engine, self.component = scene(SOURCE)
        self.addCleanup(self.view.close)
        self.events = ContextEvents(self.view)
        self.items = {i.objectName(): i for i in descendants(self.root) if i.objectName()}

    @staticmethod
    def menu_of(item, name='textContextMenu'):
        return lambda: next((o for o in item.findChildren(QObject) if o.inherits('QQuickMenu') and o.objectName() == name),
                            None)

    def open_once(self, label, item, menu_of):
        """The right button on `item` opens the menu `menu_of()` and no other (a second menu opened by the same press
        would close the first: the one left open is the last)."""
        # near the start of the item: a number field's steppers take the press at its end
        box = item.boundingRect()
        point = item.mapToScene(box.topLeft() + type(box.center())(min(12, box.width() / 2), box.height() / 2)).toPoint()
        QTest.mouseClick(self.view, Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier, point)
        try:
            until(lambda: menu_of() is not None and menu_of().property('visible'), timeout=3)
        except AssertionError:
            self.fail(f'{label}: no menu')
        menu = menu_of()
        for _ in range(10):
            APP.processEvents()
        self.assertTrue(menu.property('visible'), f'{label}: the menu closed at once')
        # every open popup is an item of the window's overlay, where the menu's own item is
        ground = menu.property('background').parentItem()
        overlay = ground.parentItem()
        self.keep = (ground, overlay)       # wrappers kept: a collected one took its item with it (test_menu_clicks)
        shown = [i for i in overlay.childItems() if i.isVisible()]
        self.assertEqual(len(shown), 1, f'{label}: {len(shown)} popups open')
        menu.close()
        until(lambda: not menu.property('visible'), timeout=3)

    def every_menu(self, phase):
        for name in ('field', 'number', 'area', 'label'):
            self.open_once(f'{phase}: {name}', self.items[name], self.menu_of(self.items[name]))
        self.open_once(f'{phase}: a cell\'s value', self.items['value1'], self.menu_of(self.items['values'], ''))   # the table's own, unnamed
        self.root.setProperty('rowMenuIndex', -1)
        self.root.setProperty('rowMenuAsked', 0)
        self.open_once(f'{phase}: a row\'s menu', self.items['row0'], self.menu_of(self.items['rows'], 'rowMenu'))
        self.assertEqual((self.root.property('rowMenuIndex'), self.root.property('rowMenuAsked')), (0, 1), phase)
        figure = self.items['info-figure-value']
        self.open_once(f'{phase}: the figure inside a described slot', figure, self.menu_of(figure))

    def test_the_right_button_opens_each_menu_with_and_without_a_3d_scene(self):
        self.every_menu('before a 3D scene')
        self.assertEqual(self.events.count, 0, 'a QContextMenuEvent came: the menus were not opened by ContextTap alone')
        engine = QQmlEngine()
        component = QQmlComponent(engine)
        component.setData(SUBSCENE, QUrl())
        made = component.create()
        if made is None and 'QtQuick3D' in ' '.join(e.toString() for e in component.errors()):
            self.skipTest('QtQuick3D is not installed: the menus were proven without a QContextMenuEvent above')
        self.assertIsNotNone(made, [e.toString() for e in component.errors()])
        self.subscene = (engine, component, made)      # the window lives to the end of the test, its engine with it
        self.addCleanup(made.deleteLater)
        for _ in range(10):
            APP.processEvents()
        self.every_menu('after a 3D scene with a 2D item')


class EveryHolderHasItsTap(unittest.TestCase):
    def test_every_context_menu_of_the_kit_has_its_context_tap(self):
        wrong = []
        for path in sorted(CONTROLS.rglob('*.qml')):
            text = path.read_text(encoding='utf8')
            holders = len(re.findall(r'\bContextMenu\.menu\s*:', text))
            taps = len(re.findall(r'\bContextTap\s*\{', text))
            if holders != taps:
                wrong.append(f'{path.relative_to(CONTROLS)}: {holders} ContextMenu.menu, {taps} ContextTap')
        self.assertEqual(wrong, [])


if __name__ == '__main__':
    unittest.main()
