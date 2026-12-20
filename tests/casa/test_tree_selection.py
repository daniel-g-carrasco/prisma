# SPDX-License-Identifier: GPL-3.0-or-later
"""A Tree's choice follows the node, not the row: `selectedId` is the node chosen, `cursorId` the row the keyboard
stands on, `currentIndex` only tells where the cursor is. Opening or closing a branch never gives the choice to
another node; the arrow opens and closes without choosing; left and right move the cursor along the branches without
choosing and Enter chooses the row of the cursor; up and down choose the row they reach, as before (27/11/2026)."""

import unittest

import _setup
from PySide6.QtCore import QPointF, Qt, QUrl
from PySide6.QtTest import QTest

from ._surface_matrix import walk
from ._surface_probe import until
from .shell_fixtures.workbench import WorkbenchFixture

SCENE = """
import QtQuick
import Casa.Controls as C
C.Tree {
    objectName: "stateTree"
    anchors.fill: parent
    expandedIds: ["root", "branch", "earlier"]
    rootAsRow: true
    model: [{id: "root", text: "All", children: [
        {id: "earlier", text: "Earlier", children: [{id: "earlier-child", text: "Details"}]},
        {id: "branch", text: "Branch", children: [{id: "selected", text: "Details"}]},
        {id: "later", text: "Other branch"}
    ]}]
}
"""


def variant(value):
    return value.toVariant() if hasattr(value, "toVariant") else value


