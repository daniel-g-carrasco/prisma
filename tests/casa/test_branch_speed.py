# SPDX-License-Identifier: GPL-3.0-or-later
"""Opening a branch redraws only what changed (Daniel 18/12/2026: «ultra rapide e quasi istantanee»), offscreen.

The work that made a branch slow, each held by a test that failed before: a raster per twig, decoded again for
each row at a fractional pitch; the tree of a cell asked again, and its contour redrawn, at every layout of the
view; every visible row of a tree rebound when a branch opened above it; a menu entry built and thrown away for
each row of a tree; a tooltip and an arrow built for every entry. The times of the gestures themselves are
tools/bench_branches.py, a test here only with CASA_TIMINGS=1, on a quiet machine (skill prove-dal-vero)."""
import os
import sys
import unittest
from pathlib import Path

from PySide6.QtCore import Q_ARG, Q_RETURN_ARG, SIGNAL, QMetaObject, QObject
from PySide6.QtQml import QJSValue

from ._surface_matrix import walk
from ._surface_probe import class_name, scene
from .table_fixtures import TableScene
from .test_core import messages

TREE = """
import QtQuick
import Casa.Controls as C
C.Tree {
    width: 300; height: 600
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: true
    rowMotion: false
    rowAir: 9.37
}
"""


def nodes(groups, leaves):
    return [{'id': f'g{g}', 'text': f'Group {g}', 'children': [{'id': f'g{g}/{j}', 'text': f'Leaf {j}'}
                                                              for j in range(leaves)]} for g in range(groups)]


def flattened(tree):
    rows = tree.property('flattened')
    return rows.toVariant() if isinstance(rows, QJSValue) else rows


