# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic scene registry and physical-pixel assertions for command G."""
import json
import math
from pathlib import Path

from PySide6.QtCore import QObject, QPointF, QUrl
from PySide6.QtGui import QColor, QImage, QPainter
from shiboken6 import delete, isValid

from ._surface_probe import APP, capture, scene, until

DIRECTORY = Path(__file__).parent
KINDS = {'card', 'table', 'data-table', 'list', 'tree', 'dialog', 'popup', 'menu', 'combo', 'scrollpage', 'panelpage', 'infogroup'}
WORKBENCH_VIEWS = {'file', 'settings', 'panel', 'dialog'}


def registry(path=None):
    rows = json.loads(Path(path or DIRECTORY / 'surface_scenes.json').read_text(encoding='utf8'))
    assert isinstance(rows, list) and len(rows) >= 12, 'incomplete surface inventory'
    assert {r['id'] for r in rows} >= KINDS, 'missing container scene'
    assert {r.get('workbench') for r in rows} >= WORKBENCH_VIEWS, 'missing Workbench scene'
    ids = set()
    for row in rows:
        assert row['id'] not in ids, 'duplicate scene'
        ids.add(row['id'])
        if 'workbench' in row:
            assert set(row) == {'id', 'workbench', 'visibleObjects'}
            assert row['workbench'] in WORKBENCH_VIEWS and row['id'] == 'workbench-' + row['workbench']
            names = row['visibleObjects']
            assert isinstance(names, list) and names and all(isinstance(name, str) and name for name in names)
            assert len(set(names)) == len(names)
            continue
        assert set(row) == {'id', 'qml', 'surfaceIds', 'scrollObjectName'}
        path = Path(row['qml'])
        assert not path.is_absolute() and '..' not in path.parts
        assert (DIRECTORY / 'surface_fixtures' / path).is_file(), f'missing scene: {path}'
        assert isinstance(row['surfaceIds'], list) and row['surfaceIds']
        assert len(set(row['surfaceIds'])) == len(row['surfaceIds'])
        assert row['scrollObjectName'] is None or isinstance(row['scrollObjectName'], str)
    return rows


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def distance(a, b):
    return max(abs(a.red()-b.red()), abs(a.green()-b.green()), abs(a.blue()-b.blue()))


def ink_coverage(color, ink, background):
    # Antialiased pixels are a convex mixture of the known background,
    # magenta content and frame ink. Solve the two weights and check RGB
    # residual <= 3/255. This tests ink presence rather than relaxing its hue.
    rgb = lambda c: (c.red(), c.green(), c.blue())
    base, target, frame, content = map(rgb, (background, color, ink, QColor('magenta')))
    a = [x-y for x, y in zip(frame, base)]
    b = [x-y for x, y in zip(content, base)]
    c = [x-y for x, y in zip(target, base)]
    dot = lambda x, y: sum(u*v for u, v in zip(x, y))
    aa, ab, bb = dot(a, a), dot(a, b), dot(b, b)
    determinant = aa*bb-ab*ab
    if determinant <= 0:
        return 0
    u = (dot(a, c)*bb-dot(b, c)*ab)/determinant
    v = (dot(b, c)*aa-dot(a, c)*ab)/determinant
    residual = max(abs(z-u*x-v*y) for x, y, z in zip(a, b, c))
    return u if residual <= 3 and u >= -.02 and v >= -.02 and u+v <= 1.02 else 0


def capture_pair(window_item, surfaces):
    for surface in surfaces:
        surface.setProperty('frameVisible', False)
    APP.processEvents()
    reference = capture(window_item)
    for surface in surfaces:
        surface.setProperty('frameVisible', True)
    APP.processEvents()
    return capture(window_item), reference


def reference_coverage(sample, ink, base):
    """Largest alpha consistent with two RGB8 captures, within one code value.

    Rounding each capture contributes at most half a code value. Intersect
    the three channel intervals instead of rejecting a half-covered pixel
    whose least-squares estimate rounds just below 0.5 on a dark fade.
    """
    lower, upper = 0.0, 1.0
    for channel in ('red', 'green', 'blue'):
        delta = getattr(ink, channel)()-getattr(base, channel)()
        observed = getattr(sample, channel)()-getattr(base, channel)()
        if delta == 0:
            if abs(observed) > 1:
                return 0
            continue
        a, b = sorted(((observed-1)/delta, (observed+1)/delta))
        lower, upper = max(lower, a), min(upper, b)
    return upper if lower <= upper else 0


