# SPDX-License-Identifier: GPL-3.0-or-later
"""Window-scoped composition root, independent of any document domain."""
from copy import deepcopy

from PySide6.QtCore import Property, QObject, QRect, Qt, Signal, Slot
from PySide6.QtGui import QGuiApplication

from .alt import AltTap
from .dialogs import DialogsController, rectangle
from .files import FilesController
from .pages import indexed
from .parts import Parts
from .scaffold import Scaffold
from .settings import Section, SettingsController
from .window_frame import FrameTheme, WindowFrame


class ShellController(QObject):
    changed = Signal()
    closed = Signal()
    closeAsked = Signal()
    preloadInteraction = Signal(bool)

    def __init__(self, pages=(), commands=(), services=None, initial_state=None,
                 *, factories=(), sections=(), decoration_mode='native', parent=None):
        super().__init__(parent)
        self._pages, self._commands = indexed(pages), indexed(commands)
        self._page_incubation = None
        self._preload_enabled = any(page.preload and page.enabled for page in self._pages.values())
        for command in self._commands.values():
            if command.parent() is not None:
                raise ValueError('Commands must belong to one window')
            command.setParent(self)
        for command in self._commands.values():
            for other in command.more:
                if other == command.id or other not in self._commands:
                    raise ValueError('Unknown command in more of ' + command.id + ': ' + str(other))
        self._current = next((key for key, page in self._pages.items() if page.enabled), '')
        # pages the open document has not (set_page_shown): out of the tabs, their numbers taken by the others
        self._hidden = set()
        self._view, self._closed, self._closing_save = 'pages', False, False
        self.window, self._initial = None, deepcopy(initial_state or {})
        self._shown_states = Qt.WindowState.WindowNoState   # maximized or full screen before a minimizing
        services = services or {}
        self._panels = {}
        self._panel_layouts = {}
        for panel in services.get('panels', ()):
            key = panel.get('id')
            if not key or key in self._panels:
                raise ValueError('Empty or duplicate panel: ' + str(key))
            self._panels[key] = dict(panel)
            self._panel_layouts[key] = {'zone': panel.get('zone', 'right'), 'geometry': [20, 20, 300, 300]}
        self.files = FilesController(services.get('files'), recent=services.get('recent', ()),
                                     sections=services.get('file_sections', ()), recovery=services.get('recovery'), parent=self)
        policy = services.get('memory_policy')
        if policy is not None:
            sections = [*sections, Section('performance', services.get('translate', str)('Performance'))]
        self.settings = SettingsController(services.get('load', dict), services.get('save', lambda v: None),
                                           sections, self, memory_policy=policy)
        self._preferences_changed = services.get('preferences_changed')
        if self._preferences_changed:
            self.settings.changed.connect(self._apply_preferences)
            self._apply_preferences()
        self.dialogs = DialogsController(self)
        self.frame = WindowFrame(decoration_mode=decoration_mode, parent=self)
        self.parts = Parts(self, factories)
        self.files.finished.connect(self._file_finished)
        self.dialogs.register('close', lambda: {'title': 'Save changes?'})
        self._scaffold = Scaffold(self, services)
        self._assistant_review = self._assistant = None
        self._message = {}

    pages = Property('QVariantList', lambda self: [{'id': p.id, 'title': p.title, 'source': p.source, 'enabled': p.enabled,
                                                    'reason': p.reason, 'numbered': p.numbered, 'framed': p.framed, 'flush': p.flush,
                                                    'preload': p.preload} for p in self._pages.values()], constant=True)
    preloadEnabled = Property(bool, lambda self: self._preload_enabled, constant=True)
    commands = Property('QVariantList', lambda self: list(self._commands.values()), constant=True)
    currentPage = Property(str, lambda self: self._current, notify=changed)
    activeView = Property(str, lambda self: self._view, notify=changed)
    isClosed = Property(bool, lambda self: self._closed, notify=changed)
    fileController = Property(QObject, lambda self: self.files, constant=True)
    settingsController = Property(QObject, lambda self: self.settings, constant=True)
    dialogController = Property(QObject, lambda self: self.dialogs, constant=True)
    frameController = Property(QObject, lambda self: self.frame, constant=True)
    partProperties = Property('QVariantMap', lambda self: dict(self.parts.properties), constant=True)
    panels = Property('QVariantList', lambda self: [dict(p, **self._panel_layouts[key]) for key, p in self._panels.items()], notify=changed)
    scaffold = Property(QObject, lambda self: self._scaffold, constant=True)
    assistantChanged = Signal()
    # the assistant's request the DialogLayer shows (mcp_review.WindowReview), given by the link (mcp_link.py)
    assistantReview = Property(QObject, lambda self: self._assistant_review, notify=changed)
    # the sign of a trusted session in the status bar (review B3)
    assistantTrusted = Property(bool, lambda self: bool(self._assistant and self._assistant.trusted),
                                notify=assistantChanged)
    assistantTip = Property(str, lambda self: self._assistant.command.tip if self._assistant else '',
                            notify=assistantChanged)

    def use_review(self, review):
        self._assistant_review = review
        self.changed.emit()

    def use_assistant(self, link):
        """The window's assistant link: its request in the DialogLayer, its trust in the status bar."""
        self._assistant = link
        link.changed.connect(self.assistantChanged)
        self.use_review(link.review)

    @Slot()
    def endAssistantTrust(self):
        if self._assistant is not None:
            self._assistant.end_trust()

    def tell(self, title, text, actions=()):
        """A sentence in a window of its own, with the actions it offers besides Close: [{'text', 'run'}], one closes
        the window and runs (Quotario's tell, 27/11/2026). The window is the dialog `message`: registered here at the
        first use, unless the host registered its own (then the host shows its messages and does not call tell)."""
        if self._closed:
            return
        if not self.dialogs.registered('message'):
            self.dialogs.register('message', lambda: dict(self._message))
        self._message = {'title': title, 'message': text, 'actions': list(actions)}
        self.dialogs.open('message')

    @Slot(result=bool)
    def preparePreload(self):
        from PySide6.QtQml import QQmlEngine

        return not self._closed and isinstance(self.parent(), QQmlEngine)

    @Slot(result=bool)
    @Slot(bool, result=bool)
    def resumePreload(self, priority=False):
        if not self.preparePreload():
            return False
        engine = self.parent()
        if self._page_incubation is None and engine.incubationController() is None:
            self._page_incubation = _PageIncubation(engine, self)
        if self._page_incubation is not None:
            self._page_incubation.resume(priority)
        return True

    @Slot(result=bool)
    def pausePreload(self):
        # Only Casa's controller can park the engine queue. A shared
        # controller must keep serving the host's other incubators.
        return self._page_incubation is not None and self._page_incubation.pause()

    @Property(int)
    def preload_steps(self):
        return self._page_incubation.steps if self._page_incubation else 0

    @property
    def longest_preload_step_ms(self):
        return self._page_incubation.longest_step_ns / 1_000_000 if self._page_incubation else 0

    @Slot(str, str, 'QVariantList')
    def set_panel_layout(self, key, zone, geometry):
        if key not in self._panels or zone not in ('left', 'right', 'bottom', 'floating'):
            return
        bounds = [0, 0, self.window.width(), self.window.height()] if self.window else [0, 0, 1000, 700]
        valid = rectangle(geometry, bounds)
        if valid:
            self._panel_layouts[key] = {'zone': zone, 'geometry': valid}
            self.changed.emit()

    @Slot(str, result=QObject)
    def command(self, command_id):
        return self._commands.get(command_id)

    def _apply_preferences(self):
        self._preferences_changed(self.settings.values)

    @Slot(str, bool, result=bool)
    def set_page_shown(self, key, shown):
        """A page that comes and goes with the document (Daniel 21/11/2026: Quotario's «Contabilità» only for a SAL): its
        tab and its number go, the others count again; the current page, hidden, gives way to the first page shown."""
        if key not in self._pages or (key not in self._hidden) == shown:
            return False
        if shown:
            self._hidden.discard(key)
        else:
            self._hidden.add(key)
            if self._current == key:
                self._current = next((k for k, p in self._pages.items() if p.enabled and k not in self._hidden), '')
        self.changed.emit()
        self._scaffold.catalogChanged.emit()
        return True

    pagesShown = Property('QVariantList', lambda self: [k for k in self._pages if k not in self._hidden], notify=changed)

    @Slot(str, result=bool)
    def select_page(self, key):
        if self._closed or key not in self._pages or not self._pages[key].enabled or key in self._hidden:
            return False
        self._current, self._view = key, 'pages'
        self.changed.emit()
        return True

    @Slot(str)
    def show_view(self, key):
        if not self._closed and key in ('pages', 'file', 'settings'):
            self._view = key
            self.changed.emit()

    def show_settings(self, section):
        """The settings open on a section of the app (`sections`), as Meridiana's «Profile» opens its «Report»."""
        self.show_view('settings')
        if not self._closed and self._scaffold is not None:
            self._scaffold.filePage.selectSection('preferences:' + section)

    @Slot(str, result=bool)
    def trigger(self, command_id):
        command = self._commands.get(command_id)
        return bool(not self._closed and command and command.trigger())

    def bind(self, window):
        if self.window is not None:
            if self.window is not window:
                raise ValueError('Shell already bound to another window')
            return
        self.window = window
        self._remember_window_state()
        window.windowStateChanged.connect(self._remember_window_state)
        from PySide6.QtCore import Q_ARG, QMetaObject
        self._alt_tap = AltTap(window, self)
        if self._preload_enabled:
            self._alt_tap.interaction.connect(self.preloadInteraction)
        self._alt_tap.tapped.connect(lambda: QMetaObject.invokeMethod(window, 'altTapped'))
        window.setProperty('altFilter', True)        # the tap is the filter's alone (Workbench.altReleased)
        self._alt_tap.held.connect(lambda down: QMetaObject.invokeMethod(window, 'setAltHeld', Q_ARG('QVariant', down)))
        self._alt_tap.pressed.connect(lambda x, y: QMetaObject.invokeMethod(window, 'pointerPressedAt', Q_ARG('QVariant', x), Q_ARG('QVariant', y)))
        self.frame.bind(window)
        # the system's title bar in the theme's background, light or dark (window_frame.FrameTheme, as Meridiana)
        # services['help']: the texts of the «?» of this window's fields and sections (scaffold.HelpBook)
        if self._scaffold.services.get('help'):
            from PySide6.QtQml import QQmlEngine

            from .scaffold import HelpBook
            self._help_book = HelpBook(self._scaffold.services['help'], self)
            # the engine is the controller's parent (the hosts make it so): a wrapper of the window's engine asked here
            # was Python's, and took the engine and the window with it when it went
            engine = self.parent()
            if isinstance(engine, QQmlEngine):
                engine.rootContext().setContextProperty('helpBook', self._help_book)
        theme = self._scaffold.services.get('theme_tokens')
        if theme is not None and getattr(self, '_frame_theme', None) is None:
            self._frame_theme = FrameTheme(theme, self)
        window.setProperty('toolbarMode', 'under')
        self.parts.bind(window)
        self.restore_layout(self._initial or self.settings.values.get('layout', {}))

    @Slot(result='QVariantMap')
    def capture_layout(self):
        geometry = self.window.geometry().getRect() if self.window else (0, 0, 1000, 700)
        state = {'version': 1, 'page': self._current, 'geometry': list(geometry),
                'dialogs': self.dialogs.geometries, 'panels': deepcopy(self._panel_layouts)}
        if self.window and hasattr(self.window, 'savedLayout'):
            state['workbench'] = self.window.savedLayout().toVariant()
        return state

    @Slot('QVariantMap')
    def restore_layout(self, state):
        if not isinstance(state, dict):
            return
        self.select_page(state.get('page', self._current))
        if self.window:
            screens = QGuiApplication.screens()
            screen = next((s for s in screens if s.name() == state.get('screen')), QGuiApplication.primaryScreen())
            if screen:
                valid = rectangle(state.get('geometry'), screen.availableGeometry().getRect())
                if valid:
                    self.window.setGeometry(QRect(*(round(v) for v in valid)))
            self.dialogs.bounds = [0, 0, self.window.width(), self.window.height()]
        self.dialogs.restore(state.get('dialogs', {}))
        if self.window and state.get('workbench') and hasattr(self.window, 'restoreLayout'):
            self.window.restoreLayout(state['workbench'])
        panels = state.get('panels', {})
        if isinstance(panels, dict):
            for key, value in panels.items():
                if isinstance(value, dict):
                    self.set_panel_layout(key, value.get('zone'), value.get('geometry'))

    def _remember_window_state(self, _state=None):
        states = self.window.windowStates() if self.window is not None else Qt.WindowState.WindowNoState
        if not states & Qt.WindowState.WindowMinimized:
            self._shown_states = states & (Qt.WindowState.WindowMaximized | Qt.WindowState.WindowFullScreen)

    @Slot()
    def bring_forward(self):
        """The window in front, as it was before it was minimized (normal, maximized or full screen).

        A minimized window closed from the taskbar with changes asks there (27/11/2026, Daniel: the closing was
        stopped and nothing came). Windows keeps the maximized bit while minimized; offscreen and X11 drop it."""
        window = self.window
        if window is None or self._closed:
            return
        states = window.windowStates()
        if states & Qt.WindowState.WindowMinimized:
            window.setWindowStates((states & ~Qt.WindowState.WindowMinimized) | self._shown_states)
        window.raise_()
        window.requestActivate()

    @Slot(result=bool)
    def request_close(self):
        if self._closed:
            return True
        if self.files.busy:
            self.bring_forward()        # «Save as» or a saving is there: shown, nothing more asked
            return False
        if self.files.dirty:
            self.bring_forward()
            if self.dialogs.current != 'close':     # a second close while the question is open asks nothing more
                self.dialogs.open('close')
                self.closeAsked.emit()
            return False
        self.close()                    # without changes at once, also minimized: the window does not come back
        return True

    @Slot(str, str, result=bool)
    def resolve_close(self, choice, path=''):
        if self._closed:
            return True
        if self.files.busy:
            return False
        if choice == 'discard':
            self.close()
        elif choice == 'save':
            self._closing_save = True
            if not self.files.request('save', path):
                self._closing_save = False
        elif choice == 'cancel':
            self._closing_save = False
            self.dialogs.dismiss()
        return self._closed

    def _file_finished(self, status, message):
        pending, self._closing_save = self._closing_save, False
        if pending and status == 'success' and not self.files.dirty:
            self.close()
        elif pending and self.dialogs.current == 'close':
            # the saving of the closing cancelled (also in «Save as») or failed: the document stays open with its
            # changes, and the next closing asks again
            self.dialogs.dismiss()

    @Slot()
    def close(self):
        if self._closed:
            return
        self._closed = True
        self.pausePreload()
        if self.window is not None and getattr(self, '_alt_tap', None) is not None:
            # A window being destroyed still sends focus events: its Alt filter must not answer them any more
            self.window.removeEventFilter(self._alt_tap)
        self.files.close()
        self.frame.close()
        if getattr(self, '_frame_theme', None) is not None:
            try:
                QGuiApplication.instance().focusWindowChanged.disconnect(self._frame_theme._focused)
            except (RuntimeError, TypeError):
                pass
        try:
            self.parts.close()
        finally:
            self.dialogs.dismiss()
            self.changed.emit()
            self.closed.emit()


