# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the IFC worker and source-scoped picking with synthetic models."""

import tempfile
import time
import unittest
from pathlib import Path

import _setup  # noqa: F401
import numpy as np

from prisma.app.ifc import Scene, engine_available, open_model
from prisma.app.work import Job

GUID = "0PrismaSynthetic000001"
SECOND_GUID = "0PrismaSynthetic000011"
MISSING_POLYGON = "#20=IFCPOLYLOOP((#21,#22,#23,#24));\n"
IFC = f"""ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [DesignTransferView]'),'2;1');
FILE_NAME('sample.ifc','2026-01-01T00:00:00',(''),(''),'','','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCCARTESIANPOINT((0.,0.,0.));
#2=IFCAXIS2PLACEMENT3D(#1,$,$);
#3=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-5,#2,$);
#4=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#5=IFCUNITASSIGNMENT((#4));
#6=IFCPROJECT('0PrismaSynthetic000002',$,'Synthetic',$,$,$,$,(#3),#5);
#10=IFCRECTANGLEPROFILEDEF(.AREA.,$,$,4.,4.);
#11=IFCDIRECTION((0.,0.,1.));
#12=IFCEXTRUDEDAREASOLID(#10,#2,#11,2.);
#13=IFCSHAPEREPRESENTATION(#3,'Body','SweptSolid',(#12));
#14=IFCPRODUCTDEFINITIONSHAPE($,$,(#13));
#15=IFCLOCALPLACEMENT($,#2);
#16=IFCBUILDINGELEMENTPROXY('{GUID}',$,'Inspection block','Synthetic object',$,#15,#14,'DEMO',.NOTDEFINED.);
#17=IFCPROPERTYSINGLEVALUE('Finish',$,IFCLABEL('Matte'),$);
#18=IFCPROPERTYSET('0PrismaSynthetic000003',$,'Sample', $,(#17));
#19=IFCRELDEFINESBYPROPERTIES('0PrismaSynthetic000004',$,$,$,(#16),#18);
ENDSEC;
END-ISO-10303-21;
"""


def positioned_ifc(east, elevation, *, guid=SECOND_GUID, finish="Gloss"):
    placement = f"""#8=IFCCARTESIANPOINT(({float(east)},{0.},{float(elevation)}));
#9=IFCAXIS2PLACEMENT3D(#8,$,$);
#15=IFCLOCALPLACEMENT($,#9);"""
    return IFC.replace("#15=IFCLOCALPLACEMENT($,#2);", placement).replace(GUID, guid).replace("Matte", finish)


