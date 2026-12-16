# SPDX-License-Identifier: GPL-3.0-or-later
"""The portable end-of-job contract, independent of the sample file counter."""
import unittest

import _setup  # noqa: F401

from ._surface_probe import until
from .shell_fixtures.workbench import WorkbenchFixture
from .test_status_bar import JOB, Jobs


class EndOfJob(WorkbenchFixture, unittest.TestCase):
    def test_only_confirmed_success_gets_a_tick(self):
        jobs = Jobs([])
        _controller, window, _theme = self.make(extra_services={'work': jobs})
        bar = self.find(window, 'statusProgress')
        tick = self.find(window, 'statusProgressDone')
        for index, state in enumerate(('unspecified', 'failed', 'cancelled', 'done'), 1):
            with self.subTest(state=state):
                jobs._rows = [dict(JOB, id=index)]
                jobs.changed.emit()
                until(lambda: bar.isVisible() and bar.opacity() == 1)
                jobs.ended.emit(str(index), state)
                jobs._rows = []
                jobs.changed.emit()
                until(lambda: tick.isVisible() or not bar.isVisible())
                self.assertEqual(tick.isVisible(), state == 'done')
                until(lambda: not bar.isVisible(), timeout=6)
