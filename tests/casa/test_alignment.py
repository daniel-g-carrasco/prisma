# SPDX-License-Identifier: GPL-3.0-or-later
"""The pixel guard must reject a five-pixel displacement, even with unchanged item sizes."""
import sys
import unittest
from pathlib import Path

import _setup
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAccessible
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from shiboken6 import delete

sys.path.insert(0, str(_setup.ROOT / 'tools'))
from ._surface_probe import APP, scene, until


def install_controls(engine):
    controls = _setup.shared('gui.casa.controls')
    resources = _setup.shared('gui.casa.resources')
    return controls.install_controls(engine, resources=resources.Resources(Path(controls.__file__).parent), translate=str)

from alignment import (
    control_overflow,
    difference,
    drawn_ratio,
    ink,
    items,
    kind,
    pixels,
    rect,
)


def load_window(case, source):
    """The exposed window of `source`, on a plain QQmlEngine. Never a QQmlApplicationEngine in a test: once one has
    loaded, Qt marks the whole process, every later QML window puts its own incubation controller on its engine,
    and the Workbench leaves its page preload out for the tests that follow (casa.test_phase_preload)."""
    engine = QQmlEngine()
    case.addCleanup(delete, engine)
    install_controls(engine)
    component = QQmlComponent(engine)
    case.addCleanup(delete, component)
    component.setData(source, QUrl())
    window = component.create()
    case.assertIsNotNone(window, [error.toString() for error in component.errors()])
    case.addCleanup(delete, window)
    case.addCleanup(window.close)
    case.assertTrue(QTest.qWaitForWindowExposed(window))
    return window


def setUpModule():
    APP.processEvents()


