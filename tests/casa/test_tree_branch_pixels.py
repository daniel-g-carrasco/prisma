# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare the ink of the table and tree with a circular arc in physical pixels."""
import math
import os
import subprocess
import sys
import unittest
from pathlib import Path

from PySide6.QtCore import QPointF, QRect

from ._surface_matrix import walk
from .table_fixtures import TableScene

SCENE = """
import QtQuick
import Casa.Theme
import Casa.Controls as C
Rectangle {
    width: 1280; height: 800; color: Theme.colors.card
    property bool flushZone: true
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: table.rasterReady
    readonly property real radiusToken: Theme.radius.CARD
    readonly property real stroke: C.ControlMetrics.branchLine
    function renderedCell(row, column) { return table.view.itemAtCell(Qt.point(column, row)) }
    function wrapRows() { table.wholeText = true }
    function hideLines() { table.treeLines = false; tree.treeLines = false }
    C.DataTable {
        id: table; x: 13; y: 9; width: 450; height: 203
        model: fixtureModel; columns: fixtureColumns; state: fixtureState
        rowHeight: 33; reducedMotion: true
    }
    C.Tree {
        id: tree; x: 476; y: 9; width: 168; height: 203
        rowHeight: 33; wrapLabels: true; expandedIds: ["group"]
        model: [{id: "group", text: "Capitolo", children: [
            {id: "one", text: "Prima misura"}, {id: "two", text: "Seconda misura su più righe di testo"}]}]
    }
}
"""


def compare_arc(case, image, dpr, row, axis, radius, stroke, ink, last, outline):
    origin = row.mapToScene(QPointF())
    top = math.floor(origin.y() * dpr + .5)
    bottom = math.floor((origin.y() + row.height()) * dpr + .5)
    middle = (top + bottom) / 2
    axis = (origin.x() + axis) * dpr
    radius *= dpr
    half = stroke * dpr / 2
    cx, cy = axis + radius, middle - radius
    ground = image.pixelColor(math.floor(axis - half) - 2, int(middle)).red()
    def coverage(x, y):
        return (image.pixelColor(x, y).red() - ground) / (ink.red() - ground)

    def inside(x, y):
        if abs(x - axis) <= half and (not last or y <= cy):
            return True
        return x <= cx and y >= cy and abs(math.hypot(x - cx, y - cy) - radius) <= half

    # Integrate the ideal annulus over each pixel, independently of Qt's SVG arcs.
    # A pixel just inside the tip also gives the centre of its ink, including antialiasing.
    column = math.floor(cx) - 1
    weights = [(y + .5, coverage(column, y)) for y in range(math.floor(middle - half) - 2,
                                                             math.ceil(middle + half) + 2)]
    mass = sum(a for _, a in weights)
    case.assertGreater(mass, .5)
    case.assertAlmostEqual(sum(y * a for y, a in weights) / mass, middle, delta=.5)
    if not outline:
        return
    for y in range(max(top + 1, math.floor(cy) - 2), min(bottom - 1, math.ceil(middle + half) + 3)):
        for x in range(math.floor(axis - half) - 1, math.ceil(cx) + 1):
            expected = sum(inside(x + (i + .5) / 12, y + (j + .5) / 12)
                           for i in range(12) for j in range(12)) / 144
            case.assertAlmostEqual(coverage(x, y), expected, delta=.18,
                                   msg=f"pixel {(x,y)}, centre {(cx,cy)}, scale {dpr}, last {last}")


class BranchPixels(unittest.TestCase):
    def test_quarter_circle_and_centred_tip(self):
        if os.environ.get("CASA_BRANCH_SCALE") or os.environ.get("CASA_COLLAUDO") == "1":
            self.check_scene()
            return
        for scale in ("1", "1.25", "1.5", "1.75", "2"):
            with self.subTest(scale=scale):
                env = dict(os.environ, QT_SCALE_FACTOR=scale, CASA_BRANCH_SCALE=scale)
                run = subprocess.run([sys.executable, "-m", "unittest", self.id()], cwd=Path(__file__).resolve().parents[1],
                                     env=env, capture_output=True, text=True, errors="replace", timeout=60, check=False)
                self.assertEqual(run.returncode, 0, run.stderr)

    def check_scene(self):
        scene = TableScene(False, SCENE)
        self.addCleanup(scene.close)
        scene.model.children["e:0"] = scene.model.children["e:0"][:2]
        scene.model.text = lambda key: "Presa di servizio\nSeconda linea\nTerza linea" if key.endswith("/m:1") else "Prese di servizio"
        scene.model.toggle("e:0")
        scene.call("wrapRows")
        scene.wait()
        radius = scene.root.property("radiusToken")
        stroke = scene.root.property("stroke")
        table_rows = [scene.cell(i, 0) for i in (1, 2)]
        tree_rows = sorted((r for r in walk(scene.root) if r.property("highlighted") is not None
                            and r.property("modelData") is not None), key=lambda r: r.y())
        self.assertEqual(len(tree_rows), 3)
        self.assertGreater(table_rows[-1].height(), 33)
        self.assertGreater(tree_rows[-1].height(), 33)
        # Compare the direct paint, then the tip after the framed surface has composited the row.
        for flush in (True, False):
            scene.root.setProperty("flushZone", flush)
            scene.wait()
            image = scene.window.grabWindow()
            dpr = image.width() / scene.window.width()
            if scale := os.environ.get("CASA_BRANCH_SCALE"):
                self.assertAlmostEqual(dpr, float(scale), delta=.01)
            arrow = tree_rows[0].property("contentItem").childItems()[0]
            for row in table_rows + tree_rows[1:]:
                is_table = row in table_rows
                branch = next(b for b in walk(row) if b.objectName() == "treeBranch" and b.property("twig"))
                axis = row.property("stemX") if is_table else arrow.mapToItem(row, arrow.boundingRect().center()).x()
                last = row in (table_rows[-1], tree_rows[-1])
                with self.subTest(table=is_table, last=last, flush=flush, scale=dpr):
                    compare_arc(self, image, dpr, row, axis, radius, stroke, branch.property("ink"), last, flush)
            if flush and (folder := os.environ.get("CASA_BRANCH_PHOTOS")):
                photo = image.copy(QRect(0, 0, round(655 * dpr), round(223 * dpr)))
                self.assertTrue(photo.save(str(Path(folder) / f"rametti-{round(dpr * 100)}.png")))
        scene.call("hideLines")
        scene.wait()
        self.assertFalse(any(b.isVisible() for b in walk(scene.root) if b.objectName() == "treeBranch"))