@unittest.skipUnless(engine_available(), "The shared IFC wheel is required")
class IfcOpenTest(unittest.TestCase):
    def test_worker_and_source_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            references = []
            for name in ("first.ifc", "second.ifc"):
                path = root / name
                path.write_text(IFC, encoding="ascii")
                with Job(open_model, (str(path),), name="Open IFC") as job:
                    events = iter_job(job)
                    self.assertEqual(events[-1]["kind"], "completed", job.error)
                    model = job.result
                scene = Scene()
                scene.add(model)
                layer, picked = scene.pick([0., 4., 0.], [0., -1., 0.], 0., 10.)
                self.assertIs(layer.model, model)
                ref, obj = model.inspect(picked)
                self.assertEqual(ref["step"], 16)
                self.assertEqual(ref["globalId"], GUID)
                self.assertEqual(obj["name"], "Inspection block")
                self.assertEqual(model.catalogue["file"], name)
                self.assertEqual(model.catalogue["sets"]["18"][1]["Finish"], "Matte")
                self.assertIsNone(scene.pick([10., 4., 0.], [0., -1., 0.], 0., 10.))
                self.assertEqual(path.read_text(encoding="ascii"), IFC)
                references.append(ref)
            self.assertNotEqual(references[0]["source"], references[1]["source"])
            self.assertNotEqual(references[0]["instance"], references[1]["instance"])

    def test_invalid_file_then_valid_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            invalid, valid = root / "invalid.ifc", root / "valid.ifc"
            invalid.write_text("Invalid", encoding="ascii")
            valid.write_text(IFC, encoding="ascii")
            for path, expected in ((invalid, "error"), (valid, "completed")):
                with Job(open_model, (str(path),), name="Open IFC") as job:
                    self.assertEqual(iter_job(job)[-1]["kind"], expected, job.error)

    def test_partial_and_empty_addition_keep_valid_selection(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QGuiApplication, QVector3D

        from prisma.gui.viewer import Viewer

        app = QGuiApplication.instance() or QGuiApplication([])
        viewer = Viewer()
        self.addCleanup(viewer.close)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            header = IFC.split("DATA;", 1)[0] + "DATA;\n"
            partial = positioned_ifc(8., 0.).replace("ENDSEC;\nEND-ISO", MISSING_POLYGON + "ENDSEC;\nEND-ISO")
            empty = header + MISSING_POLYGON + "ENDSEC;\nEND-ISO-10303-21;\n"
            for name, content in (("first.ifc", IFC), ("partial.ifc", partial), ("empty.ifc", empty)):
                path = root / name
                path.write_text(content, encoding="ascii")
                viewer.openFile(QUrl.fromLocalFile(str(path)))
                deadline = time.monotonic() + 15
                while viewer.job and time.monotonic() < deadline:
                    app.processEvents()
                    time.sleep(0.01)
                self.assertFalse(viewer.job)
                if name == "first.ifc":
                    self.assertEqual(viewer.error, "")
                    self.assertEqual(viewer.warning, "")
                elif name == "partial.ifc":
                    self.assertEqual(viewer.error, "")
                    self.assertIn("partial.ifc", viewer.warning)
                    models, pieces = viewer.modelNames, viewer.pieces.rowCount()
                    self.assertIn("first.ifc", models)
                    self.assertEqual(pieces, 2)
                    viewer.inspectRay(QVector3D(8., 4., 0.), QVector3D(0., -1., 0.), 0., 10.)
                    selection = viewer.selection
                    self.assertEqual(selection["reference"]["globalId"], SECOND_GUID)
                    self.assertIn(["Sample · Finish", "Gloss"], selection["rows"])
                else:
                    self.assertIn("geometric references are missing", viewer.error)
                    self.assertIn("partial.ifc", viewer.warning)
                    self.assertEqual(viewer.modelNames, models)
                    self.assertEqual(viewer.pieces.rowCount(), pieces)
                    self.assertEqual(viewer.selection, selection)

    def test_two_objects_in_one_colour_piece(self):
        second = """
#21=IFCCARTESIANPOINT((8.,0.,0.));
#22=IFCAXIS2PLACEMENT3D(#21,$,$);
#23=IFCLOCALPLACEMENT($,#22);
#24=IFCBUILDINGELEMENTPROXY('0PrismaSynthetic000005',$,'Second block',$,$,#23,#14,$,.NOTDEFINED.);
"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "group.ifc"
            path.write_text(IFC.replace("ENDSEC;\nEND-ISO", second + "ENDSEC;\nEND-ISO"), encoding="ascii")
            with Job(open_model, (str(path),), name="Open IFC") as job:
                self.assertEqual(iter_job(job)[-1]["kind"], "completed", job.error)
                model = job.result
            self.assertEqual(len(model.pieces), 1)
            scene = Scene()
            layer = scene.add(model)
            self.assertEqual(scene.pick([-4., 4., 0.], [0., -1., 0.], 0., 10.), (layer, 16))
            self.assertEqual(scene.pick([4., 4., 0.], [0., -1., 0.], 0., 10.), (layer, 24))

    def test_remove_first_layer_keeps_survivor_and_reopening_is_unambiguous(self):
        import zipfile

        from PySide6.QtCore import QPersistentModelIndex, QUrl
        from PySide6.QtGui import QGuiApplication, QVector3D

        from prisma.gui.viewer import Viewer

        app = QGuiApplication.instance() or QGuiApplication([])
        viewer = Viewer()
        self.addCleanup(viewer.close)

        def load(path):
            viewer.openFile(QUrl.fromLocalFile(str(path)))
            deadline = time.monotonic() + 15
            while viewer.job and time.monotonic() < deadline:
                app.processEvents()
                time.sleep(0.01)
            self.assertFalse(viewer.job)

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for i in range(2):
                directory = root / str(i)
                directory.mkdir()
                path = directory / "same.ifczip"
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("nested/model.IFC", positioned_ifc(800000 + 8*i, 90))
                load(path)
                self.assertFalse(viewer.error)
            survivor = QPersistentModelIndex(viewer.pieces.index(1))
            viewer.inspectRay(QVector3D(8., 4., 0.), QVector3D(0., -1., 0.), 0., 10.)
            ref = viewer.selection["reference"]
            viewer.removeModel(0)
            self.assertEqual(survivor.row(), 0)
            self.assertEqual(viewer.selection["reference"], ref)
            self.assertEqual(viewer.focus, [8., 1., 0.])
            bad = root / "bad.ifczip"
            with zipfile.ZipFile(bad, "w") as archive:
                archive.writestr("no.txt", "No model")
            load(bad)
            self.assertTrue(viewer.error)
            self.assertEqual(viewer.selection["reference"], ref)
            load(path)
            self.assertEqual(len(set(viewer.models)), 2)
            viewer.removeModel(0)
            self.assertFalse(viewer.selection)
            self.assertFalse(survivor.isValid())
            viewer.removeModel(0)
            self.assertFalse(viewer.modelNames)
            self.assertEqual(viewer.pieces.rowCount(), 0)
            load(path)
            self.assertEqual(viewer.focus, [0., 1., 0.])

    def test_federated_scene_picks_by_source_and_depth(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            # Use the same basename in separate directories and civil-scale shared coordinates.
            scene = Scene()
            for subfolder, east, elevation, guid, finish in (
                ("first", 800_000, 90, GUID, "Matte"),
                ("second", 800_008, 90.5, SECOND_GUID, "Gloss"),
            ):
                path = root / subfolder / "same.ifc"
                path.parent.mkdir()
                path.write_text(positioned_ifc(east, elevation, guid=guid, finish=finish), encoding="ascii")
                with Job(open_model, (str(path),), name="Open IFC") as job:
                    self.assertEqual(iter_job(job)[-1]["kind"], "completed", job.error)
                    scene.add(job.result)
            first, second = scene.layers
            self.assertNotEqual(first.label, second.label)
            np.testing.assert_allclose(first.position, [0., 0., 0.])
            np.testing.assert_allclose(second.position, [8., .5, 0.])
            np.testing.assert_allclose(scene.focus, [4., .25, 0.])
            self.assertGreater(scene.radius, 6.)
            self.assertEqual(scene.pick([20., 0., 0.], [-1., 0., 0.], 0., 30.), (second, 16))
            face = scene.face([20., 0., 0.], [-1., 0., 0.], 0., 30.)
            np.testing.assert_allclose(face["point"], [10., 0., 0.])
            np.testing.assert_allclose(face["normal"], [1., 0., 0.])
            # This interval excludes the second layer and the first layer's near face.
            self.assertEqual(scene.pick([20., 0., 0.], [-1., 0., 0.], 19., 25.), (first, 16))
            self.assertIsNone(scene.pick([20., 0., 0.], [-1., 0., 0.], 15., 17.))
            for east, expected, guid, finish in ((0., first, GUID, "Matte"), (8., second, SECOND_GUID, "Gloss")):
                layer, step = scene.pick([east, 4., 0.], [0., -1., 0.], 0., 10.)
                self.assertIs(layer, expected)
                self.assertEqual(step, 16)
                ref, obj = layer.model.inspect(step)
                self.assertEqual(ref["globalId"], guid)
                self.assertEqual(layer.model.catalogue["sets"][obj["sets"][0]][1]["Finish"], finish)
            self.assertNotEqual(first.model.catalogue["source"], second.model.catalogue["source"])


def iter_job(job):
    deadline = time.monotonic() + 15
    events = []
    while job.busy and time.monotonic() < deadline:
        events.extend(job.poll())
        time.sleep(0.01)
    if job.busy:
        raise TimeoutError("The IFC worker did not return")
    return events
