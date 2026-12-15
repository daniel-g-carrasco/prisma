# SPDX-License-Identifier: GPL-3.0-or-later
"""CardLayout's head rows and foot come back after all of them were hidden (12/12/2026, found by Quotario with a scene
of two items, quotario-adozione-kit-20261211_R00.md, section 5): the column of the head rows and the foot's row hid
themselves when nothing in them showed, and an item hidden by its parent stays hidden for the positioner that lays it,
so a row shown again was never laid and its column never came back."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtQuick import QQuickItem

from ._surface_probe import APP, scene

SOURCE = """import QtQuick
import Casa.Controls as C
Item {
    width: 840; height: 320
    property bool rows: false
    property bool buttons: false
    C.CardLayout {
        id: card; objectName: "card"; width: 400; height: 300; title: "Card"; flush: true
        headRows: Rectangle { objectName: "headRow"; width: 100; height: 20; visible: card.parent.rows }
        footRows: C.Button { objectName: "footButton"; text: "Apply"; visible: card.parent.buttons }
    }
    C.CardLayout { objectName: "plain"; x: 420; width: 400; height: 300; title: "Card"; flush: true }
}"""


def turn(seconds=0.2):
    """The positioners lay their items in the window's polish, before a frame: a few frames, not a turn of the events."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class CardRowsTests(unittest.TestCase):
    def setUp(self):
        self.view, self.root, self.engine, self.component = scene(SOURCE)
        self.addCleanup(self.view.close)
        self.card = self.root.findChild(QQuickItem, 'card')
        self.plain = self.root.findChild(QQuickItem, 'plain')
        self.row = self.root.findChild(QQuickItem, 'headRow')
        self.button = self.root.findChild(QQuickItem, 'footButton')

    def place(self):
        """(the head row shown, the seam's place, the foot button shown, the body's height)"""
        turn()
        return (self.row.isVisible(), self.card.property('seamY'), self.button.isVisible(),
                self.card.property('bodyItem').height())

    def test_head_rows_come_back_after_all_were_hidden(self):
        bare = self.plain.property('seamY')
        self.assertEqual(self.place()[:2], (False, bare), 'no room for a hidden head row')
        self.root.setProperty('rows', True)
        shown = self.place()
        self.assertTrue(shown[0], 'a head row shown after starting hidden')
        self.assertGreater(shown[1], bare)
        self.root.setProperty('rows', False)
        self.assertEqual(self.place()[:2], (False, bare), 'hidden again, the head takes no room')
        self.root.setProperty('rows', True)
        self.assertEqual(self.place()[:2], shown[:2], 'shown again, in the same place')

    def test_the_foot_comes_back_after_its_buttons_were_hidden(self):
        bare = self.plain.property('bodyItem').height()
        self.assertEqual(self.place()[2:], (False, bare), 'no foot for a hidden button')
        self.root.setProperty('buttons', True)
        shown = self.place()
        self.assertTrue(shown[2], 'a foot button shown after starting hidden')
        self.assertLess(shown[3], bare, 'the foot takes its room from the body')
        self.root.setProperty('buttons', False)
        self.assertEqual(self.place()[2:], (False, bare), 'hidden again, the body has the room back')
        self.root.setProperty('buttons', True)
        self.assertEqual(self.place()[2:], shown[2:], 'shown again, in the same place')


if __name__ == '__main__':
    unittest.main()
