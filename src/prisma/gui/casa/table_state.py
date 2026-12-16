# SPDX-License-Identifier: GPL-3.0-or-later
"""Per-view, in-memory keyed selection and reset anchors. No persistence."""
from PySide6.QtCore import Property, QObject, Signal, Slot


class TableState(QObject):
    changed = Signal()
    beforeReset = Signal()
    restoreRequested = Signal(int, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.model = None
        self._current = ''
        self._column = ''
        self._selected = []
        self._single = False
        self._anchor = ''
        self._offset = 0.0
        self._lead = ''
        self._saved = None
        self._order = []
        self._filter_return = None
        self._filter_order = []
        self._filter_active = False

    currentKey = Property(str, lambda self: self._current, notify=changed)
    currentColumn = Property(str, lambda self: self._column, notify=changed)
    selectedKeys = Property('QStringList', lambda self: self._selected, notify=changed)
    anchorKey = Property(str, lambda self: self._anchor, notify=changed)

    @Slot(QObject)
    def bind_model(self, model):
        if self.model is model:
            return
        if self.model:
            self.model.modelAboutToBeReset.disconnect(self._before_reset)
            self.model.modelReset.disconnect(self._after_reset)
            self.model.rowsAboutToBeRemoved.disconnect(self._removing)
            self.model.rowsInserted.disconnect(self._rows_changed)
            self.model.rowsRemoved.disconnect(self._rows_changed)
            self.model.rowsMoved.disconnect(self._rows_changed)
        self.model = model
        self.clear()
        if model:
            model.modelAboutToBeReset.connect(self._before_reset)
            model.modelReset.connect(self._after_reset)
            model.rowsAboutToBeRemoved.connect(self._removing)
            model.rowsInserted.connect(self._rows_changed)
            model.rowsRemoved.connect(self._rows_changed)
            model.rowsMoved.connect(self._rows_changed)

    def _rows_changed(self, *_):
        self.changed.emit()

    @Slot()
    def clear(self):
        self._current = self._column = self._anchor = self._lead = ''
        self._selected = []
        self._offset = 0.0
        self._saved = self._filter_return = None
        self._filter_order = []
        self._filter_active = False
        self._order = []
        self.changed.emit()

    @Slot(str, float)
    def set_anchor(self, key, offset):
        self._anchor, self._offset = key, offset

    @Slot(str)
    def set_column(self, key):
        self._column = key
        self.changed.emit()

    @Slot(str)
    def set_current(self, key):
        self._current = key
        self.changed.emit()

    @Slot(bool)
    def set_filter_active(self, active):
        self._filter_active = active

    @Slot(bool)
    def set_single_selection(self, single):
        self._single = single
        if single and len(self._selected) > 1:
            self.choose(self._current if self._current in self._selected else self._selected[0], 0)

    @Slot(str, result=bool)
    def selectable(self, key):
        predicate = getattr(self.model, 'rowSelectable', None)
        return bool(key) and (predicate is None or predicate(key))

    def _standalone(self, key):
        """An insertion row may be selected on its own but never as part of a range or Select All."""
        predicate = getattr(self.model, 'rowStandalone', None)
        return bool(predicate and predicate(key))

    def _in_group(self, key):
        return self.selectable(key) and not self._standalone(key)

    @Slot(str, int)
    def choose(self, key, modifiers):
        if not self.model or self.model.rowForKey(key) < 0:
            return
        if not self.selectable(key):
            self.set_current(key)
            return
        if self._single or self._standalone(key):
            modifiers = 0
        elif modifiers and len(self._selected) == 1 and self._standalone(self._selected[0]):
            self._selected = []
        if modifiers & 0x02000000 and self._lead:
            a, b = self.model.rowForKey(self._lead), self.model.rowForKey(key)
            a = max(0, a)
            interval = [self.model.rowKey(r) for r in range(min(a, b), max(a, b)+1)]
            interval = [k for k in interval if self._in_group(k)]
            self._selected = list(dict.fromkeys(self._selected+interval)) if modifiers & 0x04000000 else interval
        elif modifiers & 0x04000000:
            self._selected = [k for k in self._selected if k != key] if key in self._selected else self._selected + [key]
            self._lead = key
        else:
            self._selected = [key]
            self._lead = key
        self._current = key
        self.changed.emit()

    @Slot()
    def select_all(self):
        """Ctrl+A: every row the view shows (after the filters); the current row stays, or the first becomes it."""
        if not self.model or not self.model.rowCount():
            return
        eligible = (k for r in range(self.model.rowCount()) if self._in_group(k := self.model.rowKey(r)))
        if self._single:
            key = self._current
            if not self.selectable(key):
                key = next((k for k in self._selected if self.selectable(k)), '') or next(eligible, '')
            self._selected = [key] if key else []
        else:
            self._selected = list(eligible)
        if self._selected and self._current not in self._selected:
            self._current = self._selected[0]
        self._lead = self._lead if self.model.rowForKey(self._lead) >= 0 else self._current
        self.changed.emit()

    @Slot()
    def clear_selection(self):
        """Esc: no row chosen; the current row stays where it is for the keys."""
        if self._selected:
            self._selected = []
            self.changed.emit()

    def _view_state(self):
        return {'anchor': self._anchor, 'offset': self._offset, 'current': self._current,
                'column': self._column, 'selection': list(self._selected), 'lead': self._lead}

    @Slot(result='QVariantMap')
    def capture_view(self):
        expansions = self.model.capture_expansions() if self.model and hasattr(self.model, 'capture_expansions') else []
        return self._view_state() | {'expansions': expansions}

    def _before_reset(self):
        self.beforeReset.emit()
        self._saved = self._view_state()
        # Only keys up to the anchor are needed for deletion fallback. Model
        # identity queries are reset work, never hot per-cell roles.
        row = self.model.rowForKey(self._anchor)
        self._order = [self.model.rowKey(i) for i in range(row+1)]

    def _after_reset(self):
        saved, self._saved = self._saved or self._view_state(), None
        previous, self._order = self._order, []
        if self._filter_return and not self._filter_active:
            saved, self._filter_return = self._filter_return, None
            previous, self._filter_order = self._filter_order, []
        if saved['anchor'] and self.model.rowForKey(saved['anchor']) < 0:
            if self._filter_active:
                if self._filter_return is None:
                    self._filter_return = saved.copy()
                    self._filter_order = previous
            else:
                saved = saved.copy()
                saved['anchor'] = next((k for k in reversed(previous) if self.model.rowForKey(k) >= 0), self.model.rowKey(0))
        self.restore_view(saved)

    def _removing(self, parent, first, last):
        # Only identities held by this view can need a replacement. Asking for every
        # outgoing key also materializes rows in a lazy model, even far below the viewport.
        held = {self._anchor, self._current, self._lead, *self._selected}
        removed = {key for key in held if key and first <= self.model.rowForKey(key) <= last}
        if not removed:
            return
        mother = self.model.rowKey(first-1) or self.model.rowKey(last+1)
        if self._anchor in removed:
            self._anchor = mother
            self._offset = 0.0
        if self._current in removed:
            self._current = mother
        if self._lead in removed:
            self._lead = mother
        if removed.intersection(self._selected):
            self._selected = [k for k in self._selected if k not in removed]
            if self.selectable(mother) and mother not in self._selected:
                self._selected.append(mother)
        self.changed.emit()

    @Slot('QVariantMap')
    def restore_view(self, state):
        self._anchor = state.get('anchor', '')
        self._offset = float(state.get('offset', 0))
        self._column = state.get('column', '')
        self._lead = state.get('lead', '')
        self._current = state.get('current', '')
        self._selected = list(state.get('selection', []))
        if self.model:
            row = self.model.rowForKey(self._anchor)
            row = max(row, 0)
            if self.model.rowForKey(self._current) < 0:
                self._current = self.model.rowKey(row)
            self._selected = [k for k in self._selected if self.model.rowForKey(k) >= 0 and self.selectable(k)]
            if self._single:
                self._selected = [self._current] if self._current in self._selected else self._selected[:1]
            self.restoreRequested.emit(row, self._offset if self.model.rowForKey(self._anchor) >= 0 else 0)
        self.changed.emit()
