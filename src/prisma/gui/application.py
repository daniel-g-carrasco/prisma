# SPDX-License-Identifier: GPL-3.0-or-later
"""Load the Prisma IFC viewer with Casa."""

import json
import sys
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    QLocale,
    QTimer,
    QtMsgType,
    QUrl,
    qInstallMessageHandler,
)
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication

from prisma import APP_ID, APP_NAME, SLUG
from prisma.app.ifc import engine_qml_path
from prisma.app.paths import shipped
from prisma.gui.assistant import Assistant
from prisma.gui.casa import translator
from prisma.gui.casa.controls import install_controls
from prisma.gui.casa.resources import Resources
from prisma.gui.printing import Printouts
from prisma.gui.style.design_values import SCALES_JSON
from prisma.gui.viewer import Viewer
from prisma.gui.workspace import Workspace
from prisma.i18n import _, qt_catalogue, setup

GUI_ROOT = Path(__file__).resolve().parent
CHECKOUT = GUI_ROOT.parent if (GUI_ROOT.parent / "locale").is_dir() else GUI_ROOT.parents[2]


def load_window(engine, language):
    QLocale.setDefault(QLocale(language))
    translator.install(QApplication.instance(), qt_catalogue())
    resources = Resources(GUI_ROOT / "casa")
    translate = resources.translator(language)
    theme = install_controls(engine, resources=resources, translate=translate, scales=json.loads(SCALES_JSON))
    shared_qml = engine_qml_path()
    if shared_qml is not None:
        engine.addImportPath(str(shared_qml))
    viewer = Viewer(engine)
    engine.rootContext().setContextProperty("updater", viewer.updates)
    viewer.printouts = Printouts(viewer, engine)
    viewer.assistant = Assistant(viewer, translate)
    for key, backend in (("changes", viewer.comparison), ("changeColumns", viewer.comparison.columns),
                         ("changeState", viewer.comparison.state),
                         ("ifcValues", viewer.attributes),
                         ("ifcColumns", viewer.attributes.columns), ("ifcState", viewer.attributes.state)):
        engine.rootContext().setContextProperty(key, backend)
    engine.rootContext().setContextProperty("issues", viewer.issues)
    words = {
        "export": _("Export"),
        "back": _("Back to model"),
        "print": _("Print…"),
        "raster": _("Raster PDF…"),
        "vector": _("Vector PDF…"),
        "png": _("View PNG…"),
        "pdfFilter": _("PDF files (*.pdf)"),
        "pngFilter": _("PNG images (*.png)"),
        "layout": _("Layout"),
        "sectionTitle": _("Print settings"),
        "done": _("Done"),
        "signature": _("Signature"),
        "reset": _("Reset"),
        "document": _("Document"),
        "pageOf": _("Page {n} of {total}"),
        "goToPage": _("Go to page"),
        "zoomIn": _("Zoom in"),
        "zoomOut": _("Zoom out"),
        "emptyTitle": _("No pages to show"),
        "preview": _("Print preview"),
        "revisions": _("Compare revisions"),
        "before": _("Previous"),
        "after": _("Current"),
        "compare": _("Compare"),
        "exportCsv": _("Export CSV…"),
        "csvFilter": _("CSV files (*.csv)"),
        "filterRows": _("Filter"),
        "issues": _("BCF issues"),
        "importBcf": _("Import…"),
        "exportBcf": _("Export…"),
        "bcfFilter": _("BCF 2.1 (*.bcfzip *.bcf *.bcfv2.1 *.BCFZIP *.BCF)"),
        "author": _("Author (Prisma)"),
        "topic": _("New topic"),
        "capture": _("Capture view"),
        "restoreBcf": _("Show viewpoint"),
        "comment": _("Comment"),
        "sendReply": _("Reply"),
        "saveView": _("Save view…"),
        "openView": _("Open view…"),
        "viewFilter": _("IFC views (*.ifcview)"),
        "help": _("Help"),
        "open": _("Open IFC…"),
        "add": _("Add IFC…"),
        "filter": _("IFC models (*.ifc *.IFC *.ifczip *.IFCZIP *.ifcZIP)"),
        "undo": _("Undo section"),
        "apply": _("Apply"),
        "remove": _("Remove model"),
        "fit": _("Fit scene"),
        "section": _("Section box"),
        "resetSection": _("Reset section"),
        "rotateSection": _("Rotate box"),
        "alignSection": _("Align to edge or face"),
        "rotateHint": _("Drag a ring or choose X, Y or Z and drag horizontally. Hold Shift to rotate freely."),
        "measure": _("Measure"),
        "point": _("Point"),
        "distance": _("Distance"),
        "elevation": _("Elevation"),
        "angle": _("Angle"),
        "area": _("Area"),
        "finish": _("Finish"),
        "clear": _("Clear"),
        "invalid": _("Invalid polygon"),
        "face": _("Face"),
        "edge": _("Edge"),
        "side": _("Side"),
        "axis": _("Axis"),
        "autoSide": _("Auto"),
        "invert": _("Invert"),
        "orient": _("Orient only"),
        "place": _("Place at point"),
        "properties": _("Properties"),
        "models": _("Models"),
        "structure": _("Structure"),
        "classes": _("Classes"),
        "search": _("Name, floor, class, type or ID"),
        "any": _("All"),
        "visibleOnly": _("Visible"),
        "hiddenOnly": _("Hidden"),
        "matches": _("Results"),
        "noMatches": _("No matching objects"),
        "mixed": _("Partly visible. Show the whole group"),
        "solo": _("Ctrl+click to isolate"),
        "inspect": _("Select an object to inspect it."),
        "group": _("Select an object for details"),
        "hideClass": _("Hide the same class"),
        "hideType": _("Hide the same type"),
        "isolateClass": _("Isolate the same class"),
        "isolateType": _("Isolate the same type"),
        "undoVisibility": _("Undo visibility change"),
        "redoVisibility": _("Redo visibility change"),
        "chosen": _("Selected"),
        "isolate": _("Isolate"),
        "hide": _("Hide"),
        "show": _("Show"),
        "all": _("Show all"),
        "north": _("North: the white tip. Click to look North"),
        "facingNorth": _("Looking North: the white tip"),
        "noMeasures": _("No measurements"),
        "noChanges": _("No changes to show"),
        "chooseRevisions": _("Choose the previous and current models."),
        "removeTitle": _("Remove a model from the view"),
    }
    viewer.workspace = Workspace(engine, viewer, words, theme, translate, language)
    controller = viewer.workspace.controller
    if shared_qml is not None:
        from meridiana_ifc.navigation import configuration

        options = configuration({
            "navigation": _("Navigation style"), "orbit": _("Orbit"), "turntable": _("Keep vertical"),
            "arcball": _("Free orbit"), "pivot": _("Centre of the orbit"), "cursor": _("Under the pointer"),
            "selection": _("Selection"), "centre": _("Centre of the view"), "pivot_hint": _("Show the pivot on hover"),
        })
        engine.rootContext().setContextProperty("sceneNavigation", options)
        engine.rootContext().setContextProperty("scenePreferences", viewer.workspace.navigation)
    for name, value in (("ifcViewer", viewer), ("ifcWords", words), ("ifcShell", controller),
                        ("ifcSession", viewer.workspace)):
        engine.rootContext().setContextProperty(name, value)
    engine.setInitialProperties({"statusTitle": _("No IFC model open"), "controller": controller})
    engine.load(QUrl.fromLocalFile(str(GUI_ROOT / "qml" / "Window.qml")))
    if engine.rootObjects():
        viewer.workspace.bind(engine.rootObjects()[0])
        if shared_qml is not None:
            from meridiana_ifc_qt.touchpad import install as install_touchpad
            viewer.touchpad_pace, viewer.windows_touchpad = install_touchpad(engine.rootObjects()[0])
    return viewer


