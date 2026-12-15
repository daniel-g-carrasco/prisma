# SPDX-License-Identifier: GPL-3.0-or-later
"""Offscreen capture helpers shared by the surface acceptance tests."""
import os
import time
from pathlib import Path

import _setup
from PySide6.QtCore import QCoreApplication, QEvent, QMetaObject, QUrl
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtQuick import QQuickView
from PySide6.QtWidgets import QApplication

APP = QApplication.instance() or QApplication([])
# what a test reads of a meta-object, never through item.metaObject() (tests/casa/test_meta_objects.py)
_lifetimes = _setup.shared('gui.casa.surface')
class_name = _lifetimes.class_name
read_meta_object = _lifetimes.read_meta_object


def has_property(obj, name):
    """Whether obj has the property name, read as the kit reads a meta-object."""
    return read_meta_object(obj, lambda meta: meta.indexOfProperty(name)) >= 0


_FRAMES = []
_SCREENS = []


def test_screen():
    """The screen the acceptance chose (tools/collaudo_scheda.py): by its name (CASA_TEST_SCREEN), which does not depend
    on the order Windows gives the screens, else by its index (MERIDIANA_TEST_SCREEN); None when none is asked. The
    main screen only with its owner's leave (CASA_ALLOW_PRIMARY=1, the tool's --allow-primary)."""
    name, index = os.environ.get('CASA_TEST_SCREEN'), os.environ.get('MERIDIANA_TEST_SCREEN')
    if APP.platformName() == 'offscreen' or (name is None and index is None):
        return None
    screens = APP.screens()
    screen = next((s for s in screens if s.name() == name), None) if name else None
    if screen is None and index is not None and 0 <= int(index) < len(screens):
        screen = screens[int(index)]
    if screen is None:
        raise RuntimeError('Requested test screen is unavailable; no window was shown')
    if screen == APP.primaryScreen() and os.environ.get('CASA_ALLOW_PRIMARY') != '1':
        raise RuntimeError('Visible tests require a secondary screen, or the main one with its owner\'s leave')
    return screen


def place_on_screen(view, screen):
    """On `screen`, at its right edge and 40 px from its top, inside its free area as far as the window allows: Windows
    left alone puts a window where it likes, on another screen too (21/11/2026: the main screen chosen, the windows
    opened on the second one, too small for them, and no scene became ready)."""
    view.setScreen(screen)
    area = screen.availableGeometry()
    x = max(area.left(), area.right() - view.width() + 1)
    y = area.top() + 40 if view.height() + 40 <= area.height() else area.top()
    view.setPosition(x, y)


def _screen_line():
    return _SCREENS[0] + chr(10) if _SCREENS else ''


def _note_screen(view):
    """The screen a window shows on, written as words at once (at the exit Qt has already deleted the screens)."""
    if _SCREENS or not view.isVisible():
        return
    s = view.screen()
    size = s.size()
    _SCREENS.append(f'screen {s.name()}|{size.width()}|{size.height()}|{s.devicePixelRatio()}|{int(s == APP.primaryScreen())}')


def _log_frames(view):
    """tools/collaudo_scheda.py: the time of every frame of the visible windows, written when the process ends."""
    path = os.environ.get('CASA_FRAMES_LOG')
    if not path:
        return
    if not _FRAMES:
        import atexit
        _FRAMES.append(time.monotonic())
        # the first line says where the windows were: the acceptance refuses a scene that ran offscreen
        # and the screen the first window opened on, with its size and scale
        atexit.register(lambda: Path(path).write_text('platform ' + APP.platformName() + chr(10) + _screen_line() + chr(10).join(map(str, _FRAMES[1:])) + chr(10), encoding='utf8'))
    view.frameSwapped.connect(lambda: _FRAMES.append(time.monotonic()))
    # the screen it shows on, once shown (Windows may move it)
    view.visibleChanged.connect(lambda _shown: _note_screen(view))
    _note_screen(view)


