# SPDX-License-Identifier: GPL-3.0-or-later
"""One keyboard and geometry contract for every in-place editor in Casa."""

import unittest

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest

from ._surface_matrix import walk
from .table_fixtures import TableScene
from .test_cell_editing import SOURCE

TREE = """
import QtQuick
import Casa.Controls as C
Item {
    width: 1280; height: 800
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: true
    property var edits: []
    C.Tree {
        id: tree
        objectName: "categories"
        width: 400; height: 300
        expandedIds: ["super", "category"]
        model: [{id: "super", text: "Group", children: [
            {id: "category", text: "Category", children: [
                {id: "new", text: "+ New subcategory", draft: true},
                {id: "next", text: "Next", amount: "12.00"}
            ]}
        ]}]
        amountsRight: true
        canRename: node => true
        // The same scene also runs against the original Tree, which had no validation hook.
        Component.onCompleted: {
            if ("commitRename" in tree)
                tree.commitRename = (node, text) => text === "refused" ? "Not a valid value" : ""
        }
        onRenameRequested: (node, text) => parent.edits = parent.edits.concat([text])
    }
}
"""

FORM = """
import QtQuick
import Casa.Controls as C
Item {
    id: form
    width: 1280; height: 800
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: true
    property var edits: []
    C.FormRow {
        width: 440
        label: "Subject"
        labelWidth: C.ControlMetrics.labelColumn(width)
        C.InlineField {
            objectName: activeFocus ? "formEditor" : "formValue"
            width: parent.width
            multiline: true
            value: "Short"
            onSubmitted: (draft, step) => {
                invalid = draft === "refused"
                if (invalid) return
                form.edits = form.edits.concat([draft])
                value = draft
                reset()
                if (step === 1) nextField.forceActiveFocus(Qt.TabFocusReason)
            }
            onCancelled: invalid = false
        }
    }
    C.InlineField { id: nextField; objectName: "nextField"; y: 80; width: 440 }
}
"""

# Register each host, including distinct ways of starting an edit.
EDITORS = {"table": (SOURCE, "cellTextField"), "category": (TREE, "treeNameEditor"),
           "new subcategory": (TREE, "treeNameEditor"), "form": (FORM, "formEditor")}


def point(item):
    return item.mapToScene(item.boundingRect().center()).toPoint()


def show(scene, name):
    return next((i for i in walk(scene.root) if i.objectName() == name and i.isVisible()), None)


