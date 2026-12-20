# SPDX-License-Identifier: GPL-3.0-or-later
"""A summary built off the visible page must reserve the full height of its tiles."""
import tempfile
import unittest
from pathlib import Path

import _setup  # noqa: F401
from PySide6.QtCore import QPointF, QUrl
from PySide6.QtTest import QTest
from shiboken6 import delete

from ._surface_probe import until
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture


class SummaryLayoutTests(WorkbenchFixture, unittest.TestCase):
    def test_prepared_figures_clear_the_table_and_the_first_tab_fits(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        source = Path(folder) / 'Summary.qml'
        source.write_text("""import QtQuick
import Casa.Controls as C
C.SummarySheet {
    figures: [{label: "Totale del computo", figure: "1.234.567.890.123,45", unit: "€", detail: "7 voci"},
              {label: "Manodopera dell'intero documento", figure: "65.432,10", unit: "€",
               detail: "7 voci su 7 con dati di manodopera · 15 %"}]
    labels: ({name: "Categoria", amount: "Importo", share: "Sul totale", parentShare: "Sul livello sopra"})
    model: [{id: "all", text: "Tutte le categorie", amount: "1.234.567.890.123,45", value: 8765432.10}]
}""", encoding='utf8')
        page = self.module('pages').Page
        blank = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))
        pages = [page('general', 'Dati generali', blank), page('items', 'Computo', blank),
                 page('prices', 'Elenco prezzi', blank), page('books', 'Listini', blank),
                 page('summary', 'Riepilogo', QUrl.fromLocalFile(str(source)), preload=True)]
        controller, window, _theme = self.make(pages=pages, window_size=(720, 854))
        until(lambda: self.find(window, 'page_summary').property('contentReady'), 12)
        controller.select_page('summary')
        until(lambda: self.find(window, 'summaryFigure1') is not None)
        first = self.find(window, 'generalTab')
        file = self.find(window, 'fileButton')
        rows = set()
        for width in (720, 706, 600, 1100, 1440, 720):
            with self.subTest(width=width):
                window.resize(width, 854)
                QTest.qWait(120)
                self.assertLessEqual(window.minimumWidth(), width)
                self.assertEqual(window.width(), width)
                self.assertGreaterEqual(first.mapToScene(QPointF()).x(), file.mapToScene(QPointF(file.width(), 0)).x())
                self.assertLessEqual(first.mapToScene(QPointF(first.width(), 0)).x(), width)
                tree = self.find(window, 'totalsTree')
                rows.add(self.find(window, 'summaryFigures').property('lines'))
                for i in range(2):
                    tile = self.find(window, f'summaryFigure{i}')
                    self.assertGreater(tile.height(), 0)
                    for child in tile.childItems():
                        self.assertLessEqual(child.y() + child.height(), tile.height())
                    self.assertLess(tile.mapToItem(tree, QPointF(0, tile.height())).y(), 0)
        self.assertEqual(rows, {1, 2})

        # A cancelled preload can release a tile's content before its delegate.
        # Hold the delegate alive while its real QML column goes away.
        warnings = []
        engine = self.windows[-1][0]
        engine.warnings.connect(lambda errors: warnings.extend(error.toString() for error in errors))
        tile = self.find(window, 'summaryFigure0')
        delete(next(child for child in tile.childItems() if child.inherits('QQuickColumn')))
        self.assertFalse(warnings)
        self.assertEqual(tile.implicitHeight(), 0)
        self.assertGreater(self.find(window, 'summaryFigure1').implicitHeight(), 0)
