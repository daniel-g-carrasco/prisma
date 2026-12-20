# SPDX-License-Identifier: GPL-3.0-or-later
"""The dock title stays put. Tabs retain the body margin."""
import unittest

import _setup
from PySide6.QtCore import QPointF
from PySide6.QtQuick import QQuickItem

from ._geometry import measure, row_records, visible
from ._surface_probe import scene
from .test_card_rows import turn


class Heading(unittest.TestCase):
    def test_tabs_in_a_head_row_are_the_title_bar(self):
        view, card, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
C.Card { width: 380; height: 190; flush: true
    headRows: C.Tabs { objectName: "tabs"; model: [{text:"First"},{text:"Second"}] }
}""")
        self.addCleanup(view.close)
        tabs = card.findChild(QQuickItem, 'tabs')
        inset = card.property('headInset')
        for width in (380, 100):
            card.setWidth(width)
            turn(.1)
            corner = tabs.mapToItem(card, QPointF())
            self.assertEqual((corner.x(), corner.y(), tabs.width(), tabs.height()),
                             (inset, inset, width - 2 * inset, _setup.shared('gui.casa.style.design').Size.CONTROL))

    def test_preview_toolbar_geometry_and_page_number(self):
        view, card, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
C.Card {
    width: 800; height: 190; title: "Computo metrico"; flush: true
    property string pattern: "Pagina {n} di {total}"
    tools: C.PreviewTools { preview: sheets; labels: ({pageOf: pattern, goToPage: "Vai alla pagina"}) }
    C.PagedPreview { id: sheets; anchors.fill: parent
        pages: Array.from({length: 43}, (_, index) => ({page: index + 1, ratio: 1.41, source: ""})) }
    function jump(page) { sheets.goToPage(page, false) }
}""")
        self.addCleanup(view.close)
        card.jump(17)
        turn()
        rows = row_records(view)
        self.assertTrue({'centers', 'gaps', 'heights', 'baselines', 'title', 'margins'} <=
                        {row['name'].rsplit('.', 1)[1] for row in rows if row['name'].startswith('exportPreviewBar.')})
        self.assertEqual([row for row in rows if not row['ok']], [])
        bar = next(item for item in visible(card) if item.objectName() == 'exportPreviewBar')

        def words():
            return [item.property('text') for item in sorted(bar.childItems(), key=lambda item: item.x())
                    if item.isVisible() and not item.inherits('QQuickAbstractButton')]

        self.assertEqual(words(), ['Pagina', '17', 'di 43', '100 %'])
        width, right = bar.width(), bar.x() + bar.width()
        for page in (1, 8, 24, 43):
            card.jump(page)
            turn(.05)
            self.assertEqual(words(), ['Pagina', str(page), 'di 43', '100 %'])
            self.assertEqual((bar.width(), bar.x() + bar.width()), (width, right))
        card.setProperty('pattern', "{total} pages, showing {n}")
        turn(.05)
        self.assertEqual(words(), ['43 pages, showing', '43', '100 %'])
        card.setProperty('pattern', "{n} / {total}")
        turn(.05)
        self.assertEqual(words(), ['43', '/ 43', '100 %'])

    def test_wrapped_tabs_preserve_the_inset_and_show_every_word(self):
        # out of a title bar: there the tabs are a control high (test_tabs_in_a_head_row_are_the_title_bar)
        view, card, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
Item { width: 720; height: 240
    C.Tabs { objectName: "tabs"; wrapLabels: true; width: parent.width
        model: ["How the price is built", "Uses in this document", "Entry details", "Description"] }
}""")
        self.addCleanup(view.close)
        tabs = card.findChild(QQuickItem, 'tabs')
        turn(.1)
        ordinary = tabs.height()
        for width in (360, 720):
            card.setWidth(width)
            turn(.2)
            self.assertEqual(tabs.height() > ordinary, width == 360)
            face = tabs.property('contentItem')
            self.assertEqual(face.y(), _setup.shared('gui.casa.style.design').Layout.PAD)
            self.assertEqual(face.x(), face.y())
            self.assertEqual(tabs.height() - face.height(), 2 * face.y())
            buttons = [i for i in visible(tabs) if i.property('textCut') is not None]
            self.assertEqual(len(buttons), 4)
            for button in buttons:
                label = button.property('contentItem')
                if label.property('text') == 'Description':
                    self.assertEqual(label.property('lineCount'), 1)
                self.assertLessEqual(label.property('contentHeight'), label.height() + 1)
                self.assertLessEqual(label.property('contentWidth'), label.width() + 1)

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

        design = _setup.shared('gui.casa.style.design')

        def bar_ok():
            turn(0.08)
            rows = [row for row in measure(view, design) if row['kind'].startswith('bar')]
            self.assertTrue(rows)
            self.assertEqual([row for row in rows if not row['ok']], [])

        # Daniel 18/12/2026 («le barre del titolo, qualsiasi elemento contengano, ... devono avere le stesse dimensioni,
        # e da tutti gli elementi ci devono essere gli stessi spazi»): the title's box is a control high, headInset from
        # the border, its words in its middle
        inset, control = card.property('headInset'), design.Size.CONTROL
        self.assertEqual(card.property('headTop'), inset)
        turn(0.08)
        self.assertEqual((top(title), title.height()), (inset, control))
        bar_ok()
        # a tool of the title's bar: a control high, as far from the border as the title
        tool.setVisible(True)
        turn(0.08)
        self.assertEqual((top(tool), tool.height(), top(title)), (inset, control, inset))
        bar_ok()
        # a tool taller than a control goes under the title's bar
        tool.setHeight(54)
        turn(0.08)
        self.assertEqual(top(title), inset)
        self.assertGreaterEqual(top(tool), inset + control + inset)
        self.assertGreaterEqual(top(problem), top(tool) + tool.height())
        self.assertEqual(problem.property('color'), card.property('danger'))
        tool.setVisible(False)
        card.setProperty('titleShown', False)
        tabs.setVisible(True)
        turn()
        self.assertEqual(top(tabs), inset)
        bar_ok()
