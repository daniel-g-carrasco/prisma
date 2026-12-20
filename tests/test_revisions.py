# SPDX-License-Identifier: GPL-3.0-or-later
"""End-to-end revision worker, Casa table and filtered export on synthetic models."""
import csv
import tempfile
import time
import unittest
from pathlib import Path

import _setup  # noqa: F401
from test_ifc_open import GUID, IFC, MISSING_POLYGON, positioned_ifc, viewer_window

from prisma.app.ifc import engine_available


def pair():
    def block(step, name, guid):
        return f"#{step}=IFCBUILDINGELEMENTPROXY('{guid}',$,'{name}',$,$,#15,#14,$,.NOTDEFINED.);"

    def append(text, lines):
        return text.replace("ENDSEC;\nEND-ISO", "\n".join(lines) + "\nENDSEC;\nEND-ISO")

    duplicate = block(41, "Uncertain", "1" * 22)
    a = append(IFC, [block(40, "Old", "2" * 22), duplicate, block(42, "Twin", "1" * 22)])
    b = positioned_ifc(10, 0, guid=GUID).replace("4.,4.", "4.,6.")
    b = append(b, [block(40, "=2+3", "3" * 22), block(43, "Block", "4" * 22), duplicate])
    return a, b


@unittest.skipUnless(engine_available(), "The shared IFC wheel is required")
class RevisionTest(unittest.TestCase):
    def setUp(self):
        from PySide6.QtCore import QUrl

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.app, engine, self.viewer = viewer_window(self)
        self.changes = self.viewer.comparison
        self.window = engine.rootObjects()[0]
        self.assertTrue(self.viewer.workspace.controller.trigger("compare"))
        self.assertEqual(self.viewer.workspace.controller.currentPage, "compare")
        self.window.show()
        self.url = lambda name: QUrl.fromLocalFile(str(self.folder / name))

    def compare(self, files):
        for index, source in enumerate(files):
            name = f"model-{index}.ifc"
            (self.folder / name).write_text(source, encoding="ascii")
            self.changes.choose(index, self.url(name))
        self.viewer.compareFiles()
        end = time.monotonic() + 30
        while self.viewer.job and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(.01)
        self.app.processEvents()
        self.assertFalse(self.viewer.job)
        self.assertFalse(self.viewer.error, self.viewer.error)

    def test_worker_filter_and_export(self):
        self.compare(pair())
        counts = {entry["key"]: entry["count"] for entry in self.changes.filters}
        self.assertEqual(counts, {"": 9, "added": 2, "removed": 1, "moved": 1, "geometry": 1,
                                  "properties": 1, "ambiguous": 3})
        self.changes.filterRows("properties", "SAMPLE.FINISH")
        self.assertEqual(self.changes.count, 1)
        self.changes.filterRows("added", "")
        self.changes.orderBy("name", "descending")
        self.changes.save(self.url("changes.csv"))
        path = self.folder / "changes.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream, delimiter=";"))
        self.assertEqual([r[1] for r in rows[1:]], ["Block", "'=2+3"])
        self.assertEqual(rows[1][-2:], self.changes.files)
        self.changes.save(self.url("changes.csv"))
        self.assertTrue(self.viewer.error)

    def test_invalid_revision_and_cancellation(self):
        self.compare((IFC, IFC))
        self.assertEqual(self.changes.count, 0)
        self.assertTrue(self.changes.note)
        self.compare((IFC.replace("#1=", MISSING_POLYGON + "#1="), IFC))
        self.assertIn("model-0.ifc", self.changes.note)
        self.assertFalse(self.changes.filters)
        self.viewer.compareFiles()
        self.viewer.cancel(self.viewer.job["id"])
        self.assertFalse(self.viewer.job)
        self.assertFalse(self.changes.filters)
