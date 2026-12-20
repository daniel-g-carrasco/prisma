# SPDX-License-Identifier: GPL-3.0-or-later
"""The panel of sections, one open at a time (Daniel 18/12/2026, Quotario: «Sottoschede come la scheda destra di
Impianto in Meridiana»): M.AccordionPage, as Meridiana's Plant (PlantSide.qml). The page is the panel's only scroll,
each section as tall as what it holds, a click on another head opens it and closes the first, on the open one closes
it; a body is made when its section is first opened."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPointF, Qt
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest
from shiboken6 import isValid

from ._surface_probe import scene
from .test_card_rows import turn


def walk(item):
    found = [item]
    for child in item.childItems():
        found.extend(walk(child))
    return found


class AccordionPage(unittest.TestCase):
    def setUp(self):
        self.view, self.root, self.engine, self.component = scene("""import QtQuick
import Casa.Controls as C
Item { width: 420; height: 360
    property var toggles: []
    C.AccordionPage { id: page; objectName: "page"; anchors.fill: parent
        sections: [{key: "short", title: "Short", body: short}, {key: "tall", title: "Tall", body: tall},
                   {key: "last", title: "Last", body: short}]
        onToggled: key => parent.toggles = parent.toggles.concat([key])
    }
    Component { id: short; Rectangle { objectName: "body_" + parent.key; implicitHeight: 60; color: "#ddd" } }
    Component { id: tall; Rectangle { objectName: "body_" + parent.key; implicitHeight: 900; color: "#bbb" } }
}""", {'theme': 'light', 'reducedMotion': True})
        self.addCleanup(self.view.close)
        self.page = self.root.findChild(QQuickItem, 'page')
        turn(.3)

    def item(self, name):
        found = [i for i in walk(self.root) if i.objectName() == name and i.isVisible()]
        return found[0] if found else None

    def click_head(self, key):
        # the head where it is seen: in its place, or held at an edge of the page while that place is scrolled away
        def seen(item):
            if item is None:
                return False
            centre = item.mapToItem(self.page, QPointF(item.width() / 2, item.height() / 2))
            return 0 <= centre.y() <= self.page.height()
        head = next((h for h in (self.item('section:' + key), self.item('held-section:' + key)) if seen(h)), None)
        self.assertIsNotNone(head, key)
        QTest.mouseClick(self.view, Qt.LeftButton, pos=head.mapToScene(QPointF(head.width() / 2, head.height() / 2)).toPoint())
        turn(.35)

    def expanded(self):
        return [i.property('title') for i in walk(self.page) if isValid(i) and i.property('sectionControl') is True
                and i.isVisible() and i.property('expanded') and i.property('title')]

    def test_one_open_at_a_time_each_as_tall_as_its_body(self):
        self.assertEqual(self.expanded(), ['Short'])
        self.assertIsNotNone(self.item('body_short'))
        self.assertIsNone(self.item('body_tall'), 'made when first opened')
        self.click_head('tall')
        self.assertEqual(self.expanded(), ['Tall'])
        body = self.item('body_tall')
        self.assertEqual(body.height(), 900, 'the section as tall as what it holds')
        self.assertGreater(self.page.property('contentHeight'), self.page.height(), 'the page is the one scroll')
        self.assertFalse([i for i in walk(body) if i.inherits('QQuickFlickable')])
        self.page.setProperty('contentY', 400)
        turn(.2)
        self.click_head('last')
        self.assertEqual(self.expanded(), ['Last'])
        self.assertEqual(self.page.property('contentY'), 0, 'another section opened: the page from its top')
        self.click_head('last')
        self.assertEqual(self.expanded(), [], 'the open one closes')
        self.assertEqual(list(self.root.property('toggles').toVariant()), ['tall', 'last', ''])
        self.click_head('tall')
        self.assertEqual(self.expanded(), ['Tall'])
        self.assertIsNotNone(self.item('body_tall'), 'kept once made')


if __name__ == '__main__':
    unittest.main()
