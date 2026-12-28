# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the running host, in addition to the fingerprints of its kit."""

import tempfile
import time
import unittest
from pathlib import Path

import _setup
from test_ifc_open import IFC, viewer_window

from prisma.app.ifc import engine_available
from prisma.data import atomic


def descendants(item):
    yield item
    for child in item.childItems():
        yield from descendants(child)


def open_sample(case, shell):
    """Open the synthetic IFC through File, as the user does, and wait for it."""
    from PySide6.QtTest import QTest

    folder = Path(case.enterContext(tempfile.TemporaryDirectory()))
    path = folder / "sample.ifc"
    path.write_text(IFC, encoding="ascii")
    shell.show_view("file")
    case.assertTrue(shell.files.request("open", str(path)))
    deadline = time.monotonic() + 30
    while shell.files.busy and time.monotonic() < deadline:
        QTest.qWait(15)
    case.assertFalse(shell.files.busy)
    return folder, path


class ViewerShell(unittest.TestCase):
    def test_workbench_owns_the_viewer(self):
        app, engine, viewer = viewer_window(self)
        window, = engine.rootObjects()
        window.show()
        app.processEvents()

        items = {item.objectName(): item for item in descendants(window.contentItem()) if item.objectName()}
        for name in ("phaseBar", "phaseToolbar", "fileButton", "statusBar", "statusPanelLeft",
                     "leftPanel", "rightPanel", "panel_bcf", "panel_measures", "panel_revisions",
                     "ifcTree", "ifcSearch"):
            self.assertIn(name, items.keys(), name)
        shell = viewer.assistant.controller
        self.assertIs(shell.window, window)
        self.assertEqual(shell.currentPage, "model")
        self.assertFalse(shell.command("export").enabled)
        self.assertTrue(shell.trigger("settings"))
        self.assertEqual(shell.scaffold.filePage.section, "preferences:appearance")
        self.assertTrue(shell.select_page("compare"))
        self.assertTrue(shell.scaffold.panelOnPage("revisions", "compare"))
        self.assertFalse(shell.scaffold.panelOnPage("revisions", "model"))
        self.assertTrue(shell.trigger("bcf"))
        self.assertEqual(shell.currentPage, "model")
        self.assertTrue(items["panel_bcf"].property("opened"))
        self.assertFalse(shell.files.capabilities["save"])

    def test_signature_action_and_toolbar_edit_the_same_profile(self):
        app, engine, viewer = viewer_window(self)
        window, = engine.rootObjects()
        window.show()
        shell = viewer.workspace.controller
        shell.set_page_shown("export", True)
        shell.select_page("export")
        app.processEvents()
        viewer.printouts.controller.requestAction("profile")
        self.assertTrue(window.property("profiles"))
        self.assertTrue(shell.command("profile").checked)
        self.assertFalse(shell.command("reset").enabled)
        shell.trigger("profile")
        self.assertFalse(window.property("profiles"))
        self.assertTrue(shell.command("reset").enabled)
        shell.trigger("back")
        app.processEvents()
        self.assertNotIn("export", shell.pagesShown)

    @unittest.skipUnless(engine_available(), "The shared IFC wheel is required")
    def test_model_stays_fixed_while_resizing_panels(self):
        from casa._viewport_drag import check_drag
        from PySide6.QtTest import QSignalSpy, QTest

        _app, engine, viewer = viewer_window(self)
        window, = engine.rootObjects()
        window.resize(1600, 1000)
        window.show()
        folder, _ = open_sample(self, viewer.workspace.controller)
        viewer.workspace.preferences = folder / "workspace.json"
        items = {item.objectName(): item for item in descendants(window.contentItem()) if item.objectName()}
        # Put a real card under the model as well as on both sides.
        items["panel_bcf"].setProperty("zone", "bottom")
        window.revealPanel("bcf")
        view = items["ifcViewport"]
        view.run("zoomIn")
        QTest.qWait(600)
        self.assertFalse(view.property("autoFit"))
        pose = QSignalSpy(view.poseChanged)
        for edge in ("left", "right", "bottom"):
            with self.subTest(edge=edge):
                check_drag(self, window, items, view, edge)
        check_drag(self, window, items, view, "left", cancel=True)
        self.assertEqual(pose.count(), 0)
        self.assertFalse(view.property("autoFit"))

    @unittest.skipUnless(engine_available(), "The shared IFC wheel is required")
    def test_file_shortcuts_and_scene_share_one_document(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        app, engine, viewer = viewer_window(self)
        shell = viewer.workspace.controller
        window, = engine.rootObjects()
        window.show()
        window.requestActivate()
        app.processEvents()
        folder, path = open_sample(self, shell)
        viewer.workspace.preferences = folder / "workspace.json"
        self.assertEqual(shell.activeView, "pages")
        self.assertEqual(shell.files.recent[0]["path"], str(path))
        view = viewer.viewport
        self.assertTrue(shell.command("export").enabled)

        def find(name):
            return next(item for item in descendants(window.contentItem()) if item.objectName() == name)

        for name in ("sceneToolbar", "viewCube", "sceneNorth", "tool_section", "phaseTitle_openIfc"):
            self.assertTrue(find(name).isVisible(), name)
        QTest.keyClick(window, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
        self.assertTrue(view.property("cutActive"))
        self.assertTrue(shell.command("section").checked)
        find("sectionToggle").click()
        self.assertFalse(view.property("cutActive"))
        self.assertFalse(shell.command("section").checked)
        QTest.keyClick(window, Qt.Key.Key_M, Qt.KeyboardModifier.ControlModifier)
        self.assertTrue(find("panel_measures").property("opened"))
        self.assertTrue(view.property("measuring"))
        shell.trigger("measure")
        self.assertFalse(view.property("measuring"))
        self.assertFalse(find("panel_measures").property("opened"))
        shell.trigger("compare")
        shell.select_page("model")
        self.assertIs(viewer.viewport, view)
        self.assertTrue(shell.trigger("search"))
        self.assertTrue(find("ifcSearch").hasActiveFocus())
        self.assertTrue(window.close())
        saved, _ = atomic.read_json(viewer.workspace.preferences)
        self.assertEqual(saved["recent"][0]["path"], str(path))
        self.assertIn("workbench", saved["layout"])

    @unittest.skipUnless(engine_available(), "The shared IFC wheel is required")
    def test_every_title_bar_has_the_same_height_and_gaps(self):
        # Daniel 18/12/2026: every title bar the same height whatever it holds, the same gap from every thing.
        # The kit's measure (head_records) on every card Prisma shows, page by page.
        from casa._geometry import head_records
        from PySide6.QtCore import Q_ARG, QMetaObject, Qt
        from PySide6.QtTest import QTest

        design = _setup.shared("gui.casa.style.design")
        _app, engine, viewer = viewer_window(self)
        shell = viewer.workspace.controller
        window, = engine.rootObjects()
        window.resize(1500, 900)
        window.show()
        open_sample(self, shell)
        seen = set()

        def show(panel):
            # the window's own way to bring a card forward: the layout an earlier test saved may have closed it
            QMetaObject.invokeMethod(window, "panel", Qt.ConnectionType.DirectConnection,
                                     Q_ARG("QVariant", panel), Q_ARG("QVariant", False))

        def check(step, *cards):
            deadline = time.monotonic() + 5
            while True:
                QTest.qWait(100)
                rows = head_records(window, design)
                if set(cards) <= {row["name"] for row in rows} or time.monotonic() > deadline:
                    break
            for row in rows:
                seen.add(row["name"])
                with self.subTest(step=step, card=row["name"], kind=row["kind"]):
                    self.assertTrue(row["ok"], row)

        for panel in ("project", "measures", "properties", "bcf"):
            show(panel)
            check(panel, "leftPanel")
        shell.select_page("compare")
        show("revisions")
        check("compare", "panel_revisions")
        shell.set_page_shown("export", True)
        shell.select_page("export")
        deadline = time.monotonic() + 30
        while not viewer.printouts.ready and time.monotonic() < deadline:
            QTest.qWait(50)
        show("options")
        check("export", "exportPage", "panel_options")
        shell.select_page("model")
        viewer.updates._show("Prisma 9.9.9", "")
        check("update notice", "updateNotice")
        self.assertLessEqual({"leftPanel", "panel_revisions", "exportPage", "panel_options", "updateNotice"}, seen)