def verify_pixels(image, surface, window_item, reference=None):
    assert not image.isNull(), 'empty capture'
    origin = surface.mapToItem(window_item, QPointF(0, 0))
    dpr = image.width() / window_item.width()
    assert dpr > 0 and image.height() > 0
    w, h, r = surface.width(), surface.height(), surface.property('radius')
    assert w > 2*r and h > 2*r and r >= 3, 'empty or unrounded surface'
    background = QColor('#126948')
    ink = surface.property('frameInk')
    observations = []

    def pixel(x, y):
        px = min(image.width()-1, max(0, int((origin.x()+x)*dpr)))
        py = min(image.height()-1, max(0, int((origin.y()+y)*dpr)))
        return image.pixelColor(px, py)

    def coverage(x, y):
        if reference is None:
            return ink_coverage(pixel(x, y), ink, background)
        px = min(image.width()-1, max(0, int((origin.x()+x)*dpr)))
        py = min(image.height()-1, max(0, int((origin.y()+y)*dpr)))
        base = reference.pixelColor(px, py)
        sample = image.pixelColor(px, py)
        if distance(ink, base) < 3:
            return 0
        return reference_coverage(sample, ink, base)

    # Interior away from the synthetic text. Empty/transparent captures fail here.
    assert any(distance(pixel(w*x, h*y), QColor('magenta')) <= 2
               for x, y in ((.23, .5), (.7, .45), (.4, .7))), 'opaque interior missing'
    for corner, sx, sy in (('tl', 1, 1), ('tr', -1, 1), ('bl', 1, -1), ('br', -1, -1)):
        def at(x, y, sx=sx, sy=sy):
            return pixel(x if sx > 0 else w-x, y if sy > 0 else h-y)
        # One physical pixel in the exterior, away from the antialiased arc.
        exterior = at(.25/dpr, .25/dpr)
        assert exterior == background, f'{surface.property("surfaceId")} {corner}: exterior {exterior.name()}'
        assert at(r+3, r+3).alpha() == 255, f'{corner}: transparent interior'
        if surface.property('frameThickness') > 0:
            # A pen can straddle two physical pixels. Search +/- one physical
            # pixel and demand at least half coverage by the correct frame ink.
            radius = r - surface.property('frameThickness')*.5
            steps = max(1, math.ceil(radius*math.pi*.5*dpr))
            for step in range(steps+1):
                angle = step*math.pi*.5/steps
                x, y = r-radius*math.cos(angle), r-radius*math.sin(angle)
                colors = [at(x+dx/dpr, y+dy/dpr) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
                points = [(x+dx/dpr, y+dy/dpr) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
                weights = [coverage(px if sx > 0 else w-px, py if sy > 0 else h-py) for px, py in points]
                assert max(weights) >= .5, (
                    f'{surface.property("surfaceId")} {corner}: interrupted frame at {angle}, '
                    f'ink={ink.name()}, samples={[c.name() for c in colors]}')
        observations.append({'corner': corner, 'outside': exterior.name(), 'interior': True, 'frame': True})
    if surface.property('frameThickness') > 0:
        inset = surface.property('frameThickness')*.5
        # Check every physical pixel of each straight side too: intact corners
        # alone cannot reveal a child covering the middle of the outline.
        for edge, length in (('top', w), ('bottom', w), ('left', h), ('right', h)):
            for index in range(math.ceil(r*dpr), math.floor((length-r)*dpr)):
                position = (index+.5)/dpr
                if edge in ('top', 'bottom'):
                    x, y = position, inset if edge == 'top' else h-inset
                    weights = [coverage(x, y+delta/dpr) for delta in (-1, 0, 1)]
                else:
                    x, y = inset if edge == 'left' else w-inset, position
                    weights = [coverage(x+delta/dpr, y) for delta in (-1, 0, 1)]
                assert max(weights) >= .5, f'{surface.property("surfaceId")}: interrupted {edge} frame at {position}'
    return observations


def render_workbench(row, theme, output):
    from .shell_fixtures.services import Documents, Memory
    from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

    fixture = WorkbenchFixture()
    fixture.setUp()
    view = row['workbench']
    panel_source = QUrl.fromLocalFile(str(FIXTURES / 'panel.qml'))
    memory = Memory()
    memory.data.update(appearance={'theme': theme}, reducedMotion=True)
    try:
        controller, window, _theme = fixture.make(
            service=Documents(), memory=memory,
            extra_services={
                'panels': [{'id': 'project', 'title': 'Project', 'source': panel_source}],
                'recent': [{'title': 'Synthetic document', 'path': 'synthetic.json'}],
            })
        if view in ('file', 'settings'):
            controller.show_view(view)
            veil = fixture.find(window, 'fileTransition')
            if APP.platformName() == 'offscreen':
                # The copied veil advances on frameSwapped, which can stop on
                # QPA offscreen. These scenes cover the page after the fade.
                assert veil.setProperty('running', False)
            else:
                until(lambda: not veil.property('running'))
        elif view == 'panel':
            panel = fixture.find(window, 'leftPanel')
            assert panel.isVisible()
            window.runCommand('panel_project')
            until(lambda: not panel.isVisible())
            window.runCommand('panel_project')
        else:
            controller.dialogs.register('message', lambda: {
                'title': 'Synthetic message', 'message': 'The synthetic operation is complete.',
            })
            assert controller.dialogs.open('message')
            dialog = window.findChild(QObject, 'shellCommandDialog')
            until(lambda: dialog.property('opened'))
        names = row['visibleObjects']

        def visible():
            items = [item for item in walk(window.contentItem()) if item.isVisible()]
            return (set(names) <= {item.objectName() for item in items if item.width() > 0 and item.height() > 0}
                    and all(item.property('rasterReady') is not False for item in items))

        try:
            until(visible)
        except AssertionError as error:
            raise AssertionError(f'{row["id"]}: expected settled and visible {names}') from error
        image = capture(window.contentItem())
        assert len({image.pixelColor(x, y).rgba() for x in range(0, image.width(), 16)
                    for y in range(0, image.height(), 16)}) > 4, f'{row["id"]}: blank frame'
        if output:
            folder = Path(output)
            folder.mkdir(parents=True, exist_ok=True)
            # The content readback excludes ApplicationWindow.color.
            frame = QImage(image.size(), QImage.Format.Format_RGB32)
            frame.fill(window.color())
            image.setDevicePixelRatio(1)
            with QPainter(frame) as painter:
                painter.drawImage(0, 0, image)
            assert frame.save(str(folder / f'{row["id"]}-{theme}.png'))
        return [{'scene': row['id'], 'theme': theme, 'dpr': window.effectiveDevicePixelRatio(),
                 'observations': [], 'checks': names}], window.rendererInterface().graphicsApi().name
    finally:
        fixture.tearDown()


def render_row(row, theme, positions, output=None):
    if 'workbench' in row:
        return render_workbench(row, theme, output)
    source = (DIRECTORY / 'surface_fixtures' / row['qml']).read_text(encoding='utf8')
    view, _root, _engine, _component = scene(source, {'theme': theme, 'reducedMotion': True})
    results = []
    try:
        window_item = view.contentItem()
        surfaces = {item.property('surfaceId'): item for item in walk(window_item)
                    if item.property('surfaceId')}
        assert set(surfaces) == set(row['surfaceIds']), f'{row["id"]}: surface inventory mismatch'
        scroll = next((item for item in walk(window_item) if item.objectName() == row['scrollObjectName']), None)
        assert row['scrollObjectName'] is None or scroll is not None, f'{row["id"]}: scroll object missing'
        for position in positions:
            if scroll is not None:
                maximum = max(0, scroll.property('contentHeight')-scroll.height())
                origin = scroll.property('originY') or 0
                scroll.setProperty('contentY', origin + maximum * {'top': 0, 'middle': .5, 'bottom': 1}[position])
            APP.processEvents()
            for surface in surfaces.values():
                until(lambda surface=surface: surface.property('rasterReady'))
            image, reference = capture_pair(window_item, list(surfaces.values()))
            for surface_id, surface in surfaces.items():
                observations = verify_pixels(image, surface, window_item, reference)
                results.append({'scene': row['id'], 'surface': surface_id, 'theme': theme,
                                'position': position, 'scroll': scroll is not None,
                                'contentY': scroll.property('contentY') if scroll else None,
                                'dpr': view.effectiveDevicePixelRatio(), 'observations': observations})
            if output:
                folder = Path(output)
                folder.mkdir(parents=True, exist_ok=True)
                assert image.save(str(folder / f'{row["id"]}-{theme}-{position}.png'))
        return results, view.rendererInterface().graphicsApi().name
    finally:
        view.close()
        delete(view)
        if isValid(_component):
            delete(_component)
        if isValid(_engine):
            delete(_engine)
        APP.processEvents()
