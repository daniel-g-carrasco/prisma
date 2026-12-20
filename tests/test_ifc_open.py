# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the IFC worker and source-scoped picking with synthetic models."""

import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import _setup  # noqa: F401
import numpy as np
from ifc_sample import GUID, IFC, MISSING_POLYGON, SECOND_GUID

from prisma.app.ifc import Scene, engine_available, open_model
from prisma.app.work import Job


class ViewerDependency(unittest.TestCase):
    def test_require_the_exact_distribution_and_scene_module(self):
        from prisma.app.ifc import ENGINE_VERSION

        with tempfile.TemporaryDirectory() as folder, patch("prisma.app.ifc.distribution") as find:
            engine = find.return_value
            qml = Path(folder) / "qml"
            engine.locate_file.return_value = qml
            engine.version = ENGINE_VERSION
            self.assertFalse(engine_available())
            scene = qml / "Scene3D"
            scene.mkdir(parents=True)
            (scene / "qmldir").write_text("module Scene3D", encoding="utf-8")
            self.assertTrue(engine_available())
            engine.version = "0.0.0"
            self.assertFalse(engine_available())


def positioned_ifc(east, elevation, *, guid=SECOND_GUID, finish="Gloss"):
    placement = f"""#8=IFCCARTESIANPOINT(({float(east)},{0.},{float(elevation)}));
#9=IFCAXIS2PLACEMENT3D(#8,$,$);
#15=IFCLOCALPLACEMENT($,#9);"""
    return IFC.replace("#15=IFCLOCALPLACEMENT($,#2);", placement).replace(GUID, guid).replace("Matte", finish)


def viewer_window(case):
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine

    from prisma.gui.application import close_window, load_window

    app = QGuiApplication.instance() or QGuiApplication([])
    engine = QQmlApplicationEngine()
    viewer = load_window(engine, "en")

    case.addCleanup(close_window, engine, viewer)
    return app, engine, viewer


