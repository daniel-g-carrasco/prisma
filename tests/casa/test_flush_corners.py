# SPDX-License-Identifier: GPL-3.0-or-later
"""Physical corners, the straight seam and the body against its frame."""
import math
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QObject, QPointF
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from shiboken6 import delete, isValid

from ._surface_matrix import verify_pixels, walk
from ._surface_probe import APP, scene, until

SCENE = """
import QtQuick
import Casa.Controls as C
import Casa.Theme
Rectangle {
    id: ground
    width: 240; height: 190; color: "#126948"
    property Item testedSurface: card
    property Item subject: viewport
    property bool progress: false
    property bool drag: false
    property int inset: 0
    property bool leak: false
    property bool reference: false
    Rectangle { z: 2; visible: ground.reference; x: card.x; y: card.y; width: card.width; height: card.height
        radius: card.radius; color: "magenta"; border.color: card.frameInk; border.width: card.frameThickness }
    Binding { target: C.ControlMetrics; property: "resizing"; value: ground.drag }
    C.Card {
        id: card; visible: !ground.reference; x: 20; y: 20; width: ground.drag ? 184 : 200; height: 152
        title: "Preview"; flush: true; border.color: "#1649ac"
        job: ground.progress ? {id: "preview", title: "Drawing", determinate: true, fraction: 0.4, percent: "40 %"} : null
        C.Surface { id: viewport; anchors.fill: parent; anchors.margins: ground.inset; fill: "magenta" }
    }
    Rectangle { visible: ground.leak && !ground.reference; x: card.x; y: card.y + card.height - 4
        width: 4; height: 4; color: "magenta" }
}
"""


def close_scene(view, engine, component):
    view.close()
    delete(view)
    if isValid(component):
        delete(component)
    if isValid(engine):
        delete(engine)
    APP.processEvents()


def physical_image(view, item):
    capture = item.grabToImage()
    ready = []
    capture.ready.connect(lambda: ready.append(True))
    until(lambda: ready)
    image = capture.image()
    assert abs(image.width() - item.width() * view.effectiveDevicePixelRatio()) <= 1
    return image