def show_on_test_screen(view):
    """Place authorized native windows before showing: on the screen the acceptance named, the main one only with its
    owner's leave."""
    if os.environ.get('CASA_BENCH_GPU') == '1':
        config = view.graphicsConfiguration()
        config.setTimestamps(True)
        view.setGraphicsConfiguration(config)
    screen = test_screen()
    if screen is not None:
        place_on_screen(view, screen)
        if screen != APP.primaryScreen():
            # never on the main screen without its owner's leave, even if Windows moves the window there
            view.screenChanged.connect(lambda active: view.hide() if active == APP.primaryScreen() else None)
    _log_frames(view)
    if os.environ.get('CASA_COLLAUDO') == '1':
        # the acceptance's windows over the others and active: another program in front (21/11/2026, «Sicurezza di
        # Windows» on the Dell) took the photos and the focus, and the popups closed or never answered
        from PySide6.QtCore import Qt
        if os.environ.get('CASA_NO_ACTIVATE') == '1':
            view.setFlag(Qt.WindowType.WindowDoesNotAcceptFocus, True)
            view.show()
            return
        # with an explicit flag Windows draws only what the flags say: the frame's own hints with it (21/11/2026)
        for hint in (Qt.WindowType.WindowStaysOnTopHint, Qt.WindowType.WindowTitleHint, Qt.WindowType.WindowSystemMenuHint,
                     Qt.WindowType.WindowMinMaxButtonsHint, Qt.WindowType.WindowCloseButtonHint):
            view.setFlag(hint, True)
        view.show()
        view.raise_()
        view.requestActivate()
        return
    view.show()


def until(predicate, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        APP.processEvents()
        if predicate():
            return
    raise AssertionError('Qt rendering/layout did not become ready')


class SceneView(QQuickView):
    """The window of a test scene. Its root is made apart from it (component.create(), an object Python owns), so the
    two die in whatever order Python frees them. What the scene asked to delete while it lived (destroy() on a popup,
    a Loader turned off) is deleted later, and processEvents(), which the tests turn the events with, does not run
    those deletions: they came at the first real turn of the events of some later test, when this window was long
    gone, and a popup deleted after its window takes the process down (~QQuickPopup detaches its item from a window
    that is not there; 27/11/2026, the Qt suite fell in whatever test first called QTest.qWait after
    test_surface_life). close() runs them while the window is still there."""

    def close(self):
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        return super().close()


def scene(source, options=None):
    controls = _setup.shared('gui.casa.controls')
    resources = _setup.shared('gui.casa.resources')
    engine = QQmlEngine()
    controls.install_controls(engine, options or {'theme': 'light', 'reducedMotion': True},
                              resources=resources.Resources(Path(controls.__file__).parent),
                              translate=str)
    component = QQmlComponent(engine)
    component.setData(source.encode(), QUrl())
    assert not component.isError(), [e.toString() for e in component.errors()]
    root = component.create()
    assert root is not None, [e.toString() for e in component.errors()]
    if root.property('dataTableFixture'):
        from .table_fixtures import SyntheticModel, columns
        model = SyntheticModel(parent=root)
        controller = _setup.shared('gui.casa.columns').ColumnsController(root)
        controller.configure(columns())
        state = _setup.shared('gui.casa.table_state').TableState(root)
        root.setProperty('fixtureModel', model)
        root.setProperty('fixtureColumns', controller)
        root.setProperty('fixtureState', state)
        root._table_fixture = (model, controller, state)
    view = SceneView(engine, None)
    view.setContent(QUrl(), component, root)
    view.resize(int(root.width()), int(root.height()))
    show_on_test_screen(view)
    until(view.isExposed)
    if read_meta_object(root, lambda meta: meta.indexOfMethod('prepare()')) >= 0:
        QMetaObject.invokeMethod(root, 'prepare')
    def ready(item):
        if not item.isVisible():
            return True
        revision = item.property('rasterRevision')
        if revision is not None and not item.property('rasterReady'):
            return False
        return all(ready(child) for child in item.childItems())
    until(lambda: ready(view.contentItem()))
    if root.property('testedSurface'):
        until(lambda: root.property('testedSurface').property('rasterReady'))
    return view, root, engine, component


def capture(item):
    result = item.grabToImage()
    assert result is not None
    ready = []
    result.ready.connect(lambda: ready.append(True))
    until(lambda: ready)
    image = result.image()
    assert not image.isNull()
    # on a real window at a scale above 1 the picture has the device's pixels: the tests read logical ones
    if image.width() > round(item.width()) + 1:
        from PySide6.QtCore import Qt
        image = image.scaled(round(item.width()), round(item.height()), Qt.AspectRatioMode.IgnoreAspectRatio,
                             Qt.TransformationMode.FastTransformation)
    return image