@unittest.skipUnless(engine_available(), "The shared IFC wheel is required")
class IfcOpenTest(unittest.TestCase):
    def test_zoom_preserves_ifc_geometry_and_colour(self):
        from meridiana_ifc import stream
        from PySide6.QtCore import QObject
        from PySide6.QtTest import QTest

        app, engine, viewer = viewer_window(self)
        window = engine.rootObjects()[0]
        window.show()
        context = Mock()
        context.partial.side_effect = lambda key, data: viewer._on_work(
            {"kind": "partial", "key": key, "data": data})
        with tempfile.TemporaryDirectory() as folder, patch.object(stream, "MOTION_THRESHOLD", 1):
            path = Path(folder) / "sample.ifc"
            path.write_text(IFC, encoding="ascii")
            model = open_model(*viewer._layers.start(path), context=context)
            self.assertTrue(viewer._on_work({"kind": "completed", "result": model}))
        app.processEvents()
        view = viewer.viewport
        view.fit()
        piece = window.findChild(QObject, viewer.pieces.names()[0])
        self.assertIsNotNone(piece)
        self.assertTrue(piece.property("visible"))
        colour = piece.property("pieceColour")
        view.zoomBy(1)
        view.zoomBy(-1)
        during = piece.property("visible")
        QTest.qWait(16)
        self.assertTrue(piece.property("visible"), "IFC mesh still hidden 16 ms after zoom")
        self.assertTrue(during, "IFC mesh replaced while zooming")
        self.assertEqual(piece.property("pieceColour"), colour)
        view.fit()
        self.assertTrue(piece.property("visible"))

    def test_duplicate_identity_type_groups_and_visibility(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QGuiApplication

        from prisma.gui.viewer import Viewer

        app = QGuiApplication.instance() or QGuiApplication([])
        viewer = Viewer()
        self.addCleanup(viewer.close)
        extra = f"""
#20=IFCBUILDING('a',$,'Hall',$,$,$,$,$,.ELEMENT.,$,$,$);
#21=IFCBUILDINGSTOREY('b',$,'Ground',$,$,$,$,$,.ELEMENT.,0.);
#22=IFCRELAGGREGATES('c',$,$,$,#20,(#21));
#23=IFCRELCONTAINEDINSPATIALSTRUCTURE('d',$,$,$,(#16,#26,#27),#21);
#24=IFCCARTESIANPOINT((8.,0.,0.));
#25=IFCAXIS2PLACEMENT3D(#24,$,$);
#26=IFCBUILDINGELEMENTPROXY('{GUID}',$,'Repeated',$,$,#28,#14,$,.NOTDEFINED.);
#27=IFCBUILDINGELEMENTPROXY('0PrismaSynthetic000027',$,'Repeated',$,$,#29,#14,$,.NOTDEFINED.);
#28=IFCLOCALPLACEMENT($,#25);
#29=IFCLOCALPLACEMENT(#28,#25);
#30=IFCLOCALPLACEMENT(#29,#25);
#31=IFCBUILDINGELEMENTPROXY('0PrismaSynthetic000031',$,'Loose',$,$,#30,#14,$,.NOTDEFINED.);
#32=IFCBUILDINGELEMENTPROXYTYPE('k',$,'Shared',$,$,(#18),$,$,$,.NOTDEFINED.);
#33=IFCBUILDINGELEMENTPROXYTYPE('l',$,'Shared',$,$,$,$,$,$,.NOTDEFINED.);
#34=IFCRELDEFINESBYTYPE('m',$,$,$,(#16,#26),#32);
#35=IFCRELDEFINESBYTYPE('n',$,$,$,(#27),#33);
#36=IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.);
#37=IFCQUANTITYLENGTH('Height',$,$,2.,$);
#38=IFCQUANTITYLENGTH('Width',$,#36,4000.,$);
#39=IFCELEMENTQUANTITY('q',$,'Base',$,$,(#37,#38));
#40=IFCRELDEFINESBYPROPERTIES('r',$,$,$,(#26),#39);
"""
        source = IFC.replace("ENDSEC;\nEND-ISO", extra + "ENDSEC;\nEND-ISO")
        with tempfile.TemporaryDirectory() as root:
            for i in range(2):
                path = Path(root) / str(i) / "same.ifc"
                path.parent.mkdir()
                path.write_text(source, encoding="ascii")
                viewer.openFile(QUrl.fromLocalFile(str(path)))
                deadline = time.monotonic() + 15
                while viewer.job and time.monotonic() < deadline:
                    app.processEvents()
                    time.sleep(.01)
                self.assertFalse(viewer.job or viewer.error)
            self.assertEqual(viewer.models, ["same.ifc", "same.ifc (2)"])
            matches = json.loads(viewer.tree([], GUID))
            self.assertEqual(len(matches), 4)
            self.assertEqual(len({n["id"] for n in matches}), 4)
            self.assertEqual(len(json.loads(viewer.tree([], "rEPEated"))), 4)
            second = matches[-1]["id"].split(":")[0]
            key = second + ":26"
            viewer.selectNode(key)
            chosen = viewer.selection
            self.assertEqual(chosen["reference"]["globalId"], "")
            self.assertIn(["GlobalId", GUID], chosen["rows"])
            self.assertIn(["Base · Height", "2.0 m"], chosen["rows"])
            self.assertIn(["Base · Width", "4000.0 mm"], chosen["rows"])
            self.assertIn(("Sample · Finish", "Matte", "Shared #32 · #18 · #17"), viewer.attributes.rows)
            self.assertIn(("Base · Width", "4000.0 mm", "#39 · #38 · mm #36"), viewer.attributes.rows)
            root_node = json.loads(viewer.tree(chosen["path"], ""))[1]
            hall = next(n for n in root_node["children"] if n["text"] == "Hall")
            floor = hall["children"][0]
            self.assertEqual(floor["text"], "Ground")
            types = floor["children"][0]["children"]
            self.assertEqual({n["text"] for n in types}, {"Shared #32", "Shared #33"})
            self.assertEqual(len(next(n for n in types if n["text"] == "Shared #32")["children"]), 2)
            viewer.selectNode(second + ":31")
            loose = json.loads(viewer.tree(viewer.selection["path"], ""))[1]
            missing = next(n for n in loose["children"] if n["text"] != "Hall")
            self.assertTrue(missing["children"][0]["text"])
            viewer.selectNode(key)
            viewer.visibility("isolate")
            ray = [-4., 4., 0.], [0., -1., 0.], 0., 10.
            hit = viewer.castFace(*ray)
            self.assertEqual((hit["name"], hit["index"]), (second, 26))
            self.assertFalse(viewer.cast([4., 4., 0.], *ray[1:]))
            shown = [r for r in viewer.pieces._rows if r["shown"]]
            self.assertEqual(len(shown), 1)
            self.assertEqual(shown[0]["copies"].count, 1)
            viewer.visibility("hide")
            self.assertFalse(viewer.cast(*ray))
            self.assertFalse(viewer.pieces.shown())
            viewer.visibility("show")
            viewer.selectHit(viewer.cast(*ray))
            self.assertEqual(viewer.selection["key"], key)
            viewer.visibility("all")
            self.assertFalse(viewer.filtered)
            viewer.removeModel(1)
            viewer.selectHit(hit)
            viewer.selectNode(key)
            self.assertFalse(viewer.selection)
            self.assertNotEqual(viewer.cast(*ray)["name"], second)

    def test_spatial_classes_precede_solids_and_resolve_to_the_same_branches(self):
        from meridiana_ifc import ifc_scan
        from PySide6.QtGui import QGuiApplication

        from prisma.gui.viewer import Viewer

        app = QGuiApplication.instance() or QGuiApplication([])
        viewer = Viewer()
        self.addCleanup(viewer.close)
        spatial = """
#20=IFCSITE('a',$,'Site',$,$,$,$,$,.ELEMENT.,$,$,$,$,$);
#21=IFCBUILDING('b',$,'Hall',$,$,$,$,$,.ELEMENT.,$,$,$);
#22=IFCBUILDINGSTOREY('c',$,'Floor',$,$,$,$,$,.ELEMENT.,0.);
#23=IFCRELAGGREGATES('d',$,$,$,#6,(#20));
#24=IFCRELAGGREGATES('e',$,$,$,#20,(#21));
#25=IFCRELAGGREGATES('f',$,$,$,#21,(#22));
#26=IFCRELCONTAINEDINSPATIALSTRUCTURE('g',$,$,$,(#16),#22);
"""
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "sample.ifc"
        path.write_text(IFC.replace("ENDSEC;\nEND-ISO", spatial + "ENDSEC;\nEND-ISO"), encoding="ascii")
        opened = []

        def partial(key, data):
            viewer._on_work({"kind": "partial", "key": key, "data": data})
            if key != "structure":
                return
            self.assertFalse(viewer.models)
            self.assertFalse(viewer.pieces.rowCount())
            for expected in [path.name, "Synthetic", "Site", "Hall", "Floor", "IFCBUILDINGELEMENTPROXY"]:
                node, = json.loads(viewer.tree(opened, ""))
                for _ in opened:
                    node, = node["children"]
                self.assertEqual(node["text"].upper(), expected.upper())
                opened.append(node["id"])
            self.assertEqual(node["children"], [])
            self.assertFalse(json.loads(viewer.tree([], GUID)))

        context = Mock(partial=partial)
        original = ifc_scan.Model.element_points

        def points(*args):
            self.assertEqual(len(opened), 6)
            return original(*args)

        with patch.object(ifc_scan.Model, "element_points", points):
            result = open_model(*viewer._layers.start(str(path)), context=context)
        viewer._on_work({"kind": "completed", "result": result})
        self.assertEqual(viewer.treeRoots, opened[:1])
        self.assertIsNone(result.catalogue["sets"]["18"])
        viewer.selectNode(opened[0] + ":16")
        self.assertEqual(viewer.selection["path"][:-1], opened)
        self.assertIn(["Sample · Finish", "Matte"], viewer.selection["rows"])
        app.processEvents()

    def test_large_tree_only_creates_delegates_in_view(self):
        from meridiana_ifc.directory import Directory
        from meridiana_ifc.viewer_mesh import Model
        from PySide6.QtCore import QObject
        from PySide6.QtQml import QQmlExpression
        from PySide6.QtTest import QTest

        app, engine, viewer = viewer_window(self)
        window = engine.rootObjects()[0]
        product = {"name": "Panel", "guid": "", "building": "A", "storey": "B", "cls": "IfcPlate", "type": "C"}
        objects = dict.fromkeys(map(str, range(1, 100001)), product)
        # Check the full spatial projection, including all ancestors.
        # Tiled panels show the active group directly below the file.
        window.resize(1420, 840)
        model = Model("source", {"file": "large.ifc", "objects": objects}, [],
                      np.zeros(3), np.zeros(3), np.ones(3), directory=Directory(objects))
        window.show()
        app.processEvents()
        tree = window.findChild(QObject, "ifcTree")
        routes = dict.fromkeys(objects, (("A", 1), ("B", 2), ("IfcPlate", None)))
        outline = Directory({}, routes)
        self.assertFalse(outline.paths or outline.search or outline.leaves)
        created = []
        original = Directory.nodes

        def counted(*args):
            rows = original(*args)
            def count(nodes):
                for node in nodes:
                    if node is not None:
                        created.append(node["id"])
                        count(node.get("children", []))
            count(rows)
            return rows

        with patch.object(Directory, "nodes", counted):
            viewer._on_work({"kind": "partial", "key": "structure", "data": ("source", "large.ifc", outline)})
            app.processEvents()
            self.assertTrue(tree.isVisible())
            self.assertEqual(created, ["source", "source/1"])
            self.assertEqual(tree.property("count"), 2)
        viewer._rollback()
        self.assertFalse(tree.isVisible())
        self.assertEqual(tree.property("count"), 0)
        viewer._scene.add(model)
        viewer._sync()
        viewer.treeChanged.emit()
        self.assertEqual(tree.property("count"), 2)
        tree.setProperty("expandedIds", model.directory.ancestors("source", 100000))
        QTest.qWait(120)
        self.assertEqual(tree.property("count"), 100005)
        view = tree.findChild(QObject, "surfaceScroll")

        def evaluate(expression):
            expr = QQmlExpression(engine.contextForObject(view), view, expression)
            result = expr.evaluate()[0]
            self.assertFalse(expr.hasError(), expr.error().toString())
            return result

        self.assertTrue(evaluate("!!itemAtIndex(0) && !itemAtIndex(count-1)"))
        evaluate("positionViewAtEnd()")
        QTest.qWait(120)
        self.assertEqual(evaluate("itemAtIndex(count-1).text"), "Panel · #100000")
        self.assertLess(evaluate("contentItem.children.length"), 250)
        self.assertFalse(evaluate("!!itemAtIndex(0)"))

        # A streamed sibling and its rollback must not reconstruct the 100,000 leaves.
        created.clear()
        with patch.object(Directory, "nodes", counted):
            viewer._on_work({"kind": "partial", "key": "structure", "data": ("next", "other.ifc", outline)})
            self.assertEqual(tree.property("count"), 100007)
            viewer._rollback()
            self.assertEqual(tree.property("count"), 100005)
        self.assertEqual(created, ["next", "next/1"])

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
            outcomes = []
            viewer.ended.connect(lambda _job, state: outcomes.append(state))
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

            self.assertEqual(outcomes, ["done", "done", "failed"])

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

            # Reuse the same piece through the Qt path. Both products share an index buffer.
            from meridiana_ifc.directory import Directory
            from PySide6.QtGui import QGuiApplication

            from prisma.gui.viewer import Viewer

            app = QGuiApplication.instance() or QGuiApplication([])
            viewer = Viewer()
            self.addCleanup(viewer.close)
            model.directory = Directory(model.catalogue["objects"])
            viewer._layers.take("start", (model.instance, model.centre, path.name))
            viewer._layers.take("piece0", model.pieces[0])
            viewer._layers.finish(model)
            viewer._sync()
            changes = []
            viewer.selectionChanged.connect(lambda: changes.append(viewer.selection))
            viewer.selectNode(model.instance + ":24")
            viewer.selectNode(model.instance + ":24")
            self.assertEqual(len(changes), 1)
            for x in (4., 4.5):
                viewer.selectHit(viewer.cast([x, 4., 0.], [0., -1., 0.], 0., 10.))
            self.assertEqual(len(changes), 3)
            viewer.visibility("hide")
            app.processEvents()
            visible = [r for r in viewer.pieces._rows if r["shown"]]
            self.assertEqual(len(visible), 1)
            index = model.pieces[0][0]
            self.assertEqual(bytes(visible[0]["geometry"].indexData()), index.faces[:index.ends[0]].tobytes())
            self.assertFalse(viewer.cast([4., 4., 0.], [0., -1., 0.], 0., 10.))
            viewer.visibility("all")
            viewer.selectHit({})
            self.assertEqual(viewer.pieces.rowCount(), 1)
            self.assertEqual(bytes(viewer.pieces._rows[0]["geometry"].indexData()), index.faces.tobytes())
            viewer.chooseNodes([model.instance + ":16", model.instance + ":24"])
            self.assertTrue(viewer.pieces._rows[0]["selected"])
            self.assertEqual(viewer.pieces.rowCount(), 1)
            viewer.toggleNode(model.instance + ":24", False)
            visible, = [r for r in viewer.pieces._rows if r["shown"]]
            self.assertTrue(visible["selected"])
            self.assertEqual(bytes(visible["geometry"].indexData()), index.faces[:index.ends[0]].tobytes())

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
