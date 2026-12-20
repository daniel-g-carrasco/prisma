# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only property sets for Casa's virtual table."""
from PySide6.QtCore import QAbstractTableModel, QLocale, QModelIndex, Qt, Slot
from PySide6.QtGui import QGuiApplication

from prisma.gui.casa.columns import Column, ColumnsController
from prisma.gui.casa.table_state import TableState
from prisma.i18n import _


class ReadOnlyTable(QAbstractTableModel):
    def __init__(self, parent, columns):
        super().__init__(parent)
        self.keys = tuple(column.key for column in columns)
        self.titles = [column.title for column in columns]
        self.columns = ColumnsController(self)
        self.columns.configure(columns)
        self.state = TableState(self)
        self.rows = []
        self.order = []
        self.lookup = {}

    def roleNames(self):
        return {0: b"display", 256: b"decor"}

    def rowCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else len(self.keys)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and index.row() < len(self.order):
            if role == 0:
                return self.rows[self.order[index.row()]][index.column()]
            if role == 256:
                return index.row() % 2

    @Slot(int, result=str)
    def rowKey(self, row):
        return str(self.order[row]) if 0 <= row < len(self.order) else ""

    @Slot(str, result=int)
    def rowForKey(self, key):
        return self.lookup.get(key, -1)

    @Slot(str, str, result=str)
    def fullText(self, key, column):
        if key in self.lookup and column in self.keys:
            return self.rows[int(key)][self.keys.index(column)]
        return ""

    @Slot("QStringList", "QStringList")
    def copy(self, keys, columns):
        QGuiApplication.clipboard().setText("\n".join(
            "\t".join(self.fullText(key, col) for col in columns) for key in keys
        ))

    def load(self, rows):
        self.state.clear()
        self._reset(rows, list(range(len(rows))))

    @Slot(str, str)
    def orderBy(self, column, direction):
        order = list(range(len(self.rows)))
        if direction != "none":
            at = self.keys.index(column)
            order.sort(key=lambda i: self.rows[i][at].casefold(), reverse=direction == "descending")
        self._reset(self.rows, order)

    def _reset(self, rows, order):
        self.beginResetModel()
        self.rows, self.order = rows, order
        self.lookup = {str(key): i for i, key in enumerate(order)}
        self.endResetModel()


class Attributes(ReadOnlyTable):
    """Keep the original rows for reports. Only the screen groups and formats them."""

    def __init__(self, parent):
        super().__init__(parent, [
            Column("property", _("Property"), preferred=138, flexible=True, fixed=True),
            Column("value", _("Value"), preferred=104, flexible=True),
            Column("source", _("Source"), preferred=94, visible=False),
        ])
        self.groups = {}
        self.cells = {}
        self.numbers = {}
        self.closed = set()
        self.visible = []

    def inspect(self, data=None, obj=None):
        rows, self.groups, self.cells, self.numbers = [], {}, {}, {}
        self.closed.clear()
        if obj is not None:
            from meridiana_ifc import inspection

            values = inspection.values(data, obj)
            for key, (title, props) in inspection.property_sets(data, obj):
                if not props:
                    continue
                group = "set/" + key
                self.groups[group] = []
                self.cells[group] = (title, str(len(props)), "#" + key)
                for name, value in props.items():
                    i = len(rows)
                    self.groups[group].append(i)
                    rows.append(next(values))
                    _, text, source = rows[i]
                    if isinstance(value, (int, float)) and not isinstance(value, bool):
                        self.numbers[i] = value
                        text = self._format(value) + text[len(str(value)):]
                    self.cells[str(i)] = (name, text, source)
        self.rows = rows
        self.state.clear()
        self.orderBy("", "none")
        return rows

    @staticmethod
    def _format(value):
        locale = QLocale()
        if isinstance(value, int):
            return locale.toString(value) if -(2**63) <= value < 2**63 else str(value)
        if 0 < abs(value) < .001:
            return locale.toString(value, "g", 5)
        return locale.toString(value, "f", 3).rstrip("0").removesuffix(locale.decimalPoint())

    @Slot(str)
    def toggle(self, key):
        if key in self.groups:
            self.closed.symmetric_difference_update([key])
            self._project()

    @Slot(str, str)
    def orderBy(self, column, direction):
        at = self.keys.index(column) if direction != "none" and column in self.keys else None

        def rank(i):
            if at == 1 and i in self.numbers:
                return (0, self.numbers[i])
            return (1, self.cells[str(i)][at].casefold())

        self.order = []
        for items in self.groups.values():
            items.sort(key=rank if at is not None else None, reverse=direction == "descending")
            self.order.extend(items)
        self._project()

    def _project(self):
        self.beginResetModel()
        self.visible = []
        for key, items in self.groups.items():
            self.visible.append(key)
            if key not in self.closed:
                self.visible.extend(map(str, items))
        self.lookup = {key: i for i, key in enumerate(self.visible)}
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else len(self.visible)

    @Slot(int, result=str)
    def rowKey(self, row):
        return self.visible[row] if 0 <= row < len(self.visible) else ""

    @Slot(str, str, result=str)
    def fullText(self, key, column):
        return self.cells[key][self.keys.index(column)] if key in self.cells and column in self.keys else ""

    @Slot(str, str, result=bool)
    def numeric(self, key, column):
        return column == "value" and (key in self.groups or (key.isdecimal() and int(key) in self.numbers))

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and (key := self.rowKey(index.row())):
            if role == 0:
                return self.cells[key][index.column()]
            if role == 256:
                if key in self.groups:
                    return 256 | (0 if key in self.closed else 1024)
                return 2 | (index.row() % 2)
