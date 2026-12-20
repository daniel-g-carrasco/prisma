# SPDX-License-Identifier: GPL-3.0-or-later
"""Package contracts, signed update policy and desktop opening."""

import hashlib
import json
import tempfile
import threading
import time
import unittest
import zipfile
from dataclasses import asdict, replace
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

import _setup
from test_ifc_open import IFC, viewer_window
from test_minisign import PAYLOAD, PUBLIC_KEY, SIGNED_V9

from prisma import APP_ID, __version__
from prisma.app import distribution, updates
from prisma.app.engine_version import VERSION
from prisma.app.ifc import engine_available


class Packaging(unittest.TestCase):
    def test_engine_requires_matching_version_and_scene_module(self):
        from prisma.app import ifc

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        with patch.object(ifc, "distribution") as lookup:
            lookup.return_value.locate_file.return_value = root
            lookup.return_value.version = VERSION
            self.assertFalse(ifc.engine_available())
            (root / "Scene3D").mkdir()
            (root / "Scene3D/qmldir").touch()
            self.assertTrue(ifc.engine_available())
            lookup.return_value.version = "0"
            self.assertFalse(ifc.engine_available())

    def test_pinned_engine_is_the_same_in_both_builds(self):
        aux = _setup.ROOT / "build-aux"
        name = f"meridiana_ifc-{VERSION}-py3-none-any.whl"
        wheel = aux / "flatpak" / name
        sha = hashlib.sha256(wheel.read_bytes()).hexdigest()
        self.assertIn(f"{name} --hash=sha256:{sha}", (aux / "engine.txt").read_text())
        module = json.loads((wheel.parent / "python3-meridiana-ifc.json").read_text())
        self.assertIn({"type": "file", "path": name, "sha256": sha}, module["sources"])
        with zipfile.ZipFile(wheel) as archive:
            for file in ("meridiana_ifc/viewer_mesh.py", "meridiana_ifc_qt/qml/Scene3D/qmldir"):
                self.assertTrue(archive.read(file))

    def test_open_with_does_not_take_over_file_defaults(self):
        data = _setup.ROOT / "data"
        desktop = (data / f"{APP_ID}.desktop").read_text(encoding="utf-8")
        self.assertIn("Exec=prisma -- %f", desktop)
        root = ElementTree.parse(data / f"{APP_ID}.xml").getroot()
        iss = (_setup.ROOT / "build-aux/windows/prisma.iss").read_text()
        self.assertIn('Prisma.exe"" -- ""%1""', iss)
        self.assertNotIn("UserChoice", iss)
        self.assertEqual({item[1].get("pattern") for item in root},
                         {"*.ifc", "*.ifczip", "*.ifcview", "*.bcfzip"})
        for item in root:
            self.assertIn(item.get("type") + ";", desktop)
            self.assertIn(item[1].get("pattern")[1:] + r"\OpenWithProgids", iss)

    def test_tampering_even_with_a_recomputed_digest_never_hands_off_to_setup(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            file = root / "my-app-setup-v9-windows-x64.exe"
            sig = root / (file.name + ".minisig")
            sig.write_text(SIGNED_V9, encoding="utf-8")
            file.write_bytes(PAYLOAD[:-1] + b"!")
            asset = updates.Asset(file.name, file.as_uri(), file.stat().st_size,
                                  hashlib.sha256(file.read_bytes()).hexdigest(), sig.as_uri())
            project = replace(distribution.PROJECT, public_key=PUBLIC_KEY)
            with (patch.object(distribution, "PROJECT", project),
                  patch.object(updates, "download_folder", return_value=root / "staging"),
                  patch.object(distribution.subprocess, "Popen") as start):
                (root / "staging").mkdir()
                with self.assertRaisesRegex(updates.UpdateError, "signed"):
                    distribution.fetch(asset, threading.Event())
                self.assertEqual(list((root / "staging").iterdir()), [])
                start.assert_not_called()

    def test_no_update_for_current_version(self):
        release = updates.Release(__version__, "", "")
        with patch.object(updates, "latest_release", return_value=release):
            self.assertIsNone(distribution.latest())


@unittest.skipUnless(engine_available(), "Needs the IFC package")
class Desktop(unittest.TestCase):
    def test_transport_preserves_every_registered_field(self):
        from dataclasses import fields, is_dataclass

        from meridiana_ifc.bcf import Topic
        from meridiana_ifc.directory import Directory
        from meridiana_ifc.revisions import Report

        from prisma.app import _wire_types
        from prisma.app.workers import wire

        for cls, names in _wire_types._records().values():
            if is_dataclass(cls):
                self.assertEqual(tuple(f.name for f in fields(cls)), names)
        topic = Topic("Review", "Reviewer")
        topic.reply("Check height", "Author")
        comparison = Report((2, 1), (0, 0), (0, 0), [], (2., 3., 4.))
        tree = Directory({}, {"42": (("Block", None), ("Ground", None), ("Wall", None))})
        restored, report, issue, quantity = wire.loads(wire.dumps((tree, comparison, topic, (1.25, "m"))))
        self.assertEqual(vars(restored), vars(tree))
        self.assertEqual((report, issue, quantity), (comparison, topic, (1.25, "m")))
        with self.assertRaises(ValueError):
            _wire_types.decode("unregistered", ())

    def test_open_view_waits_for_explicit_model_selection(self):
        from prisma.gui.application import open_document

        app, engine, viewer = viewer_window(self)
        window = engine.rootObjects()[0]

        def load():
            open_document(viewer, window, source)
            deadline = time.monotonic() + 20
            while viewer.job and time.monotonic() < deadline:
                app.processEvents()
                time.sleep(0.01)
            app.processEvents()
            self.assertFalse(viewer.job)
            self.assertTrue(viewer.models, viewer.error)

        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "First model.ifc"
            source.write_text(IFC, encoding="ascii")
            load()
            viewer.selectNode(viewer.treeRoots[0] + ":16")
            view = source.with_suffix(".ifcview")
            view.write_bytes(viewer.saved_view())
            viewer.removeModel(0)
            open_document(viewer, window, view)
            self.assertFalse(viewer.models)
            self.assertFalse(viewer.job)
            load()
            self.assertEqual(viewer.selection["key"], viewer.treeRoots[0] + ":16")

    def test_print_worker_accepts_data_only(self):
        from prisma.app.print_job import render_pdf
        from prisma.app.work import Job
        from prisma.gui.report_table import PageFurniture
        from prisma.gui.view_sheet import Report

        report = Report("A4", "portrait", PageFurniture(), headers=("A", "B"), rows=(("1", "2"),))
        job = Job(render_pdf, (asdict(report), 1, "offscreen"), name="Print")
        self.addCleanup(job.close)
        deadline = time.monotonic() + 30
        while job.busy and time.monotonic() < deadline:
            job.poll()
            time.sleep(0.01)
        self.assertEqual(job.status, "completed", job.error)
        self.assertTrue(job.result.startswith(b"%PDF"))
