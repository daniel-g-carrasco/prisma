# SPDX-License-Identifier: GPL-3.0-or-later
"""Lazy accessible rows/cells, independent of recycled visual delegates.

No interfaces are created per rendered cell. A native client requests rows and
cells on demand. Keys survive resets; detached entries become invalid.

One owner for every interface the kit makes: Qt. A table's interface is made
when Qt asks for it (once per table: Qt keeps the answer in its own cache) and
Qt deletes it when the table goes; the rows and cells are registered with Qt
when they are made and Qt deletes them when their table has gone. Python never
deletes one: `_tables` keeps each Python object until Qt has deleted its C++
object, then lets it go. An interface is never handed out twice: Qt registers
every answer, and an interface registered for two tables is deleted twice
(the 0xC0000374 of Quotario's suites, 27-28/11/2026). The key is the table's
C++ address, never id() of a Python wrapper: PySide makes a wrapper for the
factory's call and frees it on return, and the next table's wrapper may be born
at the same address.

Nothing here leaves a Python object behind its C++ object: the factory, asked
for every object that has an accessible name, reads class names through
class_names() (the Python object of a meta-object QML made, kept registered,
answered for the next object built at its address: «'QMetaObject' object has no
attribute 'metaObject'» in the factory, the workflow's runner, 28/11/2026), and
no table is asked for its window or its parent item through the method (both
would become children of the table for PySide, and be declared dead with it).
Every use of the table first asks whether Qt still has it.
"""
from PySide6.QtCore import QPointF, QRect
from PySide6.QtGui import QAccessible, QAccessibleInterface, QAccessibleObject
from shiboken6 import getCppPointer, isValid

from .surface import class_names, parent_item, window_of

_tables = {}        # table_key(table) -> its AccessibleTable, kept until Qt has deleted it


def table_key(table):
    """The key of a table in `_tables`: its C++ address, the same for every Python wrapper of the table."""
    return getCppPointer(table)[0]


def _registered(node):
    """A row or a cell handed to Qt: Qt's from now on, deleted by Qt when its table has gone."""
    QAccessible.registerAccessibleInterface(node)
    return node


def _global_rect(item):
    """item's rectangle on the screen."""
    return QRect(item.mapToGlobal(QPointF()).toPoint(), item.size().toSize())


class _Node(QAccessibleInterface):
    def __init__(self, table, key, column=None):
        super().__init__()
        self.table, self.key, self.column = table, key, column
        self.cells = {}

    def isValid(self):
        # the table's interface may already be deleted by Qt (its table gone) while a client still holds this node
        return (isValid(self.table) and self.table.isValid() and self.table.model is not None
                and self.table.model.rowForKey(self.key) >= 0
                and (self.column is None or any(c['key'] == self.column for c in self.table.columns)))

    def object(self):
        return None

    def window(self):
        return window_of(self.table.object()) if isValid(self.table) and self.table.isValid() else None

    def parent(self):
        return self.table if self.column is None else self.table.row(self.key)

    def role(self):
        return QAccessible.Role.Row if self.column is None else QAccessible.Role.Cell

    def childCount(self):
        return len(self.table.columns) if self.column is None and self.isValid() else 0

    def child(self, index):
        if not 0 <= index < self.childCount():
            return None
        key = self.table.columns[index]['key']
        if key not in self.cells:
            self.cells[key] = _registered(_Node(self.table, self.key, key))
        return self.cells[key]

    def indexOfChild(self, child):
        return next((i for i, c in enumerate(self.table.columns) if c['key'] == child.column), -1) if isinstance(child, _Node) else -1

    def childAt(self, x, y):
        return next((self.child(i) for i in range(self.childCount()) if self.child(i).rect().contains(x, y)), None)

    def focusChild(self):
        return next((self.child(i) for i in range(self.childCount()) if self.child(i).state().focused), None)

    def text(self, kind):
        if not self.isValid():
            return ''
        if kind not in (QAccessible.Text.Name, QAccessible.Text.Value):
            return ''
        if self.column is None:
            return self.table.model.fullText(self.key, self.table.columns[0]['key']) if self.table.columns else ''
        metadata = next((c for c in self.table.columns if c['key'] == self.column), None)
        value = self.table.model.fullText(self.key, self.column)
        return f'{metadata["title"]}: {value}' if metadata and kind == QAccessible.Text.Name else value

    def setText(self, kind, text):
        # The table is read-only, including its accessibility interface.
        return None

    def rect(self):
        if not self.isValid():
            return QRect()
        return self.table.visual_rect(self.key, self.column)

    def state(self):
        result = QAccessible.State()
        result.readOnly = True
        result.invalid = not self.isValid()
        if not result.invalid:
            state = self.table.object().property('state')
            result.selectable = True
            result.focusable = True
            result.selected = bool(state and self.key in state.selectedKeys)
            result.focused = bool(state and state.currentKey == self.key and
                                  (self.column is None or state.currentColumn == self.column))
            row = self.table.model.rowForKey(self.key)
            decor = self.table.model.data(self.table.model.index(row, 0), 256) or 0
            result.expandable = self.column is None and ((decor >> 8) & 3) in (1, 2)
            result.expanded = result.expandable and bool(decor & 1024)
            result.invisible = self.rect().isEmpty()
        return result


