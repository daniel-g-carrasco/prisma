# SPDX-License-Identifier: GPL-3.0-or-later
"""Every lane of a scroll bar takes the ground of the band beside it (Daniel 21/11/2026: under the totals the horizontal
bar's lane stayed white, «dove scorre la barra in basso deve prendere il colore panna come nella riga sopra... che d'ora
in poi non ricapiti»): the horizontal lane and the corner at the bottom right have the heading's ground, in both
themes, and the vertical lane beside the heading and the totals; in the DataTable and in the Table. The rule is in
ControlMetrics («The edges») and docs/27, rule 12."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QObject
from PySide6.QtGui import QColor

from ._surface_probe import capture, scene
from .table_fixtures import TableScene

TABLE = """
import QtQuick
import Casa.Controls as C
Rectangle {
    width: 420; height: 300; color: "#126948"
    C.Table { anchors.fill: parent; framed: true; headerName: "laneHeader"; totalName: "laneTotal"
        columns: [{key: "a", title: "One", minWidth: 220}, {key: "b", title: "Two", minWidth: 220}]
        total: ({a: "Total", b: "99"})
        model: Array.from({length: 60}, (_, i) => ({a: "Synthetic row " + i, b: String(i)})) }
}
"""


def distance(a, b):
    return max(abs(a.red() - b.red()), abs(a.green() - b.green()), abs(a.blue() - b.blue()))


class LaneGroundTests(unittest.TestCase):
    def test_the_horizontal_lane_and_the_corner_take_the_bands_ground(self):
        for theme in ('light', 'dark'):
            s = TableScene(False, options={'theme': theme})
            try:
                s.root.setProperty('width', 640)       # narrower than its rows: a horizontal bar
                s.root.setProperty('height', 420)
                s.wait()
                bar = s.root.findChild(QObject, 'dataHorizontalBar')
                self.assertTrue(bar.isVisible(), 'the rows run wider than the table: a horizontal bar')
                lane = s.root.findChild(QObject, 'horizontalLane')
                s.call('redraw')
                s.wait()
                image = capture(s.root)
                # the ground of the bands (the heading's, the totals'): the theme's panel (a pixel of the heading may be
                # lit by the pointer)
                band = QColor(s.tokens.property('colors')['panel'])
                width, height = image.width(), image.height()
                y = height - round(lane.height() / 2) - 1
                # the thumb lies over the lane from the left (the rows scrolled to their start): the lane past it
                thumb = bar.property('contentItem')
                past = round(thumb.mapToItem(s.root, thumb.width(), 0).x()) + 12
                header, footer = s.root.property('headerHeight'), s.root.property('footerHeight')
                spots = [(max(past, width // 2), y, 'the lane past the thumb'), (width - 14, y, 'the corner of the two lanes'),
                         (width - 5, round(header / 2), 'the vertical lane beside the heading')]
                if footer:
                    spots.append((width - 5, height - round(lane.height()) - round(footer / 2), 'the vertical lane beside the totals'))
                for x, y, where in spots:
                    with self.subTest(theme=theme, where=where):
                        color = image.pixelColor(x, y)
                        self.assertLessEqual(distance(color, band), 6, f'{where}: {color.name()} != {band.name()}')
            finally:
                s.close()

    def test_the_lanes_of_the_simple_table(self):
        """The Table: heading and totals run under the vertical lane; the horizontal lane, over the rows above the
        totals, takes their ground."""
        for theme in ('light', 'dark'):
            view, root, _engine, _component = scene(TABLE, {'theme': theme, 'reducedMotion': True})
            try:
                image = capture(root)
                header, total = root.findChild(QObject, 'laneHeader'), root.findChild(QObject, 'laneTotal')
                band = header.property('color')
                bar, lane = root.findChild(QObject, 'tableHorizontalBar'), root.findChild(QObject, 'tableHorizontalLane')
                self.assertTrue(bar.isVisible(), 'columns wider than the table: a horizontal bar')
                width, height = image.width(), image.height()
                thumb = bar.property('contentItem')
                past = round(thumb.mapToItem(root, thumb.width(), 0).x()) + 12
                lane_y = round(lane.mapToItem(root, 0, lane.height() / 2).y())
                for x, y, where in ((max(past, width // 2), lane_y, 'the horizontal lane past the thumb'),
                                    (width - 5, lane_y, 'the corner of the two lanes'),
                                    (width - 5, round(header.height() / 2), 'the vertical lane beside the heading'),
                                    (width - 5, height - round(total.height() / 2), 'the vertical lane beside the totals')):
                    with self.subTest(theme=theme, where=where):
                        color = image.pixelColor(x, y)
                        self.assertLessEqual(distance(color, band), 6, f'{where}: {color.name()} != {band.name()}')
            finally:
                view.close()


if __name__ == '__main__':
    unittest.main()
