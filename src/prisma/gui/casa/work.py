# SPDX-License-Identifier: GPL-3.0-or-later
"""Deliver a toolkit-independent job center's events on its Qt owner's thread."""
import time

from PySide6.QtCore import QObject, Qt, QTimer, Signal, Slot

PERIOD_MS = 50
REST_MS = 4


class WorkBridge(QObject):
    _woken = Signal()
    ended = Signal(str, str)    # a job leaving the bar: its row's id and how it ended (app/workers/job.py ENDS)

    def __init__(self, center_factory, parent=None):
        super().__init__(parent)
        self._closed = False
        self._last = 0.0
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._turn)
        self._woken.connect(self._wake, Qt.ConnectionType.QueuedConnection)
        self.center = center_factory(post=self._post)
        self.center.subscribe_ends(lambda handle: self.ended.emit(str(handle.id), handle.state))

    def _post(self):
        if not self._closed:
            self._woken.emit()

    @Slot()
    def _wake(self):
        if self._closed or self._timer.isActive():
            return
        since = (time.perf_counter() - self._last) * 1000
        self._timer.start(int(max(0, PERIOD_MS - since)))

    @Slot()
    def _turn(self):
        if self._closed:
            return
        self._last = time.perf_counter()
        if self.center.pump() and not self._closed:
            spent = (time.perf_counter() - self._last) * 1000
            self._timer.start(int(min(PERIOD_MS, max(REST_MS, spent))))

    def close(self):
        self._closed = True
        self._timer.stop()
        self.center.close()
