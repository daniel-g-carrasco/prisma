# SPDX-License-Identifier: GPL-3.0-or-later
"""K9a acceptance: real QML windows with host-owned synthetic services."""
import ast
import importlib.abc
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import _setup
from PySide6.QtCore import QMetaObject, QObject, Qt, QUrl
from PySide6.QtQml import QQmlComponent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from shiboken6 import isValid

from ._surface_probe import until
from .shell_fixtures.services import Documents, Memory
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture
from .test_core import messages

APP = QApplication.instance() or QApplication([])


class RejectDomain(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0].lower() in {'meridiana', 'quotario', 'meridio'}:
            raise AssertionError(fullname)


class ShellTests(WorkbenchFixture, unittest.TestCase):
    def test_resource_choice_survives_reopen_and_updates_other_windows(self):
        from types import SimpleNamespace

        settings = _setup.shared('gui.casa.settings')
        applied = []
        policy = SimpleNamespace(configure=applied.append)
        saved = {}
        def create():
            return settings.SettingsController(lambda: saved, saved.update, memory_policy=policy)
        first = create()
        self.assertEqual(first.values['memoryMode'], 'auto')
        second = create()
        first.set_value('memoryMode', 'save')
        self.assertEqual(second.values['memoryMode'], 'save')
        second.save()
        self.assertEqual(saved['memoryMode'], 'save')
        self.assertEqual(applied[-1], 'save')
        self.assertEqual(create().values['memoryMode'], 'save')

    def test_teardown_releases_the_window_and_its_engine(self):
        self.make()
        objects = self.windows[-1]
        self.tearDown()
        self.assertEqual([type(obj).__name__ for obj in objects if isValid(obj)], [])
        self.assertEqual(self.windows, [])

    def test_shell_without_apps(self):
        hook = RejectDomain()
        sys.meta_path.insert(0, hook)
        try:
            with messages() as warnings:
                _ctl, _window, _theme = self.make()
                root = Path(self.module('shell').__file__).parent
                for name in ('commands', 'pages', 'parts', 'files', 'settings', 'dialogs', 'window_frame'):
                    self.module(name)
                for path in root.rglob('*.py'):
                    for node in ast.walk(ast.parse(path.read_text(encoding='utf8'))):
                        names = ([node.module] if isinstance(node, ast.ImportFrom) and not node.level else
                                 [a.name for a in node.names] if isinstance(node, ast.Import) else [])
                        self.assertFalse(any(n.split('.')[0].lower() in {'meridiana', 'quotario', 'meridio', _setup.PACKAGE} for n in names))
                for module in ('Shell', 'File', 'Settings', 'Dialogs'):
                    for path in (root / 'qml/Casa' / module).glob('*.qml'):
                        component = QQmlComponent(self.windows[-1][0], QUrl.fromLocalFile(str(path)))
                        self.assertFalse(component.isError(), [e.toString() for e in component.errors()])
                APP.processEvents()
                self.assertEqual(warnings, [])
        finally:
            sys.meta_path.remove(hook)

    def test_registry_validation(self):
        Shell = self.module('shell').ShellController
        Page = self.module('pages').Page
        Command = self.module('commands').Command
        empty = Shell()
        self.assertFalse(empty.select_page('missing'))
        self.assertFalse(empty.trigger('missing'))
        self.assertEqual(empty.currentPage, '')
        for args in ({'pages': [Page('a', 'A', ''), Page('a', 'B', '')]},
                     {'commands': [Command('x', 'X'), Command('x', 'Y')]}):
            with self.assertRaises(ValueError):
                Shell(**args)
        empty.close()

    def test_changing_a_toolbar_choice_keeps_the_button_and_catalogue(self):
        ctl, window, _ = self.make()
        command = ctl.command('count')
        button = self.find(window, 'tool_count')
        changes = []
        ctl.scaffold.catalogChanged.connect(lambda: changes.append('catalogue'))
        command.toolbarValueChanged.connect(lambda: changes.append('choice'))
        command.toolbarChoices = ['Report 10', 'A much longer report title']
        APP.processEvents()
        width = button.width()
        for value in ('Report 10', 'A much longer report title', 'Report 10', 'Report 10', ''):
            command.toolbarValue = value
            APP.processEvents()
            self.assertIs(self.find(window, 'tool_count'), button)
            self.assertEqual(button.width(), width)
            self.assertEqual(button.property('text'), value or command.label)
            self.assertIn(value or command.text, button.property('faceTip'))
        self.assertEqual(changes, ['choice'] * 4)

    def test_command_single_state(self):
        ctl, window, _ = self.make()
        command = ctl.command('count')
        toolbar = self.find(window, 'tool_count')
        self.assertIsNotNone(toolbar)
        self.assertTrue(ctl.trigger('count'))
        command.set_state(enabled=True, checked=True)
        command.set_state(enabled=False)
        self.assertTrue(command.enabled)                # on: it can always be turned off (22/11/2026)
        command.set_state(checked=False)
        APP.processEvents()
        self.assertFalse(toolbar.property('enabled'))
        self.assertFalse(ctl.trigger('count'))
        self.assertEqual(self.calls, ['count'])
        command.set_state(enabled=True)
        window.requestActivate()
        APP.processEvents()
        QTest.keyClick(window, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
        APP.processEvents()
        self.assertEqual(self.calls, ['count', 'count'])
        QMetaObject.invokeMethod(toolbar, 'click')
        self.assertEqual(len(self.calls), 3)

    def test_parts_lifecycle(self):
        mod = self.module('parts')
        events = []
        class Emitter(QObject):
            from PySide6.QtCore import Signal
            ping = Signal()
        emitter = Emitter()
        def factory(host):
            part = mod.Part('one', bind=lambda window: events.append('bind'), close=lambda: events.append('close'))
            part.connect(emitter.ping, lambda: events.append('ping'))
            return part
        parts = mod.Parts(object(), [factory])
        parts.bind(None)
        parts.bind(None)
        emitter.ping.emit()
        parts.close()
        parts.close()
        emitter.ping.emit()
        self.assertEqual(events, ['bind', 'ping', 'close'])
        def bad_close():
            events.append('bad')
            raise ValueError('synthetic close')
        parts = mod.Parts(None, [lambda h: mod.Part('a', close=lambda: events.append('a')),
                                 lambda h: mod.Part('b', close=bad_close)])
        with self.assertRaises(ExceptionGroup):
            parts.close()
        parts.close()
        self.assertEqual(events[-2:], ['bad', 'a'])
        with self.assertRaises(ValueError):
            mod.Parts(None, [factory, factory])

    def test_two_windows_isolated(self):
        a, wa, ta = self.make(options={'theme': 'light'})
        b, wb, tb = self.make(options={'theme': 'dark'})
        wa.resize(1000, 700)
        wb.resize(1280, 800)
        self.assertNotEqual(a.capture_layout()['geometry'], b.capture_layout()['geometry'])
        a.select_page('second')
        a.dialogs.register('test', lambda: {'title': 'Synthetic'})
        a.dialogs.open('test')
        a.dialogs.set_geometry('test', [40, 50, 320, 200])
        self.assertEqual(b.currentPage, 'first')
        self.assertEqual(b.dialogs.current, '')
        self.assertFalse(ta.dark)
        self.assertTrue(tb.dark)
        self.assertNotEqual(a.capture_layout()['dialogs'], b.capture_layout()['dialogs'])
        a.close()
        self.assertTrue(b.trigger('count'))
        self.assertTrue(wb.isVisible())

    def test_file_capabilities_and_errors(self):
        Files = self.module('files').FilesController
        none = Files()
        self.assertFalse(none.request('save', 'x'))
        self.assertEqual(none.recent, [])
        docs = Documents()
        files = Files(docs)
        docs.dirty = True
        for outcome in ('error', 'cancelled'):
            docs.outcome = outcome
            self.assertTrue(files.request('open', 'x'))
            self.assertTrue(files.dirty)
            self.assertEqual(docs.value, 'original')
            self.assertFalse(files.busy)
        docs.capabilities['save'] = False
        self.assertFalse(files.request('save', 'x'))
        docs.outcome = 'success'
        self.assertTrue(files.request('new'))
        self.assertFalse(files.dirty)
        files.close()

    def test_dirty_close_and_recovery(self):
        for choice in ('cancel', 'discard', 'save'):
            docs = Documents()
            ctl, _window, _ = self.make(service=docs)
            docs.dirty = True
            self.assertFalse(ctl.request_close())
            if choice == 'save':
                docs.outcome = 'error'
                self.assertFalse(ctl.resolve_close('save', 'x'))
                self.assertFalse(ctl.isClosed)
                self.assertTrue(ctl.files.dirty)
                docs.outcome = 'success'
            result = ctl.resolve_close(choice, 'x')
            self.assertEqual(result, choice != 'cancel')
            self.assertEqual(ctl.isClosed, choice != 'cancel')
        docs = Documents()
        docs.dirty = True
        ctl, _, _ = self.make(service=docs)
        docs.outcome = 'pending'
        ctl.request_close()
        self.assertFalse(ctl.resolve_close('save', 'x'))
        self.assertTrue(ctl.files.busy)
        self.assertFalse(ctl.request_close())
        ctl.close()
        docs.pending.set_result({'status': 'success'})
        APP.processEvents()
        self.assertTrue(docs.dirty)
        self.assertFalse(ctl.files.recover())
        restored = []
        files = self.module('files').FilesController(Documents(), recovery=lambda: restored.append('offered'))
        self.assertTrue(files.recover())
        self.assertEqual(restored, ['offered'])

    def test_settings_and_layout_roundtrip(self):
        memory = Memory()
        ctl, window, _ = self.make(memory=memory)
        self.assertEqual(memory.writes, 0)
        ctl.settings.set_value('language', 'en')
        ctl.settings.save()
        self.assertEqual(memory.data['future'], {'keep': 42})
        self.assertEqual(memory.data['language'], 'en')
        ctl.select_page('second')
        state = ctl.capture_layout()
        ctl.select_page('first')
        ctl.restore_layout(dict(state, obsolete=99, geometry=[99999, -99999, 1200, 800], screen='missing'))
        self.assertEqual(ctl.currentPage, 'second')
        self.assertLess(window.x(), 99999)
        self.assertGreaterEqual(window.y(), 0)
        ctl.restore_layout({'page': 'obsolete', 'geometry': [float('nan'), 1, 2, 3]})
        self.assertEqual(ctl.currentPage, 'second')

    def test_r640_page_switch_without_veil(self):
        ctl, window, _ = self.make()
        first = self.find(window, 'page_first')
        self.assertIsNotNone(first, 'Persistent page slot missing')
        item = first.property('item')
        item.setProperty('draft', 'retained draft')
        for i in range(20):
            self.assertTrue(ctl.select_page('second' if i % 2 == 0 else 'first'))
            until(lambda expected=i % 2 != 0: first.property('visible') == expected)
            self.assertEqual(window.contentItem().opacity(), 1)
            self.assertEqual(first.property('visible'), i % 2 != 0)
            ancestor = first.parentItem()
            while ancestor:
                self.assertEqual(ancestor.opacity(), 1, 'Global page opacity/veil')
                ancestor = ancestor.parentItem()
        self.assertEqual(first.property('item'), item)
        self.assertEqual(item.property('draft'), 'retained draft')
        self.assertTrue(item.property('activeFocus'))
        code = (Path(self.module('shell').__file__).parent / 'qml/Casa/Shell/Workbench.qml').read_text()
        self.assertIn('M.PhaseFade', code)
        self.assertIn('fileVeil', code)
        self.assertNotIn('grabToImage', code)

    def test_f11_and_floating_geometry(self):
        ctl, window, _ = self.make()
        for maximized in (False, True):
            window.showMaximized() if maximized else window.showNormal()
            APP.processEvents()
            before = window.visibility()
            QTest.keyClick(window, Qt.Key.Key_F11)
            self.assertEqual(window.visibility(), window.Visibility.FullScreen)
            QTest.keyClick(window, Qt.Key.Key_F11)
            self.assertEqual(window.visibility(), before)
        ctl.dialogs.register('free', lambda: {'title': 'Floating', 'source': str(FIXTURES / 'page.qml')})
        ctl.dialogs.open('free')
        ctl.dialogs.set_geometry('free', [-5000, 5000, 6000, 6000])
        x, y, w, h = ctl.dialogs.geometry('free')
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)
        self.assertLessEqual(x + w, window.width())
        self.assertLessEqual(y + h, window.height())
        self.assertGreater(window.property('bottomMargin'), 0)
        self.assertEqual(window.property('tabMargin'), window.property('bottomMargin'))

    def test_r657_both_decoration_modes(self):
        for mode in ('native', 'casa'):
            ctl, window, _ = self.make(mode=mode)
            self.assertEqual(bool(window.flags() & Qt.WindowType.FramelessWindowHint), mode == 'casa')
            diag = ctl.frame.diagnostics
            self.assertEqual(diag['applied'], mode)
            self.assertEqual(diag['platformName'], 'offscreen')
            self.assertTrue(diag['qt'])
            self.assertIn('qpa', diag)
            for action in ('minimize', 'maximize', 'close'):
                button = self.find(window, 'frame_' + action)
                self.assertIsNotNone(button)
                self.assertTrue(button.property('accessibleName'))
            self.assertFalse(ctl.frame.start_move())
            self.assertFalse(ctl.frame.start_resize(0))
            self.assertFalse(ctl.frame.start_resize(Qt.Edge.LeftEdge.value))
            maximize = self.find(window, 'frame_maximize')
            QMetaObject.invokeMethod(maximize, 'click')
            self.assertEqual(window.visibility(), window.Visibility.Maximized)
            QMetaObject.invokeMethod(maximize, 'click')
            self.assertEqual(window.visibility(), window.Visibility.Windowed)
            QMetaObject.invokeMethod(self.find(window, 'frame_minimize'), 'click')
            self.assertEqual(window.visibility(), window.Visibility.Minimized)
            window.showNormal()
            ctl.frame.set_mode('casa' if mode == 'native' else 'native')
            self.assertEqual(ctl.frame.mode, 'casa' if mode == 'native' else 'native')
            QMetaObject.invokeMethod(self.find(window, 'frame_close'), 'click')
            self.assertTrue(ctl.isClosed)
        with self.assertRaises(ValueError):
            self.module('window_frame').WindowFrame(decoration_mode='automatic')

    def test_long_labels_language_motion(self):
        if not os.environ.get('CASA_SHELL_SCALE_WORKER'):
            for scale in ('1', '1.25', '2'):
                with self.subTest(dpr=scale):
                    env = dict(os.environ, QT_SCALE_FACTOR=scale, CASA_SHELL_SCALE_WORKER='1')
                    result = subprocess.run([sys.executable, '-m', 'unittest', 'casa.test_shell.ShellTests.test_long_labels_language_motion'],
                                            cwd=_setup.ROOT / 'tests', env=env, capture_output=True, text=True, check=False, timeout=60)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return
        ctl, window, theme = self.make()
        self.assertAlmostEqual(window.effectiveDevicePixelRatio(), float(os.environ['QT_SCALE_FACTOR']))
        for language in ('it', 'en'):
            ctl.settings.set_value('language', language)
            self.assertEqual(theme.translate('Settings'), 'Impostazioni' if language == 'it' else 'Settings')
            for width in (1000, 1280):
                for size in ('small', 'medium', 'large'):
                    window.resize(width, 800)
                    theme.configure({'textSize': size, 'reducedMotion': True})
                    with messages() as warnings:
                        APP.processEvents()
                        header = window.findChild(QObject, 'phaseBar')
                        self.assertLessEqual(header.property('tabsEnd'), header.width())
                        from ._surface_matrix import walk
                        for item in walk(header):
                            if item.objectName() == 'pageLabel':
                                self.assertFalse(item.property('truncated'))
                        self.assertEqual(warnings, [])
                    self.assertTrue(theme.reducedMotion)

    def test_part_bind_failure_disconnects_every_signal(self):
        mod = self.module('parts')
        from PySide6.QtCore import Signal
        class Emitter(QObject):
            ping = Signal()
        emitter, calls = Emitter(), []
        def bad(window):
            raise ValueError('bind failed')
        def factory(host):
            part = mod.Part('bad', bind=bad, close=lambda: calls.append('closed'))
            part.connect(emitter.ping, lambda: calls.append('late signal'))
            return part
        parts = mod.Parts(None, [factory])
        with self.assertRaises(ValueError):
            parts.bind(None)
        emitter.ping.emit()
        parts.close()
        self.assertEqual(calls, ['closed'])

    def test_async_save_completes_on_gui_thread(self):
        from threading import Thread
        docs = Documents()
        docs.outcome, docs.dirty = 'pending', True
        ctl, window, _ = self.make(service=docs)
        ctl.request_close()
        ctl.resolve_close('save', 'synthetic')
        def finish():
            docs.dirty = False
            docs.pending.set_result({'status': 'success'})
        thread = Thread(target=finish)
        thread.start()
        thread.join()
        until(lambda: ctl.isClosed)
        self.assertFalse(window.isVisible())

    def test_registered_dialogs_and_settings_load_content(self):
        ctl, window, _ = self.make()
        source = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))
        ctl.dialogs.register('editor', lambda: {'title': 'Synthetic editor', 'source': source})
        self.assertTrue(ctl.dialogs.open('editor'))
        APP.processEvents()
        panel = window.findChild(QObject, 'fileDialogOverlay')
        self.assertIsNotNone(panel)
        self.assertTrue(panel.property('visible'))
        loader = self.find(window, 'dialogContent')
        until(lambda: loader.property('item') is not None)
        self.assertIsNotNone(loader.property('item'))
        ctl.dialogs.dismiss()
        until(lambda: not panel.property('visible'))
        self.assertFalse(panel.property('visible'))

    def test_dialog_content_preserves_unicode_urls(self):
        ctl, _window, _theme = self.make()
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / 'caffè_日本語.qml'
        path.write_bytes((FIXTURES / 'page.qml').read_bytes())
        source = QUrl.fromLocalFile(str(path))
        ctl.dialogs.register('unicode', lambda: {'source': source, 'nested': [source]})
        self.assertTrue(ctl.dialogs.open('unicode'))
        value = ctl.dialogs.content
        self.assertEqual(value['source'].toLocalFile(), source.toLocalFile())
        self.assertEqual(value['nested'][0].toLocalFile(), source.toLocalFile())

    def test_new_module_surface_rules(self):
        # T1 replaces K9a's shell surfaces with the copied Meridiana containers.
        # Exact provenance guards their radii and compositor statements.
        from .source_check import check_sources
        self.assertEqual(check_sources(_setup.ROOT), [])

    def test_page_change_does_not_rebuild_the_toolbar_catalogue(self):
        ctl, _window, _theme = self.make()
        with patch.object(ctl.scaffold, 'tool', wraps=ctl.scaffold.tool) as tools:
            self.assertTrue(ctl.select_page('second'))
            self.assertTrue(ctl.select_page('first'))
        tools.assert_not_called()

    def test_page_change_keeps_invisible_controls_out_of_the_enabled_cascade(self):
        ctl, window, _ = self.make()
        first = self.find(window, 'page_first')
        item = first.property('item')
        item.forceActiveFocus()
        changes = []
        item.enabledChanged.connect(lambda: changes.append(item.isEnabled()))
        for key in ('second', 'first'):
            ctl.select_page(key)
            until(lambda key=key: self.find(window, 'page_' + key).property('item') is not None)
            self.assertEqual(item.hasActiveFocus(), key == 'first')
            self.assertEqual(item.isVisible(), key == 'first')
        self.assertEqual(changes, [])

    def test_command_change_does_not_read_global_maps_for_every_tool(self):
        ctl, window, _ = self.make()
        button = self.find(window, 'tool_count')
        with patch.object(ctl.scaffold, '_command_value', wraps=ctl.scaffold._command_value) as reads:
            ctl.command('count').set_state(enabled=False, reason='Unavailable')
            APP.processEvents()
            self.assertFalse(button.isEnabled())
            self.assertEqual(button.property('disabledReason'), 'Unavailable')
            self.assertEqual(reads.call_count, 0)

    def test_status_changes_do_not_retranslate_the_window(self):
        calls = []
        ctl, _window, _theme = self.make(extra_services={'translate': lambda s: calls.append(s) or s})
        calls.clear()
        ctl.scaffold.changed.emit()
        self.assertNotIn('Properties', calls)

    def test_panel_and_part_registration_roundtrip(self):
        shell = self.module('shell')
        Part = self.module('parts').Part
        ctl = shell.ShellController(services={'panels': [{'id': 'inspector', 'title': 'Inspector', 'source': ''}]},
                                    factories=[lambda host: Part('host', properties={'answer': 42})])
        ctl.restore_layout({'panels': {'inspector': {'zone': 'floating', 'geometry': [20, 30, 400, 300]},
                                       'obsolete': {'zone': 'right'}}})
        self.assertEqual(ctl.partProperties['answer'], 42)
        state = ctl.capture_layout()
        self.assertEqual(state['panels'], {'inspector': {'zone': 'floating', 'geometry': [20, 30, 400, 300]}})
        ctl.close()

    def test_file_service_exceptions_are_transactional(self):
        docs = Documents()
        docs.dirty = True
        def broken(path):
            docs.value = 'half read'
            raise RuntimeError('Synthetic read error')
        docs.open = broken
        files = self.module('files').FilesController(docs)
        self.assertTrue(files.request('open', 'x'))
        self.assertEqual(docs.value, 'original')
        self.assertTrue(files.dirty)
        self.assertIn('Synthetic read error', files.message)
        self.assertFalse(files.busy)
        files.close()

    def test_no_save_document_can_discard_or_cancel(self):
        docs = Documents()
        docs.capabilities['save'] = False
        docs.dirty = True
        ctl, _, _ = self.make(service=docs)
        ctl.request_close()
        self.assertFalse(ctl.resolve_close('save', ''))
        self.assertFalse(ctl.resolve_close('cancel', ''))
        self.assertFalse(ctl.isClosed)
        self.assertTrue(ctl.resolve_close('discard', ''))

    def test_registered_file_actions_use_command_state(self):
        ctl, window, _ = self.make(extra_services={'file_sections': [{'title': 'Synthetic actions',
                                     'actions': [{'title': 'Count from File', 'command': 'count'}]}]})
        ctl.show_view('file')
        APP.processEvents()
        from ._surface_matrix import walk
        tile = next(item for item in walk(window.contentItem()) if item.objectName() == 'fileAction_count')
        self.assertTrue(tile.isEnabled())
        QMetaObject.invokeMethod(tile, 'click')
        self.assertEqual(self.calls, ['count'])
        ctl.command('count').set_state(enabled=False)
        APP.processEvents()
        tile = next(item for item in walk(window.contentItem()) if item.objectName() == 'fileAction_count')
        self.assertFalse(tile.isEnabled())

    def test_registered_settings_section_and_panel_load(self):
        Section = self.module('settings').Section
        page = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))
        with messages() as warnings:
            ctl, _window, _ = self.make(sections=[Section('extra', 'Synthetic settings', page)],
                                       extra_services={'panels': [{'id': 'test', 'source': page, 'title': 'Synthetic inspector'}]})
            ctl.show_view('settings')
            APP.processEvents()
            self.assertEqual(warnings, [])
        self.assertEqual(len(ctl.settings.sections), 1)
        self.assertEqual(len(ctl.panels), 1)

    def test_recent_entries_follow_open_capability(self):
        docs = Documents()
        docs.capabilities['open'] = False
        ctl, window, _ = self.make(service=docs, extra_services={'recent': [{'title': 'Synthetic recent', 'path': 'fake'}]})
        ctl.show_view('file')
        APP.processEvents()
        from ._surface_matrix import walk
        recent = next(item for item in walk(window.contentItem()) if item.property('text') == 'Synthetic recent')
        self.assertFalse(recent.isEnabled())
        docs.capabilities['open'] = True
        ctl.files.changed.emit()
        APP.processEvents()
        self.assertTrue(recent.isEnabled())
        QMetaObject.invokeMethod(recent, 'click')
        self.assertEqual(docs.value, 'openfake')

    def test_cell_editor_takes_esc_and_enter_before_the_window(self):
        from .table_fixtures import SyntheticModel, columns
        model = SyntheticModel(False)
        layout = self.module('columns').ColumnsController()
        layout.configure(columns())
        state = self.module('table_state').TableState()
        Page = self.module('pages').Page
        ctl, window, _ = self.make(
            pages=[Page('table', 'Table', QUrl.fromLocalFile(str(FIXTURES / 'table_page.qml')))],
            context={'fixtureModel': model, 'fixtureColumns': layout, 'fixtureState': state})
        until(lambda: self.find(window, 'dataViewport') is not None)
        table = self.find(window, 'shellTable')
        state.choose('e:0', 0)
        state.set_column('description')
        original = model.fullText('e:0', 'description')
        window.requestActivate()
        for key in (Qt.Key.Key_Escape, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            with self.subTest(key=key):
                self.find(window, 'dataViewport').forceActiveFocus()
                QTest.keyClick(window, Qt.Key.Key_F2)
                self.assertTrue(table.property('editing'))
                field = self.find(window, 'cellTextField')
                for letter in (Qt.Key.Key_T, Qt.Key.Key_Y, Qt.Key.Key_P):
                    QTest.keyClick(window, letter)
                QTest.keyClick(window, key)
                APP.processEvents()
                self.assertFalse(table.property('editing'))
                self.assertEqual(field.property('text'), original)
                self.assertEqual(model.fullText('e:0', 'description'), original)
                self.assertEqual(ctl.activeView, 'pages')
        # with no cell editor the window's Esc does what it did: it leaves the file view
        ctl.show_view('file')
        APP.processEvents()
        self.assertEqual(ctl.activeView, 'file')
        QTest.keyClick(window, Qt.Key.Key_Escape)
        APP.processEvents()
        self.assertEqual(ctl.activeView, 'pages')
