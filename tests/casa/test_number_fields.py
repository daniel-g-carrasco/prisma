# SPDX-License-Identifier: GPL-3.0-or-later
"""A field with a number in it stands at the right, the unit after the number (Daniel 21/11/2026: «le caselle di input
con dentro dei numeri sono allineate a sinistra: non sarebbe più corretto a destra?»; docs/27): every number field of
the sample (the Properties of a row) and the kit's NumberField with a unit and its steps; the text fields stay at the
left."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPointF, Qt

from ._surface_probe import APP, has_property, scene

RIGHT, LEFT = int(Qt.AlignmentFlag.AlignRight.value), int(Qt.AlignmentFlag.AlignLeft.value)


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def wait(seconds=0.8):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def qml(item, expression):
    """A property PySide cannot convert (an enum of TextInput, the text actions), read by QML itself."""
    from PySide6.QtQml import QQmlEngine, QQmlExpression
    value, _failed = QQmlExpression(QQmlEngine.contextForObject(item), item, expression).evaluate()
    return value


def field(item):
    return has_property(item, 'textActions') and has_property(item, 'horizontalAlignment')


def alignment(item):
    return int(qml(item, 'horizontalAlignment & (Qt.AlignLeft | Qt.AlignRight | Qt.AlignHCenter)'))


def numeric(item):
    return bool(qml(item, '!!(textActions && textActions.numericPolicy)'))


class NumberFieldsTests(unittest.TestCase):
    def check_unit(self, field, unit):
        """The unit right after the number's end (the field's right padding), before the steps."""
        end = field.mapToScene(QPointF(field.width() - field.property('rightPadding'), 0)).x()
        at = unit.mapToScene(QPointF(0, 0)).x()
        self.assertAlmostEqual(at, end + 3, delta=1, msg='the unit just after the number')
        self.assertLessEqual(at + unit.width(), field.mapToScene(QPointF(field.width(), 0)).x() - 16,
                             'the unit before the steps')

    def test_empty_special_value_commits_the_minimum_only_for_opted_in_fields(self):
        view, root, _engine, _component = scene("""
import QtQuick
import Casa.Controls as C
C.NumberField { width: 240; height: 40; minimum: -1; value: 12; specialValueText: "Auto" }
""")
        self.addCleanup(view.close)
        for enabled, expected in ((False, 12), (True, -1)):
            root.setProperty('emptyMeansMinimum', enabled)
            root.setProperty('text', '')
            qml(root, 'commit()')
            self.assertEqual(root.property('value'), expected)
        self.assertEqual(root.property('text'), 'Auto')

    def test_the_kit_number_field(self):
        view, root, _engine, _component = scene("""
import QtQuick
import Casa.Controls as C
Item { width: 320; height: 80
    C.NumberField { objectName: "withUnit"; x: 10; y: 10; width: 220; value: 12.5; decimals: 2; unit: "kW" }
    C.TextField { objectName: "words"; x: 10; y: 46; width: 220; text: "Synthetic" } }
""")
        self.addCleanup(view.close)
        found = {i.objectName(): i for i in walk(root)}
        number = found['withUnit']
        self.assertEqual(alignment(number), RIGHT)
        self.assertEqual(alignment(found['words']), LEFT, 'a text stays at the left')
        self.check_unit(number, next(i for i in walk(number) if i.objectName() == 'numberUnit'))


if __name__ == '__main__':
    unittest.main()
