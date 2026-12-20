# SPDX-License-Identifier: GPL-3.0-or-later
"""Open the installed scene and the read-only stdio session with synthetic IFCs."""

import asyncio
import json
import math
import os
import sys
import tempfile
import time
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import _mcp_client
import _setup
from test_ifc_open import IFC, positioned_ifc, viewer_window

from prisma.app.ifc import engine_available


@unittest.skipUnless(engine_available(), "The shared IFC wheel is required")
class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.paths = [Path(tmp.name) / f"model{i}.ifc" for i in range(2)]
        for path, text in zip(self.paths, (IFC, positioned_ifc(8, 0)), strict=True):
            path.write_text(text, encoding="ascii")

    @unittest.skipUnless(_mcp_client.SDK, "Requires the optional MCP SDK")
    def test_stdio_read_only(self):
        second = self.paths[1]
        self.paths[1] = second.with_suffix(".ifczip")
        with zipfile.ZipFile(self.paths[1], "w") as archive:
            archive.write(second, "discipline/model.ifc")
        asyncio.run(self.read_models())

    def test_catalogue_stops_and_recovers(self):
        from prisma.app.ifc_document import document

        args = SimpleNamespace(input=self.paths[:1])
        with (patch("prisma.app.ifc.job_limits", return_value={"timeout": 0.0001}),
              self.assertRaisesRegex(ValueError, "IFC catalogue")):
            document(args)
        models, _, _ = document(args)
        self.assertEqual(models.summary()["models"][0]["file"], self.paths[0].name)

    async def read_models(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        args = ["-m", "prisma", "--mcp"]
        for path in self.paths:
            args.extend(["--input", str(path)])
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(sys.path))
        params = StdioServerParameters(command=sys.executable, args=args, env=env, cwd=str(_setup.ROOT))
        async with (stdio_client(params) as streams,
                    ClientSession(*streams, read_timeout_seconds=30) as client):
            await client.initialize()
            error, doc = await _mcp_client.call(client, "open_document")
            self.assertFalse(error, doc)
            self.assertEqual(len(doc["data"]["models"]), 2)
            self.assertEqual(doc["data"]["models"][1]["file"], self.paths[1].name)
            query = {**doc["context"], "model": 1}
            error, result = await _mcp_client.call(client, "list_objects", query)
            self.assertFalse(error, result)
            step = result["data"]["rows"][0]["step"]
            error, result = await _mcp_client.call(client, "inspect_object", {**query, "step": step})
            self.assertFalse(error, result)
            self.assertEqual(result["data"]["sets"][0][1]["Finish"], "Gloss")
            for invalid in ({"model": 2}, {"revision": "stale"}, {"path": "another.ifc"}):
                error, _ = await _mcp_client.call(client, "list_objects", {**query, **invalid})
                self.assertTrue(error)

    def open_viewer(self):
        self.app, self.engine, self.viewer = viewer_window(self)
        self.load(self.paths[0])
        self.viewer.viewport.setWidth(800)
        self.viewer.viewport.setHeight(600)

    def load(self, path):
        from PySide6.QtCore import QUrl

        self.viewer.openFile(QUrl.fromLocalFile(str(path)))
        self.wait_for_work()
        self.assertFalse(self.viewer.error)

    def wait_for_work(self):
        from PySide6.QtTest import QTest

        deadline = time.monotonic() + 30
        while self.viewer.job and time.monotonic() < deadline:
            QTest.qWait(10)
        self.assertFalse(self.viewer.job)

    def test_visibility_across_models_and_view_round_trip(self):
        from meridiana_ifc import views

        self.open_viewer()
        self.load(self.paths[1])
        v = self.viewer
        a, b = v.treeRoots
        v.viewport.toggleSection()
        before = json.loads(v.viewport.captureView())["section"]
        v.selectNode(a + ":16")
        other = v._scene.layers[1].model
        hit = {"index": 16, "name": b, "token": other.token, "point": [0., 0., 0.], "sourcePoint": [0., 0., 0.]}
        self.assertTrue(v.pickObject(hit, True, False))
        self.assertEqual(v.chosen, [a + ":16", b + ":16"])
        v.visibility("hide")
        self.assertEqual(v.hiddenCount, 2)
        v.visibility("show")
        self.assertEqual(v.hiddenCount, 0)
        v.visibility("hideClass")
        self.assertEqual(v.hiddenCount, 2)
        v.visibility("isolateType")
        self.assertEqual(v.hiddenCount, 1)
        v.visibility("all")
        v.toggleNode(a, True)
        self.assertEqual(v.visibilityState(b), 0)
        self.assertEqual(before, json.loads(v.viewport.captureView())["section"])
        saved = v.saved_view()
        v.visibility("undo")
        self.assertEqual(v.hiddenCount, 0)
        v.visibility("redo")
        self.assertEqual(v.hiddenCount, 1)
        v.visibility("all")
        v.apply_view(views.decode(saved, v._scene))
        self.assertEqual(v.visibilityState(a), 2)
        self.assertEqual(v.visibilityState(b), 0)
        self.assertFalse(v.history.undo)
        v.visibility("all")
        v.selectHit(hit)
        self.assertTrue(v.pickObject(hit, True, False))
        self.assertFalse(v.chosen)
        v.chooseNodes([a, b])
        v.removeModel(1)
        self.assertEqual(v.chosen, [a])
        v.visibility("hide")
        self.assertEqual(v.hiddenCount, 1)

    def test_object_menu_selection(self):
        from PySide6.QtCore import QObject, QPointF, Qt
        from PySide6.QtTest import QTest

        self.open_viewer()
        window, = self.engine.rootObjects()
        window.show()
        QTest.qWait(250)
        v = self.viewer
        viewport = v.viewport
        point = viewport.mapToScene(QPointF(viewport.width() / 2, viewport.height() / 2)).toPoint()
        QTest.mouseClick(window, Qt.RightButton, Qt.NoModifier, point)
        QTest.qWait(200)
        menu = window.findChild(QObject, "ifcVisibilityMenu")
        self.assertTrue(menu.property("visible"))
        self.assertEqual(v.chosen, [v.treeRoots[0] + ":16"])
        # A context menu can open under the pointer with any row hovered.
        hide = window.findChild(QObject, "ifcHide")
        QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, hide.mapToScene(hide.boundingRect().center()).toPoint())
        QTest.qWait(120)
        self.assertEqual(v.hiddenCount, 1)

    def test_bcf_worker_and_saved_view(self):
        from meridiana_ifc import bcf
        from PySide6.QtCore import QUrl

        self.open_viewer()
        self.load(self.paths[1])
        viewer = self.viewer
        issues = viewer.issues
        viewer.selectNode(viewer.treeRoots[1] + ":16")
        viewer.visibility("isolate")
        viewer.viewport.toggleSection()
        viewer.viewport.applyAngle(12.5)
        before = json.loads(viewer.viewport.captureView())
        topic = bcf.create("Check", "Reader", viewer._scene, viewer.saved_view(), b"")
        path = self.paths[0].with_suffix(".bcfzip")
        path.write_bytes(bcf.pack([topic]))
        viewer.visibility("all")
        viewer.viewport.resetSection()
        viewer.selectHit({})
        issues.exchange(QUrl.fromLocalFile(str(path)), False)
        self.wait_for_work()
        self.assertFalse(viewer.error, viewer.error)
        self.assertEqual(issues.titles, ["Check"])
        issues.restore()
        self.assertEqual(viewer.selection["key"], viewer.treeRoots[1] + ":16")
        self.assertEqual(viewer._scene.layers[0].hidden, {16})
        after = json.loads(viewer.viewport.captureView())
        self.assertTrue(after["section"]["active"])
        for left, right in zip(before["section"]["frame"]["axes"], after["section"]["frame"]["axes"], strict=True):
            self.assertLess(math.dist(left, right), 1e-6)
        self.assertLess(math.dist(before["camera"]["position"], after["camera"]["position"]), 1e-6)
        self.assertTrue(issues.reply("Approved", "Reviewer"))
        self.assertFalse(issues.reply("file:///private", "Reviewer"))
        dest = path.with_name("review.bcfzip")
        url = QUrl.fromLocalFile(str(dest))
        issues.exchange(url, True)
        self.wait_for_work()
        self.assertFalse(viewer.error, viewer.error)
        self.assertEqual(bcf.load(dest)[0].comments[0].text, "Approved")
        issues.exchange(url, True)
        self.wait_for_work()
        self.assertTrue(viewer.error)
        path.write_bytes(b"bad")
        issues.exchange(QUrl.fromLocalFile(str(path)), False)
        self.wait_for_work()
        self.assertTrue(viewer.error)
        self.assertEqual(issues.titles, ["Check"])

    def test_saved_federation(self):
        from PySide6.QtCore import QUrl

        self.open_viewer()
        self.load(self.paths[1])
        viewer = self.viewer
        view = viewer.viewport
        viewer.selectNode(viewer.treeRoots[1] + ":16")
        viewer.visibility("isolate")
        viewer.ruler.place("point", {"token": viewer._scene.layers[1].model.token,
                                    "index": 16, "kind": "face", "point": [8, 2, 0]})
        view.toggleSection()
        view.applyAngle(12.5)
        self.assertTrue(viewer.navigate("set_projection", {"orthographic": True}))
        before = json.loads(view.captureView())
        self.assertTrue(before["camera"]["ortho"])
        path = self.paths[0].with_suffix(".ifcview")
        url = QUrl.fromLocalFile(str(path))
        viewer.viewFile(url, True)
        self.assertFalse(viewer.error)
        raw = path.read_bytes()
        viewer.visibility("all")
        viewer.removeModel(1)
        viewer.viewFile(url, False)
        self.assertTrue(viewer.error)
        self.assertFalse(viewer.selection)
        self.paths[1].write_text(IFC, encoding="ascii")
        self.load(self.paths[1])
        state = view.captureView()
        viewer.viewFile(url, False)
        self.assertTrue(viewer.error)
        self.assertEqual(view.captureView(), state)
        self.assertFalse(viewer.filtered)
        self.assertFalse(viewer.ruler.rows)
        viewer.removeModel(1)
        renamed = self.paths[1].with_name("renamed.ifc")
        renamed.write_text(positioned_ifc(8, 0), encoding="ascii")
        self.load(renamed)
        viewer.viewFile(url, True)
        self.assertTrue(viewer.error)
        self.assertEqual(path.read_bytes(), raw)
        viewer.viewFile(url, False)
        self.assertFalse(viewer.error)
        self.assertEqual(json.loads(view.captureView()), before)
        self.assertEqual(viewer.selection["key"], viewer.treeRoots[1] + ":16")
        self.assertEqual(viewer._scene.layers[0].hidden, {16})
        self.assertEqual(viewer.ruler.rows[0]["points"], [[8, 2, 0]])
        self.assertEqual(renamed.read_text(), positioned_ifc(8, 0))

    @unittest.skipUnless(_mcp_client.SDK and (not _setup.WINDOWS or _mcp_client.PYWIN32), "Window SDK")
    def test_window_grants_and_expired_code(self):
        from unittest.mock import patch

        from PySide6.QtCore import QMimeData
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtTest import QTest

        from prisma.app.mcp_contracts import Level

        self.open_viewer()
        host = self.viewer.assistant
        # Keep the system clipboard untouched. On Linux, restoring a Python-owned QMimeData
        # to Qt's offscreen clipboard can destroy it after the interpreter has shut down.
        clipboard = QMimeData()
        with patch.object(QGuiApplication, "clipboard", return_value=clipboard), ThreadPoolExecutor(1) as pool:
            def call(work):
                future = pool.submit(asyncio.run, work)
                deadline = time.monotonic() + 60
                while not future.done() and time.monotonic() < deadline:
                    if host.link.review.shown:
                        host.link.review.answer("yes")
                        confirmations.append(True)
                    # A cold client imports the SDK on this worker. Give it
                    # the GIL between Qt turns, as the normal event loop does.
                    self.app.processEvents()
                    time.sleep(.01)
                return future.result(timeout=1)

            confirmations = []
            host.link.toggle()
            tasks = host.controller.scaffold.tasks
            self.assertEqual(len(tasks.messageActions), 2)
            tasks.runAction(0)
            QTest.qWait(50)
            self.assertTrue(host.link.linked)
            self.assertFalse(clipboard.text())
            tasks.runAction(0)
            code = host.link.door.code
            self.assertEqual(clipboard.text(), "--mcp --window " + code)
            call(self.window_client(code, False))
            self.assertFalse(host.link.copied)
            self.assertFalse(clipboard.text())
            self.assertFalse(self.viewer.selection)
            host.link.stop()
            self.assertTrue(host.link.start({Level.READ, Level.VIEW}))
            call(self.window_client(code, None))
            call(self.window_client(host.link.door.code, True))
            self.assertEqual(self.viewer.selection["reference"]["step"], 16)
            state = json.loads(self.viewer.viewport.captureView())
            self.assertTrue(state["camera"]["ortho"])
            self.assertTrue(state["section"]["oriented"])
            self.assertEqual(len(confirmations), 2)
            self.assertFalse(host.link.trusted)
            host.link.stop()
            self.assertTrue(host.link.start({Level.READ}))
            unused = host.link.door.code
            host.link._copy()
            self.assertTrue(clipboard.text())
            host.deadline = 0
            host.expire()
            self.assertFalse(host.link.linked)
            self.assertFalse(clipboard.text())
            call(self.window_client(unused, None))

    async def window_client(self, code, navigate):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        env = dict(os.environ, PYTHONPATH=os.pathsep.join(sys.path), PRISMA_MCP_CODE=code)
        params = StdioServerParameters(command=sys.executable, args=["-m", "prisma", "--mcp", "--window", "clipboard"],
                                       env=env, cwd=str(_setup.ROOT))
        if navigate is None:
            proc = await asyncio.create_subprocess_exec(sys.executable, *params.args, env=env,
                                                        stderr=asyncio.subprocess.PIPE)
            _, err = await proc.communicate()
            self.assertEqual(proc.returncode, 2, err)
            self.assertIn(b"no window", err)
            return
        async with (stdio_client(params) as streams,
                    ClientSession(*streams, read_timeout_seconds=20) as client):
            await client.initialize()
            names = {t.name for t in (await client.list_tools()).tools}
            self.assertEqual("fit_scene" in names, navigate)
            self.assertNotIn("apply_change", names)
            error, doc = await _mcp_client.call(client, "open_document")
            self.assertFalse(error, doc)
            ctx = doc["context"]
            obj = {**ctx, "model": 0, "step": 16}
            error, result = await _mcp_client.call(client, "inspect_object", obj)
            self.assertFalse(error, result)
            self.assertEqual(result["data"]["sets"][0][1]["Finish"], "Matte")
            for name, args in (("apply_change", ctx), ("select_object", {**obj, "trust": True}),
                               ("fit_scene", {**ctx, "revision": "stale"})):
                error, _ = await _mcp_client.call(client, name, args)
                self.assertTrue(error)
            error, _ = await _mcp_client.call(client, "select_object", obj)
            self.assertEqual(error, not navigate)
            if navigate:
                for name, options in (("fit_scene", {}), ("orient_view", {"bearing": 0, "elevation": -90}),
                                      ("set_projection", {"orthographic": True}), ("set_section", {"active": True}),
                                      ("align_section", {"x": .5, "y": .5}), ("reset_section", {}),
                                      ("rotate_section", {"axis": "Z", "degrees": 30})):
                    error, result = await _mcp_client.call(client, name, {**ctx, **options})
                    self.assertFalse(error, (name, result))

    def test_section_rotates_about_local_vertical_and_undo_restores_frame(self):
        from PySide6.QtCore import QObject
        from PySide6.QtQml import QQmlExpression
        from PySide6.QtTest import QSignalSpy

        self.open_viewer()
        engine, viewer = self.engine, self.viewer
        root = engine.rootObjects()[0]
        view = root.findChild(QObject, "ifcViewport")
        self.assertIsNotNone(view)
        self.assertIsNotNone(root.findChild(QObject, "viewCube"))

        surface = root.findChild(QObject, "ifcSurface")
        self.assertIsNotNone(surface)
        for name in ("vertexShader", "fragmentShader"):
            shader = surface.property(name)
            self.assertTrue(shader.isLocalFile() and Path(shader.toLocalFile()).is_file(), shader)

        def evaluate(code):
            expr = QQmlExpression(engine.contextForObject(view), view, code)
            result, _ = expr.evaluate()
            self.assertFalse(expr.hasError(), expr.error().toString())
            return result

        view.fit()
        movement = QSignalSpy(view.movingChanged)
        evaluate("projectParallel(true)")
        self.assertTrue(evaluate("pose.ortho"))
        evaluate("projectParallel(false)")
        self.assertFalse(evaluate("pose.ortho"))
        # Repeated camera changes must not bring back detailed meshes between updates.
        self.assertTrue(view.property("moving"))
        self.assertEqual(movement.count(), 1)
        view.fit()
        self.assertFalse(view.property("moving"))
        self.assertEqual(movement.count(), 2)
        view.toggleSection()
        view.applyAngle(12.5)
        self.assertAlmostEqual(evaluate("sectionBox.frame.axes[0][0]"), math.cos(math.radians(12.5)))
        self.assertAlmostEqual(evaluate("sectionBox.frame.axes[0][2]"), -math.sin(math.radians(12.5)))
        view.undoBox()
        self.assertFalse(evaluate("sectionBox.changed"))
        self.assertEqual(evaluate("sectionBox.frame.axes[0][0]"), 1)
        view.startSectionTool("rotate")
        evaluate("sectionBox.turnStep = 15")
        evaluate("sectionBox.beginTurn(0, 0, 179)")
        evaluate("sectionBox.moveTurn(18, 0, false, -166)")
        self.assertEqual(evaluate("sectionBox.angle"), 15)
        evaluate("sectionBox.moveTurn(35, 0, false, -151)")
        self.assertEqual(evaluate("sectionBox.angle"), 30)
        evaluate("sectionBox.endTurn()")
        self.assertAlmostEqual(evaluate("sectionBox.frame.axes[0][2]"), -.5)
        view.undoBox()
        self.assertFalse(evaluate("sectionBox.changed || sectionBox.undoAvailable"))
        evaluate("sectionBox.redoBox()")
        self.assertAlmostEqual(evaluate("sectionBox.frame.axes[0][2]"), -.5)
        view.undoBox()
        face = viewer.castFace([0, 5, 0], [0, -1, 0], 0, 10)
        self.assertEqual(len(face["edges"]), 2)
        viewer.selectHit(face)
        self.assertEqual(viewer.selection["scenePoint"], [0., 2., 0.])
        viewer.selectHit({**face, "token": [face["token"][0], "stale"]})
        self.assertFalse(viewer.selection)
        evaluate("sectionBox.alignSection(hitAt(width/2, height/2, null, true))")
        self.assertTrue(evaluate("sectionBox.oriented"))
        view.undoBox()
        self.assertFalse(evaluate("sectionBox.changed"))
        evaluate("orientView(0, -90); projectParallel(true); measures.toggle()")
        evaluate("measures.place(...project([-1.98, 2, 1.98]))")
        evaluate("measures.place(...project([1.98, 2, 1.98]))")
        row, = viewer.ruler.rows
        self.assertEqual(row["kinds"], ["vertex", "vertex"])
        self.assertEqual(row["unit"], "m")
        self.assertAlmostEqual(row["values"][0], 4., delta=.001)
        view.startSectionTool("align")
        self.assertFalse(evaluate("measures.opened"))
        viewer.removeModel(0)
        self.assertFalse(viewer.ruler.rows)
