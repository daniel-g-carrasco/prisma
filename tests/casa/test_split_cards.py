# SPDX-License-Identifier: GPL-3.0-or-later
"""SplitCards: a page of two cards with a divider the pointer and the keys move (Daniel 21/11/2026, Quotario's price
list), each card never under its least, the shares kept with the arrangement and kept through a resize."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPoint, Qt

from . import _pointer as gesture
from ._surface_probe import APP, scene, until

SOURCE = """import QtQuick
import Casa.Controls as C
C.SplitCards {
    objectName: "splitCards"; width: 600; height: 500; memoryKey: "prices"
    C.Card { objectName: "upper"; title: "Upper" }
    C.Card { objectName: "lower"; title: "Lower" }
}"""


def wait(seconds=0.3):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


class SplitCardsTests(unittest.TestCase):
    def test_cards_and_divider_share_the_room_after_a_phase_change(self):
        source = """import QtQuick
import Casa.Controls as C
Item {
    width: 320; height: 920
    property bool phase: false
    property real splitHeight: 848
    C.Button {
        objectName: "changePhase"; y: 42; width: 100; height: 26; text: "Prices"
        onClicked: parent.phase = true
    }
    C.Button {
        objectName: "otherPhase"; x: 110; y: 42; width: 100; height: 26; text: "Other"
        onClicked: parent.phase = false
    }
    C.SplitCards {
        objectName: "split"; width: parent.width; y: 72; height: parent.splitHeight; visible: parent.phase
        least: 100
        C.Card { objectName: "upper" }
        C.Card { objectName: "lower" }
    }
}"""
        view, root, _engine, _component = scene(source)
        self.addCleanup(view.close)
        controls = {item.objectName(): item for item in walk(root)}
        prices = controls['changePhase']
        other = controls['otherPhase']
        enter = prices.mapToScene(prices.boundingRect().center()).toPoint()
        leave = other.mapToScene(other.boundingRect().center()).toPoint()
        for height in (848, 243, 90, 4, 848):
            root.setProperty('splitHeight', height)
            gesture.click(view, enter)
            until(lambda: root.property('phase'))
            items = {i.objectName(): i for i in walk(root)}
            upper, lower, divider = (items[name] for name in ('upper', 'lower', 'splitDivider0'))
            self.assertAlmostEqual(upper.y() + upper.height(), divider.y())
            self.assertAlmostEqual(divider.y() + divider.height(), lower.y())
            self.assertAlmostEqual(lower.y() + lower.height(), height)
            gesture.click(view, leave)
            until(lambda: not root.property('phase'))

    def test_hiding_a_page_does_not_resize_the_tables_in_its_cards(self):
        view, root, _engine, _component = scene(SOURCE)
        self.addCleanup(view.close)
        cards = [i for i in walk(root) if i.objectName() in ('upper', 'lower')]
        self.assertEqual(len(cards), 2)
        changes = []
        for card in cards:
            card.heightChanged.connect(lambda: changes.append([c.height() for c in cards]))
        root.setVisible(False)
        APP.processEvents()
        root.setVisible(True)
        APP.processEvents()
        self.assertEqual(changes, [])
        cards[1].setVisible(False)
        until(lambda: cards[0].height() == root.height())
        cards[1].setVisible(True)
        until(lambda: abs(cards[0].height() - cards[1].height()) <= 1)

    def test_divider_pointer_keys_least_and_memory(self):
        view, root, _engine, _component = scene(SOURCE)
        self.addCleanup(view.close)
        wait()
        items = {i.objectName(): i for i in walk(root)}
        upper, lower, divider = items['upper'], items['lower'], items['splitDivider0']
        gap = root.property('gap')
        self.assertAlmostEqual(upper.height(), lower.height(), delta=1, msg='even at the start')
        self.assertAlmostEqual(upper.height() + gap + lower.height(), 500, delta=1)
        marker = items['splitDividerLine']
        self.assertFalse(marker.isVisible())
        start = divider.mapToScene(divider.boundingRect().center()).toPoint()
        gesture.press(view, start)
        self.assertTrue(marker.isVisible())
        for step in range(1, 7):
            gesture.move(view, start + QPoint(0, step * 10))
            wait(0.02)
            self.assertAlmostEqual(upper.y() + upper.height(), divider.y())
            self.assertAlmostEqual(divider.y() + divider.height(), lower.y())
            self.assertAlmostEqual(lower.y() + lower.height(), root.height())
        gesture.release(view, start + QPoint(0, 60))
        wait()
        self.assertAlmostEqual(upper.height() - lower.height(), 120, delta=2, msg='the divider followed the pointer')
        self.assertFalse(marker.isVisible(), 'pointer release clears the accent line')
        self.assertEqual(root.property('sizeKey'), 'split:prices')
        before = upper.height()
        gesture.key(view, Qt.Key.Key_Up)
        wait()
        self.assertAlmostEqual(before - upper.height(), root.property('step'), delta=1, msg='Up moves it a step')
        for _ in range(40):
            gesture.key(view, Qt.Key.Key_Down)
        wait()
        self.assertAlmostEqual(lower.height(), root.property('least'), delta=1, msg='never under its least')
        share = upper.height() / (upper.height() + lower.height())
        root.setProperty('height', 800)
        wait()
        self.assertAlmostEqual(upper.height() / (upper.height() + lower.height()), share, delta=0.12,
                               msg='the shares kept through a resize')


if __name__ == '__main__':
    unittest.main()
