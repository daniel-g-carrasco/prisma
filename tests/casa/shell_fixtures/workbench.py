# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic host for the real Casa Workbench."""
from pathlib import Path

import _setup
from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent, QQmlEngine
from shiboken6 import delete

from .._surface_probe import APP, show_on_test_screen, until

FIXTURES = Path(__file__).parent


class WorkbenchFixture:
    def module(self, name):
        path = _setup.ROOT / 'src' / _setup.PACKAGE / 'gui/casa' / (name + '.py')
        assert path.exists(), 'K9a registry/controller missing: ' + name
        return _setup.shared('gui.casa.' + name)

    def make(self, *, service=None, memory=None, mode='native', options=None, extra_services=None, sections=(),
             pages=None, commands=None, context=None, window_size=None, shown=True, application_engine=False):
        """`pages` and `commands`: a host's own registries instead of the two synthetic pages and «Count».
        `context`: names a host page reads from the engine (a table's model, for instance). `shown=False`: the window
        made and nothing more, before its first turn of the events."""
        shell = self.module('shell')
        Page = self.module('pages').Page
        Command = self.module('commands').Command
        engine = QQmlApplicationEngine() if application_engine else QQmlEngine()
        for name, value in (context or {}).items():
            engine.rootContext().setContextProperty(name, value)
        controls = _setup.shared('gui.casa.controls')
        resources = _setup.shared('gui.casa.resources').Resources(Path(controls.__file__).parent)
        theme = controls.install_controls(engine, options, resources=resources, translate=resources.translator('it'))
        def preferences(values):
            theme.set_translator(resources.translator(values['language']))
            theme.configure(dict(values.get('appearance', {}), reducedMotion=values['reducedMotion']))
        controller = shell.ShellController(
            pages=pages if pages is not None else [
                Page('first', 'Pagina sintetica con una etichetta molto lunga / Long synthetic page label', QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))),
                Page('second', 'Altra pagina indipendente / Another independent page', QUrl.fromLocalFile(str(FIXTURES / 'page.qml')))],
            commands=commands if commands is not None else [Command('count', 'Count', 'Ctrl+K', True, False, lambda: self.calls.append('count'))],
            services={'files': service, 'load': memory.load if memory else dict,
                      'save': memory.save if memory else lambda value: None, 'preferences_changed': preferences,
                      **(extra_services or {})},
            sections=sections, decoration_mode=mode, parent=engine)
        component = None
        source = QUrl.fromLocalFile(str(FIXTURES / 'window.qml'))
        if application_engine:
            engine.setInitialProperties({'controller': controller})
            engine.load(source)
            (window,) = engine.rootObjects()
        else:
            component = QQmlComponent(engine, source)
            assert not component.isError(), [e.toString() for e in component.errors()]
            window = component.createWithInitialProperties({'controller': controller})
            assert window is not None, [e.toString() for e in component.errors()]
        controller.bind(window)
        if window_size is not None:
            window.resize(*window_size)
        self.windows.append((engine, component, controller, window, theme))
        if shown:
            show_on_test_screen(window)
            until(window.isExposed)
            APP.processEvents()
        return controller, window, theme

    def setUp(self):
        self.calls, self.windows = [], []

    def find(self, window, name):
        from .._surface_matrix import walk
        return next((item for item in walk(window.contentItem()) if item.objectName() == name), None)

    def tearDown(self):
        for engine, component, controller, window, _theme in self.windows:
            controller.close()
            window.hide()
            # These tests pump events without exec(), so DeferredDelete may
            # never run. Destroy the window while the QML context is alive.
            if component is not None:
                delete(window)
                delete(component)
            delete(engine)
        self.windows.clear()
        APP.processEvents()
