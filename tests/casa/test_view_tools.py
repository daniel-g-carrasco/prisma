# SPDX-License-Identifier: GPL-3.0-or-later
"""Views edge to edge (Meridiana, Daniel 14/12/2026, study «vista-spazio»): the surface covers its corners with the ground
behind it instead of a layer (capCorners); two views meet at a hair with a wider grip that alone shows the divider's
pointer (SplitCards seam); the tools over a view keep their first place, go to a column when it holds more of them and
put the rest in «…» (ViewTools)."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QColor, QMouseEvent

from ._surface_probe import APP, scene


def wait(seconds=0.3):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def named(root, name):
    return next((i for i in walk(root) if i.objectName() == name), None)


def box(item):
    p = item.mapToScene(QPointF(0, 0))
    return p.x(), p.y(), item.width(), item.height()


def inside(inner, outer):
    return (inner[0] >= outer[0] - .5 and inner[1] >= outer[1] - .5 and inner[0] + inner[2] <= outer[0] + outer[2] + .5
            and inner[1] + inner[3] <= outer[1] + outer[3] + .5)


TOOLS = """
        C.ToolButton { objectName: "a"; compact: true; iconName: "move"; tip: "Move (M)"; property int toolRank: 0; property string toolGroup: "g1"; onClicked: page.last = objectName }
        C.ToolButton { objectName: "b"; compact: true; iconName: "ruler"; tip: "In"; property int toolRank: 1; property string toolGroup: "g1"; property string toolPair: "z"; onClicked: page.last = objectName }
        C.ToolButton { objectName: "c"; compact: true; iconName: "layers"; tip: "Out"; property int toolRank: 1; property string toolGroup: "g1"; property string toolPair: "z"; onClicked: page.last = objectName }
        C.ToolButton { objectName: "d"; compact: true; iconName: "eraser"; tip: "Erase"; property int toolRank: 3; property string toolGroup: "g2"; onClicked: page.last = objectName }
        C.ToolButton { objectName: "e"; compact: true; iconName: "settings"; tip: "Settings"; property int toolRank: 4; property string toolGroup: "g2"; onClicked: page.last = objectName }
"""


class ViewToolsTests(unittest.TestCase):
    def test_row_pair_more_menu_and_column(self):
        source = """import QtQuick
import Casa.Controls as C
Item { id: page; width: 400; height: 300
  property string last: ""
  C.ViewTools { objectName: "bar"; x: 8; y: 8; roomWidth: 110; roomHeight: 70; moreName: "more"
""" + TOOLS + """  }
}"""
        view, root, _engine, _component = scene(source)
        self.addCleanup(view.close)
        wait()
        bar = named(root, 'bar')
        frame = box(bar)
        self.assertFalse(bar.property('vertical'))
        self.assertLessEqual(bar.width(), 110)
        self.assertEqual((bar.x(), bar.y()), (8, 8))
        shown = {n for n in 'abcde' if inside(box(named(root, n)), frame)}
        self.assertIn('a', shown, 'the first tool stays')
        self.assertIn({'b', 'c'} & shown, (set(), {'b', 'c'}), 'a pair stays whole')
        more = named(root, 'more')
        self.assertTrue(more.isVisible())
        p = more.mapToScene(QPointF(more.width() / 2, more.height() / 2))
        for kind, buttons in ((QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton),
                              (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton)):
            APP.sendEvent(view, QMouseEvent(kind, p, p, p, Qt.MouseButton.LeftButton, buttons, Qt.KeyboardModifier.NoModifier))
        wait(0.4)
        entries = [n for n in 'abcde' if named(view.contentItem(), 'more-' + n) is not None]
        self.assertEqual(entries, [n for n in 'abcde' if n not in shown], 'the tools put away, in their order')
        entry = named(view.contentItem(), 'more-e')
        self.assertTrue(str(entry.property('text')).startswith('Settings'))
        q = entry.mapToScene(QPointF(entry.width() / 2, entry.height() / 2))
        for kind, buttons in ((QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton),
                              (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton)):
            APP.sendEvent(view, QMouseEvent(kind, q, q, q, Qt.MouseButton.LeftButton, buttons, Qt.KeyboardModifier.NoModifier))
        wait()
        self.assertEqual(root.property('last'), 'e', '«…» runs the tool put away')
        bar.setProperty('roomHeight', 400)
        wait()
        self.assertTrue(bar.property('vertical'), 'the column holds more than the row: the bar turns')
        self.assertFalse(more.isVisible())
        self.assertEqual((bar.x(), bar.y()), (8, 8), 'the first tool did not move')


class SeamAndCornersTests(unittest.TestCase):
    def test_views_meet_at_a_hair_and_the_corners_show_the_ground(self):
        source = """import QtQuick
import Casa.Controls as C
import Casa.Theme
Rectangle { width: 420; height: 260; color: "#00ff00"
  C.Surface { objectName: "card"; x: 10; y: 10; width: 400; height: 240; capCorners: true; capColor: "#00ff00"; maskContent: false
    C.SplitCards { objectName: "split"; anchors.fill: parent; orientation: Qt.Horizontal; seam: true; weights: [60, 40]
      Rectangle { objectName: "left"; color: "#ff0000" }
      Rectangle { objectName: "right"; color: "#0000ff" }
    }
  }
}"""
        view, root, _engine, _component = scene(source)
        self.addCleanup(view.close)
        wait()
        left, right = named(root, 'left'), named(root, 'right')
        line, grip = named(root, 'splitDividerLine'), named(root, 'splitDivider0')
        self.assertEqual(right.x(), left.width() + 1, 'only a hair between the views')
        self.assertEqual(line.width(), 1)
        self.assertGreater(grip.width(), line.width())
        self.assertAlmostEqual(box(line)[0], box(left)[0] + left.width(), delta=.01)
        self.assertEqual(round(left.width()), round((400 - 1) * .6))
        image = view.grabWindow()
        dpr = image.devicePixelRatio()

        def at(x, y):
            return image.pixelColor(int((x + .5) * dpr), int((y + .5) * dpr))

        ground = QColor('#00ff00')
        for x, y in ((10, 10), (409, 10), (10, 249), (409, 249)):
            with self.subTest(corner=(x, y)):
                self.assertEqual(at(x, y).name(), ground.name(), 'the corner shows the ground, not the view')
        self.assertEqual(at(12, 130).name(), '#ff0000', 'the view reaches the side of the card')
        self.assertEqual(at(407, 130).name(), '#0000ff')
        self.assertFalse(named(root, 'card').property('needsMask'), 'no layer for the corners')

        def hover(x):
            p = QPointF(10 + x, 130)
            APP.sendEvent(view, QMouseEvent(QEvent.Type.MouseMove, p, p, p, Qt.MouseButton.NoButton,
                                            Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier))
            wait(0.05)
            return view.cursor().shape()

        hair = left.width() + .5
        self.assertEqual(hover(hair + 3), Qt.CursorShape.SplitHCursor)
        self.assertEqual(hover(hair - 3), Qt.CursorShape.SplitHCursor)
        self.assertNotEqual(hover(hair + 8), Qt.CursorShape.SplitHCursor, 'past the grip the view keeps its pointer')


if __name__ == '__main__':
    unittest.main()
