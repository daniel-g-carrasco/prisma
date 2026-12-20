# SPDX-License-Identifier: GPL-3.0-or-later
"""Where a card's head carries it (Daniel 18/12/2026: «ovunque si passi sulla barra del titolo compare il puntatore a
quattro frecce, e trascinando in qualunque punto la scheda si scompone in più pezzi»). The four arrows show only on
what carries: the title of a card alone, each tab of a group; never on the rest of the head nor on its commands. A
press carries only past the theme's distance; a tab carries its own card only, the group stays whole without it."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPointF, QUrl

from . import _pointer as pointer
from ._geometry import visible
from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))
PANEL = QUrl.fromLocalFile(str(FIXTURES / 'panel.qml'))
PANELS = [{'id': 'project', 'title': 'Synthetic tree', 'source': PANEL},
          {'id': 'checks', 'title': 'Synthetic description', 'source': PANEL},
          {'id': 'extra', 'title': 'Synthetic extra', 'zone': 'bottom', 'source': PANEL}]
# the three cards in one group of tabs at the bottom
GROUPED = {'one': {'panels': ['project', 'checks', 'extra'], 'zones': {'project': 'bottom', 'checks': 'bottom'}}}


def wait(seconds=.6):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class HeadGrip(WorkbenchFixture, unittest.TestCase):
    def open(self, workspaces):
        page = self.module('pages').Page
        ctl, window, _ = self.make(pages=[page('one', 'One', PAGE)],
                                   extra_services={'panels': PANELS, 'workspaces': workspaces,
                                                   'layout_pins': {'checks_open': True}},
                                   window_size=(1400, 860))
        wait(1.2)
        self.window, self.area = window, self.find(window, 'workspace')
        return ctl, window

    def cursor(self, point):
        pointer.move(self.window, point)
        wait(.05)
        return self.window.cursor().shape().name

    def head_points(self, card):
        """Points along the middle of the head's row, every 9 px, from the card's border to the other."""
        head = card.property('headRow').parentItem()
        y = head.mapToScene(QPointF(0, head.height() / 2)).y()
        left = card.mapToScene(QPointF(1, 0)).x()
        return [QPointF(left + x, y).toPoint() for x in range(0, int(card.width()) - 2, 9)]

    def inside(self, item, point):
        local = item.mapFromScene(QPointF(point))
        return 0 <= local.x() <= item.width() and 0 <= local.y() <= item.height()

    def test_only_the_title_of_a_card_alone_shows_the_arrows(self):
        _ctl, window = self.open({'one': {'panels': ['project', 'checks']}})
        card = self.find(window, 'leftPanel')
        title = card.property('titleItem') or card.property('headRow').childItems()[0]
        commands = [i for i in visible(card) if i.objectName() in ('cardClose', 'cardHelp')]
        self.assertTrue(commands)
        seen = {'title': set(), 'other': set()}
        for point in self.head_points(card):
            where = 'title' if self.inside(title, point) else 'other'
            seen[where].add(self.cursor(point))
        self.assertEqual(seen['title'], {'SizeAllCursor'})
        self.assertNotIn('SizeAllCursor', seen['other'])
        for command in commands:
            self.assertNotEqual(self.cursor(command.mapToScene(command.boundingRect().center()).toPoint()),
                                'SizeAllCursor', command.objectName())

    def test_the_rest_of_the_head_does_not_carry(self):
        _ctl, window = self.open({'one': {'panels': ['project', 'checks']}})
        card = self.find(window, 'leftPanel')
        title = card.property('titleItem') or card.property('headRow').childItems()[0]
        blank = [p for p in self.head_points(card) if not self.inside(title, p)]
        for start in (blank[0], blank[len(blank) // 2], card.mapToScene(QPointF(5, 5)).toPoint()):
            pointer.press(window, start)
            for step in range(1, 7):
                pointer.move(window, start + QPointF(30 * step, 25 * step).toPoint())
            wait(.1)
            dragged = self.area.property('draggedPanel')
            pointer.release(window, start + QPointF(180, 150).toPoint())
            wait(.5)
            self.assertEqual(dragged, '', start)
            self.assertEqual(card.property('zone'), 'left')

    def test_a_tab_carries_only_its_card_past_the_distance(self):
        _ctl, window = self.open(GROUPED)
        cards = {key: self.find(window, name) for key, name in
                 (('project', 'leftPanel'), ('checks', 'checksPanel'), ('extra', 'panel_extra'))}
        self.assertEqual({c.property('zone') for c in cards.values()}, {'bottom'})
        front = next(c for c in cards.values() if c.isVisible() and c.opacity() > .5)
        tabs = self.find(window, front.property('panelId') + 'GroupTabs')
        segments = [b for b in visible(tabs) if b.property('textCut') is not None]
        self.assertEqual(len(segments), 3)
        # the arrows on every tab, never on the blank of the head around them
        for segment in segments:
            self.assertEqual(self.cursor(segment.mapToScene(segment.boundingRect().center()).toPoint()), 'SizeAllCursor')
        outside = [p for p in self.head_points(front) if not self.inside(tabs, p)]
        self.assertTrue(outside)
        self.assertNotIn('SizeAllCursor', {self.cursor(p) for p in outside})
        # a short move is a click: the tab comes forward, nothing is carried
        behind = segments[2]
        name = behind.property('text')
        start = behind.mapToScene(behind.boundingRect().center()).toPoint()
        pointer.press(window, start)
        pointer.move(window, start + QPointF(3, 2).toPoint())
        wait(.05)
        self.assertEqual(self.area.property('draggedPanel'), '')
        pointer.release(window, start + QPointF(3, 2).toPoint())
        wait(.4)
        shown = next(c for c in cards.values() if c.isVisible() and c.opacity() > .5 and c.property('zone') == 'bottom')
        self.assertEqual(shown.property('title'), name)
        # carried past the distance: that card only, the other two stay a group with their tabs
        for which in (1, 0):
            front = next(c for c in cards.values() if c.property('grouped') and c.isVisible() and c.opacity() > .5)
            tabs = self.find(window, front.property('panelId') + 'GroupTabs')
            segment = [b for b in visible(tabs) if b.property('textCut') is not None][which]
            carried = next(c for c in cards.values() if c.property('title') == segment.property('text'))
            start = segment.mapToScene(segment.boundingRect().center()).toPoint()
            end = self.area.mapToScene(QPointF(self.area.width() - 6, self.area.height() / 3)).toPoint()
            pointer.press(window, start)
            try:
                for step in range(1, 10):
                    pointer.move(window, start + (end - start) * step / 9)
                    wait(.03)
                wait(.5)
                self.assertEqual(self.area.property('draggedPanel'), carried.property('panelId'))
                lift = self.find(window, 'cardLift')
                self.assertTrue(lift.isVisible())
                self.assertTrue(lift.property('titleShown'), 'the lift is the card alone, with its title')
                stay = [c for c in cards.values() if c is not carried and c.property('zone') == 'bottom']
                self.assertTrue(any(c.isVisible() and c.opacity() > .5 for c in stay), 'the group stays in its place')
                for card in stay:
                    members = card.property('members')
                    titles = [members.property(i).toQObject().property('title')
                              for i in range(members.property('length').toInt())]
                    self.assertNotIn(carried.property('title'), titles)
            finally:
                pointer.release(window, end)
            wait(.8)
            self.assertEqual(carried.property('zone'), 'right')
        self.assertFalse(any(c.property('grouped') for c in cards.values() if c.property('zone') == 'bottom'))


if __name__ == '__main__':
    unittest.main()