def verify_body(image, expected, card, item, root):
    dpr = image.width() / root.width()
    origin = card.mapToItem(root, QPointF())
    x, y = round(origin.x() * dpr), round(origin.y() * dpr)
    w, h = round(card.width() * dpr), round(card.height() * dpr)
    radius = card.property('radius') * dpr
    frame = card.property('frameThickness') * dpr
    seam = round((item.mapToItem(card, QPointF()).y()) * dpr)
    outside, inside = QColor('#126948'), QColor('magenta')
    for px in (x, x + w - 1):
        for py in (y, y + h - 1):
            assert image.pixelColor(px, py) == outside, ('outside', px, py)
    for row in range(math.ceil(radius)):
        for col in range(math.ceil(radius)):
            for px in (x + col, x + w - col - 1):
                py = y + h - row - 1
                # A native Qt rectangle on this renderer supplies the reference
                # for its own antialiasing. Outside both transition pixels the
                # underlying field or the outside must match it exactly.
                neighbours = {expected.pixelColor(px + dx, py + dy).rgba()
                              for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
                if neighbours == {outside.rgba()} or neighbours == {inside.rgba()}:
                    assert image.pixelColor(px, py) == expected.pixelColor(px, py), ('corner', px, py)
    inset = math.ceil(frame) + 1
    for px in range(x + inset, x + w - inset):
        assert image.pixelColor(px, y + seam + 1) == inside, ('seam', px)
        if x + radius < px < x + w - radius:
            assert image.pixelColor(px, y + h - inset - 1) == inside, ('foot', px)
    for py in range(y + seam + 1, y + h - math.ceil(radius)):
        for px in (x + inset, x + w - inset - 1):
            assert image.pixelColor(px, py) == inside, ('side', px, py)


# The Workbench wraps central pages in Surface, while the other hosts use Card.
# DockPanel is exercised both docked and floating. SplitCards positions its card.
HOSTS = {
    'central': 'C.Surface { id: card; anchors.fill: parent; keepMaskOnResize: true; C.CardLayout { id: layout; anchors.fill: parent; BODY } }',
    'docked': 'S.DockPanel { id: card; zone: "left"; workspace: null; anchors.fill: parent; closeTip: ""; BODY }',
    'floating': 'S.DockPanel { id: card; zone: "floating"; workspace: null; anchors.fill: parent; closeTip: ""; BODY }',
    'split': 'C.SplitCards { anchors.fill: parent; C.Card { id: card; BODY } }',
}
CONTENTS = (
    'C.Table { columns: [{key:"text", title:"Text"}]; model: root.rows }',
    'C.ScrollPage { fill: Theme.colors.field; C.Label { text: "Description" } }',
    'C.PagedPreview { zoom: 2; pages: root.pages }',
    'C.PagedPreview { zoom: 0.5; pages: root.pages }',
    'C.PagedPreview { pages: root.pages; Component.onCompleted: Qt.callLater(() => goToPage(2, false)) }',
    'C.List { model: root.rows }',
    'C.Tree { model: root.rows }',
)
HOST_SCENE = """
import QtQuick
import Casa.Controls as C
import Casa.Shell as S
import Casa.Theme
Rectangle {
    id: root; color: "#126948"; width: 280; height: 224
    property int kind: 0
    property bool drag: false
    property bool working: false
    property var shell: ({words: {closeCard: ""}})
    property var rows: Array.from({length: 40}, (_, i) => ({id: "r"+i, text: "Row "+i, title: "Row "+i}))
    property var pages: Array.from({length: 4}, (_, i) => ({page: i+1, source: "", ratio: 1.414}))
    Binding { target: C.ControlMetrics; property: "resizing"; value: root.drag }
    Item { x: 16; y: 16; width: root.drag ? 224 : 248; height: 192
        HOST
    }
    COMPONENTS
}
"""
BODY = """
    flush: true; title: "Title"; subtitle: "Subtitle"
    job: root.working ? {id: "report", title: "Preview", determinate: true, fraction: .4, percent: "40 %"} : null
    Loader { objectName: "bodyLoader"; anchors.fill: parent; sourceComponent: TYPES[root.kind] }
"""


def host_scene(host):
    names = ['sample' + str(i) for i in range(len(CONTENTS))]
    components = '\n'.join('Component { id: ' + name + '; ' + content + ' }'
                           for name, content in zip(names, CONTENTS))
    body = BODY.replace('TYPES', '[' + ','.join(names) + ']')
    return HOST_SCENE.replace('HOST', HOSTS[host].replace('id: card;', 'id: card; objectName: "hostCard";')
                              .replace('BODY', body)).replace('COMPONENTS', components)


class FlushCornerTests(unittest.TestCase):
    def assert_scene(self, theme, defect=None):
        view, root, engine, component = scene(SCENE, {'theme': theme, 'reducedMotion': True})
        try:
            card, body = root.property('testedSurface'), root.property('subject')
            self.assertTrue(body.property('edgeToEdge'))
            self.assertEqual((body.property('radius'), body.property('frameThickness')), (0, 0))
            # the title on the bars' margin (ControlMetrics.headInset)
            self.assertEqual(card.property('titleX'), card.property('headInset'))
            for drag, progress in ((False, False), (True, False), (False, True)):
                root.setProperty('drag', drag)
                root.setProperty('progress', progress)
                if defect:
                    root.setProperty(defect, 5 if defect == 'inset' else True)
                QTest.qWait(250)
                until(lambda card=card: card.property('rasterReady'))
                image = physical_image(view, root)
                self.assertFalse(image.isNull())
                root.setProperty('reference', True)
                expected = physical_image(view, root)
                root.setProperty('reference', False)
                verify_body(image, expected, card, body, root)
                if not defect:
                    card.setProperty('frameVisible', False)
                    QTest.qWait(35)
                    reference = physical_image(view, root)
                    card.setProperty('frameVisible', True)
                    QTest.qWait(35)
                    self.assertEqual(len(verify_pixels(physical_image(view, root), card, root, reference)), 4)
        finally:
            close_scene(view, engine, component)

    def test_body_and_seam_in_both_themes(self):
        for theme in ('light', 'dark'):
            with self.subTest(theme=theme):
                self.assert_scene(theme)

    def test_an_inset_or_an_unmasked_corner_fails(self):
        for defect in ('inset', 'leak'):
            with self.subTest(defect=defect), self.assertRaises(AssertionError):
                self.assert_scene('light', defect)

    def test_views_follow_their_host_in_each_state(self):
        for theme in ('light', 'dark'):
            for host in HOSTS:
                view, root, engine, component = scene(host_scene(host), {'theme': theme, 'reducedMotion': True})
                try:
                    card = root.findChild(QObject, 'hostCard')
                    loader = root.findChild(QObject, 'bodyLoader')
                    for index in range(len(CONTENTS)):
                        root.setProperty('kind', index)
                        APP.processEvents()
                        content = loader.property('item')
                        self.assertTrue(content.property('edgeToEdge'), (host, index))
                        self.assertEqual(content.property('frameThickness'), 0)
                        for state in ('idle', 'scroll', 'drag', 'job'):
                            with self.subTest(theme=theme, host=host, content=index, state=state):
                                root.setProperty('drag', state == 'drag')
                                root.setProperty('working', state == 'job')
                                flick = next((it for it in walk(content) if it.property('contentY') is not None
                                             and it.property('originY') is not None), None)
                                if flick is not None:
                                    length = max(0, flick.property('contentHeight') - flick.height())
                                    flick.setProperty('contentY', flick.property('originY') + (length / 2 if state == 'scroll' else 0))
                                if state == 'job':
                                    until(lambda card=card: any(i.objectName() == 'progressFill' and i.isVisible() for i in walk(card)))
                                APP.processEvents()
                                until(lambda card=card: card.property('rasterReady'))
                                image = physical_image(view, root)
                                ratio = image.width() / root.width()
                                origin = card.mapToItem(root, QPointF())
                                left, top = round(origin.x()*ratio), round(origin.y()*ratio)
                                right = round((origin.x()+card.width())*ratio)-1
                                bottom = round((origin.y()+card.height())*ratio)-1
                                self.assertEqual(content.width(), card.width())
                                self.assertEqual(content.mapToItem(card, QPointF()).x(), 0)
                                self.assertAlmostEqual(content.mapToItem(card, QPointF()).y()+content.height(), card.height())
                                for px in (left, right):
                                    for py in (top, bottom):
                                        self.assertEqual(image.pixelColor(px, py), QColor('#126948'))
                finally:
                    close_scene(view, engine, component)
