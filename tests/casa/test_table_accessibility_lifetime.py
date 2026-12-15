# SPDX-License-Identifier: GPL-3.0-or-later
"""A table's accessible interface lives as long as the table, never answers for another table, and is deleted once.

Quotario's suites fell with 0xC0000374 (27-28/11/2026): the cache keyed the interfaces with id() of the Python
wrapper PySide makes for the factory's call, freed at once; the next table's wrapper was born at the same address, the
factory gave that table the first table's interface, Qt registered it for both and deleted it when each table went:
two deletes of the same memory, found by the heap at the next free (QAccessibleCache::deleteInterface, from the
destroyed() of a table, during the deferred deletion of a closed window). A table whose Python object is freed first
(the root of a scene that Python owns) left its entry behind, and a table born with accessibility already on answered
with no rows (the interface was valid only as long as the factory's wrapper lived)."""
import gc
import os
import subprocess
import sys
import unittest
from pathlib import Path

import _setup
from PySide6.QtGui import QAccessible
from PySide6.QtQuick import QQuickItem

from .table_fixtures import TableScene

accessibility = _setup.shared('gui.casa.table_accessibility')
TESTS = Path(__file__).resolve().parents[1]


def table_key(root):
    """The key the module keeps a table's interface under."""
    return getattr(accessibility, 'table_key', id)(root)


def freed_by_python():
    """A table shown, asked for its interface, then let go by Python without closing its scene first."""
    scene = TableScene(False)
    scene.wait()
    interface = QAccessible.queryAccessibleInterface(scene.root)
    assert interface.childCount() == scene.model.rowCount()
    scene.model.filterChanging.disconnect()
    scene.window.close()
    del scene, interface
    gc.collect()


# Two tables made one after the other in one window, the second while the first lives, and both destroyed with a
# deferred deletion, as Quotario's windows do. Every Python wrapper "born at the same address": what CPython does by
# chance once the factory's wrapper is freed (the module's id(), if it has one, answers the same for all).
PROBE = r'''
import gc, os, sys
from pathlib import Path
sys.path[:0] = [os.environ["PROBE_SRC"], os.environ["PROBE_TESTS"]]
import _setup
from PySide6.QtCore import QCoreApplication, QEvent, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtWidgets import QApplication
from casa.table_fixtures import SyntheticModel, columns
app = QApplication.instance() or QApplication([])
accessibility = _setup.shared("gui.casa.table_accessibility")
accessibility.id = lambda obj: 0x5A3E
controls = _setup.shared("gui.casa.controls")
resources = _setup.shared("gui.casa.resources")
ColumnsController = _setup.shared("gui.casa.columns").ColumnsController
TableState = _setup.shared("gui.casa.table_state").TableState
SOURCE = b"""import QtQuick
import QtQuick.Window
import Casa.Controls as C
Window { width: 900; height: 400; visible: true
  property int tables: 0
  property var tableModel; property var columnSets: []; property var states: []
  Repeater { model: tables
    delegate: C.DataTable { width: 420; height: 300; x: index * 440; reducedMotion: true
                            model: tableModel; columns: columnSets[index]; state: states[index] } } }"""
def turn():
    for _ in range(10):
        app.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
engine = QQmlEngine()
controls.install_controls(engine, {"theme": "light", "reducedMotion": True},
                          resources=resources.Resources(Path(controls.__file__).parent), translate=str)
component = QQmlComponent(engine)
component.setData(SOURCE, QUrl())
window = component.create()
model = SyntheticModel(False, parent=window)
sets = [ColumnsController(window), ColumnsController(window)]
for c in sets:
    c.configure(columns())
window.setProperty("tableModel", model)
window.setProperty("columnSets", sets)
window.setProperty("states", [TableState(window), TableState(window)])
del window, sets, c
def win():
    return next(w for w in QGuiApplication.topLevelWindows() if w.property("tables") is not None)
for _ in range(4):
    win().setProperty("tables", 1)
    turn()
    gc.collect()
    win().setProperty("tables", 2)
    turn()
    win().setProperty("tables", 0)
    turn()
    gc.collect()
    turn()
print("survived", flush=True)
'''


