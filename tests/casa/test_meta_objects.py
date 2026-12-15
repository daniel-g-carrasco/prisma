# SPDX-License-Identifier: GPL-3.0-or-later
"""No Python object of a meta-object QML made stays registered, and no item is asked for its window or parent item.

PySide takes what a function returns as a pointer for a child of the object asked, and keeps it registered at its
C++ address as long as that object's Python object lives. A meta-object QML made (class name with "_QML") is freed by
Qt with its element or its component; the Python object left registered then answers for whatever Qt builds next at
that address: «'QMetaObject' object has no attribute 'metaObject'» in the accessibility factory, then a SystemError in
the event filter and a segmentation fault (the workflow's runner, main 8334b82, 28/11/2026), «... no attribute
'isVisible'» in a test (PR #13). The factory read the meta-object of every object Qt asked it about, for an
accessible name (234,660 reads in one share of the suite, 97% of all). The kit reads a meta-object only through
surface.read_meta_object() and its two companions, which let go of a QML-made one as soon as it is read (a class's
own meta-object is shared by the whole process and is left alone). A window or a parent item asked through the method
would become a child of the item and be declared dead with it: surface.window_of(), surface.parent_item().

The census here: objects the program holds (the window, an element with its own property, a table) asked about as
the factory is asked, and read as the tests read them; then the Python objects of QML-made meta-objects still
registered, while the window lives and after it is destroyed (on main 8334b82: two, Button_QMLTYPE_.._QML_.. and
QQuickWindowQmlImpl_QML_.., and both still registered after the window: they stay as long as the program's Python
objects that led to them)."""
import ast
import os
import subprocess
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]
ROOT = TESTS.parent
KIT = sorted(ROOT.glob('src/*/gui/casa'))
# where the kit asks: the one reader of meta-objects and its companions
READERS = {('surface.py', 'read_meta_object'), ('surface.py', 'class_names')}

PROBE = r'''
import gc, os, sys
from pathlib import Path
sys.path[:0] = [os.environ["PROBE_SRC"], os.environ["PROBE_TESTS"]]
import _setup
import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QUrl
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtWidgets import QApplication
from casa.table_fixtures import SyntheticModel, columns
app = QApplication.instance() or QApplication([])
accessibility = _setup.shared("gui.casa.table_accessibility")
surface = _setup.shared("gui.casa.surface")
controls = _setup.shared("gui.casa.controls")
resources = _setup.shared("gui.casa.resources")
engine = QQmlEngine()
controls.install_controls(engine, {"theme": "light", "reducedMotion": True},
                          resources=resources.Resources(Path(controls.__file__).parent), translate=str)
component = QQmlComponent(engine)
component.setData(b"""import QtQuick
import QtQuick.Window
import Casa.Controls as C
Window { width: 700; height: 400; visible: true; property int own: 1
  property var tableModel; property var tableColumns; property var tableState
  C.Button { objectName: "button"; text: "One"; property int own: 2 }
  C.DataTable { objectName: "table"; y: 40; width: 600; height: 300; reducedMotion: true
                model: tableModel; columns: tableColumns; state: tableState } }""", QUrl())
window = component.create()
if window is None:
    sys.exit("\n".join(e.toString() for e in component.errors()))
model = SyntheticModel(False, parent=window)
chosen = _setup.shared("gui.casa.columns").ColumnsController(window)
chosen.configure(columns())
window.setProperty("tableModel", model)
window.setProperty("tableColumns", chosen)
window.setProperty("tableState", _setup.shared("gui.casa.table_state").TableState(window))
for _ in range(10):
    app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
held = [window, window.findChild(QQuickItem, "button"), window.findChild(QQuickItem, "table")]
for obj in held[:2]:                  # as Qt asks the factory, for each class: not a table, so no interface
    print("factory answered", accessibility.factory("QObject", obj))
for obj in held:                      # as the tests read
    surface.class_name(obj)
    surface.class_names(obj)
    surface.read_meta_object(obj, lambda meta: meta.indexOfProperty("own"))
qml_made = [w for w in shiboken6.getAllValidWrappers()
            if type(w).__name__ == "QMetaObject" and "_QML" in w.className()]
print("meta-objects kept", sorted(w.className() for w in qml_made))
kept = {id(w) for w in qml_made}
del qml_made
import PySide6.QtQuick
print("class meta-object alive", shiboken6.isValid(PySide6.QtQuick.QQuickItem.staticMetaObject),
      PySide6.QtQuick.QQuickItem.staticMetaObject.className())
del held, obj
window.close()
window.deleteLater()
del window
for _ in range(10):
    app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
gc.collect()
# after the destruction the meta-objects may be freed: counted by identity, never read
print("still registered after the window", sum(1 for w in shiboken6.getAllValidWrappers() if id(w) in kept))
print("done", flush=True)
'''


