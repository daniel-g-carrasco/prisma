# SPDX-License-Identifier: GPL-3.0-or-later
"""Bridge the shared IFC session to the Casa window and Quick 3D."""

import logging

from PySide6.QtCore import (
    Property,
    QObject,
    QTimer,
    QUrl,
    Signal,
    Slot,
)
from PySide6.QtGui import QVector3D

from prisma.app.ifc import engine_available, open_model
from prisma.app.work import Center
from prisma.i18n import _


class Viewer(QObject):
    sceneChanged = Signal()
    selectionChanged = Signal()
    workChanged = Signal()
    ended = Signal(str, str)
    errorChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._center = Center()
        self._center.subscribe_ends(lambda handle: self.ended.emit(str(handle.id), handle.state))
        self._scene = self._layers = None
        self._pieces = None
        if engine_available():
            from meridiana_ifc_qt.layers import Federation
            from meridiana_ifc_qt.pieces import ContextSlots

            self._pieces = ContextSlots(self)
            self._layers = Federation(self._pieces)
            self._scene = self._layers.scene
        self._selection = {}
        self._error = ""
        self._timer = QTimer(self, interval=20)
        self._timer.timeout.connect(self._center.pump)

    @Property(QObject, constant=True)
    def pieces(self):
        return self._pieces

    @Property("QStringList", notify=sceneChanged)
    def models(self):
        return [layer.label for layer in self._scene.layers] if self._scene else []

    @Slot(int)
    def removeModel(self, index):
        if self.job or not 0 <= index < len(self.models):
            return
        removed = self._layers.remove(index)
        if self._selection.get("reference", {}).get("instance") == removed:
            self.selectHit({})
        self._sync()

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

    @Slot(QUrl)
    def openFile(self, url):
        path = url.toLocalFile()
        if not path or self._center.rows():
            return
        if not engine_available():
            self._set_error(_("Install the current shared IFC wheel to open models. See Contributing."))
            return
        self._set_error("")
        self._center.submit(open_model, self._layers.start(path), name=_("Opening IFC"), on_event=self._on_work)
        self._timer.start()
        self.workChanged.emit()

    @Slot(int)
    def cancel(self, job_id):
        handle = self._center.find(job_id)
        if handle:
            handle.cancel()
            self._rollback()
            self._timer.stop()
            self.workChanged.emit()

    def _on_work(self, event):
        try:
            if event["kind"] == "partial":
                if self._layers.take(event["key"], event["data"]):
                    self._sync()
            elif event["kind"] == "completed":
                result = event["result"]
                if not self._layers.finish(result):
                    self._set_error(
                        _("No IFC geometry can be displayed because geometric references are missing.")
                        if result.missing_references else _("No supported IFC geometry to display.")
                    )
                else:
                    self._sync()
            elif event["kind"] == "error":
                self._rollback()
                logging.getLogger(__name__).error("Could not open IFC: %s", event["message"])
                self._set_error(_("Could not open the IFC model."))
        except (TypeError, ValueError, RuntimeError, OSError, OverflowError, MemoryError):
            if self.job:
                self.cancel(self.job["id"])
            else:
                self._rollback()
            logging.getLogger(__name__).exception("Could not display IFC")
            self._set_error(_("Could not open the IFC model."))
        finally:
            if not self._center.rows():
                self._timer.stop()
            self.workChanged.emit()

    def _rollback(self):
        if self._layers.discard():
            self._sync()

    def _sync(self):
        entries = self._layers.visible()
        if not entries:
            self._pieces.retain([])
        self._pieces.show(entries)
        self.sceneChanged.emit()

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
        layer = self._scene.resolve(hit)
        self._selection = {}
        if layer is not None:
            step = hit["index"]
            model = layer.model
            ref, obj = model.inspect(step)
            rows = [
                [_("Model"), layer.label],
                ["STEP", f"#{step}"],
                ["GlobalId", obj["guid"]],
                [_("Class"), obj["cls"]],
                [_("Storey"), obj["storey"]],
                [_("Description"), obj["description"]],
                ["Tag", obj["tag"]],
                ["IFC", model.catalogue["schema"]],
            ]
            rows = [[label, str(value)] for label, value in rows if value not in (None, "")]
            for key in obj["sets"]:
                group, values = model.catalogue["sets"][key]
                rows.extend([f"{group} · {label}", str(value)] for label, value in values.items())
            self._selection = {"title": obj["name"] or obj["cls"], "rows": rows, "reference": ref,
                               "sourcePoint": hit["sourcePoint"], "scenePoint": hit["point"]}
        self.selectionChanged.emit()

    def close(self):
        self._timer.stop()
        self._center.close()
        if self._layers:
            self._layers.discard()
