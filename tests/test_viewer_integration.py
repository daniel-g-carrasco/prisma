# SPDX-License-Identifier: GPL-3.0-or-later
"""Open the installed scene and the read-only stdio session with synthetic IFCs."""

import asyncio
import math
import os
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

import _mcp_client
import _setup
from test_ifc_open import IFC, positioned_ifc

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

    def test_section_rotates_about_local_vertical_and_undo_restores_frame(self):
        from PySide6.QtCore import QObject, QUrl
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtQml import QQmlApplicationEngine, QQmlExpression
        from PySide6.QtTest import QTest

        from prisma.gui.application import load_window

        app = QGuiApplication.instance() or QGuiApplication([])
        engine = QQmlApplicationEngine()
        viewer = load_window(engine, "en")
        try:
            root = engine.rootObjects()[0]
            viewer.openFile(QUrl.fromLocalFile(str(self.paths[0])))
            deadline = time.monotonic() + 15
            while viewer.job and time.monotonic() < deadline:
                QTest.qWait(10)
            self.assertFalse(viewer.job)
            self.assertFalse(viewer.error)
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

            view.setWidth(800)
            view.setHeight(600)
            view.fit()
            evaluate("projectParallel(true)")
            self.assertTrue(evaluate("pose.ortho"))
            evaluate("projectParallel(false)")
            self.assertFalse(evaluate("pose.ortho"))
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
        finally:
            viewer.close()
            engine.deleteLater()
            app.processEvents()
