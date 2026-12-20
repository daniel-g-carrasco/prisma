# SPDX-License-Identifier: GPL-3.0-or-later
"""Prisma's documents and commands for the shared Export phase."""

from dataclasses import asdict, replace
from pathlib import Path

from PySide6.QtCore import Property, QDate, QLocale, QObject, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtPrintSupport import QAbstractPrintDialog, QPrintDialog
from PySide6.QtWidgets import QDialog

from prisma import APP_NAME, SLUG
from prisma.app.paths import Paths
from prisma.app.print_job import render_pdf
from prisma.data import atomic, revision_csv
from prisma.data.exports import write_export
from prisma.desktop import restore_report
from prisma.gui.export_phase import PROVIDER, Choice, ExportController, ExportDocument
from prisma.gui.report_table import PageFurniture
from prisma.gui.signature import Signature, furniture_fields
from prisma.gui.view_sheet import Frame, Report, SheetPrinter
from prisma.i18n import _


def _signature(load, save, parent):
    return Signature(load, save, {
        "name": _("Profile"), "signer": _("Name and title"), "firm": _("Firm"),
        "register": _("Professional register"), "address": _("Address"), "phone": _("Phone"),
        "email": _("Email"), "web": _("Website"), "accent": _("Colour"), "logo": _("Logo"),
    }, {"accent": "#3b3a37"}, {
        "addProfile": _("Add profile"), "remove": _("Remove"), "choose": _("Choose…"),
        "nobody": _("Nobody"), "byDefault": _("Default ({name})"), "defaultProfile": _("Default profile"),
        "logo": _("Logo"), "logoFilter": _("Images (*.png *.jpg *.jpeg *.gif *.webp *.svg)"),
        "noLogo": _("No logo"), "newProfile": _("Profile {number}"),
        "uniqueName": _("Choose a unique profile name."), "chooseProfile": _("Choose a profile."),
        "colour": _("Use six hexadecimal digits."), "logoProblem": _("Cannot use {file} as a logo."),
    }, parent)


def _scales():
    return [("", _("Auto"))] + [(str(d), f"1:{d}") for d in (1, 5, 10, 20, 25, 50, 100, 200, 500, 1000)]


def _documents(profiles):
    common = (
        Choice("paper", _("Paper"), "choice", "A4", (("A4", "A4"), ("A3", "A3")), "page"),
        Choice("orientation", _("Orientation"), "choice", "landscape",
               (("landscape", _("Landscape")), ("portrait", _("Portrait"))), "page"),
        Choice("profile", _("Signed by"), "choice", "", tuple(profiles), group="signature", action=_("Profiles…")),
    )
    groups = (("page", _("Page")), ("signature", _("Signature")))
    return [
        ExportDocument("view", _("IFC view"), groups, (
            *common,
            Choice("scale", _("Scale"), "choice", "", tuple(_scales()), group="page"),
        ), note=_("Raster view, not vector geometry. Print at 100%. Scale applies in the projection plane only.")),
        ExportDocument("properties", _("Properties"), groups, common,
                       note=_("Vector table of the selected object and its properties.")),
        ExportDocument("measures", _("Measurements"), groups, common,
                       note=_("Vector table of all completed measurements, including those outside the section.")),
    ]


def _tables(viewer):
    attrs = viewer.attributes
    properties = []
    if viewer.selection:
        properties.append((_("Name"), viewer.selection["title"], ""))
        identity = viewer.identity_rows
        properties.extend((label, value, "") for label, value in identity)
        properties.extend(tuple(attrs.rows[i]) for i in attrs.order)
    measures = []
    modes = {"point": _("Point"), "distance": _("Distance"), "elevation": _("Elevation"),
             "area": _("Area"), "angle": _("Angle")}
    locale = QLocale()
    locale.setNumberOptions(QLocale.NumberOption.OmitGroupSeparator)
    for index, row in enumerate(viewer.ruler.rows, 1):
        for axis, value in enumerate(row["values"]):
            label = modes[row["mode"]]
            if len(row["values"]) > 1:
                label += " " + "XYZ"[axis]
            number = revision_csv.Measurement(locale.toString(float(value), "f", row["decimals"]))
            measures.append((str(index), label, number,
                             row["unit"], row["reference"]))
    return {
        "properties": (tuple(attrs.titles), tuple(properties)),
        "measures": ((_("No."), _("Measurement"), _("Value"), _("Unit"), _("Reference")), tuple(measures)),
    }


