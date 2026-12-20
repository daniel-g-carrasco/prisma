# SPDX-License-Identifier: GPL-3.0-or-later
"""Portable contracts for text actions and compact split commands."""
import unittest
from pathlib import Path

import _setup
from PySide6.QtCore import QMetaObject, QObject, Qt
from PySide6.QtQml import QQmlEngine
from shiboken6 import delete

from . import _pointer as gesture
from ._surface_probe import APP, scene, until


class SyncedControls(unittest.TestCase):
    def test_card_keeps_natural_layout_inside_the_surface(self):
        view, root, engine, component = scene('''import QtQuick
import Casa.Controls as C
Item { width: 400; height: 300
 C.Card { objectName: "card"; width: 200; height: 180; layoutWidth: 360; layoutHeight: 240
   title: "Natural layout"
   Rectangle { width: 400; height: 300; color: "magenta" }
 }
}''')
        try:
            card = root.findChild(QObject, 'card')
            body, face, clip = (card.property(key) for key in ('contentItem', 'faceItem', 'clippingItem'))
            self.assertEqual(body.parentItem(), face)
            self.assertEqual(face.parentItem(), clip)
            self.assertEqual(body.width(), 360 - 2 * body.x())
            self.assertEqual(body.height(), 240 - body.y() - body.x())
        finally:
            view.close()
            delete(view)
            delete(component)
            delete(engine)
            APP.processEvents()

    def test_text_translations_belong_to_each_engine(self):
        controls = _setup.shared('gui.casa.controls')
        resources = _setup.shared('gui.casa.resources').Resources(Path(controls.__file__).parent)
        engines = []
        try:
            for prefix in ('First: ', 'Second: '):
                engine = QQmlEngine()
                engines.append(engine)
                controls.install_controls(engine, resources=resources, translate=lambda text, p=prefix: p + text)
            for engine, prefix in zip(engines, ('First: ', 'Second: '), strict=True):
                editing = engine._text_editing
                self.assertEqual(editing.labels['copy'], prefix + 'Copy')
                self.assertEqual(editing.plainHtml('<b>A &amp; B</b>'), 'A & B')
        finally:
            for engine in engines:
                delete(engine)

    def test_numeric_paste_is_bounded_and_has_no_domain_parser(self):
        editing = _setup.shared('gui.casa.text_editing').TextEditing(translate=str)
        self.addCleanup(delete, editing)
        for text, unit, expected in (('12,5 mm', 'mm', 12.5), ('\u22122.5', '', -2.5), ('1e1', '', 10)):
            result = editing.numeric(text, unit, '', -20, 20, 2)
            self.assertTrue(result['ok'], result)
            self.assertEqual(result['value'], expected)
        for text in ('21', '1.234', '0.123', '1\n2', 'nan', '1e999'):
            self.assertFalse(editing.numeric(text, '', '', -20, 20, 2)['ok'], text)
        self.assertFalse(editing.numeric('1', '', 'host-specific', -20, 20, 2)['ok'])

    def test_split_arrow_tracks_available_actions(self):
        view, root, engine, component = scene('''import QtQuick
import Casa.Controls as C
Item {
    width: 400; height: 300
    property int chosen: -1
    property bool external: false
    C.SplitButton { id: split; objectName: "split"; y: 60; compact: true; text: "Import"
        mainEnabled: false; iconName: "download"; model: [{text: "Import", enabled: false}]
        onChosen: index => parent.chosen = index
    }
    C.Menu { id: shared; objectName: "externalMenu"
        C.MenuItem { objectName: "externalAction"; text: "Import"; enabled: false }
    }
    onExternalChanged: if (external) split.menu = shared
}''')
        try:
            split = root.findChild(QObject, 'split')
            arrow = split.findChild(QObject, 'splitArrow')
            point = arrow.mapToScene(arrow.boundingRect().center()).toPoint()
            gesture.move(view, point)
            gesture.click(view, point)
            self.assertFalse(arrow.isEnabled())
            self.assertFalse(arrow.property('hovered'))
            self.assertFalse(split.property('menuShown'))
            split.setProperty('model', [{'text': 'Import', 'enabled': False}, {'text': 'Open'}])
            self.assertTrue(arrow.isEnabled())
            gesture.click(view, point)
            until(lambda: split.property('menuShown'))
            self.assertFalse(split.findChild(QObject, 'splitCommand').isEnabled())
            ground = split.findChild(QObject, 'splitGround').findChild(QObject, 'splitGround')
            self.assertGreater(ground.x(), 0, 'only the arrow has a ground')
            gesture.key(view, Qt.Key.Key_Escape)
            split.setEnabled(False)
            gesture.click(view, point)
            self.assertFalse(arrow.isEnabled())
            self.assertFalse(split.property('menuShown'))
            split.setEnabled(True)
            root.setProperty('external', True)
            self.assertFalse(arrow.isEnabled())
            external = root.findChild(QObject, 'externalAction')
            external.setProperty('shown', False)
            external.setProperty('enabled', True)
            self.assertFalse(arrow.isEnabled(), 'an action hidden by the host cannot be used')
            external.setProperty('shown', True)
            self.assertTrue(arrow.isEnabled())
            gesture.click(view, point)
            until(lambda: split.property('menuShown'))
            gesture.key(view, Qt.Key.Key_Escape)
            until(lambda: not split.property('menuShown'))
        finally:
            view.close()
            delete(view)
            delete(component)
            delete(engine)
            APP.processEvents()

    def test_text_identity_and_compact_split_geometry(self):
        view, root, engine, component = scene('''import QtQuick
import Casa.Controls as C
Item { width: 400; height: 300
 C.TextField { id: field; objectName: "field"; text: "Original"; width: 200
   textActions.identity: "first"; textActions.objectName: "commands" }
 C.SplitButton { objectName: "split"; y: 60; compact: true; text: "Action" }
}''')
        try:
            field = root.findChild(QObject, 'field')
            actions = field.findChild(QObject, 'commands')
            QMetaObject.invokeMethod(actions, 'begin')
            field.setProperty('text', 'Replacement')
            self.assertEqual(actions.property('frozenWhole'), 'Original')
            actions.setProperty('identity', 'second')
            self.assertTrue(actions.property('invalidTarget'))
            QMetaObject.invokeMethod(actions, 'end')
            split = root.findChild(QObject, 'split')
            command = split.findChild(QObject, 'splitCommand')
            arrow = split.findChild(QObject, 'splitArrow')
            design = _setup.shared('gui.casa.style.design')
            self.assertEqual(split.height(), design.Size.CONTROL)
            self.assertEqual(command.width(), design.Size.CONTROL)
            self.assertEqual(arrow.width(), design.Space.XL)
            self.assertEqual(command.width() + arrow.width(), split.width())
        finally:
            view.close()
            delete(view)
            delete(component)
            delete(engine)
            APP.processEvents()
