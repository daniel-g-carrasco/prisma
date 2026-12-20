# SPDX-License-Identifier: GPL-3.0-or-later
"""Per-window Casa dialog state. The host persists the committed map with its other preferences."""

from PySide6.QtCore import Property, QObject, Signal, Slot


class NavigationPreferences(QObject):
    changed = Signal()
    draftChanged = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self._values = {}
        self._draft = {}

    values = Property("QVariantMap", lambda self: self._values.copy(), notify=changed)
    draft = Property("QVariantMap", lambda self: self._draft.copy(), notify=draftChanged)

    def restore(self, value):
        self._values = dict(value) if isinstance(value, dict) else {}
        self.changed.emit()

    @Slot("QVariantMap")
    def edit(self, values):
        self._draft = dict(values)
        self.draftChanged.emit()

    def register(self, controller, title, source):
        def accept():
            self.restore(self._draft)
            controller.settings.save()

        def begin():
            self.edit(self._values)
            return {"title": title, "source": source, "accept": accept}

        controller.dialogs.register("navigation3D", begin)
