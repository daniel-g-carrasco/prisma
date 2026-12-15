# SPDX-License-Identifier: GPL-3.0-or-later
"""The remaining time as a job changes pace, total or phase."""
import unittest

import _setup

Eta = _setup.shared("app.workers.eta").Eta


class Estimate(unittest.TestCase):

    def test_at_a_steady_pace_the_estimate_comes_after_the_warm_up_and_counts_down(self):
        eta = Eta()
        said = []
        for t in range(0, 30):
            eta.feed(t, 3.0 * t, 120.0)             # 3 units a second, 40 s in all
            said.append(eta.left(t))
        self.assertEqual(said[:5], [None] * 5, "nothing before 5 s of data")
        for t in range(5, 30):
            self.assertAlmostEqual(said[t], 40.0 - t, delta=0.01)
        self.assertAlmostEqual(eta.left(30.5), 9.5, delta=0.01, msg="between two pieces of data it counts down")

    def test_an_uneven_pace_does_not_make_the_estimate_jump(self):
        eta = Eta()
        done, said = 0.0, []
        for t in range(0, 60):
            done += 1.0 if t % 2 else 5.0           # 3 units a second on average, in jerks
            eta.feed(t, done, 300.0)
            said.append(eta.left(t))
        shown = [s for s in said if s is not None]
        self.assertTrue(shown)
        for before, after in zip(shown, shown[1:], strict=False):
            self.assertLess(after, before, "it counts down, never back up")
        for t in range(25, 60):                     # once the window is full, close to the truth
            self.assertAlmostEqual(said[t], (300 - (3.0 * (t + 1) + (0 if t % 2 else 2))) / 3.0, delta=1.5)

    def test_a_total_that_grows_changes_what_is_left_not_the_pace(self):
        eta = Eta()
        for t in range(0, 7):
            eta.feed(t, 10.0 * t, 100.0)
        self.assertAlmostEqual(eta.left(6), 4.0)
        eta.feed(7, 70.0, 200.0)                    # more tiles found: twice the work
        self.assertAlmostEqual(eta.left(7), 13.0, msg="taken at once, not started again")

    def test_a_new_phase_counted_from_zero_starts_the_measure_again(self):
        eta = Eta()
        for t in range(0, 8):
            eta.feed(t, 10.0 * t, 100.0)
        self.assertIsNotNone(eta.left(7))
        eta.feed(8, 0.0, 50.0)                      # the next pass counts its own units from zero
        for t in range(9, 13):
            eta.feed(t, 2.0 * (t - 8), 50.0)
            self.assertIsNone(eta.left(t), "warm again before a time is said")
        eta.feed(13, 10.0, 50.0)
        self.assertAlmostEqual(eta.left(13), 20.0, msg="the new pace alone: 2 units a second, 40 left")
