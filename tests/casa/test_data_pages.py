# SPDX-License-Identifier: GPL-3.0-or-later
"""The data page (DataSheet) and the summary page (SummarySheet, SummaryFigures, TotalsTree) keep the rule of
docs/27-pagine-di-dati.md: a column of limited width in the middle, two balanced columns of tiles only when they fit,
values by their kind, the results' parts on one line, the totals in their order and to the level asked."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]

PROBE = r'''
import json, os, sys, tempfile
from pathlib import Path
sys.path[:0] = [os.environ["PROBE_SRC"], os.environ["PROBE_TESTS"]]
import _setup
from PySide6.QtCore import QPointF, QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
app = QApplication.instance() or QApplication([])
controls = _setup.shared('gui.casa.controls')
resources = _setup.shared('gui.casa.resources')
view = QQuickView()
view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
controls.install_controls(view.engine(), dict(theme="light", reducedMotion=True),
                          resources=resources.Resources(Path(controls.__file__).parent), translate=str)
qml = """
import QtQuick
import Casa.Theme
import Casa.Controls as M
Rectangle {
  objectName: "root"; width: 1600; height: 1000; color: Theme.colors.panel
  property var groups: [
    {title: "Documento", rows: [
      {label: "Intestazione", value: "Comune di Esempio"},
      {label: "Oggetto", kind: "long", value: "UN OGGETTO MOLTO LUNGO CHE VA A CAPO PERCHE' NON STA ACCANTO AL SUO NOME NEL RIQUADRO DI QUESTA PAGINA"},
      {label: "Responsabile", value: ""},
      {label: "Data", kind: "date", value: "14/02/2025"}]},
    {title: "Contenuto", rows: [{label: "Voci", kind: "number", value: "128"}]},
    {title: "Parametri", rows: [
      {label: "Spese generali", kind: "percent", value: "15 %"},
      {label: "Utili sul costo", kind: "bool", value: true},
      {label: "Oneri detratti", kind: "bool", value: false},
      {label: "Aumento", kind: "percent", value: "0 %"},
      {label: "Descrizione", value: "Percentuale"}]},
    {title: "Firma", rows: [{label: "Firmato", kind: "bool", value: true}]}]
  M.DataSheet { objectName: "sheet"; anchors.fill: parent; visible: !summaryShown; groups: parent.groups
                yesText: "Si"; noText: "No"; emptyText: "Non indicato" }
  property bool summaryShown: false
  M.SummarySheet {
    objectName: "summary"; anchors.fill: parent; visible: parent.summaryShown
    figures: [{label: "Totale", figure: "419.503,50", unit: "EUR", detail: "128 voci"},
              {label: "Manodopera", figure: "81.377,12", unit: "EUR", badge: "Parziale", detail: "117 voci su 128"},
              {label: "Oneri", figure: "9.840,00", unit: "EUR", detail: "2,3 %"},
              {label: "Base d'asta", figure: "409.663,50", unit: "EUR", detail: "totale meno gli oneri"}]
    model: [{id: "all", text: "Tutto", amount: "100", value: 100, children: [
      {id: "a", text: "A", amount: "30", value: 30, children: [{id: "a1", text: "A1", amount: "10", value: 10}, {id: "a2", text: "A2", amount: "20", value: 20}]},
      {id: "b", text: "B", amount: "60", value: 60, children: [{id: "b1", text: "B1", amount: "60", value: 60}]},
      {id: "c", text: "C", amount: "10", value: 10}]}]
    labels: ({title: "Importi", name: "Capitolo", amount: "Importo", share: "Sul totale", parentShare: "Sul capitolo",
              byAmount: "Per importo", levels: "Livelli", all: "Tutti"})
  }
}"""
with tempfile.NamedTemporaryFile("wb", suffix=".qml", delete=False) as f:
    f.write(qml.encode())
view.setSource(QUrl.fromLocalFile(f.name))
view.resize(1600, 1000); view.show(); QTest.qWait(400)
root = view.rootObject()

def items(item, name):
    found = [item] if item.objectName() == name else []
    for child in item.childItems():
        found += items(child, name)
    return found

def box(item):
    at = item.mapToItem(root, QPointF(0, 0))
    return [round(at.x(), 1), round(at.y(), 1), round(item.width(), 1), round(item.height(), 1)]

def sheet_state():
    body = items(root, "dataSheetBody")[0]
    count = items(root, "sheet")[0].property("columns")
    columns = [items(root, "dataColumn%d" % i)[0] for i in range(count)]
    values = {}
    for row in items(root, "dataRow"):
        value = items(row, "dataValue")[0]; words = items(row, "dataWords")[0]; mark = items(row, "dataMark")[0]
        name = items(row, "dataName")[0]
        values[name.property("text")] = dict(row=box(row), value=box(value), text=words.property("text"),
            color=words.property("color").name(), mark=mark.property("name") if mark.isVisible() else "",
            tnum=bool(words.property("font").featureTags()), height=row.height(), words_x=box(words)[0],
            right=words.property("cursorRectangle").x() > words.width() / 2)
    titles = [box(t) for t in items(root, "dataGroupTitle")]
    tiles = [box(t) for t in items(root, "dataTile")]
    return dict(body=box(body), columns=[box(c) for c in columns], values=values, titles=titles, tiles=tiles,
                width=root.width())

out = {}
for width in (2400, 1600, 600):
    view.resize(width, 1000); QTest.qWait(300)
    out[str(width)] = sheet_state()
view.resize(1600, 1000); root.setProperty("summaryShown", True); QTest.qWait(400)
tree = items(root, "totalsTree")[0]
figures = [box(items(root, "summaryFigure%d" % i)[0]) for i in range(4)]
names = [box(n) for n in items(root, "summaryFigureName")] if items(root, "summaryFigureName") else []
def rows():
    view_ = items(tree, "totalsRows")[0]
    return [n.property("text") for n in items(view_, "totalsName")]
out["summary"] = dict(column=box(items(root, "summaryColumn")[0]), figures=figures, tree=box(tree),
                      lead=items(tree, "totalsLeadName")[0].property("text"), rows=rows(),
                      count=tree.property("count"), levels=tree.property("levels"))
tree.setProperty("sortByAmount", True); QTest.qWait(100)
out["summary"]["sorted"] = rows()
tree.expandTo(1); QTest.qWait(100)
out["summary"]["level1"] = rows()
print(json.dumps(out))
view.close(); os.unlink(f.name)
'''


def probe() -> dict:
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR='1',
               PROBE_SRC=str(TESTS.parent / 'src'), PROBE_TESTS=str(TESTS))
    done = subprocess.run([sys.executable, '-c', PROBE], env=env, capture_output=True, text=True, timeout=180,
                          cwd=str(TESTS), check=False)
    lines = [line for line in done.stdout.splitlines() if line.startswith('{')]
    if done.returncode or not lines:
        raise AssertionError(done.stdout + done.stderr)
    return json.loads(lines[-1])


class DataAndSummaryPages(unittest.TestCase):
    READING, GAP, PAD, PAGE_X = 440, 16, 12, 28    # Theme.size.READING, Theme.space.XL, Layout.TITLE_X, Layout.PAGE

    @classmethod
    def setUpClass(cls):
        cls.got = probe()

    def test_the_sheet_stops_growing_and_stands_in_the_middle(self):
        for width in ('2400', '1600'):
            got = self.got[width]
            body = got['body']
            self.assertEqual(len(got['columns']), 2, width)
            self.assertAlmostEqual(body[2], 2 * self.READING + self.GAP, delta=1, msg=width)
            middle = body[0] + body[2] / 2
            self.assertLess(abs(middle - got['width'] / 2), 12, width)   # the page's own bar lane makes the page a little narrower

    def test_one_column_when_two_do_not_fit(self):
        got = self.got['600']
        self.assertEqual(len(got['columns']), 1)
        self.assertGreaterEqual(got['body'][0], self.PAGE_X)

    def test_the_columns_are_balanced(self):
        left, right = self.got['1600']['columns']
        tallest = max(tile[3] for tile in self.got['1600']['tiles'])
        self.assertLess(abs(left[3] - right[3]), tallest)

    def test_titles_and_rows_on_the_same_line_inside(self):
        got = self.got['1600']
        tile = got['tiles'][0]
        title = got['titles'][0]
        self.assertAlmostEqual(title[0], tile[0] + self.PAD, delta=1)
        first = got['values']['Intestazione']['row']
        self.assertAlmostEqual(first[0], tile[0] + self.PAD, delta=1)
        self.assertAlmostEqual(first[1], tile[1] + self.PAD, delta=1)
        self.assertAlmostEqual(first[0] + first[2], tile[0] + tile[2] - self.PAD, delta=1)

    def test_values_by_their_kind(self):
        values = self.got['1600']['values']
        short = values['Intestazione']
        self.assertAlmostEqual(short['value'][0] + short['value'][2], short['row'][0] + short['row'][2], delta=1)
        self.assertEqual(short['words_x'], short['value'][0])
        self.assertFalse(short['right'])
        self.assertTrue(values['Voci']['right'] and values['Spese generali']['right'])
        long = values['Oggetto']
        self.assertAlmostEqual(long['words_x'], short['words_x'], delta=1)
        self.assertGreater(long['height'], 3 * short['height'])
        self.assertEqual((values['Utili sul costo']['mark'], values['Utili sul costo']['text']), ('sign:check', 'Si'))
        self.assertEqual((values['Oneri detratti']['mark'], values['Oneri detratti']['text']), ('control:minus', 'No'))
        self.assertNotEqual(values['Oneri detratti']['color'], values['Utili sul costo']['color'])
        self.assertEqual(values['Responsabile']['text'], 'Non indicato')
        self.assertEqual(values['Responsabile']['color'], values['Oneri detratti']['color'])
        self.assertTrue(values['Voci']['tnum'] and values['Data']['tnum'] and values['Spese generali']['tnum'])
        self.assertFalse(values['Intestazione']['tnum'])

    def test_a_tile_of_one_row(self):
        tiles = self.got['1600']['tiles']
        smallest = min(tile[3] for tile in tiles)
        row = self.got['1600']['values']['Firmato']['row']
        self.assertAlmostEqual(smallest, row[3] + 2 * self.PAD, delta=1)

    def test_the_results_stand_on_one_line_and_end_with_the_figures(self):
        got = self.got['summary']
        self.assertEqual(len({figure[1] for figure in got['figures']}), 1)
        self.assertEqual(len({figure[3] for figure in got['figures']}), 1)
        self.assertAlmostEqual(got['figures'][0][0], got['column'][0], delta=1)
        self.assertLessEqual(got['column'][2], 2 * self.READING + self.GAP)

    def test_the_totals_order_and_levels(self):
        got = self.got['summary']
        self.assertEqual(got['lead'], 'Tutto')
        self.assertEqual(got['rows'], ['A', 'A1', 'A2', 'B', 'B1', 'C'])
        self.assertEqual(got['sorted'], ['B', 'B1', 'A', 'A2', 'A1', 'C'])
        self.assertEqual(got['level1'], ['B', 'A', 'C'])
        self.assertEqual(got['levels'], 2)


if __name__ == '__main__':
    unittest.main()
