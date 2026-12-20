# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure the live host rather than the preferred dimensions of its controls."""
import unittest
from itertools import pairwise
from time import perf_counter

import _setup  # noqa: F401
import numpy as np
from PySide6.QtCore import QObject, QPointF
from PySide6.QtQml import QQmlExpression
from PySide6.QtTest import QTest
from test_ifc_open import engine_available, viewer_window
from test_viewer_shell import descendants


@unittest.skipUnless(engine_available(), "IFC engine required")
class PanelGeometry(unittest.TestCase):
    def setUp(self):
        from meridiana_ifc.directory import Directory
        from meridiana_ifc.viewer_mesh import Model

        self.app, self.engine, self.viewer = viewer_window(self)
        self.window, = self.engine.rootObjects()
        self.window.resize(1420, 840)
        self.window.show()
        self.app.processEvents()
        product = {"name": "Panel", "guid": "", "building": "A", "storey": "B", "cls": "IfcPlate", "type": "C",
                       "sets": ["3"], "unique": False}
        objects = dict.fromkeys(map(str, range(1, 1501)), product)
        data = {"file": "plates.ifc", "source": "test", "revision": "r", "objects": objects,
                    "sets": {"3": ["Common", {"Height": 3.125}]}}
        self.model = Model("source", data, [], np.zeros(3), np.zeros(3), np.ones(3), directory=Directory(objects))
        self.viewer._scene.add(self.model)
        self.viewer._sync()
        self.viewer.treeChanged.emit()
        self.viewer.selectNode("source:1")
        self.tree = self.find("ifcTree")
        self.view = self.tree.findChild(QObject, "surfaceScroll")
        QTest.qWait(240)

    def find(self, name):
        return next(x for x in descendants(self.window.contentItem()) if x.objectName() == name)

    def evaluate(self, code):
        expr = QQmlExpression(self.engine.contextForObject(self.view), self.view, code)
        result = expr.evaluate()[0]
        self.assertFalse(expr.hasError(), expr.error().toString())
        return result

    def test_narrow_tree_keeps_the_selected_label_and_a_way_back(self):
        # A tiled Wayland window left only 194 logical pixels for the tree.
        tree = self.tree
        wide = tree.width()
        path = self.viewer.selection["path"]
        tree.setWidth(194)
        self.assertEqual(tree.property("count"), 1503)
        self.assertEqual(self.evaluate("itemAtIndex(3).text"), "Panel · #1")
        self.assertGreater(self.evaluate("itemAtIndex(3).contentItem.children[1].width"), 60)
        self.assertEqual(self.evaluate("itemAtIndex(0).modelData.node.id"), "source")
        # The type stays in place during the fold.
        tree.toggle(2)
        self.assertEqual(tree.property("count"), 3)
        self.assertEqual(self.evaluate("itemAtIndex(2).modelData.node.id"), path[-1])
        tree.toggle(2)
        self.assertEqual(tree.property("count"), 1503)
        tree.setWidth(wide)
        self.assertEqual(tree.property("count"), 1500 + len(path))
        self.assertLess(self.evaluate("contentItem.children.length"), 250)

    def test_visibility_keeps_the_tree_in_place_and_only_refreshes_affected_commands(self):
        scope = self.find("ifcScope")
        before = self.tree.mapToScene(QPointF())
        size = self.tree.height()
        changes = []
        self.viewer.workspace.commands["isolate"].changed.connect(lambda: changes.append(True))
        self.viewer.visibility("hide")
        QTest.qWait(120)
        self.assertTrue(scope.isVisible() and scope.isEnabled())
        self.assertEqual(self.tree.mapToScene(QPointF()), before)
        self.assertEqual(self.tree.height(), size)
        self.assertFalse(changes)
        scope.choose(2)
        self.assertEqual(self.tree.property("count"), 1)
        self.viewer.visibility("all")
        QTest.qWait(120)
        self.assertEqual(scope.property("currentIndex"), 0)
        self.assertFalse(scope.isEnabled())
        self.assertEqual(self.tree.height(), size)

    def test_table_meets_both_edges(self):
        panel = self.find("rightPanel")
        table = self.find("ifcAttributes")
        self.assertTrue(table.isVisible())
        left = table.mapToItem(panel, QPointF()).x()
        self.assertLessEqual(max(abs(left), abs(panel.width() - left - table.width())), 1.01)

    def test_bend_clears_the_next_chevron(self):
        # The child arrow extends 4 units left of its axis plus half a stroke.
        branch = self.find("treeBranch")
        step = self.evaluate("itemAtIndex(1).contentItem.x - itemAtIndex(0).contentItem.x")
        gap = step - branch.property("bend") - 4 - branch.property("line")
        self.assertGreaterEqual(gap, 1)

    def test_scroll_does_not_repaint_stationary_branches(self):
        self.evaluate("contentY = 220")
        QTest.qWait(60)
        branches = [x for x in descendants(self.view) if x.objectName() == "treeBranch" and x.isVisible()
                    and 45 < x.mapToItem(self.view, QPointF()).y() < self.view.height() - 70]
        self.assertGreater(len(branches), 3)
        changes = []
        for b in branches:
            b.originChanged.connect(lambda: changes.append(1))
        start = self.view.property("contentY")
        frames = []

        def swapped():
            frames.append(perf_counter())

        self.window.frameSwapped.connect(swapped)
        try:
            for _ in range(12):
                self.evaluate("contentY += 1.25")
                QTest.qWait(16)
        finally:
            self.window.frameSwapped.disconnect(swapped)
        intervals = [(b - a) * 1000 for a, b in pairwise(frames)]
        if self.window.isExposed():
            self.assertTrue(intervals, "the scroll must produce at least two frames")
            print(f"Tree: {len(branches)} branches, {len(changes)} origin changes, "
                  f"{len(intervals)} intervals, worst {max(intervals):.1f} ms")
        self.assertGreater(self.view.property("contentY"), start + 10)
        self.assertEqual(len(changes), 0, "stationary branch raster origins changed")

    def test_group_partial_filter_history_and_typed_rows(self):
        import json

        v = self.viewer
        obj = "source:1"
        group = v.selection["path"][-1]
        cls = v.selection["classPath"][1]
        self.assertEqual(len(json.loads(v.tree([], "IfcPlate #15", "", False, 0))), 12)
        browser = v._browsers["source"]
        browser.objects["1"] = dict(browser.objects["1"], name="Panel:Frame:134221", tag="134221")
        for path, classes in [(v.selection["path"], False), (v.selection["classPath"], True)]:
            row, = json.loads(v.tree(path, "", "source", classes, 0))
            for _ in path:
                row = row["children"][0]
            self.assertEqual(row["text"], "#1 · 134221")
        self.assertEqual(v.visibilityState(group), 2)
        v.chooseNodes([obj, "source:2"])
        v.visibility("hide")
        self.assertEqual(v.hiddenCount, 2)
        self.assertEqual(v.visibilityState(group), 1)
        self.assertEqual(v.visibilityState(obj), 0)
        self.assertEqual(v.visibilityState(cls), 1)
        self.assertEqual(len(json.loads(v.tree([], "", "", True, 2))), 2)
        v.toggleNode(group, False)
        self.assertEqual(v.hiddenCount, 0)
        v.visibility("undo")
        self.assertEqual(v.hiddenCount, 2)
        v.visibility("redo")
        self.assertEqual(v.hiddenCount, 0)
        v.toggleNode(group, False)
        self.assertEqual(v.hiddenCount, 1500)
        self.assertEqual(v.visibilityState(cls), 0)
        v.toggleNode(obj, True)
        self.assertEqual(v.hiddenCount, 1499)
        v.visibility("all")
        self.assertEqual(v.hiddenCount, 0)
        self.assertTrue(v.attributes.numeric("0", "value"))
        self.assertEqual(v.attributes.rowCount(), 2)
        v.attributes.toggle("set/3")
        self.assertEqual(v.attributes.rowCount(), 1)
        v.attributes.toggle("set/3")
        self.assertEqual(v.attributes.rowCount(), 2)
        self.assertEqual(v.attributes.fullText("0", "property"), "Height")
        self.assertEqual(v.attributes.fullText("0", "value"), "3.125")

    def test_eye_range_and_restore_button(self):
        from PySide6.QtCore import Qt

        def click(point, mods=Qt.NoModifier):
            QTest.mouseClick(self.window, Qt.LeftButton, mods, point.toPoint())
            QTest.qWait(80)

        def row(index):
            return next(item for item in self.view.property("contentItem").childItems()
                        if item.property("index") == index and item.isVisible())

        first = len(self.viewer.selection["path"])
        for n, mods in [(0, Qt.NoModifier), (1, Qt.ControlModifier), (3, Qt.ShiftModifier)]:
            leaf = row(first + n)
            click(leaf.mapToScene(leaf.boundingRect().center()), mods)
        self.assertEqual(self.viewer.chosen, ["source:2", "source:3", "source:4"])
        leaf = row(first)
        eye = next(x for x in descendants(leaf) if x.objectName() == "treeVisibility")
        click(eye.mapToScene(eye.boundingRect().center()), Qt.ControlModifier)
        self.assertEqual(self.viewer.hiddenCount, 1499)
        restore = self.find("ifcRestoreHidden")
        self.assertTrue(restore.isVisible())
        click(restore.mapToScene(restore.boundingRect().center()))
        self.assertEqual(self.viewer.hiddenCount, 0)
        QTest.keyClick(self.window, Qt.Key_Z, Qt.ControlModifier)
        QTest.qWait(60)
        self.assertEqual(self.viewer.hiddenCount, 1499)
        QTest.keyClick(self.window, Qt.Key_Y, Qt.ControlModifier)
        QTest.qWait(60)
        self.assertEqual(self.viewer.hiddenCount, 0)
