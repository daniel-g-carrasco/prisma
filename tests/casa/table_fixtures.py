# SPDX-License-Identifier: GPL-3.0-or-later
"""Seed 731: stable document identities, 21 columns, inherited entry bands.

Large: 20,000 entries + 30,000 measures = exactly 50,000 expanded rows.
Small: 600 entries + 900 measures = 1,500 expanded rows. Entry 0 has 300.
Tariffs deliberately repeat; reconstructed groups use classification paths.
"""
import _setup
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal, Slot

SEED = 731
KEYS = ['code', 'description'] + [f'number{i}' for i in range(19)]


def arrow_of(cell):
    """The loader which actually displays a Chevron in this cell, if present."""
    from ._surface_probe import class_name
    return next((slot for slot in cell.childItems() if slot.property('active') is True
                 and any(class_name(item).startswith('Chevron') for item in slot.childItems())), None)


def columns():
    Column = _setup.shared('gui.casa.columns').Column
    return [Column(key, key.title(), numeric=i > 1, minimum=200 if i == 1 else 72,
                   preferred=260 if i == 1 else 90, visible=i < 9,
                   flexible=i == 1, elide='middle' if i == 1 else 'right')
            for i, key in enumerate(KEYS)]


class SyntheticModel(QAbstractTableModel):
    filterChanging = Signal(bool)
    def __init__(self, large=False, parent=None):
        super().__init__(parent)
        self.entries = 20000 if large else 600
        self.measures = 30000 if large else 900
        remaining = self.measures - 300
        self.children = {f'e:{i}': [f'e:{i}/m:{j}' for j in range(
            300 if i == 0 else remaining // (self.entries-1) + (i <= remaining % (self.entries-1)))]
            for i in range(self.entries)}
        self.all_keys = [f'e:{i}' for i in range(self.entries)]
        self.expanded = set()
        self.query = ''
        self.order = 'none'
        self._sort_key = 'number0'
        self.removed = set()
        self.calls = 0
        self.grouped = False
        self.groups = {}
        self._rebuild()

    def _rebuild(self):
        roots = [k for k in self.all_keys if k not in self.removed and (not self.query or self.query in self.text(k))]
        if self.order != 'none':
            def original(key):
                entry = int(key[2:])
                if self._sort_key == 'code':
                    return entry % 17
                if self._sort_key == 'description':
                    return self.text(key)
                return entry * (KEYS.index(self._sort_key)+1)/100
            roots.sort(key=original, reverse=self.order == 'descending')
        def entry_keys(key):
            return [key] + (self.children[key] if key in self.expanded else [])
        if self.grouped:
            self.groups = {}
            for key in roots:
                group = self.group_key(['tariff', f'T{int(key[2:]) % 17:03}'])
                self.groups.setdefault(group, []).append(key)
            self.keys = []
            for group, entries in self.groups.items():
                self.keys.append(group)
                if group in self.expanded:
                    for key in entries:
                        self.keys.extend(entry_keys(key))
        else:
            self.keys = [key for k in roots for key in entry_keys(k)]
        self.lookup = {k: i for i, k in enumerate(self.keys)}

    def rowCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else len(self.keys)

    def columnCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else 21

    def roleNames(self):
        return {0: b'display', 256: b'decor'}

    @staticmethod
    def text(key):
        return f'Entry {key}: alpha <tag> & Unicode café\n' + 'middle words ' * 18 + 'tailword'

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self.keys):
            return None
        self.calls += 1
        key = self.keys[index.row()]
        if key.startswith('group:'):
            return 512 | (1024 if key in self.expanded else 0) if role == 256 else key if role == 0 else None
        entry = int(key.split('/')[0][2:])
        if role == 256:
            # band bit 0; depth bits 1..7; kind bits 8..9; expanded bit 10.
            return (entry % 2) | ((2 if '/' in key else 0) + (2 if self.grouped else 0)) | (256 if '/' not in key else 0) | (1024 if key in self.expanded else 0)
        if role == 0:
            if index.column() == 0:
                return f'T{entry % 17:03}'
            if index.column() == 1:
                return self.text(key)
            return f'{entry * (index.column()+1) / 100:.2f}'
        return None

    @Slot(int, result=str)
    def rowKey(self, row):
        return self.keys[row] if 0 <= row < len(self.keys) else ''

    @Slot(str, result=int)
    def rowForKey(self, key):
        return self.lookup.get(key, -1)

    @Slot(str, str, result=str)
    def fullText(self, key, columnKey):
        if columnKey == 'description':
            return self.text(key)
        return str(self.data(self.index(self.rowForKey(key), KEYS.index(columnKey)), 0) or '')

    @Slot(str)
    def toggle(self, key):
        row = self.rowForKey(key)
        children = self.children.get(key, [])
        if key in self.groups:
            children = [child for entry in self.groups[key] for child in [entry] + (self.children[entry] if entry in self.expanded else [])]
        if row < 0 or not children:
            return
        if key in self.expanded:
            self.beginRemoveRows(QModelIndex(), row+1, row+len(children))
            del self.keys[row+1:row+1+len(children)]
            self.expanded.remove(key)
            self.lookup = {k: i for i, k in enumerate(self.keys)}
            self.endRemoveRows()
        else:
            self.beginInsertRows(QModelIndex(), row+1, row+len(children))
            self.keys[row+1:row+1] = children
            self.expanded.add(key)
            self.lookup = {k: i for i, k in enumerate(self.keys)}
            self.endInsertRows()
        self.lookup = {k: i for i, k in enumerate(self.keys)}
        self.dataChanged.emit(self.index(row, 0), self.index(row, 20), [256])

    @Slot('QStringList', str)
    def move(self, keys, before):
        """Rows dropped before another ("" the end), as a host moves them: one block, beginMoveRows."""
        rows = sorted(self.rowForKey(key) for key in keys)
        first, last = rows[0], rows[-1]
        if not self.beginMoveRows(QModelIndex(), first, last, QModelIndex(),
                                  self.rowForKey(before) if before else len(self.keys)):
            return
        block, rest = self.keys[first:last + 1], self.keys[:first] + self.keys[last + 1:]
        at = rest.index(before) if before else len(rest)
        self.keys = rest[:at] + block + rest[at:]
        self.lookup = {k: i for i, k in enumerate(self.keys)}
        self.endMoveRows()

    def reset_rows(self, *, query=None, expanded=None, order=None):
        if query is not None:
            self.filterChanging.emit(bool(query))
        self.beginResetModel()
        if query is not None:
            self.query = query
        if expanded is not None:
            self.expanded = set(self.all_keys) if expanded else set()
        if order is not None:
            self.order = order
        self._rebuild()
        self.endResetModel()

    @Slot(str, str)
    def sortRows(self, column, order):
        if column not in KEYS:
            return
        self._sort_key = column
        self.reset_rows(order=order)

    @Slot('QStringList', 'QStringList', str, result=str)
    def copyText(self, keys, columnKeys, mode):
        lines = ['\t'.join(key.title() for key in columnKeys)] if mode == 'with_headers' else []
        for key in keys:
            lines.append('\t'.join(self.fullText(key, column) for column in columnKeys))
        return '\n'.join(lines)

    @Slot(str)
    def copyClipboard(self, text):
        from PySide6.QtGui import QGuiApplication
        if QGuiApplication.platformName() == 'offscreen':
            QGuiApplication.clipboard().setText(text)

    def capture_expansions(self):
        return sorted(self.expanded)

    def regroup(self):
        self.beginResetModel()
        self.grouped = True
        self._rebuild()
        self.endResetModel()

    @staticmethod
    def group_key(path):
        return 'group:' + '/'.join(path)


class TableScene:
    """Owned engine/model/window bundle, shared by acceptance and benchmark."""
    def __init__(self, large=False, source=None, *, options=None):
        from pathlib import Path

        from PySide6.QtCore import QUrl
        from PySide6.QtQml import QQmlComponent, QQmlEngine
        from PySide6.QtQuick import QQuickView

        from ._surface_probe import APP, show_on_test_screen, until
        self.app = APP
        self.model = SyntheticModel(large)
        self.columns = _setup.shared('gui.casa.columns').ColumnsController()
        self.columns.configure(columns())
        self.state = _setup.shared('gui.casa.table_state').TableState()
        self.engine = QQmlEngine()
        controls = _setup.shared('gui.casa.controls')
        resources = _setup.shared('gui.casa.resources').Resources(Path(controls.__file__).parent)
        self.tokens = controls.install_controls(self.engine, {'theme': 'light'} | (options or {}),
                                                resources=resources, translate=str)
        self.component = QQmlComponent(self.engine)
        if source:
            self.component.setData(source.encode(), QUrl())
        else:
            self.component.loadUrl(QUrl.fromLocalFile(str(Path(__file__).with_name('table_scene.qml'))))
        assert not self.component.isError(), [e.toString() for e in self.component.errors()]
        self.root = self.component.createWithInitialProperties({'fixtureModel': self.model,
                    'fixtureColumns': self.columns, 'fixtureState': self.state})
        assert self.root, [e.toString() for e in self.component.errors()]
        self.model.filterChanging.connect(lambda active: self.root.setProperty('filterActive', active))
        self.window = QQuickView(self.engine, None)
        self.window.setContent(QUrl(), self.component, self.root)
        self.window.resize(1280, 800)
        show_on_test_screen(self.window)
        until(self.window.isExposed)
        self.wait()

    def call(self, method, *args):
        from PySide6.QtCore import Q_ARG, QMetaObject, Qt
        values = [Q_ARG('QVariant', value) for value in args]
        return QMetaObject.invokeMethod(self.root, method, Qt.ConnectionType.DirectConnection, *values)

    def wait(self):
        from ._surface_probe import until
        frames = []
        def swapped():
            frames.append(True)
        self.window.frameSwapped.connect(swapped)
        self.app.processEvents()
        try:
            self.window.update()
            until(lambda: frames)
            until(lambda: self.root.property('rasterReady'))
        finally:
            self.window.frameSwapped.disconnect(swapped)

    def cell(self, row, column):
        from PySide6.QtCore import Q_ARG, Q_RETURN_ARG, QMetaObject
        return QMetaObject.invokeMethod(self.root, 'renderedCell', Q_RETURN_ARG('QVariant'),
                                       Q_ARG('QVariant',row), Q_ARG('QVariant',column))

    def close(self):
        from shiboken6 import delete
        # the model's connection to this scene would keep the scene, its engine and its window alive
        self.model.filterChanging.disconnect()
        self.window.close()
        # Destroy QML while its context objects are still alive.
        delete(self.window)
        delete(self.engine)
        self.app.processEvents()
