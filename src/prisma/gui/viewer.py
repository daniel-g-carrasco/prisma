# SPDX-License-Identifier: GPL-3.0-or-later
"""Bridge the shared IFC session to the Casa window and Quick 3D."""

import json
import logging
from pathlib import Path

from PySide6.QtCore import (
    Property,
    QBuffer,
    QIODevice,
    QObject,
    QTimer,
    QUrl,
    Signal,
    Slot,
)
from PySide6.QtGui import QVector3D

from prisma.app.ifc import engine_available, job_limits, open_model
from prisma.app.ifc_browser import Browser, Visibility, products, source
from prisma.app.work import Center
from prisma.data.exports import write_export
from prisma.gui.casa.properties import PropertyModule
from prisma.i18n import N_, _

from .attributes import Attributes
from .comparison import Comparison
from .issues import Issues
from .updates import Updates

# Gettext markers for the labels supplied by the separately installed inspection engine.
_IDENTITY_MESSAGES = (N_("Model"), N_("Class"), N_("Building"), N_("Storey"), N_("Type"), N_("Description"))


class Viewer(QObject):
    sceneChanged = Signal()
    treeChanged = Signal()
    selectionChanged = Signal()
    selectionBoundsChanged = Signal()
    visibilityChanged = Signal()
    workChanged = Signal()
    ended = Signal(str, str)
    errorChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.properties = PropertyModule(translate=_, empty={"title": _("Select an object to inspect it.")}, parent=self)
        self.attributes = Attributes(self)
        self._browsers = {}
        self._chosen = []
        self._selected = {}
        self.history = Visibility()
        self.comparison = Comparison(self)
        self.issues = Issues(self)
        self.updates = Updates(self)
        self._grab = self.printouts = None
        self.comparison.message.connect(self._set_error)
        self._center = Center()
        self._center.subscribe_ends(self._process_ended)
        self._scene = self._layers = None
        self._outline = None
        self._pieces = None
        if engine_available():
            from meridiana_ifc_qt.layers import Federation
            from meridiana_ifc_qt.pieces import ContextSlots

            self._pieces = ContextSlots(self)
            self._layers = Federation(self._pieces)
            self._scene = self._layers.scene
        self.assistant = None
        self.viewport = None
        self._pending_view = None
        self._selection = {}
        self.identity_rows = ()
        self._error = ""
        self._timer = QTimer(self, interval=20)
        self._timer.timeout.connect(self._center.pump)

    @Property(QObject, constant=True)
    def pieces(self):
        return self._pieces

    @Property(QObject, constant=True)
    def ruler(self):
        return self._layers.ruler if self._layers else None

    @Property("QStringList", notify=sceneChanged)
    def models(self):
        return [layer.label for layer in self._scene.layers] if self._scene else []

    @Slot(int)
    def removeModel(self, index):
        if self.job or not 0 <= index < len(self.models):
            return
        removed = self._layers.remove(index)
        self.history = Visibility()
        remaining = [key for key in self._chosen if source(key) != removed]
        if remaining != self._chosen:
            self.chooseNodes(remaining)
        self._sync()
        self.treeChanged.emit()
        self.visibilityChanged.emit()

    @property
    def object_count(self):
        return sum(len(layer.model.catalogue["objects"]) for layer in self._scene.layers) if self._scene else 0

    @Property(str, notify=sceneChanged)
    def modelNames(self):
        return " · ".join(self.models) or (self._layers.file if self._layers and self._layers.preview else "")

    @Property(str, notify=sceneChanged)
    def warning(self):
        if not self._scene:
            return ""
        models = ", ".join(layer.label for layer in self._scene.layers
                           if layer.model.catalogue.get("missing_geometry_references"))
        if models:
            return _("Some IFC geometry was omitted because references are missing ({models}).").format(models=models)
        return ""

    @Property("QVariantList", notify=sceneChanged)
    def focus(self):
        return self._scene.focus.tolist() if self._scene else [0., 0., 0.]

    @Property(float, notify=sceneChanged)
    def radius(self):
        return self._scene.radius if self._scene else 1.

    @Property("QVariantList", notify=sceneChanged)
    def sectionBounds(self):
        return self._scene.bounds if self._scene else []

    @Property("QVariantMap", notify=selectionChanged)
    def selection(self):
        return self._selection

    @Property("QVariantMap", notify=selectionBoundsChanged)
    def selectionBounds(self):
        return self._scene.navigation_bounds(selected=self._selected) if self._selected else {}

    @Property("QVariantMap", notify=visibilityChanged)
    def visibleBounds(self):
        return self._scene.navigation_bounds() if self.filtered else {}

    @Property("QVariantMap", notify=workChanged)
    def job(self):
        rows = self._center.rows()
        if not rows:
            return {}
        row = rows[0]
        fraction = row["fraction"]
        if row["left"] is not None:
            minutes, seconds = divmod(round(row["left"]), 60)
            row["left"] = f"{minutes}:{seconds:02d}"
        row.update(determinate=fraction is not None, percent=f"{fraction:.0%}" if fraction is not None else "")
        return row

    @Property("QVariantList", notify=workChanged)
    def rows(self):
        row = self.job
        return [row] if row else []

    @Property(str, notify=errorChanged)
    def error(self):
        return self._error

    @Property("QVariantMap", constant=True)
    def texts(self):
        return {"others": _("Other jobs"), "leftWidest": ""}

    def _set_error(self, message):
        self._error = message
        self.errorChanged.emit()

    @Slot(QObject)
    def attach(self, viewport):
        self.viewport = viewport

    def navigate(self, command, options):
        if self.job or not self.models or not self.viewport or self.ruler.points or self.ruler.editing >= 0:
            return False
        if command == "select_object":
            self._select(self._scene.layers[options["model"]], options["step"])
            return True
        return self.viewport.navigateView(command, json.dumps(options))

    @Slot()
    def clearMessage(self):
        self._set_error("")

    @property
    def grabbing(self):
        return self._grab is not None

    def capture_png(self, receive):
        """One asynchronous viewport readback for BCF and the print phase."""
        self._grab = self.viewport.grabToImage()
        if not self._grab:
            receive(b"")
            return

        def ready():
            grab, self._grab = self._grab, None
            buffer = QBuffer()
            buffer.open(QIODevice.WriteOnly)
            receive(bytes(buffer.data()) if grab.image().save(buffer, "PNG") else b"")

        self._grab.ready.connect(ready)

    def saved_view(self):
        from meridiana_ifc import views

        state = json.loads(self.viewport.captureView())
        return views.encode(self._scene, state, self._selection.get("reference"), self.ruler)

    def apply_view(self, restored):
        self.viewport.restoreView(json.dumps(restored.viewport))
        for layer, hidden in restored.visibility:
            layer.hidden = hidden
        self.ruler.restore(restored.measurements)
        self.history = Visibility()
        self._selection = {}
        self._select(*restored.selection)
        self.visibilityChanged.emit()

    def request_view(self, url):
        # A view may identify revisions but cannot grant access to any file.
        self._pending_view = url
        self._set_error(_("Open the matching IFC models to restore this view."))

    def _restore_pending(self):
        if self._pending_view and self.viewport and not self.job:
            self.viewFile(self._pending_view, False)

    @Slot(QUrl, bool)
    def viewFile(self, url, save):
        if self.job or not self.models or not self.viewport or not url.isLocalFile():
            return
        from meridiana_ifc import views

        path = Path(url.toLocalFile())
        pending = url == self._pending_view
        self._pending_view = None
        self._set_error("")
        try:
            if path.suffix.lower() != ".ifcview":
                raise ValueError("Unexpected suffix")
            if save:
                write_export(path, self.saved_view())
            else:
                with path.open("rb") as stream:
                    restored = views.decode(stream.read(views.MAX_BYTES + 1), self._scene)
                self.apply_view(restored)
        except views.Mismatch:
            if pending:
                self._pending_view = url
            self._set_error(_("Missing, changed or unmatched IFC models"))
        except FileExistsError:
            self._set_error(_("View already exists"))
        except (ValueError, OSError):
            self._set_error(_("View not saved") if save else _("Invalid or unreadable view"))

    @Slot(QUrl)
    def openFile(self, url):
        path = url.toLocalFile()
        if not path or self._center.rows():
            return
        if not engine_available():
            self._set_error(_("Install the current shared IFC wheel to open models. See Contributing."))
            return
        self._set_error("")
        if self.assistant and self.assistant.link.linked:
            self.assistant.link.stop()
        self._submit(open_model, self._layers.start(path), _("Opening IFC"), self._on_work)

    @Slot()
    def compareFiles(self):
        if self.job or not all(self.comparison.paths):
            return
        if not engine_available():
            self._set_error(_("Install the current shared IFC wheel to open models. See Contributing."))
            return
        from meridiana_ifc.revisions import compare

        self._set_error("")
        self.comparison.present(None)
        self._submit(compare, self.comparison.paths, _("Comparing revisions"), self._on_comparison)

    def _process_ended(self, handle):
        # A completed calculation is only a candidate until its owner accepts it.
        if handle.state != "done":
            self.ended.emit(str(handle.id), handle.state)

    def _submit(self, function, args, title, callback):
        def dispatch(event):
            accepted = False
            try:
                accepted = callback(event) is not False
            finally:
                if event["kind"] == "completed":
                    self.ended.emit(str(handle.id), "done" if accepted else "failed")
                self._refresh_work()

        handle = self._center.submit(function, args, name=title, on_event=dispatch, **job_limits())
        self._timer.start()
        self.workChanged.emit()

    def _on_comparison(self, event):
        if event["kind"] == "completed":
            self.comparison.present(event["result"])
        elif event["kind"] == "error":
            self._set_error(_("Could not compare IFC revisions"))

    def _refresh_work(self):
        if not self._center.rows():
            self._timer.stop()
        self.workChanged.emit()

    @Slot(int)
    def cancel(self, job_id):
        handle = self._center.find(int(job_id))
        if handle:
            handle.cancel()
            self._rollback()
            self._timer.stop()
            self.workChanged.emit()

    def _on_work(self, event):
        try:
            if event["kind"] == "partial":
                if event["key"] == "structure":
                    instance, file, directory = event["data"]
                    self._outline = instance, self._scene.label_for(file), directory
                    self.treeChanged.emit()
                elif self._layers.take(event["key"], event["data"]):
                    self._sync()
                else:
                    self._layers.stage(self._pieces)
            elif event["kind"] == "completed":
                result = event["result"]
                accepted = self._layers.finish(result)
                if not accepted:
                    self._set_error(
                        _("No IFC geometry can be displayed because geometric references are missing.")
                        if result.missing_references else _("No supported IFC geometry to display.")
                    )
                else:
                    self._sync()
                    if self._pending_view:
                        QTimer.singleShot(0, self._restore_pending)
                self._outline = None
                self.treeChanged.emit()
                return accepted
            elif event["kind"] == "error":
                self._rollback()
                logging.getLogger(__name__).error("Could not open IFC")
                self._set_error(_("Could not open the IFC model."))
        except (TypeError, ValueError, RuntimeError, OSError, OverflowError, MemoryError):
            if self.job:
                self.cancel(self.job["id"])
            else:
                self._rollback()
            logging.getLogger(__name__).error("Could not display IFC")
            self._set_error(_("Could not open the IFC model."))
            return False

    def _rollback(self):
        if self._outline:
            self._outline = None
            self.treeChanged.emit()
        if self._layers.discard():
            self._sync()

    def _sync(self):
        self._index_models()
        self._render(appearance_only=False)
        self.visibilityChanged.emit()
        self.sceneChanged.emit()

    def _render(self, *, appearance_only=True):
        entries = self._layers.render(selected=self._selected)
        if not entries:
            self._pieces.retain([])
        self._pieces.show(entries, appearance_only=appearance_only)

    def _index_models(self):
        layers = self._scene.layers if self._scene else []
        self._browsers = {layer.model.instance: self._browsers.get(layer.model.instance) or Browser(layer)
                          for layer in layers}

    @Property("QStringList", notify=treeChanged)
    def treeRoots(self):
        roots = list(self._browsers)
        if self._outline:
            roots.append(self._outline[0])
        return roots

    @Slot(str, result="QStringList")
    def firstLevel(self, root):
        browser = self._browsers.get(root)
        return browser.initial() if browser else [root]

    @Slot("QStringList", str, result=str)
    @Slot("QStringList", str, str, result=str)
    @Slot("QStringList", str, str, bool, int, result=str)
    def tree(self, expanded, query, root="", by_class=False, scope=0):
        opened = set(expanded)
        missing = (_("No building"), _("No storey"), "", _("No type"))
        nodes = []
        if self._scene:
            for layer in self._scene.layers:
                instance = layer.model.instance
                if root and instance != root:
                    continue
                browser = self._browsers[instance]
                if query.strip() or scope:
                    nodes.extend(browser.search(query, layer.hidden, scope))
                else:
                    nodes.extend(browser.nodes(opened, missing, by_class))
        if self._outline and not query.strip() and not scope and (not root or self._outline[0] == root):
            instance, label, directory = self._outline
            nodes.extend(directory.nodes(instance, label, {}, opened, "", missing))
        return json.dumps(nodes, ensure_ascii=False, separators=(",", ":"))

    @Property("QStringList", notify=selectionChanged)
    def chosen(self):
        return self._chosen

    @Slot(str)
    def selectNode(self, key):
        self.chooseNodes([key])

    @Slot("QStringList")
    def chooseNodes(self, keys):
        keys = [key for key in keys if (b := self._browsers.get(source(key))) and b.targets(key)]
        if not keys:
            self._select(None)
            return
        key = keys[-1]
        instance, _, step = key.partition(":")
        if not step:
            self._select(None, keys=keys)
            return
        layer = next(x for x in self._scene.layers if x.model.instance == instance)
        self._select(layer, int(step), keys=keys)

    @Slot("QVariantMap", bool, bool, result=bool)
    def pickObject(self, hit, extend, menu):
        layer = self._scene.resolve(hit)
        step = hit.get("index")
        if layer is None or step in layer.hidden or str(step) not in layer.model.catalogue["objects"]:
            if not extend and not menu:
                self._select(None)
            return False
        key = f"{layer.model.instance}:{step}"
        keys = self._chosen.copy() if extend or (menu and key in self._chosen) else []
        if key in keys:
            keys.remove(key)
            if not menu:
                self.chooseNodes(keys)
                return True
        self._select(layer, step, hit, keys=[*keys, key])
        return True

    @Property(int, notify=visibilityChanged)
    def hiddenCount(self):
        return sum(len(layer.hidden) for layer in self._scene.layers) if self._scene else 0

    @Property(bool, notify=visibilityChanged)
    def filtered(self):
        return bool(self.hiddenCount)

    @Slot(str, result=int)
    def visibilityState(self, key):
        root = source(key)
        browser = self._browsers.get(root)
        if browser is None:
            return -1
        members = browser.targets(key)
        hidden = next(x.hidden for x in self._scene.layers if x.model.instance == root)
        if members.isdisjoint(hidden):
            return 2
        return 0 if members <= hidden else 1

    @Slot(str, bool)
    def toggleNode(self, key, exclusive):
        state = self.visibilityState(key)
        if state >= 0:
            self._change_visibility([key], "isolate" if exclusive else "hide" if state == 2 else "show")

    @Slot(str)
    def visibility(self, command):
        keys = self._chosen
        if command in ("hideClass", "hideType", "isolateClass", "isolateType"):
            path = self._selection.get("classPath")
            if not path:
                return
            group = path[1].split("/", 2)[-1]
            if command.endswith("Class"):
                keys = [root + "/c/" + group for root in self._browsers]
            else:
                # A type is a definition in one IFC file, even when two names coincide.
                keys = [path[2]]
            command = "hide" if command.startswith("hide") else "isolate"
        self._change_visibility(keys, command)

    def _change_visibility(self, keys, command):
        if not self._scene or not self.history.change(self._scene.layers, self._browsers, keys, command):
            return
        key = self._selection.get("key")
        was_hidden = self._selection.get("hidden")
        if key:
            self._selection["hidden"] = self.visibilityState(key) == 0
            if self._selection["hidden"]:
                self._selection.pop("scenePoint", None)
        self._render()
        self._layers.ruler.reset()
        self.visibilityChanged.emit()
        if self._selected:
            self.selectionBoundsChanged.emit()
        if self._selection.get("hidden") != was_hidden:
            self.selectionChanged.emit()

    @Slot("QVariantList", "QVariantList", float, float, result="QVariantMap")
    def cast(self, origin, direction, near, far):
        return self._scene.cast(origin, direction, near, far)

    @Slot("QVariantList", "QVariantList", float, float, result="QVariantMap")
    def castFace(self, origin, direction, near, far):
        return self._scene.face(origin, direction, near, far)

    @Slot(QVector3D, QVector3D, float, float)
    def inspectRay(self, origin, direction, near, far):
        self.selectHit(self.cast(origin.toTuple(), direction.toTuple(), near, far))

    @Slot("QVariantMap")
    def selectHit(self, hit):
        self.pickObject(hit, False, False)

    def _select(self, layer, step=None, hit=None, *, render=True, keys=None):
        keys = keys or ([f"{layer.model.instance}:{step}"] if layer is not None else [])
        if layer is not None and keys == self._chosen:
            current = self._selection
            ref = current.get("reference", {})
            if (ref.get("instance") == layer.model.instance and ref.get("step") == step
                    and ref.get("revision") == layer.model.catalogue["revision"]
                    and current.get("hidden") == (step in layer.hidden)
                    and current.get("scenePoint") == (hit or {}).get("point")
                    and current.get("sourcePoint") == (hit or {}).get("sourcePoint")):
                return
        self._selection = {}
        self._chosen = keys
        self._selected = products(self._browsers, keys)
        sections = []
        if layer is None:
            self.attributes.inspect()
        self.identity_rows = ()
        if layer is not None:
            from meridiana_ifc import inspection

            model = layer.model
            ref, obj = model.inspect(step)
            title = obj["name"] or obj["cls"]
            rows = inspection.identity(model.catalogue, obj, layer.label, step, _)
            fields = [{"id": "name", "kind": "heading", "value": title}]
            fields.extend({"id": f"identity{i}", "kind": "readonly", "label": label, "value": value}
                          for i, (label, value) in enumerate(rows))
            sections.append({"key": "ifc", "title": _("Object"), "fields": fields})
            attributes = self.attributes.inspect(model.catalogue, obj)
            self.identity_rows = tuple(rows)
            rows.extend([name, value] for name, value, source in attributes)
            self._selection = {"title": title, "rows": rows, "reference": ref, "hidden": step in layer.hidden,
                               "key": f"{model.instance}:{step}", "path": model.directory.ancestors(model.instance, step),
                               "classPath": self._browsers[model.instance].class_path(step),
                               "identity": [{"label": k, "value": v} for k, v in self.identity_rows],
                               "hasValues": bool(attributes)}
            if hit:
                self._selection.update(sourcePoint=hit["sourcePoint"], scenePoint=hit["point"])
        self.properties.select(sections)
        if render:
            self._render()
        self.selectionBoundsChanged.emit()
        self.selectionChanged.emit()

    def close(self):
        self.updates.close()
        if self.printouts:
            self.printouts.close()
        if self.assistant:
            self.assistant.link.stop()
        self._timer.stop()
        self._center.close()
        if self._layers:
            self._layers.discard()
