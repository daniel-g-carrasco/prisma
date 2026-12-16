# SPDX-License-Identifier: GPL-3.0-or-later
"""Pixel regressions for opaque children at the rounded surface boundary."""
import subprocess
import sys
import unittest
from pathlib import Path

import _setup
from PySide6.QtCore import QMetaObject, QObject, QUrl
from PySide6.QtQml import QQmlComponent
from shiboken6 import delete

from ._surface_matrix import capture_pair, registry, render_row, verify_pixels, walk
from ._surface_probe import APP, capture, scene, until

SCROLL_SCENE = '''
import QtQuick
import Casa.Controls as C
Rectangle { width: 260; height: 220; color: "#126948"
    C.Surface { id: surface; objectName:"surface"; surfaceId:"scroll-test"
        x:20; y:20; width:220; height:180; fill:"#126948"
        headerItem: Rectangle { width:220; height:24; color:"#1122dd" }
        footerItem: Rectangle { y:156; width:220; height:24; color:"#1122dd" }
        barItem: Rectangle { x:204; y:24; width:16; height:132; color:"#11aadd" }
        Flickable { id: view; objectName:"viewport"; x:1; y:24; width:203; height:132
            contentWidth:width; contentHeight:400; clip:true
            Rectangle { width:view.width; height:400; color:"magenta"; Text { text:"Synthetic scroll"; y:60 } }
        }
        C.EdgeFades { flickable:view }
    }
}'''