def _calls(tree, names):
    """(line, function, attribute) of every call obj.<name>() with no argument, with the function it is in."""
    found = []

    def visit(node, function):
        for child in ast.iter_child_nodes(node):
            inside = child.name if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else function
            if (isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute) and child.func.attr in names
                    and not child.args and not child.keywords):
                receiver = child.func.value
                palette = (isinstance(receiver, ast.Call) and isinstance(receiver.func, ast.Attribute)
                           and receiver.func.attr == 'palette')       # QPalette.window(), a colour role
                if not palette:
                    found.append((child.lineno, function, child.func.attr))
            visit(child, inside)
    visit(tree, None)
    return found


def _scripts(tree):
    """The scripts a test runs in a process of its own (string constants that are Python)."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and '\n' in node.value:
            try:
                yield node.lineno, ast.parse(node.value)
            except SyntaxError:
                continue        # prose, or QML


class MetaObjectTests(unittest.TestCase):
    def test_the_kit_asks_for_a_meta_object_only_through_its_reader(self):
        self.assertTrue(KIT, 'the kit is under src/*/gui/casa')
        bare = []
        for path in [p for kit in KIT for p in kit.rglob('*.py')] + sorted(TESTS.rglob('*.py')):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            shown = path.relative_to(ROOT).as_posix()
            for line, function, _name in _calls(tree, {'metaObject'}):
                if (path.name, function) not in READERS:
                    bare.append(f'{shown}:{line}')
            for start, script in _scripts(tree):
                bare += [f'{shown}:{start + line - 1} (script)' for line, _f, _n in _calls(script, {'metaObject'})]
        self.assertEqual(bare, [], 'read it with surface.read_meta_object(), class_name() or class_names(): the '
                                   'Python object of a meta-object QML made, left registered, answers for the next '
                                   'object built at its address')

    def test_the_kit_never_asks_an_item_for_its_window_or_parent_item(self):
        asked = []
        for path in (p for kit in KIT for p in kit.rglob('*.py')):
            for line, _function, name in _calls(ast.parse(path.read_text(encoding='utf-8')), {'window', 'parentItem'}):
                asked.append(f'{path.relative_to(ROOT).as_posix()}:{line} {name}()')
        self.assertEqual(asked, [], 'use surface.window_of() and surface.parent_item(): what the method returns '
                                    'becomes a child of the item for PySide and is declared dead with it')

    def test_no_python_object_of_a_qml_meta_object_stays_registered(self):
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR='1',
                   PROBE_SRC=str(ROOT / 'src'), PROBE_TESTS=str(TESTS))
        # Qt writes its own messages in the system's code page: a path with «à» (the generated app's tests) is not
        # UTF-8, and a strict reading left stdout None (modello-tabella-ridisegno-20261212_R00.md)
        done = subprocess.run([sys.executable, '-c', PROBE], env=env, capture_output=True, encoding='utf-8',
                              errors='replace', timeout=120, cwd=str(TESTS), check=False)
        said = done.stdout.splitlines()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('done', said, done.stdout + done.stderr)
        self.assertEqual(said.count('factory answered None'), 2, done.stdout + done.stderr)
        self.assertIn('meta-objects kept []', said, done.stdout)
        self.assertIn('still registered after the window 0', said, done.stdout)
        self.assertIn('class meta-object alive True QQuickItem', said, 'a class meta-object is never let go: '
                      + done.stdout)


if __name__ == '__main__':
    unittest.main()