class AccessibleTable(QAccessibleObject):
    def __init__(self, root):
        super().__init__(root)
        self.rows = {}

    @property
    def model(self):
        return self.object().property('model') if self.isValid() else None

    @property
    def columns(self):
        controller = self.object().property('columns') if self.isValid() else None
        return controller.items if controller else []

    def isValid(self):
        # Qt's own weak pointer to the table: no Python wrapper is asked for (the factory's was freed at once, and a
        # table being destroyed must not be wrapped), and a table born with accessibility already on keeps its rows
        return QAccessibleObject.isValid(self)

    def nodes(self):
        """The rows and cells made for this table, every one registered with Qt."""
        for row in self.rows.values():
            yield row
            yield from row.cells.values()

    def role(self):
        return QAccessible.Role.Table

    def state(self):
        result = QAccessible.State()
        result.readOnly = True
        result.multiSelectable = True
        return result

    def text(self, kind):
        return self.object().property('accessibilityName') if kind == QAccessible.Text.Name and self.isValid() else ''

    def setText(self, kind, text):
        return None

    def window(self):
        return window_of(self.object()) if self.isValid() else None

    def parent(self):
        item = parent_item(self.object()) if self.isValid() else None
        return QAccessible.queryAccessibleInterface(item) if item else None

    def rect(self):
        return _global_rect(self.object()) if self.isValid() else QRect()

    def row(self, key):
        if key not in self.rows:
            self.rows[key] = _registered(_Node(self, key))
        return self.rows[key]

    def childCount(self):
        return self.model.rowCount() if self.model else 0

    def child(self, index):
        return self.row(self.model.rowKey(index)) if 0 <= index < self.childCount() else None

    def indexOfChild(self, child):
        return self.model.rowForKey(child.key) if isinstance(child, _Node) and child.table is self and self.model else -1

    def childAt(self, x, y):
        view = self.object().property('view') if self.isValid() else None
        if not view:
            return None
        return next((self.child(i) for i in range(max(0, view.property('topRow')), min(self.childCount(), view.property('bottomRow')+1))
                     if self.child(i).rect().contains(x, y)), None)

    def focusChild(self):
        state = self.object().property('state') if self.isValid() else None
        return self.row(state.currentKey) if state and state.currentKey else None

    def visual_rect(self, key, column):
        view = self.object().property('view') if self.isValid() else None
        if not view:
            return QRect()
        row = self.model.rowForKey(key)
        index = next((i for i, c in enumerate(self.columns) if c['key'] == column), -1)
        result = QRect()
        def visit(item):
            nonlocal result
            name = item.objectName()
            if item.isVisible() and name.startswith(f'dataCell-{row}-') and (index < 0 or name == f'dataCell-{row}-{index}'):
                result = result.united(_global_rect(item))
            for child in item.childItems():
                visit(child)
        visit(self.object())
        return result.intersected(_global_rect(view))


def _forget_deleted():
    """Let go of the interfaces Qt has deleted with their tables, after asking Qt to delete their rows and cells."""
    for key, table in list(_tables.items()):
        if not isValid(table):
            for node in table.nodes():
                QAccessible.deleteAccessibleInterface(QAccessible.uniqueId(node))
            del _tables[key]


_TABLE_CLASSES = {}     # a class name -> whether it is the DataTable's or of a component made of a DataTable


def factory(class_name, obj):
    """Qt asks only for a table it has no interface for: a new one every time, never one handed out before. Qt asks
    for each class of the object, its own first, until a factory answers (Qt Quick's answers at the first for any
    accessible item): so the whole chain is read at the first call, as a component made of a DataTable is a table
    too, never through obj.metaObject().

    What a class name answers is kept: whether that class is the DataTable's or inherits from it, which is the
    class's own and the same for every object (QML numbers its classes once in a process). A page brings thousands
    of elements of a few classes, and Qt asks for every class of each: reading the whole chain again at every call
    cost up to 61 ms on opening Quotario's Price list (3,921 calls, 04/12/2026)."""
    table = _TABLE_CLASSES.get(class_name)
    if table is None:
        names = class_names(obj)
        own = names[names.index(class_name):] if class_name in names else names
        table = any(name.startswith('DataTable_QMLTYPE_') for name in own)
        if len(_TABLE_CLASSES) > 4096:
            _TABLE_CLASSES.clear()
        _TABLE_CLASSES[class_name] = table
    if not table:
        return None
    _forget_deleted()
    interface = _tables[table_key(obj)] = AccessibleTable(obj)
    return interface


def install():
    QAccessible.installFactory(factory)
