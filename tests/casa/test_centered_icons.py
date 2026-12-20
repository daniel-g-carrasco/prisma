# SPDX-License-Identifier: GPL-3.0-or-later
"""Photograph Casa's icon controls and measure their ink in physical pixels."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

import _setup
from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow  # noqa: F401
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

controls = _setup.shared("gui.casa.controls")
INK_ALPHA = _setup.shared("gui.casa.ink").INK_ALPHA
resources = _setup.shared("gui.casa.resources")
CASES = (
    ("disc", ('Rectangle { width: 21; height: width; radius: width / 2; color: "white"; '
             'C.Icon { centerInFace: true; '
             'name: "settings"; centerInk: true } }')),
    ("button", 'C.Button { width: 27; height: 23; padding: 0; flat: true; iconName: "settings" }'),
    ("menu-arrow", ('Item { width: 27; height: 23; C.Arrow { anchors.fill: parent } }')),
    ("help", 'C.HelpMark {}'),
    ("badge-one", 'C.CountBadge { count: 1; color: "white" }'),
    ("badge-many", 'C.CountBadge { count: 27; color: "white" }'),
    ("compact-button", 'C.Button { compact: true; flat: true; iconName: "settings" }'),
    ("compact-tool", 'C.ToolButton { compact: true; iconName: "settings" }'),
    ("icon-toolbar", 'C.ToolButton { mode: "icons"; iconName: "settings" }'),
)


def frame(window):
    window.update()
    QTest.qWait(45)
    image = window.grabWindow()
    if image.isNull():
        raise AssertionError("Empty frame")
    return image


def icon_child(item):
    for child in item.childItems():
        name = child.property("name") or ""
        if name == "settings" or name.startswith("control:arrow-") or child.property("badgeText"):
            return child
        if found := icon_child(child):
            return found
    return None


def measure(window, face, icon):
    live = frame(window)
    icon.setOpacity(0)
    try:
        ground = frame(window)
    finally:
        icon.setOpacity(1)
    scale = window.devicePixelRatio()
    origin = face.mapToScene(QPointF())
    cx = (origin.x() + face.width() / 2) * scale
    cy = (origin.y() + face.height() / 2) * scale
    points = []
    for y in range(int(origin.y() * scale), int((origin.y() + face.height()) * scale + 1)):
        for x in range(int(origin.x() * scale), int((origin.x() + face.width()) * scale + 1)):
            a, b = live.pixelColor(x, y), ground.pixelColor(x, y)
            if max(abs(a.red() - b.red()), abs(a.green() - b.green()), abs(a.blue() - b.blue())) >= INK_ALPHA:
                points.append((x, y))
    if not points:
        raise AssertionError("No visible ink")
    xs, ys = zip(*points)
    return scale, (min(xs) + max(xs) + 1) / 2 - cx, (min(ys) + max(ys) + 1) / 2 - cy


def capture():
    app = QApplication([])
    engine = QQmlApplicationEngine()
    resource_root = Path(resources.__file__).parent
    theme = controls.install_controls(engine, resources=resources.Resources(resource_root), translate=lambda s: s)
    errors = []
    for mode in ("light", "dark"):
        theme.configure({"theme": mode})
        for kind, body in CASES:
            engine.loadData(('import QtQuick\nimport Casa.Theme\nimport Casa.Controls as C\n'
                             'Window { width: 160; height: 120; visible: true; color: "white"; '
                             'Item { x: 20.25; y: 30.625; objectName: "slot"; ' + body + ' } }').encode())
            window = engine.rootObjects()[-1]
            if not QTest.qWaitForWindowExposed(window):
                raise AssertionError("The offscreen window was never exposed")
            face = window.contentItem().childItems()[0].childItems()[0]
            icon = icon_child(face)
            icon.setProperty("color", QColor("black"))
            icon.setProperty("duo", QColor(0, 0, 0, icon.property("duo").alpha()))
            if kind == "help":
                face = next(item for item in icon.parentItem().childItems() if item.objectName() == "helpDisc")
                face.setProperty("color", QColor("white"))
            scale, dx, dy = measure(window, face, icon)
            print(f"{scale:g},{mode},{kind},{dx:.3f},{dy:.3f}", flush=True)
            if abs(dx) > .50001 or abs(dy) > .50001:
                errors.append((mode, kind, dx, dy))
            window.close()
            app.processEvents()
    if errors:
        raise AssertionError(errors)


class CenteredIcons(unittest.TestCase):
    def test_registered_icon_controls_at_four_scales_in_both_themes(self):
        for scale in ("1", "1.25", "1.5", "2"):
            with self.subTest(scale=scale):
                process = subprocess.run(
                    [sys.executable, __file__], check=False, capture_output=True, text=True, timeout=60,
                    env={**os.environ, "QT_SCALE_FACTOR": scale, "QT_SCALE_FACTOR_ROUNDING_POLICY": "PassThrough",
                         "PYTHONPATH": str(_setup.ROOT / "tests")},
                )
                self.assertEqual(process.returncode, 0, process.stdout + process.stderr)


if __name__ == "__main__":
    capture()
