# SPDX-License-Identifier: GPL-3.0-or-later
"""Casa section v1, no persistence. Load/save functions belong to the host."""
from copy import deepcopy
from dataclasses import dataclass
from typing import ClassVar
from weakref import WeakValueDictionary

from PySide6.QtCore import Property, QObject, Signal, Slot

from .pages import indexed

VERSION = 1
MEMORY_LABELS = {'save': 'Save resources', 'auto': 'Automatic', 'all': 'Use all resources'}


class _MemoryChoice(QObject):
    """All windows using the same process resource manager share the active choice."""
    changed = Signal()
    active: ClassVar = WeakValueDictionary()

    @classmethod
    def for_policy(cls, policy, saved):
        choice = cls.active.get(id(policy))
        if choice is None:
            choice = cls.active[id(policy)] = cls(policy, saved)
        return choice

    def __init__(self, policy, saved):
        super().__init__()
        self.policy = policy
        self.value = saved if isinstance(saved, str) and saved in MEMORY_LABELS else 'auto'
        policy.configure(self.value)

    def choose(self, value):
        if isinstance(value, str) and value in MEMORY_LABELS and value != self.value:
            self.policy.configure(value)
            self.value = value
            self.changed.emit()


@dataclass(frozen=True)
class Section:
    id: str
    title: str
    source: object = ''


class SettingsController(QObject):
    changed = Signal()

    def __init__(self, load=dict, save=lambda value: None, sections=(), parent=None, *, memory_policy=None):
        super().__init__(parent)
        self._save = save
        self._values = {'version': VERSION, 'appearance': {}, 'language': 'en',
                        'reducedMotion': False, 'geometry': {}, 'layout': {}}
        value = load()
        if isinstance(value, dict):
            self._values.update(deepcopy(value))
        self._memory = None
        if memory_policy is not None:
            self._memory = _MemoryChoice.for_policy(memory_policy, self._values.pop('memoryMode', None))
            self._memory.changed.connect(self.changed)
        self._sections = indexed(sections)

    @Property('QVariantMap', notify=changed)
    def values(self):
        saved = deepcopy(self._values)
        if self._memory is not None:
            saved['memoryMode'] = self._memory.value
        return saved

    sections = Property('QVariantList', lambda self: [{'id': s.id, 'title': s.title, 'source': s.source}
                                                     for s in self._sections.values()], constant=True)

    @Slot(str, 'QVariant')
    def set_value(self, key, value):
        if key == 'memoryMode' and self._memory is not None:
            self._memory.choose(value)
            return
        if key not in ('appearance', 'language', 'reducedMotion', 'geometry', 'layout'):
            return
        valid = {'appearance': dict, 'language': str, 'reducedMotion': bool, 'geometry': dict, 'layout': dict}
        if not isinstance(value, valid[key]):
            raise TypeError('Invalid Casa preference: ' + key)
        if key == 'language' and not value:
            raise ValueError('Empty language')
        self._values[key] = deepcopy(value)
        self.changed.emit()

    @Slot()
    def save(self):
        self._save(self.values)