class TableAccessibilityLifetimeTests(unittest.TestCase):
    def test_a_table_freed_by_python_leaves_no_interface_behind(self):
        freed_by_python()
        scene = TableScene(False)
        scene.wait()
        interface = QAccessible.queryAccessibleInterface(scene.root)
        self.assertEqual(interface.childCount(), scene.model.rowCount())
        self.assertTrue(all(entry.isValid() for entry in accessibility._tables.values()),
                        'no interface of a freed table is kept')
        self.assertIn(table_key(scene.root), accessibility._tables)
        scene.close()

    def test_an_interface_left_under_a_new_tables_key_is_not_given_to_it(self):
        # what a new table born at a freed table's address met: the dead table's entry under its own key
        freed_by_python()
        left = list(accessibility._tables.values())
        scene = TableScene(False)
        scene.wait()
        if left:
            accessibility._tables[table_key(scene.root)] = left[0]
        else:       # the cache was emptied as it should: plant a dead interface by hand
            other = TableScene(False)
            other.wait()
            dead = QAccessible.queryAccessibleInterface(other.root)
            other.close()
            gc.collect()
            accessibility._tables[table_key(scene.root)] = dead
        interface = QAccessible.queryAccessibleInterface(scene.root)
        self.assertEqual(interface.childCount(), scene.model.rowCount())
        self.assertEqual(interface.object(), scene.root)
        scene.close()

    def test_the_interface_answers_while_the_table_lives(self):
        scene = TableScene(False)
        scene.wait()
        interface = QAccessible.queryAccessibleInterface(scene.root)
        self.assertTrue(interface.isValid())
        self.assertIs(QAccessible.queryAccessibleInterface(scene.root), interface)
        gc.collect()
        self.assertTrue(interface.isValid())
        self.assertEqual(interface.childCount(), scene.model.rowCount())
        scene.close()

    def test_a_table_born_with_accessibility_on_has_its_rows(self):
        # a screen reader on before the table is made, in a window as the apps make it (the table the window's, not
        # Python's): Qt asks for the interface while it makes the table, with a wrapper freed at once
        from PySide6.QtCore import QUrl
        from PySide6.QtQml import QQmlComponent, QQmlEngine
        from shiboken6 import delete

        from ._surface_probe import APP, until
        from .table_fixtures import SyntheticModel, columns
        QAccessible.setActive(True)
        self.addCleanup(QAccessible.setActive, False)
        engine = QQmlEngine()
        controls = _setup.shared('gui.casa.controls')
        controls.install_controls(engine, {'theme': 'light', 'reducedMotion': True},
                                  resources=_setup.shared('gui.casa.resources').Resources(Path(controls.__file__).parent),
                                  translate=str)
        component = QQmlComponent(engine)
        component.setData(b'''import QtQuick
import QtQuick.Window
import Casa.Controls as C
Window { width: 600; height: 400; visible: true
  property bool shown: false
  property var tableModel; property var tableColumns; property var tableState
  Loader { active: shown; anchors.fill: parent
           sourceComponent: C.DataTable { objectName: "bornTable"; reducedMotion: true
                                          model: tableModel; columns: tableColumns; state: tableState } } }''', QUrl())
        window = component.create()
        model = SyntheticModel(False, parent=window)
        columns_ = _setup.shared('gui.casa.columns').ColumnsController(window)
        columns_.configure(columns())
        window.setProperty('tableModel', model)
        window.setProperty('tableColumns', columns_)
        window.setProperty('tableState', _setup.shared('gui.casa.table_state').TableState(window))
        window.setProperty('shown', True)
        until(lambda: window.findChild(QQuickItem, 'bornTable') is not None)
        gc.collect()
        interface = QAccessible.queryAccessibleInterface(window.findChild(QQuickItem, 'bornTable'))
        self.assertTrue(interface.isValid())
        self.assertEqual(interface.childCount(), model.rowCount())
        row = interface.child(0)
        self.assertTrue(row.isValid())
        self.assertGreater(row.childCount(), 0)
        del interface, row
        window.setProperty('shown', False)
        window.close()
        delete(window)
        delete(component)
        delete(engine)
        APP.processEvents()

    def test_two_tables_whose_wrappers_share_an_address_keep_their_own_interfaces(self):
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR='1',
                   PROBE_SRC=str(TESTS.parent / 'src'), PROBE_TESTS=str(TESTS))
        done = subprocess.run([sys.executable, '-c', PROBE], env=env, capture_output=True, text=True, timeout=180,
                              cwd=str(TESTS), check=False)
        self.assertEqual(done.returncode, 0, f'exit {done.returncode:#x}\n' + done.stdout + done.stderr)
        self.assertIn('survived', done.stdout, done.stdout + done.stderr)


if __name__ == '__main__':
    unittest.main()