class Printouts(QObject):
    opened = Signal()
    changed = Signal()

    def __init__(self, viewer, engine):
        super().__init__(viewer)
        self.viewer = viewer
        self.frame = self.report = self.prepared = None
        self.prepared_values = None
        self.tables = {}
        self.settings = Paths.from_env(SLUG, APP_NAME).config / "print.json"
        try:
            settings, _warning = atomic.read_json(self.settings)
        except (OSError, ValueError):
            settings = {}
        self.settings_data = settings if isinstance(settings, dict) else {}
        profiles = self.settings_data.get("signature")
        if not isinstance(profiles, dict) or not isinstance(profiles.get("profiles"), list):
            profiles = {}
        self.signature = _signature(lambda: profiles, lambda data: self._save("signature", data), self)
        self.signature.failed.connect(viewer._set_error)
        self.controller = ExportController(_documents(self.options("profile")), self.make, self.settings_data.get("choices"),
                                           lambda data: self._save("choices", data), self, options=self.options,
                                           restore=restore_report)
        self.signature.changed.connect(self.controller.options_changed)
        self.controller.changed.connect(self.invalidate)
        self.controller.pagesChanged.connect(self._published)
        self.controller.stateChanged.connect(self.changed)
        viewer.workChanged.connect(self.changed)
        engine.addImageProvider(PROVIDER, self.controller.provider)
        for key, backend in (("printouts", self), ("exporter", self.controller), ("signature", self.signature)):
            engine.rootContext().setContextProperty(key, backend)

    def _save(self, key, data):
        self.settings_data[key] = data
        try:
            atomic.write_json(self.settings, self.settings_data)
        except OSError:
            self.viewer._set_error(_("Print settings could not be saved."))

    def _published(self):
        if not self.controller.problem and self.prepared_values == self.controller.values:
            self.report = self.prepared

    def invalidate(self):
        self.report = None
        self.changed.emit()

    @Property(bool, notify=changed)
    def ready(self):
        c = self.controller
        return bool(self.report and not self.viewer.job and not c.busy and not c.problem and c.pageCount and c.readyPages == c.pageCount)

    def options(self, key):
        if key == "profile":
            return [(o["value"], o["label"]) for o in self.signature.options]
        if key == "scale":
            if not self.frame or self.frame.height_m is None:
                return [("", _("Not to scale"))]
            return _scales()

    @Slot()
    def capture(self):
        viewer = self.viewer
        viewport = viewer.viewport
        if not viewport or viewer.job or not viewer.models or viewer.grabbing:
            return
        viewer._set_error("")
        state = viewport.captureView()
        if not state or viewport.property("moving") or viewer.ruler.points or viewer.ruler.editing >= 0:
            viewer._set_error(_("Finish the current operation before exporting."))
            return
        size = viewport.size()
        height = viewport.property("viewMetres")
        viewport.setProperty("printing", True)

        def received(png):
            viewport.setProperty("printing", False)
            if not png or state != viewport.captureView() or size != viewport.size():
                viewer._set_error(_("Could not capture the viewpoint."))
                return
            self.frame = Frame(png, size.width() / size.height(), height or None)
            self.tables = _tables(viewer)
            self.models = viewer.modelNames
            self.section = viewport.property("cutActive")
            self.opened.emit()
            if self.controller.document != "view":
                self.controller.setDocument("view")
            self.controller.options_changed()

        viewer.capture_png(received)

    def make(self, key, values):
        profile = furniture_fields(self.signature.profile(values["profile"]))
        furniture = PageFurniture(title=self.models, subtitle=self.controller.documentTitle,
                                  revision=values["paper"], date=QDate.currentDate().toString(Qt.DateFormat.ISODate),
                                  foot_centre=APP_NAME, page_of=_("Page {n} of {total}"), **profile)
        report = Report(values["paper"], values["orientation"], furniture)
        if key == "view":
            scale = values["scale"]
            _size, denominator = self.frame.placement(report.sheet, scale)
            projection = (_("Orthographic · 1:{scale}").format(scale=denominator)
                          if denominator else _("Perspective · not to scale"))
            subtitle = _("Section · raster") if self.section else _("IFC view · raster")
            furniture = replace(furniture, subtitle=subtitle, foot_centre=projection, foot_centre2=_("Print at 100%"))
            report = replace(report, frame=self.frame, scale=scale, furniture=furniture)
        else:
            headers, rows = self.tables[key]
            if not rows:
                raise ValueError(_("Select an object first.") if key == "properties" else _("No measurements yet."))
            report = replace(report, headers=headers, rows=tuple(tuple(map(str, row)) for row in rows))
        self.prepared, self.prepared_values = report, values
        return report

    @Slot(str, QUrl)
    def save(self, kind, url):
        if not self.ready or not url.isLocalFile():
            return
        path = Path(url.toLocalFile())
        self.viewer._set_error("")
        try:
            if path.suffix.casefold() != "." + kind:
                raise ValueError(_("Check the file extension."))
            if path.exists():
                raise FileExistsError
            if kind == "csv" and self.report.rows:
                revision_csv.export(path, *self.tables[self.controller.document])
            elif kind == "png" and self.report.frame:
                write_export(path, self.frame.png)
            elif kind == "pdf":
                args = asdict(self.report), self.controller.pageCount, QGuiApplication.platformName()
                self.viewer._submit(render_pdf, args, _("Exporting PDF"), lambda event: self._done(path, event))
        except FileExistsError:
            self.viewer._set_error(_("File already exists"))
        except ValueError as error:
            self.viewer._set_error(str(error))
        except (RuntimeError, OSError):
            self.viewer._set_error(_("Export failed."))

    def _done(self, path, event):
        try:
            if event["kind"] == "completed":
                write_export(path, event["result"])
            elif event["kind"] == "error":
                self.viewer._set_error(_("Export failed."))
                return False
        except FileExistsError:
            self.viewer._set_error(_("File already exists"))
            return False
        except OSError:
            self.viewer._set_error(_("Export failed."))
            return False

    @Slot()
    def printView(self):
        if not self.ready:
            return
        self.viewer._set_error("")
        printer = SheetPrinter(self.report.sheet)
        dialog = QPrintDialog(printer)
        dialog.setOption(QAbstractPrintDialog.PrintDialogOption.PrintToFile, False)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                if printer.outputFileName():
                    raise ValueError(_("Use Export PDF to save a file."))
                self.report.print_to(printer, self.controller.pageCount)
            except ValueError as error:
                self.viewer._set_error(str(error))
            except (OSError, RuntimeError):
                self.viewer._set_error(_("Printing failed."))

    def close(self):
        self.signature.flushPending()
        self.controller.close()
