# SPDX-License-Identifier: GPL-3.0-or-later
"""Send real Qt events through the viewer surface and the pinned engine."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import _setup  # noqa: F401
import numpy as np
from test_ifc_open import positioned_ifc, viewer_window

from prisma.app.ifc import engine_available, open_model


@unittest.skipUnless(engine_available(), "The shared IFC wheel is required")
class Navigation(unittest.TestCase):
    def setUp(self):
        from PySide6.QtCore import QPointF
        from PySide6.QtQml import QQmlExpression

        self.app, engine, viewer = viewer_window(self)
        self.window, = engine.rootObjects()
        self.window.show()
        self.viewer = viewer
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        viewer.workspace.preferences = folder / "workspace.json"
        self.add_layer(folder / "east.ifc", 800000)

        view = viewer.viewport
        view.fit()
        self.point = view.mapToScene(QPointF(view.width()/2, view.height()/2)).toPoint()
        self.span = round(view.height()/8)

        def evaluate(code):
            expr = QQmlExpression(engine.contextForObject(view), view, "JSON.stringify(" + code + ")")
            value, _ = expr.evaluate()
            self.assertFalse(expr.hasError(), expr.error().toString())
            return json.loads(value)
        self.read = evaluate

    def add_layer(self, path, east):
        viewer = self.viewer
        path.write_text(positioned_ifc(east, 90), encoding="ascii")
        context = Mock()
        context.partial.side_effect = lambda key, data: viewer._on_work(
            {"kind": "partial", "key": key, "data": data})
        model = open_model(*viewer._layers.start(path), context=context)
        self.assertTrue(viewer._on_work({"kind": "completed", "result": model}))
        self.app.processEvents()

    def drag(self, button, mods=None):
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtTest import QTest

        end = self.point + QPoint(self.span, 0)
        if mods is None:
            mods = Qt.NoModifier
        QTest.mousePress(self.window, button, mods, self.point)
        # QTest.mouseMove does not carry the pressed modifiers.
        from PySide6.QtCore import QEvent, QPointF
        from PySide6.QtGui import QMouseEvent

        self.app.sendEvent(self.window, QMouseEvent(
            QEvent.MouseMove, QPointF(end), QPointF(self.window.mapToGlobal(end)), Qt.NoButton, button, mods))
        QTest.mouseRelease(self.window, button, mods, end)

    def test_blender_style_survives_saving_and_changes_the_middle_button(self):
        from PySide6.QtCore import Qt

        workspace = self.viewer.workspace
        ctl = workspace.controller
        ctl.trigger("navigation3D")
        workspace.navigation.edit({"navigation": "blender"})
        ctl.dialogs.dismiss()
        self.assertEqual(workspace.navigation.values, {})
        ctl.trigger("navigation3D")
        self.assertEqual(workspace.navigation.draft, {})
        workspace.navigation.edit({"navigation": "blender"})
        ctl.dialogs.content["accept"]()
        ctl.dialogs.dismiss()
        self.assertNotIn("navigation3D", ctl.settings.values["appearance"])
        self.assertEqual(workspace.navigation.values, {"navigation": "blender"})
        workspace.navigation.restore({})
        workspace.load("it")
        self.assertEqual(workspace.navigation.values, {"navigation": "blender"})
        before = self.read("pose.rotation")
        self.drag(Qt.MiddleButton)
        self.assertNotEqual(before, self.read("pose.rotation"))

    def test_fit_and_fallback_distinguish_same_step_in_two_distant_layers(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        viewer = self.viewer
        self.add_layer(viewer.workspace.preferences.parent / "other.ifc", 800100)
        viewer.selectHit(viewer.cast([100, 8, 0], [0, -1, 0], 0, 20))
        self.assertEqual(self.read("selectedBounds.centre"), [100, 1, 0])
        viewer.viewport.forceActiveFocus()
        QTest.keyClick(self.window, Qt.Key_F)
        QTest.qWait(500)
        np.testing.assert_allclose(self.read("pose.target"), [100, 1, 0])
        selected_distance = np.linalg.norm(np.subtract(self.read("pose.position"), [100, 1, 0]))
        self.assertEqual(self.read("selectedBounds.radius"), 3)
        viewer.visibility("hide")
        self.assertEqual(self.read("focusPoint()"), [0, 1, 0])
        viewer.viewport.fit()
        np.testing.assert_allclose(self.read("pose.target"), [0, 1, 0])
        # Both layers are equal solids. A tall viewport needs more distance than a wide one.
        self.assertAlmostEqual(np.linalg.norm(np.subtract(self.read("pose.position"), [0, 1, 0])), selected_distance)

    def test_clicks_highlight_both_models_and_menu_keeps_the_selection(self):
        from PySide6.QtCore import QObject, QPointF, Qt
        from PySide6.QtTest import QTest

        v = self.viewer
        self.add_layer(v.workspace.preferences.parent / "other.ifc", 800010)
        v.viewport.fit()
        QTest.qWait(240)
        a, b = v.treeRoots

        def click(x, mods=Qt.NoModifier, button=Qt.LeftButton):
            pos = QPointF(*self.read(f"project([{x},1,0])"))
            QTest.mouseClick(self.window, button, mods, v.viewport.mapToScene(pos).toPoint())
            QTest.qWait(100)

        def highlights():
            return {r["name"] for r in v.pieces._rows if r["selected"] and r["shown"]}

        click(0)
        click(10, Qt.ControlModifier)
        self.assertEqual(v.chosen, [a + ":16", b + ":16"])
        self.assertEqual(len(highlights()), 2)
        self.assertEqual(self.read("selectedBounds.centre"), [5, 1, 0])
        click(10, Qt.ShiftModifier)
        self.assertEqual(v.chosen, [a + ":16"])
        self.assertEqual(len(highlights()), 1)
        click(10, Qt.ShiftModifier)
        click(0, button=Qt.RightButton)
        menu = self.window.findChild(QObject, "ifcVisibilityMenu")
        self.assertTrue(menu.property("visible"))
        hide = self.window.findChild(QObject, "ifcHide")
        QTest.mouseClick(self.window, Qt.LeftButton, Qt.NoModifier, hide.mapToScene(hide.boundingRect().center()).toPoint())
        QTest.qWait(160)
        self.assertEqual(v.hiddenCount, 2)
        self.assertFalse(highlights())
        self.assertEqual(self.read("selectedBounds"), {})
        QTest.keyClick(self.window, Qt.Key_Z, Qt.ControlModifier)
        QTest.qWait(80)
        self.assertEqual(len(highlights()), 2)
        v.toggleNode(b, False)
        self.assertEqual(self.read("selectedBounds.centre"), [0, 1, 0])
        v.visibility("show")
        v.chooseNodes([a, b])
        self.assertEqual(len(highlights()), 2)
        v.visibility("isolate")
        self.assertFalse(v.hiddenCount)

    def test_section_keys_work_like_the_editor(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        viewport = self.viewer.viewport
        viewport.forceActiveFocus()
        mods = Qt.ControlModifier | Qt.ShiftModifier
        QTest.keyClick(self.window, Qt.Key_X, mods)
        self.assertTrue(self.read("sectionBox.active"))
        viewport.applyAngle(34)
        self.assertTrue(self.read("sectionBox.changed"))
        QTest.keyClick(self.window, Qt.Key_Y, mods)
        self.assertFalse(self.read("sectionBox.changed"))

    def test_autocad_left_drag_does_not_orbit(self):
        from PySide6.QtCore import Qt

        initial = self.read("pose")
        self.drag(Qt.LeftButton)
        self.assertEqual(self.read("pose"), initial)

    def test_right_drag_keeps_pressed_surface_under_pointer(self):
        from PySide6.QtCore import Qt

        hit = self.read("hitAt(width/2,height/2).point")
        self.assertLess(np.linalg.norm(hit), 10)
        before = self.read("pose.rotation")
        self.drag(Qt.RightButton)
        after = self.read("pose.rotation")
        from PySide6.QtCore import QObject

        self.assertFalse(self.window.findChild(QObject, "ifcVisibilityMenu").property("visible"))
        self.assertFalse(self.viewer.chosen)
        degrees = np.degrees(2*np.arccos(np.clip(np.dot(before, after), -1, 1)))
        self.assertGreater(degrees, 12)
        self.assertLess(degrees, 30)
        np.testing.assert_allclose(self.read(f"project({hit})"), self.read("[width/2,height/2]"), atol=1)

    def test_shift_drag_orbits_without_selecting(self):
        from PySide6.QtCore import Qt

        initial = self.read("pose.rotation")
        self.drag(Qt.LeftButton, Qt.ShiftModifier)
        self.assertNotEqual(self.read("pose.rotation"), initial)
        self.assertFalse(self.viewer.chosen)

    def test_horizon_wheel_cannot_drag_the_target_into_the_distance(self):
        from PySide6.QtCore import QCoreApplication, QPoint, QPointF, Qt
        from PySide6.QtGui import QWheelEvent

        view = self.viewer.viewport
        from PySide6.QtTest import QTest

        view.orientView(0, -20)
        QTest.qWait(500)
        view.fit()
        p = view.mapToScene(QPointF(view.width()*.86, view.height()*.21))
        before = self.read("pose.target")
        event = QWheelEvent(p, p, QPoint(), QPoint(0,120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
        QCoreApplication.sendEvent(self.window, event)
        self.assertLess(np.linalg.norm(np.subtract(self.read("pose.target"), before)), self.read("radius"))