def close_window(engine, viewer):
    # Destroy the QML bindings while their Python objects, including the ruler, are alive.
    viewer.close()
    for window in engine.rootObjects():
        window.close()
    engine.deleteLater()
    QApplication.sendPostedEvents(engine, QEvent.Type.DeferredDelete)


def open_document(viewer, window, path):
    url = QUrl.fromLocalFile(str(path))
    suffix = path.suffix.lower()
    if suffix == ".bcfzip":
        viewer.workspace.controller.trigger("bcf")
        viewer.issues.exchange(url, False)
    elif suffix == ".ifcview":
        viewer.request_view(url)
    else:
        viewer.workspace.controller.files.request("open", str(path.resolve()))


def run(language: str, *, smoke: bool = False, document=None) -> int:
    setup(SLUG, CHECKOUT, language)
    QQuickStyle.setStyle("Basic")
    app = QApplication([APP_NAME])
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName(APP_ID)
    icon = shipped("icons", "hicolor", "scalable", "apps", APP_ID + ".svg", checkout=CHECKOUT, slug=SLUG)
    if icon:
        app.setWindowIcon(QIcon(str(icon)))

    warnings = []
    previous_handler = None
    viewer = None
    if smoke:
        def capture(kind, _context, message):
            if kind in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
                # Offscreen Qt Quick has no 3D surface. The file smoke check
                # verifies the loader and viewport, not rendered pixels.
                if document and message.startswith((
                    'Unexpected condition met: "QSGRendererInterface::isApiRhiBased',
                    "The Qt Quick scene is using a rendering method that is not based on QRhi",
                )):
                    return
                warnings.append(message)

        previous_handler = qInstallMessageHandler(capture)

    try:
        engine = QQmlApplicationEngine()
        viewer = load_window(engine, language)
        roots = engine.rootObjects()
        if not roots:
            return 1
        viewer.workspace.controller.closed.connect(app.quit)
        roots[0].show()
        if not smoke:
            viewer.updates.start(roots[0])
        if document:
            open_document(viewer, roots[0], document)
        if smoke:
            if not roots[0].isVisible():
                print("The viewer window did not open.", file=sys.stderr)
                return 1
            title = roots[0].property("statusTitle")
            if document:
                def finished(*_):
                    ok = viewer.issues.topics if document.suffix.lower() == ".bcfzip" else (
                        viewer.models and viewer.viewport is not None
                    )
                    if not ok:
                        print(viewer.error or "No model or issues loaded", file=sys.stderr)
                    app.exit(0 if ok else 1)

                if not viewer.job:
                    return 1
                viewer.ended.connect(lambda *_: QTimer.singleShot(100, finished))
                QTimer.singleShot(60000, lambda: app.exit(1))
            else:
                QTimer.singleShot(0, app.quit)
        result = app.exec()
    finally:
        if viewer is not None:
            close_window(engine, viewer)
        if smoke:
            qInstallMessageHandler(previous_handler)
            if warnings:
                print("\n".join(dict.fromkeys(warnings)), file=sys.stderr)
    if smoke and not warnings and not result:
        print(json.dumps({"platform": app.platformName(), "language": language, "title": title}))
    return int(bool(warnings or result)) if smoke else result
