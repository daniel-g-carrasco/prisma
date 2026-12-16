# SPDX-License-Identifier: GPL-3.0-or-later
"""A wheel gesture takes precedence over an animated jump."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPoint

from . import _pointer as gesture
from ._surface_probe import scene, until


class PreviewGesture(unittest.TestCase):
    def test_wheel_interrupts_jump(self):
        view, root, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
C.PagedPreview {
    width: 420; height: 280
    pages: Array.from({length: 12}, (_, i) => ({page:i+1,source:"",ratio:1}))
    readonly property real offset: contentItem.children[0].contentItem.contentY
    function jump() { goToPage(12, true) }
}""", {'theme': 'light', 'reducedMotion': False})
        self.addCleanup(view.close)
        gesture.pump(250)
        root.jump()
        until(lambda: root.property('offset') > 0)
        before = root.property('offset')
        gesture.wheel(view, QPoint(150, 100), 1)
        gesture.pump(450)
        self.assertLess(root.property('offset'), before)