class BranchSpeedTests(unittest.TestCase):
    def test_twigs_of_one_height_share_one_raster_at_a_fractional_pitch(self):
        s = TableScene(False, TREE)
        try:
            s.root.setProperty('expandedIds', ['g0'])
            s.root.setProperty('model', nodes(1, 30))
            s.wait()
            self.assertNotEqual(s.root.property('rowHeight') % 1, 0)
            # the raster each contour asks for, whatever the renderer of the run (software draws a Shape)
            sources = [QMetaObject.invokeMethod(item, 'raster', Q_RETURN_ARG('QVariant'))
                       for item in walk(s.window.contentItem()) if item.objectName() == 'treeBranch']
            self.assertGreater(len(sources), 15)
            # a stem under the open arrow, a middle twig, the last twig, each at the two pixel heights of the pitch
            self.assertLessEqual(len(set(sources)), 6, sorted(set(sources)))
        finally:
            s.close()

    def test_a_layout_of_the_view_redraws_no_unchanged_contour(self):
        s = TableScene(False)
        try:
            s.root.setProperty('rowMotion', False)
            s.model.reset_rows(expanded=True)
            s.call('jump', 0)
            s.wait()
            viewport = s.root.findChild(QObject, 'dataViewport')
            cells = [item for item in viewport.property('contentItem').childItems()
                     if item.objectName().startswith('dataCell-') and item.property('column') == 0
                     and item.isVisible()]
            self.assertGreater(len(cells), 10)
            changes = []
            for cell in cells:
                QObject.connect(cell, SIGNAL('treeChanged()'), lambda: changes.append(1))
            for _ in range(3):
                s.root.setProperty('treeRevision', s.root.property('treeRevision') + 1)
            self.assertEqual(len(changes), 0)
        finally:
            s.close()

    def test_rows_above_an_opened_branch_keep_their_bindings(self):
        s = TableScene(False, TREE)
        try:
            s.root.setProperty('model', nodes(12, 4))
            s.wait()
            view = s.root.findChild(QObject, 'surfaceScroll')
            above = [item for item in view.property('contentItem').childItems()
                     if item.property('index') is not None and 0 <= item.property('index') < 5 and item.isVisible()]
            self.assertEqual(len(above), 5)
            changes = []
            for row in above:
                QObject.connect(row, SIGNAL('modelDataChanged()'), lambda: changes.append(1))
            index = next(i for i, row in enumerate(flattened(s.root)) if row['node']['id'] == 'g5')
            for _ in range(2):
                QMetaObject.invokeMethod(s.root, 'toggle', Q_ARG('QVariant', index))
                s.wait()
            self.assertEqual(changes, [])
        finally:
            s.close()

    def test_a_change_of_model_keeps_the_rows_without_errors(self):
        # the rows kept between openings are asked for before the tree's own properties have their first values
        # A total over everything shown as a first row (rootAsRow), then a model without it: the kept rows must not
        # ask for the rows again while the tree is still told the old shape (a SAL in Quotario, 18/12/2026).
        with messages() as found:
            view, tree, _engine, _component = scene("""
import QtQuick
import Casa.Controls as C
C.Tree {
    width: 300; height: 200; rootAsRow: true
    model: [{id: "all", text: "All", children: [{id: "a", text: "A"}, {id: "b", text: "B"}]}]
}""")
            try:
                self.assertEqual(tree.property('count'), 3)
                for model in ([], [{'id': 'x', 'text': 'X'}, {'id': 'y', 'text': 'Y'}],
                              [{'id': 'all', 'text': 'All', 'children': [{'id': 'a', 'text': 'A'}]}]):
                    tree.setProperty('model', model)
                self.assertEqual(tree.property('count'), 2)
            finally:
                view.close()
        self.assertEqual([text for text in found if 'Tree.qml' in text], [])

    def test_a_tree_row_is_the_control_template_itself(self):
        # the kit's MenuItem builds its own entry (mark, text, keys) even when a row draws another, and throws it away
        s = TableScene(False, TREE)
        try:
            s.root.setProperty('expandedIds', ['g0'])
            s.root.setProperty('model', nodes(2, 6))
            s.wait()
            view = s.root.findChild(QObject, 'surfaceScroll')
            rows = [item for item in view.property('contentItem').childItems() if item.property('index') is not None]
            self.assertGreater(len(rows), 5)
            # the delegate's own properties make a type of its own, straight on QQuickMenuItem
            self.assertEqual([class_name(row) for row in rows
                              if not class_name(row).startswith('QQuickMenuItem')], [])
            self.assertTrue(all(row.property('hoverEnabled') for row in rows))
        finally:
            s.close()

    def test_an_entry_without_tip_or_submenu_builds_neither(self):
        view, root, _engine, _component = scene("""
import QtQuick
import Casa.Controls as C
Item {
    width: 300; height: 200
    C.MenuItem { objectName: "plain"; text: "Plain" }
    C.MenuItem { objectName: "tipped"; y: 40; text: "Tipped"; tip: "Explained" }
}""")
        try:
            def popups(item):
                return [o for o in item.findChildren(QObject) if class_name(o).startswith('ToolTip')]
            plain, tipped = root.findChild(QObject, 'plain'), root.findChild(QObject, 'tipped')
            self.assertEqual(popups(plain), [])
            self.assertEqual(len(popups(tipped)), 1)
            self.assertEqual([o for o in plain.findChildren(QObject) if o.objectName() == 'menuArrow'], [])
        finally:
            view.close()

    @unittest.skipUnless(os.environ.get('CASA_TIMINGS') == '1', 'timings only on an isolated measurement run')
    def test_every_branch_gesture_within_the_frame_budget(self):
        tools = Path(__file__).resolve().parents[2] / 'tools'
        sys.path.insert(0, str(tools))
        try:
            from bench_branches import (
                failures,
                scrolling,
                table_openings,
                tree_openings,
            )
        finally:
            sys.path.pop(0)
        samples = table_openings((10, 50, 100, 300, 600), 3) + tree_openings((10, 50, 100, 300, 600), 3)
        self.assertEqual(failures(samples, scrolling()), [])


if __name__ == '__main__':
    unittest.main()
