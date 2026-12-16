# SPDX-License-Identifier: GPL-3.0-or-later
"""Load the Prisma IFC viewer with Casa."""

import json
import sys
from pathlib import Path

from PySide6.QtCore import QLocale, QTimer, QtMsgType, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from prisma import APP_ID, APP_NAME, SLUG
from prisma.app.ifc import engine_qml_path
from prisma.app.paths import shipped
from prisma.gui.casa.controls import install_controls
from prisma.gui.casa.resources import Resources
from prisma.gui.style.design_values import SCALES_JSON
from prisma.gui.viewer import Viewer
from prisma.i18n import _, setup

GUI_ROOT = Path(__file__).resolve().parent
CHECKOUT = GUI_ROOT.parent if (GUI_ROOT.parent / "locale").is_dir() else GUI_ROOT.parents[2]


def load_window(engine, language):
    QLocale.setDefault(QLocale(language))
    resources = Resources(GUI_ROOT / "casa")
    install_controls(engine, resources=resources, translate=resources.translator(language), scales=json.loads(SCALES_JSON))
    shared_qml = engine_qml_path()
    if shared_qml is not None:
        engine.addImportPath(str(shared_qml))
    viewer = Viewer(engine)
    engine.rootContext().setContextProperty("work", viewer)
    engine.setInitialProperties({
        "title": APP_NAME,
        "statusTitle": _("No IFC model open"),
        "viewer": viewer,
        "words": {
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
            "face": _("Face"),
            "edge": _("Edge"),
            "side": _("Side"),
            "axis": _("Axis"),
            "autoSide": _("Auto"),
            "invert": _("Invert"),
            "orient": _("Orient only"),
            "place": _("Place at point"),
            "properties": _("Properties"),
            "select": _("Select an object in the 3D view"),
        },
    })
    engine.load(QUrl.fromLocalFile(str(GUI_ROOT / "qml" / "Window.qml")))
    return viewer


def run(language: str, *, smoke: bool = False) -> int:
    setup(SLUG, CHECKOUT, language)
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication([APP_NAME])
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
                warnings.append(message)

        previous_handler = qInstallMessageHandler(capture)

    try:
        engine = QQmlApplicationEngine()
        viewer = load_window(engine, language)
        roots = engine.rootObjects()
        if not roots:
            return 1
        roots[0].show()
        if smoke:
            if not roots[0].isVisible():
                print("The viewer window did not open.", file=sys.stderr)
                return 1
            title = roots[0].property("statusTitle")
            QTimer.singleShot(0, app.quit)
        result = app.exec()
        if smoke and not warnings and not result:
            print(json.dumps({"platform": app.platformName(), "language": language, "title": title}))
        return int(bool(warnings or result)) if smoke else result
    finally:
        if viewer is not None:
            viewer.close()
        if smoke:
            qInstallMessageHandler(previous_handler)
            if warnings:
                print("\n".join(dict.fromkeys(warnings)), file=sys.stderr)