class SurfaceTests(unittest.TestCase):
    def test_one_connection_per_notify_signal_lives_only_as_long_as_the_raster(self):
        from PySide6.QtCore import SIGNAL, Property, Signal
        from PySide6.QtQuick import QQuickItem

        class Shared(QQuickItem):
            changed = Signal(int)
            first = Property(int, lambda self: 1, notify=changed)
            second = Property(int, lambda self: 2, notify=changed)

        item = Shared()
        raster = _setup.shared('gui.casa.surface').RasterSurface()
        signal = SIGNAL('changed(int)')
        before = item.receivers(signal)
        raster._watch(item)
        raster._watch(item)
        self.assertEqual(item.receivers(signal), before + 1)
        changes = []
        raster.revisionChanged.connect(lambda: changes.append(True))
        item.changed.emit(2)
        self.assertEqual(changes, [True])
        delete(raster)
        self.assertEqual(item.receivers(signal), before)

    def test_nested_rasters_own_their_content_and_publish_their_image(self):
        source = '''import QtQuick
import Casa.Controls as C
Rectangle { id: fixture; width: 650; height: 350; color: "black"
    property bool dataTableFixture: true
    property var fixtureModel; property var fixtureColumns; property var fixtureState
    function redrawTable() { table.redraw() }
    C.Surface { id: outer; objectName: "outer"; anchors.fill: parent; fill: "#223344"
        C.Surface { id: inner; objectName: "inner"; x: 20; y: 20; width: 600; height: 310; fill: "#445566"
            Rectangle { objectName: "unmaskedContent"; x: 12; y: 12; width: 20; height: 20; color: "#00ff00" }
            C.DataTable { id: table; objectName: "table"; x: 50; y: 14; width: 450; height: 250
                model: fixture.fixtureModel; columns: fixture.fixtureColumns; state: fixture.fixtureState
                Rectangle { objectName: "tableContent"; z: 100; x: table.width - 60; y: 50
                    width: 40; height: 40; color: "#ff0000" }
            }
        }
    }
}'''
        view, root, engine, component = scene(source)
        self.addCleanup(APP.processEvents)
        self.addCleanup(delete, engine)
        self.addCleanup(delete, component)
        self.addCleanup(delete, view)
        outer, inner, table = [root.findChild(QObject, name) for name in ('outer', 'inner', 'table')]
        if not outer.property('software'):
            self.skipTest('nested raster observers belong to the software renderer')
        table_content = root.findChild(QObject, 'tableContent')
        plain_content = root.findChild(QObject, 'unmaskedContent')
        raster_type = _setup.shared('gui.casa.surface').RasterSurface

        def compositor(surface):
            return next(child for child in surface.property('frameLayer').childItems() if isinstance(child, raster_type))

        outer_raster, inner_raster, table_raster = map(compositor, (outer, inner, table))
        cells = set(walk(table.property('view')))
        self.assertGreater(len(cells), 100)
        self.assertEqual(len(outer_raster._watched & {plain_content, table_content, *cells}), 0)
        self.assertIn(plain_content, inner_raster._watched)
        self.assertEqual(len(inner_raster._watched & {table_content, *cells}), 0)
        self.assertEqual(len(table_raster._watched & {table_content, *cells}), 0)

        def check_pixels(*samples):
            # A parent may briefly have a previous image while a child grab is finishing.
            # Wait for the expected image, then verify it survives another rendered frame.
            def colors():
                image = capture(root)
                return [image.pixelColor(x, y).name() for x, y, _expected in samples]

            expected = [color for _x, _y, color in samples]
            until(lambda: colors() == expected)
            self.assertEqual(colors(), expected)

        check_pixels((42, 42, '#00ff00'), (490, 94, '#ff0000'))
        plain_content.setProperty('color', '#ffff00')
        check_pixels((42, 42, '#ffff00'))
        table_content.setProperty('color', '#0000ff')
        QMetaObject.invokeMethod(root, 'redrawTable')
        check_pixels((490, 94, '#0000ff'))
        table.setProperty('x', 5)
        check_pixels((490, 94, '#445566'), (445, 94, '#0000ff'))
        table.setProperty('width', 410)
        check_pixels((445, 94, '#445566'), (405, 94, '#0000ff'))
        table.setProperty('visible', False)
        check_pixels((405, 94, '#445566'))
        table_content.setProperty('color', '#ff00ff')
        QMetaObject.invokeMethod(root, 'redrawTable')
        table.setProperty('visible', True)
        check_pixels((405, 94, '#ff00ff'))

    def test_workbench_scenes_show_real_content_in_both_themes(self):
        rows = {row['id']: row for row in registry()}
        for name in ('workbench-file', 'workbench-settings', 'workbench-panel', 'workbench-dialog'):
            for theme in ('light', 'dark'):
                with self.subTest(scene=name, theme=theme):
                    results, api = render_row(rows[name], theme, ['top'])
                    self.assertEqual(len(results), 1)
                    self.assertTrue(results[0]['checks'])
                    self.assertIn(api, ('Software', 'Direct3D11', 'OpenGL'))

    def test_fractional_border_coverage_accounts_for_rounding(self):
        from PySide6.QtGui import QColor

        from ._surface_matrix import reference_coverage
        ink, base = QColor('#404040'), QColor('#2e232e')
        self.assertGreaterEqual(reference_coverage(QColor('#373137'), ink, base), .5)
        self.assertLess(reference_coverage(base, ink, base), .5)
        self.assertLess(reference_coverage(QColor('#332a33'), ink, base), .5)
        self.assertEqual(reference_coverage(QColor('cyan'), ink, base), 0)

    def test_matrix_releases_closed_windows(self):
        before = set(APP.allWindows())
        render_row(registry()[0], 'light', ['top'])
        self.assertEqual(set(APP.allWindows()) - before, set())

    def test_raster_teardown_does_not_leave_qml_null_reads(self):
        # Isolate direct C++ destruction: the binding's QMetaObject wrapper
        # cache must not affect subsequent engines in this test process.
        code = '''import sys
sys.path.insert(0, sys.argv[1])
import _setup
from shiboken6 import delete
from casa._surface_matrix import walk
from casa._surface_probe import APP, scene
from casa.test_core import messages
RasterSurface = _setup.shared('gui.casa.surface').RasterSurface
view, root, engine, component = scene(SOURCE)
with messages() as warnings:
    raster = next(item for item in walk(root) if isinstance(item, RasterSurface))
    delete(raster)
    APP.processEvents()
    assert warnings == [], warnings
view.close()
'''.replace('SOURCE', repr(SCROLL_SCENE))
        run = subprocess.run([sys.executable, '-c', code, str(_setup.ROOT / 'tests')],
                             capture_output=True, text=True, check=False, timeout=20)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_two_pages_do_not_compete_for_one_fade(self):
        source = '''import QtQuick
import Casa.Controls as C
Item { width:320; height:220; C.Card { anchors.fill:parent
    Row { anchors.fill:parent
        C.ScrollPage {objectName:"firstPage"; width:120; height:140; Rectangle{width:100;height:400;color:"magenta"}}
        C.ScrollPage {objectName:"secondPage"; width:120; height:140; Rectangle{width:100;height:400;color:"magenta"}}
    }
}}'''
        view, root, _engine, _component = scene(source)
        try:
            for name in ('firstPage', 'secondPage'):
                self.assertFalse(root.findChild(QObject, name).property('sharesSurface'))
                self.assertIsNotNone(root.findChild(QObject, name).property('fade'))
        finally:
            view.close()

    def test_nested_page_reuses_surface(self):
        view, root, _engine, _component = scene('''import QtQuick
import Casa.Controls as C
Item { width:300; height:240; C.Card { anchors.fill:parent
    C.ScrollPage { objectName:"page"; anchors.fill:parent
        Rectangle { objectName:"sharedContent"; width:100; height:600; color:"magenta" }
    }
}}''')
        try:
            page = root.findChild(QObject, 'page')
            self.assertTrue(page.property('sharesSurface'))
            self.assertEqual(capture(root).pixelColor(50, 50).name(), '#ff00ff')
            root.findChild(QObject, 'sharedContent').setProperty('color', 'cyan')
            until(lambda: capture(root).pixelColor(50, 50).name() == '#00ffff')
        finally:
            view.close()

    def test_opaque_child_is_clipped(self):
        view, root, _engine, _component = scene('''
import QtQuick
import Casa.Controls as C
Rectangle { width: 240; height: 180; color: "#126948"
    C.Card { x: 20; y: 20; width: 200; height: 140; bodyMargin: 0
        Rectangle { anchors.fill: parent; color: "magenta" }
    }
}''')
        try:
            image = capture(root)
            dpr = image.width() / root.width()
            for x, y in ((20, 20), (219, 20), (20, 159), (219, 159)):
                self.assertEqual(image.pixelColor(round(x*dpr), round(y*dpr)).name(), '#126948')
            self.assertEqual(image.pixelColor(round(120*dpr), round(90*dpr)).name(), '#ff00ff')
        finally:
            view.close()

    def test_mask_without_overflow(self):
        row = next(r for r in registry() if r['id'] == 'card')
        results, api = render_row(row, 'light', ['top', 'middle', 'bottom'])
        self.assertEqual(len(results), 3)
        self.assertTrue(all(not r['scroll'] and r['contentY'] is None for r in results))
        self.assertIn(api, ('Software', 'Direct3D11', 'OpenGL'))

    def test_scroll_keeps_frame(self):
        view, root, _engine, _component = scene(SCROLL_SCENE)
        try:
            surface = root.findChild(QObject, 'surface')
            scroll = root.findChild(QObject, 'viewport')
            for y in (0, 134, 268):
                scroll.setProperty('contentY', y)
                APP.processEvents()
                until(lambda surface=surface: surface.property('rasterReady'))
                image, reference = capture_pair(root, [surface])
                # Header, footer and the bar lane do not participate in fading.
                for point, expected in (((100, 32), '#1122dd'), ((100, 188), '#1122dd'), ((232, 100), '#11aadd')):
                    self.assertEqual(image.pixelColor(*point).name(), expected)
                self.assertEqual(len(verify_pixels(image, surface, root, reference)), 4)
        finally:
            view.close()

    def test_meridiana_shader_owns_fade_and_software_keeps_content_whole(self):
        directory = Path(_setup.shared('gui.casa.controls').__file__).parent / 'qml/Casa/Controls'
        self.assertIn('layer.effect', (directory / 'EdgeFades.qml').read_text())
        self.assertEqual((directory / 'Surface.qml').read_text().count('layer.effect:'), 1)
        # Meridiana's dissolve is the option since P1b3; the default shadow
        # is drawn without a shader (test_data_table).
        view, root, _engine, _component = scene(SCROLL_SCENE, {'theme': 'light', 'reducedMotion': True,
                                                               'edgeFades': 'dissolve'})
        try:
            surface = root.findChild(QObject, 'surface')
            scroll = root.findChild(QObject, 'viewport')
            self.assertIsNotNone(surface.property('fade'))
            scroll.setProperty('contentY', 100)
            APP.processEvents()
            until(lambda surface=surface: surface.property('rasterReady'))
            image = capture(root)
            self.assertEqual(image.pixelColor(100, 45).name(), '#ff00ff')
            self.assertEqual(image.pixelColor(100, 100).name(), '#ff00ff')
            self.assertEqual(image.pixelColor(20, 20).name(), '#126948')
        finally:
            view.close()

    def test_theme_scale_and_resize(self):
        from .test_core import messages
        with messages() as warnings:
            for theme in ('light', 'dark'):
                view, root, engine, _component = scene(SCROLL_SCENE, {'theme': theme, 'reducedMotion': True})
                try:
                    surface = root.findChild(QObject, 'surface')
                    radius = surface.property('radius')
                    engine._casa_theme_tokens.configure({'textSize': 'large', 'font': 'inter'})
                    root.setWidth(300)
                    root.setHeight(250)
                    view.resize(300, 250)
                    APP.processEvents()
                    until(lambda surface=surface: surface.property('rasterReady'))
                    self.assertEqual(surface.property('radius'), radius)
                    image, reference = capture_pair(root, [surface])
                    self.assertEqual(len(verify_pixels(image, surface, root, reference)), 4)
                finally:
                    view.close()
        self.assertEqual(warnings, [])

    def test_frame_cover_is_detected(self):
        view, root, engine, _component = scene(SCROLL_SCENE)
        try:
            surface = root.findChild(QObject, 'surface')
            cover = QQmlComponent(engine)
            cover.setData(b'import QtQuick; Rectangle { width:220; height:180; color:"magenta"; z:2000000 }', QUrl())
            item = cover.create()
            self.assertIsNotNone(item)
            item.setParentItem(surface)
            APP.processEvents()
            with self.assertRaises(AssertionError):
                verify_pixels(capture(root), surface, root)
        finally:
            view.close()

    def test_local_frame_gap_is_detected(self):
        view, root, engine, _component = scene(SCROLL_SCENE)
        try:
            surface = root.findChild(QObject, 'surface')
            cover = QQmlComponent(engine)
            cover.setData(b'import QtQuick; Rectangle { x:70; y:0; width:40; height:2; color:"magenta"; z:2000000 }', QUrl())
            item = cover.create()
            item.setParentItem(surface)
            APP.processEvents()
            image, reference = capture_pair(root, [surface])
            with self.assertRaises(AssertionError):
                verify_pixels(image, surface, root, reference)
        finally:
            view.close()

    def test_held_header_is_not_dissolved(self):
        source = SCROLL_SCENE.replace('C.EdgeFades { flickable:view }', '''
        Item { id: held; property real topInset:20; property real bottomInset:0
            property real topRoom:20; property real bottomRoom:20 }
        Rectangle { x:1; y:24; width:203; height:20; color:"#1122dd"; z:2 }
        C.EdgeFades { flickable:view; held:held }''')
        view, root, _engine, _component = scene(source)
        try:
            self.assertEqual(capture(root).pixelColor(100, 50).name(), '#1122dd')
        finally:
            view.close()

    def test_unframed_popup_keeps_opaque_content(self):
        source = '''import QtQuick
import Casa.Controls as C
Rectangle { width:300; height:240; color:"#126948"
    function prepare() { popup.open() }
    C.Popup { id:popup; x:30; y:30; width:200; height:140; framed:false
        Rectangle { objectName:"popupBody"; anchors.fill:parent; color:"magenta" }
    }
}'''
        view, root, _engine, _component = scene(source)
        try:
            body = root.findChild(QObject, 'popupBody')
            centre = body.mapToItem(view.contentItem(), body.boundingRect().center()).toPoint()
            image = capture(view.contentItem())
            self.assertEqual(image.pixelColor(centre).name(), '#ff00ff')
        finally:
            view.close()
