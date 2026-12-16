# SPDX-License-Identifier: GPL-3.0-or-later
"""The dock title stays put. Tabs retain the body margin."""
import unittest

import _setup
from PySide6.QtCore import QPointF
from PySide6.QtQuick import QQuickItem

from ._geometry import measure
from ._surface_probe import scene
from .test_card_rows import turn


class Heading(unittest.TestCase):
    def test_tabs_in_a_head_row_fit_and_stay_centred(self):
        view, card, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
C.Card { width: 380; height: 190; flush: true
    headRows: C.Tabs { objectName: "tabs"; model: [{text:"First"},{text:"Second"}] }
}""")
        self.addCleanup(view.close)
        tabs = card.findChild(QQuickItem, 'tabs')
        for width in (380, 100):
            card.setWidth(width)
            turn(.1)
            self.assertLessEqual(tabs.width(), tabs.parentItem().width())
            self.assertAlmostEqual(tabs.mapToItem(card, QPointF(tabs.width()/2, 0)).x(), width/2, delta=.5)

    def test_title_and_status(self):
        view, card, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
import Casa.Theme
C.Card {
    width: 360; height: 210; title: "Checks"; flush: true
    bodyMargin: C.ControlMetrics.cardMargin
    subtitleName: "problem"; subtitleColor: Theme.colors.danger; subtitle: "Problem"
    property color danger: Theme.colors.danger
    tools: C.Button { objectName: "tool"; text: "Copy"; visible: false }
    headerExtra: C.Tabs { objectName: "tabs"; visible: false; model: [{text:"A"},{text:"B"}] }
}""")
        self.addCleanup(view.close)
        title = card.property('headRow').childItems()[0]
        tool = card.findChild(QQuickItem, 'tool')
        tabs = card.findChild(QQuickItem, 'tabs')
        problem = card.findChild(QQuickItem, 'problem')

        def top(item):
            return item.mapToItem(card, QPointF()).y()

        def line():
            turn(0.08)
            return top(title) + title.property('topPadding')

        original = line()
        tool.setVisible(True)
        self.assertEqual(line(), original)
        self.assertAlmostEqual(top(tool) + tool.height()/2, original + card.property('titleHeight')/2, delta=1)
        # The sample measures this margin both before and after the preview tools arrive.
        rows = measure(view, _setup.shared('gui.casa.style.design'))
        header, = (row for row in rows if row['kind'] == 'header')
        self.assertTrue(header['ok'], header)
        tool.setHeight(54)
        self.assertEqual(line(), original)
        self.assertGreaterEqual(top(tool), original + card.property('titleHeight'))
        self.assertGreaterEqual(top(problem), top(tool) + tool.height())
        self.assertEqual(problem.property('color'), card.property('danger'))
        tool.setVisible(False)
        card.setProperty('titleShown', False)
        tabs.setVisible(True)
        turn()
        self.assertEqual(top(tabs), card.property('bodyMargin'))