class TreeSelectionTest(WorkbenchFixture, unittest.TestCase):
    def open_tree(self, scene=SCENE):
        source = _setup.TEMP / "tree-selection.qml"
        source.write_text(scene, encoding="utf8")
        Page = self.module("pages").Page
        _ctl, window, _theme = self.make(pages=[Page("one", "Tree", QUrl.fromLocalFile(str(source)))])
        until(lambda: self.find(window, "stateTree") is not None)
        self.theme = _theme
        self.window, self.tree = window, self.find(window, "stateTree")
        self.activations = []
        self.tree.activated.connect(lambda node: self.activations.append(variant(node)["id"]))

    def test_motion_preference_keeps_the_same_view_and_row(self):
        self.open_tree()
        until(lambda: any(i.objectName() == "treeBranch" for i in walk(self.tree)))
        row = self.row("selected")
        for reduced in (True, False, True, False):
            self.theme.configure({"reducedMotion": reduced})
            QTest.qWait(40)
            self.assertIs(self.row("selected"), row)
            self.assertEqual(self.tree.property("count"), 6)

    def test_compact_tree_keeps_bends_clear_and_reuses_stems(self):
        self.open_tree(SCENE.replace("anchors.fill: parent", "anchors.fill: parent; indentStep: 10"))
        tree = self.tree
        until(lambda: any(i.objectName() == "treeBranch" for i in walk(tree)))
        twig = next(i for i in walk(tree) if i.objectName() == "treeBranch" and i.property("twig"))
        self.assertGreater(tree.property("levelStep"), twig.property("bend") + 4 + twig.property("line"))
        self.assertTrue(next(i for i in walk(tree) if i.objectName() == "surfaceScroll").property("reuseItems"))
        # A new set of equal-length axis lists must not destroy the live branch objects.
        branches = [i for i in walk(tree) if i.objectName() == "treeBranch"]
        tree.setProperty("expandedIds", ["earlier", "branch", "root"])
        QTest.qWait(40)
        self.assertEqual(branches, [i for i in walk(tree) if i.objectName() == "treeBranch"])

    def row(self, identifier):
        return next(item for item in walk(self.tree) if item.property("highlighted") is not None
                    and (variant(item.property("modelData")) or {}).get("node", {}).get("id") == identifier)

    def lit(self):
        return [variant(item.property("modelData"))["node"]["id"] for item in walk(self.tree)
                if item.property("highlighted") is True]

    def click(self, identifier, chevron=False):
        # where the row is at rest: a branch just opened grows for Theme.motion.FAST (Tree.unfold)
        until(lambda: self.tree.property("unfold") == 1)
        item = self.row(identifier).property("contentItem").childItems()[0 if chevron else 1]
        QTest.mouseClick(self.window, Qt.MouseButton.LeftButton,
                         pos=item.mapToScene(item.boundingRect().center()).toPoint())
        QTest.qWait(30)

    def key(self, key):
        QTest.keyClick(self.window, key)
        QTest.qWait(30)

    def test_a_reorder_updates_existing_rows_and_follows_the_selected_id(self):
        self.open_tree()
        self.tree.setProperty("selectedId", "branch")
        self.tree.setProperty("cursorId", "branch")
        rows = [self.row(k) for k in ("root", "earlier", "earlier-child", "branch", "selected", "later")]
        nodes = variant(self.tree.property("model"))
        nodes[0]["children"].reverse()
        self.assertTrue(self.tree.setProperty("model", nodes))
        until(lambda: self.tree.property("currentIndex") == 2)
        for i, key in enumerate(("root", "later", "branch", "selected", "earlier", "earlier-child")):
            self.assertIs(self.row(key), rows[i])
        self.assertEqual(self.lit(), ["branch"])

    def test_a_wrapped_subheading_can_be_activated_from_its_second_line(self):
        title = "Expected photovoltaic production by month and by generator"
        self.open_tree(f'''
import QtQuick
import Casa.Controls as C
Item {{
    C.Tree {{
        objectName: "stateTree"
        width: 284; height: parent.height
        expandedIds: ["branch"]
        model: [{{id: "branch", text: "Chapter", children: [{{id: "selected", text: "{title}"}}]}}]
    }}
}}
''')
        chapter, subheading = self.row("branch"), self.row("selected")
        heading = chapter.property("contentItem").childItems()[1]
        label = subheading.property("contentItem").childItems()[1]
        self.assertTrue(label.property("truncated"), "long labels are elided by default")

        self.tree.setProperty("wrapLabels", True)
        QTest.qWait(30)
        self.assertFalse(label.property("truncated"), "the outline must display the whole label")
        self.assertEqual(label.property("text"), title)
        self.assertGreater(label.property("lineCount"), 1)
        self.assertEqual(chapter.height(), self.tree.property("rowHeight"))
        self.assertGreater(subheading.height(), chapter.height())
        self.assertGreater(label.mapToScene(QPointF()).x(), heading.mapToScene(QPointF()).x())

        second_line = QPointF(5, label.height() * 1.5 / label.property("lineCount"))
        QTest.mouseClick(self.window, Qt.MouseButton.LeftButton, pos=label.mapToScene(second_line).toPoint())
        self.assertEqual(self.activations, ["selected"])
        self.assertEqual(self.tree.property("selectedId"), "selected")

    def test_a_hidden_selection_never_highlights_another_row(self):
        self.open_tree()
        self.click("selected")
        self.assertEqual(self.activations, ["selected"])
        self.click("branch", chevron=True)
        self.assertFalse(self.row("later").property("highlighted"))
        self.assertFalse(self.row("branch").property("highlighted"))
        self.click("earlier", chevron=True)
        self.click("branch", chevron=True)
        self.assertTrue(self.row("selected").property("highlighted"))
        self.assertEqual(self.activations, ["selected"])
        self.click("selected")
        self.key(Qt.Key.Key_Left)
        self.key(Qt.Key.Key_Left)
        self.assertEqual(self.tree.property("cursorId"), "branch")
        self.assertEqual(self.tree.property("selectedId"), "selected")
        self.key(Qt.Key.Key_Right)
        until(lambda: self.row("selected").property("highlighted"))
        self.assertEqual(self.activations, ["selected", "selected"])

    def test_a_branch_above_opens_and_closes_under_the_choice(self):
        self.open_tree()
        self.click("selected")
        for _ in range(2):                     # the rows above the choice go and come back: its row changes, not the choice
            self.click("earlier", chevron=True)
            self.assertEqual(self.lit(), ["selected"])
            self.assertEqual(self.tree.property("selectedId"), "selected")
        self.assertEqual(self.activations, ["selected"], "the arrow opens and closes, it chooses nothing")

    def test_the_cursor_is_not_the_choice_and_enter_chooses(self):
        self.open_tree()
        self.click("selected")
        self.key(Qt.Key.Key_Left)                 # a row without branches: the cursor goes to its parent
        self.assertEqual((self.tree.property("cursorId"), self.tree.property("selectedId")), ("branch", "selected"))
        self.assertEqual(self.lit(), ["selected"], "the cursor is not the choice")
        self.assertEqual(self.activations, ["selected"])
        self.key(Qt.Key.Key_Return)
        self.assertEqual(self.tree.property("selectedId"), "branch")
        self.assertEqual(self.lit(), ["branch"])
        self.assertEqual(self.activations, ["selected", "branch"])
        self.key(Qt.Key.Key_Down)                 # up and down choose the row they reach, as they always did
        self.assertEqual((self.tree.property("cursorId"), self.tree.property("selectedId")), ("selected", "selected"))
        self.assertEqual(self.activations, ["selected", "branch", "selected"])

if __name__ == "__main__":
    unittest.main()
