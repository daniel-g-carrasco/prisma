# SPDX-License-Identifier: GPL-3.0-or-later
"""Local and status bar feedback, busy commands and toolbar buttons (docs/29-lavori-in-corso.md)."""
import unittest
from pathlib import Path
from types import MappingProxyType

import _setup
from PySide6.QtCore import QObject, Signal

Work = _setup.shared('gui.casa.scaffold').Work
Motion = _setup.shared('gui.casa.style.design').Motion

CASA = Path(_setup.ROOT) / 'src' / _setup.PACKAGE / 'gui' / 'casa' / 'qml' / 'Casa'


class _Provider:
    slot_commands = MappingProxyType({'count': ('count', 'recount')})
    rows = ({'id': 1, 'slot': 'count', 'title': 'Count files'}, {'id': 2, 'slot': 'other', 'title': 'Other'})


class _Mutable(QObject):
    changed = Signal()
    shown_slots = frozenset({'count'})

    def __init__(self):
        super().__init__()
        self.rows = ({'id': 1, 'slot': 'count', 'fraction': 0.0}, {'id': 2, 'slot': 'other', 'fraction': 0.0})

    def step(self, slot, fraction):
        self.rows = tuple(dict(r, fraction=fraction) if r['slot'] == slot else r for r in self.rows)
        self.changed.emit()


class _Scaffold(QObject):
    def tr(self, text):
        return text


class WorkSign(unittest.TestCase):
    def test_local_feedback_precedes_the_status_bar(self):
        self.assertEqual(Motion.SIGN, 150)
        self.assertIn('interval: Theme.motion.SIGN', (CASA / 'Controls' / 'CardLayout.qml').read_text(encoding='utf8'))
        self.assertGreaterEqual(Motion.PATIENCE, 300)
        self.assertLessEqual(Motion.PATIENCE, 400)

    def test_the_commands_of_a_job_in_progress_are_busy_with_their_tooltip(self):
        scaffold = _Scaffold()
        work = Work(scaffold, _Provider())
        self.assertEqual(set(work.slots), {'count', 'other'})
        busy = work._busy_commands()
        self.assertEqual(set(busy), {'count', 'recount'})
        self.assertEqual(busy['count'], 'Count files in progress: Cancel in the status bar')

    def test_slots_are_told_only_when_the_rows_shown_change(self):
        provider = _Mutable()
        work = Work(_Scaffold(), provider)
        told = []
        work.slotsChanged.connect(lambda: told.append(1))
        provider.step('other', 0.5)                 # a step of a job no page shows: nothing re-read
        self.assertEqual(told, [])
        provider.step('count', 0.5)                 # the row a page shows
        self.assertEqual(len(told), 1)
        self.assertEqual(work.slots['count']['fraction'], 0.5)
        provider.step('count', 0.5)                 # the same row again: nothing
        self.assertEqual(len(told), 1)
        provider.rows = provider.rows[:1]           # a job goes
        provider.changed.emit()
        self.assertEqual(len(told), 2)
        self.assertEqual(set(work.slots), {'count'})

    def test_the_toolbar_button_shows_a_thread_or_a_ring_and_cannot_start_twice(self):
        button = (CASA / 'Shell' / 'PhaseToolButton.qml').read_text(encoding='utf8')
        header = (CASA / 'Shell' / 'PhaseHeader.qml').read_text(encoding='utf8')
        self.assertIn('objectName: "toolBusy"', button)
        self.assertIn('objectName: "toolRing"', button)
        self.assertIn('enabled: !busy &&', header)
        self.assertIn('work.busyCommands[', header)


if __name__ == '__main__':
    unittest.main()
