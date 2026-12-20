# SPDX-License-Identifier: GPL-3.0-or-later
"""Permanent provenance and native picker regression checks."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path, PurePosixPath
from unittest.mock import patch

import _setup

KIT = PurePosixPath('gui/casa')


def widget_parts():
    """The host's Qt Widgets interface kept beside the Quick one, {"path in the package": "why"}: tests/_setup.py."""
    return dict(getattr(_setup, 'WIDGETS_PARTS', {}))


def widget_part_errors(root, parts):
    errors = []
    for part, reason in parts.items():
        path = PurePosixPath(part)
        if path.is_absolute() or '..' in path.parts or not str(reason).strip():
            errors.append(f'{part}: a path inside the package, with its reason')
        elif path == KIT or KIT in path.parents or path in KIT.parents:
            errors.append(f'{part}: the kit is always checked')
        elif not (root / path).exists():
            errors.append(f'{part}: not in the package')
    return errors


def copy_kit(root):
    """The kit with its provenance and the tools that read it, in an empty folder."""
    from .source_check import COPIED_TOOLS
    casa = Path('src') / _setup.PACKAGE / 'gui/casa'
    shutil.copytree(_setup.ROOT / casa, root / casa, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(_setup.ROOT / 'po/casa', root / 'po/casa')
    for name in ('kit-sources.json', 'kit-deviazioni.md', 'tests/casa/source-snapshot.zip',
                 'tests/casa/source_check.py', 'tests/casa/__init__.py', 'tools/compile_po.py', *COPIED_TOOLS):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(_setup.ROOT / name, target)
    return casa


def run_tool(root, name, *arguments):
    return subprocess.run([sys.executable, '-I', f'tools/{name}', *arguments], cwd=root,
                          capture_output=True, text=True, encoding='utf8', check=False)


def widget_picker_paths(root, parts=()):
    skipped = [PurePosixPath(part) for part in parts]
    names = []
    for path in sorted(root.rglob('*')):
        name = PurePosixPath(path.relative_to(root).as_posix())
        if (path.suffix in ('.py', '.qml') and not any(part == name or part in name.parents for part in skipped)
                and re.search(r'\bQFileDialog\b', path.read_text(encoding='utf8'))):
            names.append(name.as_posix())
    return names


class TelaioTests(unittest.TestCase):
    def test_close_save_uses_async_qml_picker_and_cancel_keeps_document(self):
        from .shell_fixtures.services import Documents
        docs = Documents()
        docs.dirty = True
        docs.picker = lambda operation: ('save', 'Save', '', ['JSON (*.json)'])
        shell = _setup.shared('gui.casa.shell').ShellController(services={'files': docs})
        self.addCleanup(shell.close)
        requests = []
        shell.files.fileDialogRequested.connect(lambda *args: requests.append(args))
        self.assertFalse(shell.request_close())
        self.assertFalse(shell.resolve_close('save'))
        self.assertTrue(shell.files.busy)
        self.assertEqual(requests[0][0], 'save')
        shell.files.cancelFileDialog()
        self.assertTrue(docs.dirty)
        self.assertFalse(shell.isClosed)
        shell.resolve_close('save')
        shell.files.fileChosen('save', 'synthetic.json')
        self.assertTrue(shell.isClosed)

    def test_declared_property_module_keeps_fields_and_rejects_stale_edits(self):
        module = _setup.shared('gui.casa.properties')
        changes = []
        schema = [{'key': 'general', 'title': 'General', 'fields': [
            {'id': 'name', 'label': 'Name', 'kind': 'text', 'value': 'First'},
            {'id': 'amount', 'label': 'Amount', 'kind': 'number', 'value': 2, 'minimum': 0, 'maximum': 10}]}]
        backend = module.PropertyModule(schema, commit=lambda key, value: changes.append((key, value)) or True)
        field = backend.sections[0]['fields'][0]
        self.assertTrue(backend.commit('name', 'Second', backend.epoch))
        self.assertEqual(field.data['value'], 'Second')
        epoch = backend.epoch
        backend.select(schema)
        self.assertIs(backend.sections[0]['fields'][0], field)
        self.assertFalse(backend.commit('name', 'Late draft', epoch))
        self.assertEqual(changes, [('name', 'Second')])

    def shell(self):
        from .test_shell import ShellTests
        helper = ShellTests()
        helper.setUp()
        self.addCleanup(helper.tearDown)
        controller, window, theme = helper.make()
        return helper, controller, window, theme

    def test_alt_tap_and_combination_in_the_real_window(self):
        from PySide6.QtCore import QCoreApplication, QEvent, Qt
        from PySide6.QtGui import QKeyEvent
        _helper, _controller, window, _theme = self.shell()
        for expected in (True, False):
            QCoreApplication.sendEvent(window, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Alt, Qt.KeyboardModifier.AltModifier))
            QCoreApplication.sendEvent(window, QKeyEvent(QEvent.Type.KeyRelease, Qt.Key.Key_Alt, Qt.KeyboardModifier.NoModifier))
            self.assertEqual(window.property('menuOpen'), expected)
        QCoreApplication.sendEvent(window, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Alt, Qt.KeyboardModifier.ControlModifier))
        QCoreApplication.sendEvent(window, QKeyEvent(QEvent.Type.KeyRelease, Qt.Key.Key_Alt, Qt.KeyboardModifier.NoModifier))
        self.assertFalse(window.property('menuOpen'))

    def test_wheel_tabs_clamps_and_toolbar_and_panel_width_are_remembered(self):
        from PySide6.QtCore import Q_ARG, QMetaObject
        helper, controller, window, theme = self.shell()
        theme.configure({'reducedMotion': True})
        header = helper.find(window, 'phaseBar')
        # Run the copied mouse-wheel function with its complete gesture record.
        QMetaObject.invokeMethod(header, 'wheelPhases', Q_ARG('QVariant', {'phase': 0, 'angleDelta': {'x': 0, 'y': -120}}))
        self.assertEqual(controller.currentPage, 'second')
        QMetaObject.invokeMethod(header, 'wheelPhases', Q_ARG('QVariant', {'phase': 0, 'angleDelta': {'x': 0, 'y': -120}}))
        self.assertEqual(controller.currentPage, 'second')
        window.setProperty('toolbarMode', 'icons')
        window.setProperty('rightWidth', 412)
        snapshot = controller.capture_layout()
        window.setProperty('toolbarMode', 'auto')
        window.setProperty('rightWidth', 360)
        controller.restore_layout(snapshot)
        self.assertEqual(window.property('toolbarMode'), 'icons')
        self.assertEqual(window.property('rightWidth'), 412)

    def test_shortcuts_content_gets_its_backend_before_creation(self):
        from PySide6.QtCore import QUrl

        from ._surface_probe import until
        helper, controller, window, _theme = self.shell()
        source = _setup.ROOT / 'src' / _setup.PACKAGE / 'gui/casa/qml/Casa/Dialogs/ShortcutsPage.qml'
        controller.dialogs.register('shortcuts', lambda: {'title': 'Keyboard shortcuts', 'source': QUrl.fromLocalFile(str(source)).toString()})
        controller.dialogs.open('shortcuts')
        until(lambda: helper.find(window, 'dialogShortcutTable') is not None)
        table = helper.find(window, 'dialogShortcutTable')
        model = table.property('model')
        model = model.toVariant() if hasattr(model, 'toVariant') else model
        self.assertEqual(len(model), len(controller._commands))
        self.assertTrue(model[0]['label'])
        self.assertTrue(helper.find(window, 'dialogShortcutSearch').property('placeholderText'))
        tasks = controller._scaffold.tasks
        command = next(iter(controller._commands.values()))
        original = command.shortcut
        tasks.assignShortcut(command.id, 'Ctrl+Shift+J')
        self.assertEqual(command.shortcut, original)
        controller.dialogs.dismiss()
        self.assertEqual(command.shortcut, original)
        controller.dialogs.open('shortcuts')
        tasks.assignShortcut(command.id, 'Ctrl+Shift+J')
        tasks.accept()
        self.assertEqual(command.shortcut, 'Ctrl+Shift+J')

    def test_shortcut_table_rebinds_after_filter_and_dialog_dismissal(self):
        from PySide6.QtCore import QObject, QUrl

        from ._surface_probe import until
        from .test_core import messages

        helper, controller, window, theme = self.shell()
        theme.configure({'reducedMotion': True})
        source = _setup.ROOT / 'src' / _setup.PACKAGE / 'gui/casa/qml/Casa/Dialogs/ShortcutsPage.qml'
        controller.dialogs.register('shortcuts', lambda: {
            'title': 'Keyboard shortcuts', 'source': QUrl.fromLocalFile(str(source)).toString()})

        def visible_row(table):
            body = table.findChild(QObject, 'tableView').property('contentItem')
            return next((item for item in body.childItems() if item.property('source') == 0 and item.isVisible()), None)

        def check_cells(table):
            until(lambda: visible_row(table) is not None)
            row = visible_row(table)
            cells = [cell for cell in row.childItems()[0].childItems() if cell.property('spec') is not None]
            self.assertEqual([cell.property('text') for cell in cells], ['Count', 'Ctrl+K', 'Ctrl+K'])
            self.assertTrue(all(cell.width() > 0 for cell in cells))

        with messages() as warnings:
            for _ in range(2):
                controller.dialogs.open('shortcuts')
                until(lambda: helper.find(window, 'dialogShortcutTable') is not None)
                table = helper.find(window, 'dialogShortcutTable')
                check_cells(table)
                search = helper.find(window, 'dialogShortcutSearch')
                search.setProperty('text', 'missing synthetic shortcut')
                until(lambda table=table: table.property('count') == 0)
                search.setProperty('text', '')
                check_cells(table)
                controller.dialogs.dismiss()
                until(lambda: helper.find(window, 'dialogShortcutTable') is None)
        self.assertEqual([warning for warning in warnings if '/Table.qml:' in warning], [])

    def test_portal_only_when_installed_and_not_overridden_or_flatpak(self):
        platform = _setup.shared('gui.casa.platform')
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            marker = root / '.flatpak-info'
            def fixture_path(value):
                return marker if str(value) == '/.flatpak-info' else Path(value)
            lookup = patch.object(platform, 'Path', side_effect=fixture_path)
            lookup.start()
            self.addCleanup(lookup.stop)
            env = {}
            self.assertFalse(platform.configure_portal(environ=env, platform='linux', plugins=root))
            (root / 'platformthemes').mkdir()
            (root / 'platformthemes/libqxdgdesktopportal.so').touch()
            self.assertTrue(platform.configure_portal(environ=env, platform='linux', plugins=root))
            self.assertEqual(env['QT_QPA_PLATFORMTHEME'], 'xdgdesktopportal')
            for env in ({'QT_QPA_PLATFORMTHEME': 'custom'}, {'QT_QPA_PLATFORMTHEME': ''}, {'FLATPAK_ID': 'fixture'}):
                before = dict(env)
                self.assertFalse(platform.configure_portal(environ=env, platform='linux', plugins=root))
                self.assertEqual(env, before)
            marker.touch()
            self.assertFalse(platform.configure_portal(environ={}, platform='linux', plugins=root))

    def test_every_qml_has_verified_snapshot_or_documented_patch(self):
        from .source_check import check_sources
        self.assertEqual([], check_sources(_setup.ROOT))

    def test_native_file_selection_is_requested_from_qml(self):
        root = _setup.ROOT / 'src' / _setup.PACKAGE / 'gui'
        parts = widget_parts()
        self.assertEqual(widget_part_errors(root.parent, parts), [])
        self.assertEqual(widget_picker_paths(root.parent, parts), [])
        # the selector itself, one for the kit and the app: tests/casa/test_system_file_dialog.py
        self.assertIn('D.SystemFileDialog {', (root / 'casa/qml/Casa/File/FilePage.qml').read_text(encoding='utf8'))
        files = _setup.shared('gui.casa.files')
        controller = files.FilesController(None)
        requests = []
        controller.fileDialogRequested.connect(lambda *args: requests.append(args))
        controller.choose('open', 'Open', '', ['All files (*)'])
        self.assertEqual('open', requests[0][0])

    def test_picker_guard_detects_widgets_in_kit_and_sample(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name, code in (
                ('gui/casa/files.py', 'from PySide6.QtWidgets import QFileDialog as Picker\n'),
                ('gui/files.py', 'import PySide6.QtWidgets as widgets\nwidgets.QFileDialog()\n'),
            ):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(code, encoding='utf8')
                with self.subTest(file=name), self.assertRaisesRegex(AssertionError, re.escape(name)):
                    self.assertEqual(widget_picker_paths(root), [])
                path.unlink()
            self.assertEqual(widget_picker_paths(root), [])

    def test_picker_guard_skips_only_a_declared_widgets_part(self):
        # Quotario keeps its Qt Widgets window (gui/ui) beside the Quick one while it moves to the kit
        picker = 'from PySide6.QtWidgets import QFileDialog\n'
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name, code in (('gui/ui/window.py', picker),
                               ('gui/ui/tools/export.py', 'QFileDialog.getSaveFileName()\n'),
                               ('gui/casa/files.py', 'picker = None\n'),
                               ('gui/application.py', 'engine = None\n'),
                               ('gui/uix.py', 'other = None\n')):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(code, encoding='utf8')
            self.assertEqual(widget_picker_paths(root), ['gui/ui/tools/export.py', 'gui/ui/window.py'])
            declared = {'gui/ui': 'the Qt Widgets window, until the Quick one replaces it'}
            self.assertEqual(widget_part_errors(root, declared), [])
            self.assertEqual(widget_picker_paths(root, declared), [])
            for name in ('gui/casa/files.py', 'gui/application.py', 'gui/uix.py'):
                with self.subTest(still_checked=name):
                    path = root / name
                    before = path.read_text(encoding='utf8')
                    path.write_text(picker, encoding='utf8')
                    self.assertEqual(widget_picker_paths(root, declared), [name])
                    path.write_text(before, encoding='utf8')
            for part, reason in (('gui/casa', 'kit'), ('gui', 'all'), ('.', 'all'), ('gui/casa/files.py', 'kit'),
                                 ('gui/ui', ' '), ('gui/missing', 'gone'), ('../other', 'outside')):
                with self.subTest(rejected=part):
                    self.assertEqual(len(widget_part_errors(root, {part: reason})), 1)

    def test_file_tile_opens_quick_picker_and_handles_queued_rejection(self):
        from PySide6.QtCore import QMetaObject, QObject, Qt

        from ._surface_probe import until
        from .shell_fixtures.services import Documents
        from .test_shell import ShellTests

        helper = ShellTests()
        helper.setUp()
        self.addCleanup(helper.tearDown)
        docs = Documents()
        docs.dirty = True
        controller, window, _theme = helper.make(
            service=docs, extra_services={'file_kind': 'open', 'file_filters': ['JSON (*.json)']})
        controller.show_view('file')
        tile = helper.find(window, 'fileAction_open')
        self.assertIsNotNone(tile)
        finished = []
        controller.files.finished.connect(lambda status, message: finished.append((status, message)))
        self.assertTrue(QMetaObject.invokeMethod(tile, 'click'))
        pickers = [obj for obj in window.findChildren(QObject) if obj.inherits('QQuickFileDialog')]
        self.assertEqual(len(pickers), 1)
        picker = pickers[0]
        until(lambda: picker.property('visible'))
        self.assertEqual(picker.property('title'), 'Open')
        self.assertTrue(controller.files.busy)
        self.assertEqual(docs.calls, [])
        self.assertTrue(QMetaObject.invokeMethod(picker, 'reject', Qt.ConnectionType.QueuedConnection))
        self.assertTrue(controller.files.busy)
        self.assertEqual(finished, [])
        until(lambda: not controller.files.busy)
        self.assertFalse(picker.property('visible'))
        self.assertEqual(finished, [('cancelled', '')])
        self.assertEqual(docs.snapshot(), ('original', True))
        self.assertEqual(docs.calls, [])

    def test_manifest_rejects_untracked_and_changed_qml(self):
        from .source_check import check_sources
        folder = f'src/{_setup.PACKAGE}/gui/casa/qml/Casa'
        changed = check_sources(_setup.ROOT, overrides={'Shell/PhaseHeader.qml': b'Item {}'})
        self.assertIn(f'unreviewed change: {folder}/Shell/PhaseHeader.qml', changed)
        unknown = check_sources(_setup.ROOT, overrides={'Shell/Unknown.qml': b'Item {}'})
        self.assertEqual([f'QML without origin: {folder}/Shell/Unknown.qml'], unknown)

    def test_provenance_command_rejects_each_fault_and_accepts_intact_copy(self):
        source_commit = 'd9d62ec96c2f4b2008c03128fe70bc6a73e63245'
        manifest = json.loads((_setup.ROOT / 'kit-sources.json').read_text(encoding='utf8'))
        folder = Path('src') / _setup.PACKAGE / 'gui/casa/qml/Casa'
        adapted = 'Controls/Card.qml'
        source = next(row['source'] for row in manifest['telaio']['files'] if row['file'] == adapted)
        snapshot = 'tests/casa/source-snapshot.zip'

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            copy_kit(root)

            def run_guard():
                return run_tool(root, 'check_telaio.py')

            def check_failure(path, change, expected):
                original = path.read_bytes() if path.exists() else None
                try:
                    change(path)
                    result = run_guard()
                    self.assertEqual(1, result.returncode, result)
                    self.assertIn(expected, result.stdout.splitlines())
                    self.assertEqual('', result.stderr)
                finally:
                    if original is None:
                        path.unlink(missing_ok=True)
                    else:
                        path.write_bytes(original)

            def remove_patch(path):
                text = path.read_text(encoding='utf8')
                start = text.index('\n```diff\n', text.index(f'<!-- {adapted} -->'))
                end = text.index('\n```\n', start) + len('\n```\n')
                path.write_text(text[:start] + text[end:], encoding='utf8')

            def remove_source(path):
                with zipfile.ZipFile(path) as archive:
                    members = {name: archive.read(name) for name in archive.namelist() if name != source}
                with zipfile.ZipFile(path, 'w') as archive:
                    for name, value in members.items():
                        archive.writestr(name, value)

            wrong_commit = '0' * 40
            manifest['telaio']['commit'] = wrong_commit
            changed = (folder / adapted).as_posix()
            unknown = (folder / 'Unknown.qml').as_posix()
            cases = (
                (changed, lambda p: p.write_bytes(b'Item {}'), f'unreviewed change: {changed}'),
                (unknown, lambda p: p.write_bytes(b'Item {}'), f'QML without origin: {unknown}'),
                ('kit-deviazioni.md', remove_patch, f'undocumented difference: {changed} (kit-deviazioni.md)'),
                (snapshot, remove_source, f'missing snapshot source: {snapshot}!{source} for {changed}'),
                ('kit-sources.json', lambda p: p.write_text(json.dumps(manifest), encoding='utf8'),
                 f'unexpected source commit in kit-sources.json: expected {source_commit}, got {wrong_commit}'),
            )
            for name, change, expected in cases:
                with self.subTest(file=name):
                    check_failure(root / name, change, expected)

            def remove_exclusion_reason(path):
                data = json.loads(path.read_text(encoding='utf8'))
                data['casa_provenance']['exclusions'][0]['reason'] = ''
                path.write_text(json.dumps(data), encoding='utf8')

            casa = folder.parent.parent
            icon = (casa / 'data/icons/phosphor/unknown.svg').as_posix()
            shader = (folder / 'Controls/edgefade.frag.qsb').as_posix()
            tokens = (casa / 'style/design.py').as_posix()
            catalogue = (casa / 'locale/it/LC_MESSAGES/casa.mo').as_posix()
            exclusion = 'data/fonts/ibm-plex-report/IBMPlexSansCondensed-Light.ttf'
            asset_cases = (
                (icon, lambda p: p.write_bytes(b'<svg/>'), f'Casa file without origin: {icon}'),
                (shader, lambda p: p.write_bytes(p.read_bytes() + b'\r\n'),
                 f'unreviewed binary: {shader}'),
                (tokens, lambda p: p.write_bytes(p.read_bytes().replace(b'FAST = 110', b'FAST = 111', 1)),
                 f'unreviewed token source: {tokens}'),
                (catalogue, lambda p: p.write_bytes(p.read_bytes().replace(b'Annulla', b'AnnullX', 1)),
                 f'unreviewed compiled catalog: {catalogue}'),
                ('kit-sources.json', remove_exclusion_reason,
                 f'exclusion without reason: {exclusion}'),
            )
            for name, change, expected in asset_cases:
                with self.subTest(file=name):
                    check_failure(root / name, change, expected)
            result = run_guard()
            self.assertEqual(0, result.returncode, result)
            self.assertEqual('', result.stderr)
            self.assertIn('All Casa file origins and documented transformations match.', result.stdout)

    def test_refresh_command_rewrites_what_a_changed_file_made_stale(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            casa = root / copy_kit(root)
            first = run_tool(root, 'refresh_telaio.py')          # the copy has fewer tests: its own count
            self.assertEqual(0, first.returncode, first)
            records = [root / name for name in ('kit-sources.json', 'kit-deviazioni.md', 'tests/casa/source-snapshot.zip')]

            card = casa / 'qml/Casa/Controls/Card.qml'           # a difference that has its reason
            card.write_bytes(card.read_bytes().replace(b'Surface {', b'Surface { // changed here', 1))
            alt = casa / 'alt.py'                                # a Python file kept as a patch
            alt.write_bytes(alt.read_bytes() + b'# changed here\n')
            self.assertEqual(1, run_tool(root, 'check_telaio.py').returncode)
            self.assertEqual(1, run_tool(root, 'refresh_telaio.py', '--check').returncode)
            written = run_tool(root, 'refresh_telaio.py')
            self.assertEqual(0, written.returncode, written)
            self.assertIn('patch in kit-deviazioni.md: Controls/Card.qml', written.stdout)
            self.assertIn('patch in the archive: src/' + _setup.PACKAGE + '/gui/casa/alt.py', written.stdout)
            guard = run_tool(root, 'check_telaio.py')
            self.assertEqual(0, guard.returncode, guard)
            before = [path.read_bytes() for path in records]
            again = run_tool(root, 'refresh_telaio.py', '--check')
            self.assertEqual((0, 'Casa provenance is up to date.'), (again.returncode, again.stdout.strip()))

            inventory = json.loads(records[0].read_text(encoding='utf8'))
            unchanged = next(row['file'] for row in inventory['telaio']['files'] if not row.get('reason'))
            control = casa / 'qml' / 'Casa' / unchanged
            control.write_bytes(control.read_bytes() + b'// changed here\n')
            refused = run_tool(root, 'refresh_telaio.py')
            self.assertEqual(2, refused.returncode, refused)
            self.assertIn(f'to do by hand: difference without a reason in kit-sources.json: {unchanged}',
                          refused.stdout)
            self.assertEqual(before, [path.read_bytes() for path in records])
