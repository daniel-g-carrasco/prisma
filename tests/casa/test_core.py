# SPDX-License-Identifier: GPL-3.0-or-later
"""Eight portable acceptance cases for Casa's independent core."""
import _setup

import ast
from contextlib import contextmanager
from dataclasses import replace
import gettext
import importlib.abc
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PySide6.QtCore import QSize, QUrl, qInstallMessageHandler
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtWidgets import QApplication

from ._fingerprints import fingerprint
from .source_check import adoptable_files

APP = QApplication.instance() or QApplication([])


class RejectApps(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'meridiana', 'quotario'}:
            raise AssertionError('Application import: ' + fullname)


@contextmanager
def messages():
    found = []
    previous = qInstallMessageHandler(lambda kind, context, text: found.append(text))
    try:
        yield found
    finally:
        qInstallMessageHandler(previous)


class CoreTests(unittest.TestCase):
    def kit(self):
        self.assertTrue((_setup.ROOT / 'src' / _setup.PACKAGE / 'gui/casa/resources.py').is_file(),
                        'Casa is not implemented')
        controls = _setup.shared('gui.casa.controls')
        resources = _setup.shared('gui.casa.resources')
        return controls, resources

    def install(self, options=None, resources=None, translate=str):
        controls, module = self.kit()
        engine = QQmlEngine()
        root = Path(controls.__file__).parent
        tokens = controls.install_controls(engine, options, resources=resources or module.Resources(root),
                                           translate=translate)
        return engine, tokens

    def scene(self, engine, source, url=None):
        component = QQmlComponent(engine)
        component.setData(source.encode(), url or QUrl())
        self.assertFalse(component.isError(), '\n'.join(e.toString() for e in component.errors()))
        item = component.create()
        self.assertIsNotNone(item, '\n'.join(e.toString() for e in component.errors()))
        APP.processEvents()
        self.assertEqual(component.errors(), [])
        return item, component

    def test_import_without_apps(self):
        hook = RejectApps()
        sys.meta_path.insert(0, hook)
        # only what this test loads: in an app the other tests of the process load the app's own modules first
        before = set(sys.modules)
        try:
            engine, _tokens = self.install()
            item, _component = self.scene(engine, 'import QtQuick\nimport Casa.Controls as C\nC.Button { text: "Fixture" }')
            self.assertTrue(item.property('text'))
            loaded = set(sys.modules) - before
            self.assertFalse(any('report_pages' in name for name in loaded))
            self.assertFalse(any(n.split('.')[0] in {'meridiana', 'quotario'} for n in loaded))
            directory = Path(_tokens._resources.root)
            for path in directory.rglob('*.py'):
                for node in ast.walk(ast.parse(path.read_text(encoding='utf8'))):
                    names = ([node.module] if isinstance(node, ast.ImportFrom) and not node.level
                             else [alias.name for alias in node.names] if isinstance(node, ast.Import) else [])
                    self.assertFalse(any(name.split('.')[0] in {'meridiana', 'quotario'} for name in names), str(path))
        finally:
            sys.meta_path.remove(hook)

    def test_every_core_component(self):
        controls, _resources = self.kit()
        directory = Path(controls.__file__).parent / 'qml/Casa/Controls'
        files = sorted(directory.glob('*.qml'))
        registered = {line.split()[-1] for line in (directory / 'qmldir').read_text(encoding='utf8').splitlines()
                      if line.strip().endswith('.qml')}
        self.assertSetEqual({path.name for path in files}, registered)
        engine, _tokens = self.install()
        with messages() as warnings:
            for file in files:
                with self.subTest(component=file.stem):
                    # Internal types need a scene in their own module directory.
                    item, _component = self.scene(engine, self.fixture(file.stem),
                                                 QUrl.fromLocalFile(str(directory / '_fixture.qml')))
                    item.deleteLater()
                    APP.processEvents()
            item, _component = self.scene(engine, 'import QtQuick\nimport Casa.Theme\nQtObject { property color ink: Theme.colors.text }')
            self.assertTrue(item.property('ink').isValid())
            item, _component = self.scene(engine, 'import QtQuick\nimport Casa.Controls\n'
                                         'QtObject { property point at: ControlMetrics.besideMenu('
                                         'Qt.point(100, 100), 200, 120, 40, Qt.rect(0, 0, 800, 600)) }')
            self.assertEqual(item.property('at').x(), 304)
            self.assertEqual(warnings, [], '\n'.join(warnings))

    def fixture(self, name):
        header = 'import QtQuick\nimport QtQuick.Templates as T\nimport Casa.Theme\nimport Casa.Controls as C\n'
        if name in {'ControlMetrics', 'DialogSizes', 'Help', 'TextActions'}:
            return header + f'QtObject {{ property var instance: C.{name} }}'
        extras = {
            'PreviewTools': 'preview: C.PagedPreview {}',
            'PopupGuard': 'popup: T.Popup {} layer: Item {}',
            # the kit's own menu on a page (Meridiana 11/12/2026: a Basic menu's type refused it)
            'PagedPreview': 'pageMenu: C.Menu {}',
            'TextMenu': 'actions: C.TextActions {}',
            'TextKeys': 'editor: C.TextField {} actions: C.TextActions {}',
            'MenuEntry': 'entry: ({text: "Fixture", enabled: true})',
            'ComboList': 'combo: C.ComboBox { model: ["Fixture"] }',
            'TextSuggestions': 'field: C.TextField {} source: null',
            'SectionHead': 'section: C.Section { title: "Fixture" }',
            'Scrolling': 'flickable: Flickable { width: 400; height: 300 }',
            'HelpBubble': 'entry: ({text: "Fixture", source: "", manual: ""})',
            'ModalVeil': 'progress: 0.5',
            'TreeBranch': 'height: 33; twig: true; last: false; ink: Theme.colors.text',
            'CellText': 'viewport: Item { width: 500; height: 300 } frameLayer: Item {}',
            'DataHeader': 'table: DataTable { width: 500; height: 300 }',
            'DataCell': 'row: 0; column: 0; display: "Fixture"; decor: 0; table: DataTable { width: 500; height: 300 }',
        }
        if name == 'CommandToolTip':
            return (header + 'Item { id: host; C.Button { id: button; enabled: false } '
                    'C.CommandToolTip { target: button; hoverHost: host; text: "Fixture" } }')
        if name == 'ViewPath':
            return header + 'import QtQuick.Shapes\nShape { C.ViewPath {} }'
        if name == 'HeldHeads':
            return header + 'Item { width: 800; height: 600; Flickable { id: f; width: 400; height: 300 } HeldHeads { flickable: f } }'
        return header + f'Item {{ width: 800; height: 600; {name} {{ {extras.get(name, "")} }} }}'

    def test_engine_ownership(self):
        controls, resources = self.kit()
        root = resources.Resources(Path(controls.__file__).parent)
        first, a = self.install({'theme': 'light'})
        second, b = self.install({'theme': 'dark'})
        self.assertIsNot(a, b)
        self.assertFalse(a.dark)
        self.assertTrue(b.dark)
        self.assertIs(controls.install_controls(first, resources=root, translate=str), a)
        self.assertIs(first._casa_resources, a._resources)
        self.assertIs(first._casa_icons._resources, a._resources)
        with self.assertRaises(ValueError):
            controls.install_controls(second, a, resources=root, translate=str)
        a.configure({'textSize': 'large'})
        self.assertEqual(b.textSize, 'medium')

    def test_theme_changes(self):
        _engine, tokens = self.install()
        changed = []
        tokens.changed.connect(lambda: changed.append(tokens.revision))
        tokens.configure({'theme': 'dark'})
        tokens.configure({'theme': 'dark'})
        self.assertEqual(len(changed), 1)
        sizes = []
        for size in ('small', 'medium', 'large'):
            tokens.configure({'textSize': size})
            sizes.append(tokens.text['body']['size'])
        self.assertEqual(sizes, [12, 13, 14])
        tokens.configure({'reducedMotion': True})
        self.assertEqual(tokens.motion['NORMAL'], 0)
        before = (tokens.options, tokens.revision, tokens.colors)
        for invalid in ({'theme': 'bad'}, {'textSize': 'bad'}, {'reducedMotion': 1}, {'accent': 'bad'}, {'unexpected': 0}):
            with self.assertRaises(ValueError):
                tokens.configure(invalid)
            self.assertEqual((tokens.options, tokens.revision, tokens.colors), before)
        tokens.configure({'theme': 'light', 'reducedMotion': False})
        self.assertFalse(tokens.dark)
        self.assertGreater(tokens.motion['NORMAL'], 0)

    def test_resources_without_source_tree(self):
        controls, module = self.kit()
        source = Path(controls.__file__).parent
        with tempfile.TemporaryDirectory(dir=_setup.ROOT) as temporary:
            root = Path(temporary)
            for folder in ('data', 'locale'):
                shutil.copytree(source / folder, root / folder)
            resources = module.Resources(root)
            self.assertEqual(resources.fonts, root / 'data/fonts')
            self.assertEqual(resources.icons, root / 'data/icons')
            self.assertEqual(resources.locale, root / 'locale')
            self.assertTrue(list(resources.fonts.rglob('OFL.txt')))
            self.assertTrue(list(resources.icons.rglob('LICENSE*')))
            engine, tokens = self.install(resources=resources)
            size = QSize()
            image = engine._casa_icons.requestImage('x/%23000000', size, QSize(24, 24))
            self.assertFalse(image.isNull())
            self.assertTrue(any(image.pixelColor(x, y).alpha() for x in range(24) for y in range(24)))
            self.assertTrue(tokens.fontFamily)
            image = engine._casa_icons.requestImage('progress:groove/%23000000/1/on', QSize(), QSize(32, 6))
            self.assertFalse(image.isNull())
            self.assertTrue((source / 'qml/Casa/Controls/edgefade.frag').is_file())
            self.assertTrue((source / 'qml/Casa/Controls/edgefade.frag.qsb').is_file())
            # A missing resource must not silently resolve against another app.
            with self.assertRaises(FileNotFoundError):
                resources.icon('missing-fixture-icon')

    def test_language_isolation(self):
        controls, module = self.kit()
        resources = module.Resources(Path(controls.__file__).parent)
        italian = resources.translator('it')
        english = resources.translator('en')
        self.assertEqual(italian('Cancel'), 'Annulla')
        self.assertEqual(english('Cancel'), 'Cancel')
        self.assertEqual(english('Unknown fixture'), 'Unknown fixture')
        with (resources.locale / 'it/LC_MESSAGES/casa.mo').open('rb') as stream:
            catalogue = gettext.GNUTranslations(stream)
        for path in resources.root.rglob('*.py'):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf8'))):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id == 'translate' and node.args
                        and isinstance(node.args[0], ast.Constant)):
                    message = node.args[0].value
                    self.assertIn(message, catalogue._catalog)
                    self.assertEqual(english(message), message)
        palette = _setup.shared('gui.casa.style.theme_colors')
        calls = []
        def translate(message):
            calls.append(message)
            return english(message)
        report = replace(palette.derive('#4444aa', False).report, near='warning')
        note = palette.retouch_note(report, False, translate=translate)
        self.assertTrue(calls)
        self.assertNotIn('Meridiana', note)
        scenes = []
        for translate, expected in ((italian, 'Annulla'), (english, 'Cancel')):
            engine, _tokens = self.install(translate=translate)
            item, _component = self.scene(engine, 'import Casa.Controls\nWorkRow {}')
            scenes.append((engine, _tokens, item, _component, expected))
        for _engine, _tokens, item, _component, expected in scenes:
            self.assertEqual(item.property('cancelText'), expected)

    def test_fingerprints(self):
        self.kit()
        adopted = _setup.ROOT / 'impronte/kit.json'
        if adopted.is_file():
            # An adopting app is autonomous: verify its recorded copies,
            # without locating the model or any other checkout. Adoption
            # against today's source is exercised by the model's runner.
            manifest = json.loads(adopted.read_text(encoding='utf8'))
            self.assertEqual(manifest['replacements'], [])
            self.assertTrue(manifest['files'])
            for row in manifest['files']:
                self.assertEqual(fingerprint((_setup.ROOT / row['target']).read_bytes()), row['sha256'])
            return
        model = _setup.ROOT.parents[1]
        inventory = adoptable_files(_setup.ROOT, _setup.PACKAGE)
        self.assertEqual(len(inventory), json.loads((_setup.ROOT/'kit-sources.json').read_text(encoding='utf8'))['telaio']['adoptable_count'])  # Complete adoptable source inventory.

        def run_tool(arguments, expected=0):
            # Pass argv over stdin: 205 explicit maps exceed Windows' command-line limit.
            result = subprocess.run(
                [sys.executable, '-c',
                 ('import json, runpy, sys; '
                 'sys.argv = ["tools/impronte.py", *json.load(sys.stdin)]; '
                 'runpy.run_path(sys.argv[0], run_name="__main__")')],
                input=json.dumps(arguments), cwd=model, capture_output=True, text=True, check=False,
                timeout=60)
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

        with tempfile.TemporaryDirectory(dir=_setup.ROOT) as temporary:
            target = Path(temporary)
            manifest_path = target / 'impronte/kit.json'
            manifest_path.parent.mkdir()
            maps = [(f'qt/template/{name}',
                     name.replace(f'src/{_setup.PACKAGE}/', 'src/different_app/', 1))
                    for name in sorted(inventory)]
            arguments = ['--target', str(target), '--group', 'kit']
            mapping_arguments = [arg for source, copy in maps for arg in ('--map', f'{source}={copy}')]
            run_tool([*arguments, *mapping_arguments, '--apply', '--output-manifest', str(manifest_path)])
            run_tool(arguments)
            manifest = json.loads(manifest_path.read_text(encoding='utf8'))
            self.assertEqual(manifest['replacements'], [])
            self.assertEqual(len(manifest['files']), len(inventory))
            self.assertEqual({(row['source'], row['target']) for row in manifest['files']}, set(maps))
            self.assertEqual({tuple(pair) for pair in manifest['mappings']}, set(maps))
            for row in manifest['files']:
                source = model / row['source']
                copy = target / row['target']
                self.assertEqual(fingerprint(source.read_bytes()), row['sha256'], str(source))
                self.assertEqual(fingerprint(copy.read_bytes()), row['sha256'], str(copy))
                self.assertNotEqual(copy.suffix, '.mo')
                self.assertNotIn('locale', Path(row['target']).parts)
            self.assertFalse(list(target.rglob('*.mo')))
            # Compile from the copied source catalogue with the real common compiler.
            import runpy
            compiler = runpy.run_path(str(model / 'comune/tools/compile_po.py'))
            catalogue = target / 'src/different_app/gui/casa/locale/it/LC_MESSAGES/casa.mo'
            catalogue.parent.mkdir(parents=True)
            compiler['compile_python'](target / 'po/casa/it.po', catalogue)
            with catalogue.open('rb') as stream:
                italian = gettext.GNUTranslations(stream)
            self.assertEqual(italian.gettext('Cancel'), 'Annulla')
            self.assertGreaterEqual(len([key for key in italian._catalog if key]), 140)
            run_tool(arguments)
            # Execute the copied shell under the host's actual package name.
            # Only this host bootstrap is adapted; Casa's adopted files stay identical.
            for name in ('_setup.py', '_paths.py', '_userfolders.py'):
                code = (_setup.ROOT / 'tests' / name).read_text(encoding='utf8')
                if name == '_setup.py':
                    code = code.replace(_setup.PACKAGE, 'different_app')
                (target / 'tests' / name).write_text(code, encoding='utf8')
            copied = subprocess.run(
                [sys.executable, '-m', 'unittest', 'discover', '-s', str(target / 'tests'), '-p', 'test_shell*.py'],
                cwd=target, capture_output=True, text=True, check=False, timeout=90)
            self.assertEqual(copied.returncode, 0, copied.stdout + copied.stderr)
            run_tool(arguments)
            # The documented adoption helper must generate the same real manifest.
            adopted = target / 'adopted'
            helper_manifest = adopted / 'impronte/kit.json'
            helper_manifest.parent.mkdir(parents=True)
            result = subprocess.run(
                [sys.executable, str(_setup.ROOT / 'tools/adopt_casa.py'),
                 '--target', str(adopted), '--package', 'different_app', '--apply',
                 '--output-manifest', str(helper_manifest)],
                cwd=model, capture_output=True, text=True, check=False, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            helper = json.loads(helper_manifest.read_text(encoding='utf8'))
            self.assertEqual(helper['files'], manifest['files'])
            self.assertEqual({tuple(pair) for pair in helper['mappings']}, set(maps))
            damaged = target / next(row['target'] for row in manifest['files']
                                    if row['target'].endswith('.py'))
            damaged.write_bytes(damaged.read_bytes() + b'\nchanged\n')
            run_tool(arguments, expected=1)

    def test_user_folders(self):
        import _userfolders
        self.kit()
        self.assertIsNotNone(_userfolders.watching())
        self.assertTrue(_userfolders.failing())
        for variable in ('HOME', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA',
                         'XDG_CONFIG_HOME', 'XDG_STATE_HOME', 'XDG_DATA_HOME', 'XDG_CACHE_HOME'):
            self.assertTrue(Path(os.environ[variable]).is_relative_to(_setup.TEMP), variable)
        before = _userfolders.snapshot([_setup.TEMP])
        _engine, _tokens = self.install()
        self.assertEqual(_userfolders.changes(before, _userfolders.snapshot([_setup.TEMP])), [])
        self.assertEqual(_userfolders.check(), [])