class InlineContract(unittest.TestCase):
    def test_keys_and_geometry(self):
        for host, (source, name) in EDITORS.items():
            with self.subTest(host=host):
                scene = TableScene(source=source)
                try:
                    self.check_editor(scene, host, name)
                finally:
                    scene.close()

    def check_editor(self, scene, host, name):
        window = scene.window
        form = host == "form"
        table = host == "table"
        draft = host == "new subcategory"
        tree = show(scene, "categories")

        if table:
            # One line, like the label in the tree. Multiline cell growth has its own tests.
            scene.model.text = lambda key: "Short"
            scene.model.reset_rows()
            scene.wait()

        def edits():
            return [value.split("=")[-1] for value in scene.root.property("edits").toVariant()]

        def start():
            if form:
                label = show(scene, "formValue")
                anchor = label.mapToScene(QPointF(label.property("leftPadding"), label.baselineOffset()))
                center = point(label)
                QTest.mouseDClick(window, Qt.LeftButton, pos=center)
            elif table:
                row = scene.cell(3, 1)
                label = row.property("textItem")
                QTest.mouseClick(window, Qt.LeftButton, pos=point(row))
                QTest.mouseDClick(window, Qt.LeftButton, pos=point(row))
            else:
                index = 2 if draft else 1
                row = next(i for i in walk(tree) if i.property("highlighted") is not None
                           and i.property("index") == index)
                label = next(i for i in walk(row) if i != row and i.property("text") == row.property("text"))
                QTest.mouseClick(window, Qt.LeftButton, pos=point(label))
                QTest.keyClick(window, Qt.Key_F2)
            scene.wait()
            field = show(scene, name)
            self.assertIsNotNone(field)
            self.assertTrue(field.hasActiveFocus())
            if draft:
                self.assertEqual(field.property("text"), "")
            if form:
                self.assertEqual(point(field), center)
                self.assertEqual(field.mapToScene(QPointF(field.property("leftPadding"), field.baselineOffset())), anchor)
            else:
                frame = show(scene, "cellEditFrame")
                self.assertIsNotNone(frame)
                origin = frame.mapToItem(row, QPointF())
                self.assertAlmostEqual(origin.y(), 0, delta=0.5)
                self.assertAlmostEqual(frame.height(), row.height(), delta=0.5)
                self.assertLessEqual(origin.x() + frame.width(), row.width() + 0.5)
                if not table:
                    self.assertGreaterEqual(origin.x(), (index + 1) * tree.property("indentStep"))
                x = field.mapToScene(QPointF(field.property("leftPadding"), 0)).x()
                self.assertAlmostEqual(x, label.mapToScene(QPointF()).x(), delta=1)
                if not table:
                    y = field.mapToScene(QPointF(0, field.baselineOffset())).y()
                    self.assertAlmostEqual(y, label.mapToScene(QPointF(0, label.baselineOffset())).y(), delta=1)
            QTest.keyClick(window, Qt.Key_A, Qt.ControlModifier)
            QTest.keyClick(window, "x")

        start()
        QTest.keyClick(window, Qt.Key_Escape)
        scene.wait()
        self.assertIsNone(show(scene, name))
        self.assertEqual(edits(), [])
        start()
        QTest.keyClick(window, Qt.Key_A, Qt.ControlModifier)
        for letter in "refused":
            QTest.keyClick(window, letter)
        QTest.keyClick(window, Qt.Key_Tab)
        scene.wait()
        field = show(scene, name)
        self.assertTrue(field.hasActiveFocus())
        self.assertEqual(field.property("text"), "refused")
        if form:
            self.assertTrue(field.property("invalid"))
        else:
            self.assertEqual(show(scene, "cellText").property("reason"), "Not a valid value")
            outside = scene.cell(4, 1) if table else next(i for i in walk(tree) if i.property("text") == "Group")
            QTest.mouseClick(window, Qt.LeftButton, pos=point(outside))
            scene.wait()
            self.assertTrue(field.hasActiveFocus())
            self.assertEqual(field.property("text"), "refused")
        self.assertEqual(edits(), [])
        QTest.keyClick(window, Qt.Key_Escape)
        scene.wait()
        if draft:
            start()
            QTest.keyClick(window, Qt.Key_Backspace)
            QTest.keyClick(window, Qt.Key_Return)
            scene.wait()
            self.assertIsNone(show(scene, name))
            self.assertEqual(edits(), [])
        # A persistent form field delegates focus changes to the host. A cell also commits on an outside click.
        keys = [Qt.Key_Return, Qt.Key_Enter, Qt.Key_Tab]
        if not form:
            keys.insert(2, None)
        for count, key in enumerate(keys, 1):
            start()
            if key is None:
                QTest.mouseClick(window, Qt.LeftButton, pos=point(scene.cell(4, 1) if table else scene.root))
            else:
                QTest.keyClick(window, key)
            scene.wait()
            self.assertEqual(edits(), ["x"] * count)
            if key == Qt.Key_Tab and form:
                self.assertTrue(show(scene, "nextField").hasActiveFocus())
            elif key == Qt.Key_Tab:
                self.assertTrue(show(scene, name).hasActiveFocus())
                if table:
                    self.assertEqual(scene.root.property("editColumn"), 2)
                else:
                    self.assertEqual(tree.property("cursorId"), "next" if draft else "new")
                QTest.keyClick(window, Qt.Key_Escape)
            else:
                self.assertIsNone(show(scene, name))
