# SPDX-License-Identifier: GPL-3.0-or-later
"""The preview keeps the page one reads when its width changes (Daniel 18/12/2026, Export: «ridimensionando i pannelli
laterali la preview del documento scorre»): the side panels narrow or widen the view, the pages are drawn larger or
smaller, and the same place of the same page stays at the top of the view."""
import unittest

import _setup  # noqa: F401
from PySide6.QtQuick import QQuickItem

from ._surface_probe import scene
from .test_card_rows import turn


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def place(preview, flick):
    """The page at the top of the view and how far down it the view begins, as a share of the page's height."""
    rows = sorted((i for i in walk(preview) if i.objectName() == 'exportPreviewPage'), key=lambda i: i.y())
    top = flick.property('contentY')
    row = [r for r in rows if r.y() <= top][-1]
    return row.property('page'), (top - row.y()) / row.height()


class PreviewPlace(unittest.TestCase):
    def test_width_changes_keep_the_page_and_the_place(self):
        view, root, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
Item { width: 900; height: 600
    C.PagedPreview { id: sheets; objectName: "sheets"; anchors.fill: parent; paperWidth: 794
        pages: Array.from({length: 30}, (_, index) => ({page: index + 1, ratio: 1.41, source: ""})) }
    function jump(page) { sheets.goToPage(page, false) }
}""")
        self.addCleanup(view.close)
        preview = root.findChild(QQuickItem, 'sheets')
        flick = preview.findChild(QQuickItem, 'exportPreview').property('contentItem')
        turn(.2)
        root.jump(12)
        turn(.1)
        flick.setProperty('contentY', flick.property('contentY') + 300)
        turn(.1)
        page, share = place(preview, flick)
        self.assertEqual(page, 12)
        self.assertGreater(share, .2)
        for width in (520, 760, 1300, 900):
            with self.subTest(width=width):
                root.setWidth(width)
                turn(.15)
                after, moved = place(preview, flick)
                self.assertEqual(after, page)
                self.assertAlmostEqual(moved, share, delta=.01)
                self.assertEqual(preview.property('currentPage'), 12)
        # a zoom keeps its own centre, and the user's scroll is the new place to keep
        flick.setProperty('contentY', flick.property('contentY') + 900)
        turn(.1)
        page, share = place(preview, flick)
        root.setWidth(640)
        turn(.15)
        self.assertEqual(place(preview, flick)[0], page)
        self.assertAlmostEqual(place(preview, flick)[1], share, delta=.01)


if __name__ == '__main__':
    unittest.main()