class PixelGuard(unittest.TestCase):
    def test_check_box_exposes_its_name_and_keyboard_state(self):
        view, root, engine, component = scene('''import QtQuick
import Casa.Controls as M
Item {
    width: 320; height: 110
    property Item labelled: labelledBox
    property Item cell: cellBox
    M.CheckBox { id: labelledBox; text: "Include in the total" }
    M.CheckBox {
        id: cellBox; y: 55; width: 65; height: 44
        Accessible.name: "Include row A"
    }
}''')
        self.addCleanup(delete, engine)
        self.addCleanup(delete, component)
        self.addCleanup(delete, view)
        self.addCleanup(view.close)

        for case, name in (('labelled', 'Include in the total'), ('cell', 'Include row A')):
            control = root.property(case)
            accessible = QAccessible.queryAccessibleInterface(control)
            self.assertIsNotNone(accessible)
            with self.subTest(control=case, attribute='identity'):
                self.assertEqual(accessible.role(), QAccessible.Role.CheckBox)
                self.assertEqual(accessible.text(QAccessible.Text.Name), name)
            with self.subTest(control=case, attribute='checkable'):
                self.assertTrue(accessible.state().checkable)
            with self.subTest(control=case, attribute='keyboard'):
                control.forceActiveFocus()
                self.assertIs(view.activeFocusItem(), control)
                self.assertFalse(accessible.state().checked)
                self.assertFalse(control.property('checked'))
                for checked in (True, False):
                    QTest.keyClick(view, Qt.Key.Key_Space)
                    self.assertEqual(accessible.state().checked, checked)
                    self.assertEqual(control.property('checked'), checked)

    def test_check_box_without_text_centres_the_drawn_square(self):
        window = load_window(self, b'''import QtQuick
import Casa.Controls as M
Window { visible: true; width: 220; height: 160; color: "white"
 property Item rows: list
 property Item natural: naturalBox
 M.CheckBox { id: naturalBox; x: 100 }
 ListView { id: list; width: 80; height: 128; cacheBuffer: 0; reuseItems: true; model: 100
  delegate: M.CheckBox {
   required property int index
   property int reuseCount: 0
   ListView.onReused: reuseCount++
   width: index % 2 === 0 ? 54 : 55; height: index % 2 === 0 ? 42 : 43
   checked: index % 2 === 1
  }
 }
}''')

        def assert_centred(control):
            indicator = control.property('indicator')
            square = indicator.childItems()[0]
            centre = rect(square).center()
            target = rect(control).center()
            self.assertAlmostEqual(centre.x(), target.x(), delta=0.5)
            self.assertAlmostEqual(centre.y(), target.y(), delta=0.5)

        natural = window.property('natural')
        self.assertEqual(natural.width(), natural.property('indicator').width())
        assert_centred(natural)

        rows = window.property('rows')
        content = rows.property('contentItem')

        def visible_rows():
            return [item for item in content.childItems() if item.property('reuseCount') is not None
                    and rect(item).intersects(rect(rows)) and item.isVisible()]

        for offset in (0, 600, 1200):
            rows.setProperty('contentY', offset)
            until(lambda offset=offset: len(visible_rows()) >= 2
                  and (not offset or any(item.property('reuseCount') > 0 for item in visible_rows())))
            visible = visible_rows()
            self.assertEqual({item.property('checked') for item in visible}, {True, False})
            for control in visible:
                assert_centred(control)

    def test_real_wrapped_controls_and_a_displaced_indicator(self):
        APP.processEvents()
        window = load_window(self, b'''import QtQuick
import QtQuick.Window
import Casa.Controls as M
Window { visible: true; width: 240; height: 300; color: "white"
 Column { width: 180
  M.CheckBox { width: parent.width; text: "A long caption that wraps over more than one line" }
  M.RadioButton { width: parent.width; text: "Another caption that wraps over more than one line" }
  M.CheckBox { id: box; width: parent.width; text: "Short caption"
    contentItem: M.ReadableText { text: box.text; leftPadding: box.indicator.width + box.spacing } }
  M.RadioButton { id: radio; width: parent.width; text: "Short caption"
    contentItem: M.ReadableText { text: radio.text; leftPadding: radio.indicator.width + radio.spacing } }
 }
}''')
        self.assertIsInstance(window, QQuickWindow)
        for control in [n for n in items(window.contentItem()) if kind(n) in ('CheckBox', 'RadioButton')]:
            with self.subTest(kind=kind(control)):
                indicator, text = control.property('indicator'), control.property('contentItem')

                def delta(indicator=indicator, text=text):
                    QTest.qWait(20)
                    image = window.grabWindow()
                    before = pixels(image)
                    indicator.setOpacity(0)
                    text.setOpacity(0)
                    QTest.qWait(20)
                    mask = difference(before, pixels(window.grabWindow()))
                    indicator.setOpacity(1)
                    text.setOpacity(1)
                    words = rect(text)
                    words.setLeft(words.left() + text.property('leftPadding'))
                    ratio = drawn_ratio(image, window)
                    a = ink(mask, rect(indicator), ratio)
                    b = ink(mask, words, ratio, first=True)
                    self.assertIsNotNone(a)
                    self.assertIsNotNone(b)
                    return a-b

                self.assertLessEqual(abs(delta()), 1.5)
                y = indicator.y()
                # The former implementation centred the indicator over the whole wrapped block.
                indicator.setY((control.height() - indicator.height()) / 2)
                if "wraps" in control.property("text"):
                    self.assertGreater(abs(delta()), 1.5)
                indicator.setY(y+5)
                self.assertGreater(abs(delta()), 3.5)
                indicator.setY(y)
                width = control.width()
                control.setWidth(window.width()+20)
                self.assertGreater(control_overflow(control, window)[0], 1.5)
                control.setWidth(width)

    def test_wrapped_labels_use_the_ink_of_the_first_and_last_lines(self):
        APP.processEvents()
        window = load_window(self, b'''import QtQuick
import QtQuick.Window
import Casa.Controls as M
Window { visible: true; width: 240; height: 180; color: "white"
 Column {
  Repeater { model: ["Project", "A long reference caption", "Rows per page, vertically", "Caption\\ngyp tails"]
   Item { width: 180; height: Math.max(28, caption.implicitHeight)
    M.Label { id: caption; objectName: "caption"; width: 140; text: modelData; wrapMode: Text.Wrap
      y: parent.height / 2 - M.ControlMetrics.textMiddleOffset(caption) }
   }
  }
 }
}''')
        for label in [n for n in items(window.contentItem()) if n.objectName() == 'caption']:
            with self.subTest(text=label.property('text')):
                QTest.qWait(20)
                image = window.grabWindow()
                before = pixels(image)
                label.setOpacity(0)
                QTest.qWait(20)
                mask = difference(before, pixels(window.grabWindow()))
                label.setOpacity(1)
                middle = ink(mask, rect(label), drawn_ratio(image, window))
                self.assertIsNotNone(middle)
                self.assertAlmostEqual(middle, rect(label.parentItem()).center().y(), delta=1.5)