class _PageIncubation:
    """Give hidden page construction short turns on the GUI thread."""

    def __init__(self, engine, parent):
        from PySide6.QtCore import QTimer
        from PySide6.QtQml import QQmlIncubationController

        self.engine = engine
        self.controller = QQmlIncubationController()
        self.timer = QTimer(parent, interval=4, timerType=Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._step)
        self.steps = self.longest_step_ns = 0

    def resume(self, priority):
        current = self.engine.incubationController()
        if current is None:
            self.engine.setIncubationController(self.controller)
        elif current is not self.controller:
            self.timer.stop()
            return
        # Only the nominated first page gets a larger slice while the window
        # is idle. Dispatch pending input between slices, even on a fast timer.
        self.slice_ms = 8 if priority else 1
        self.timer.setInterval(1 if priority else 4)
        if not self.timer.isActive():
            self.timer.start()

    def pause(self):
        self.timer.stop()
        # A detached controller leaves the queue in the engine, ready to resume.
        # Foreground loaders started by the gesture can use their normal path.
        current = self.engine.incubationController()
        if current is self.controller:
            self.engine.setIncubationController(None)
        return current is None or current is self.controller

    def _step(self):
        from time import perf_counter_ns

        if self.controller.incubatingObjectCount():
            started = perf_counter_ns()
            self.controller.incubateFor(self.slice_ms)
            self.longest_step_ns = max(self.longest_step_ns, perf_counter_ns() - started)
            self.steps += 1
