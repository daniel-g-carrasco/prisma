# SPDX-License-Identifier: GPL-3.0-or-later
"""The budget of what the program keeps in memory: its three choices, the shares of the kinds of cache, a budget
that counts what the caches hold (it does not shrink by itself), one place that makes every cache give memory back
when the machine gets short, the prudence of a PC with 8 GB, and the two containers. The machine's memory is made
up (system_memory, memory_is_short)."""
import os
import threading
import unittest
from unittest import mock

import _setup

resources = _setup.shared("core.compute.resources")

GIB, MIB = resources.GIB, resources.MIB
SHARES = {"results": 0.25, "parts": 0.10, "images": 0.12, "scenes": 0.05, "models": 0.15}
SHARES_ALL = {"results": 0.35, "parts": 0.15, "images": 0.15, "scenes": 0.08, "models": 0.20}
_environment = mock.patch.dict(os.environ)      # configure() writes MY_APP_MEMORY_MODE for the processes it starts


def setUpModule():
    _environment.start()
    found = resources.setup_arguments()
    unittest.addModuleCleanup(lambda: resources.setup(*found))
    unittest.addModuleCleanup(_environment.stop)
    resources.setup("MY_APP", SHARES, SHARES_ALL, {"tiles": "images"})


class Machine:
    """A PC of `total` bytes with `free` bytes free before the program's caches: what they hold is not available."""

    def __init__(self, total, free, short=False):
        self.total, self.free, self.short = total, free, short
        self.held = resources.held          # the bytes really held, whatever the budget is told

    def memory(self):
        return self.total, max(0, self.free - self.held())

    def patch(self):
        return (mock.patch.object(resources, "system_memory", self.memory),
                mock.patch.object(resources, "memory_is_short", lambda: self.short))


class Base(unittest.TestCase):
    def setUp(self):
        watch = mock.patch.dict(os.environ, {"MY_APP_MEMORY_WATCH": "0"})
        watch.start()
        self.addCleanup(watch.stop)
        resources.configure("auto")
        self.addCleanup(resources.configure, "auto")
        # only this test's caches: those of the other tests of the process counted for nothing
        saved = dict(resources._CACHES)
        resources._CACHES.clear()
        self.addCleanup(lambda: (resources._CACHES.clear(), resources._CACHES.update(saved)))
        look = dict(resources._LOOK)
        self.addCleanup(lambda: resources._LOOK.update(look))
        resources._LOOK.update(budget=None, short=False)

    def machine(self, *args, **kwargs):
        machine = Machine(*args, **kwargs)
        for patch in machine.patch():
            patch.start()
            self.addCleanup(patch.stop)
        return machine


def size(value):
    """The values of these caches are their size: nothing is allocated."""
    return value


class Setup(Base):
    def test_an_explicit_launch_mode_survives_the_saved_setting(self):
        old = resources.setup_arguments()
        self.addCleanup(resources.setup, *old)
        with mock.patch.dict(os.environ, {"LAUNCH_MEMORY_MODE": "all"}):
            resources.setup("LAUNCH", {})
            resources.configure("save")
            self.assertEqual(resources.mode(), "all")
            resources.apply_parent_mode("save", None)
            self.assertEqual(resources.mode(), "save")

    def test_the_program_gives_its_table_and_its_processes_take_the_choice(self):
        self.assertEqual((resources.CACHE_SHARES, resources.CACHE_SHARES_ALL), (SHARES, SHARES_ALL))
        self.assertEqual(resources.variable("PRELOAD"), "MY_APP_PRELOAD")
        self.assertEqual(resources.thread_name("memory-watch"), "my-app-memory-watch")
        resources.configure("save")
        self.assertEqual(os.environ["MY_APP_MEMORY_MODE"], "save")      # what a process started now takes
        with mock.patch.object(resources, "_MODE", "auto"):             # a process just started
            resources.setup(*resources.setup_arguments())
            self.assertEqual(resources.mode(), "save")
        with mock.patch.dict(os.environ, {"MY_APP_MEMORY_MODE_FORCED": "all"}):
            resources.configure("save")                                 # the forced choice wins
            self.assertEqual((resources.mode(), os.environ["MY_APP_MEMORY_MODE"]), ("all", "all"))
        resources.setup("MY_APP", SHARES)                               # «all» without its own shares
        self.addCleanup(resources.setup, "MY_APP", SHARES, SHARES_ALL, {"tiles": "images"})
        self.assertEqual(resources.CACHE_SHARES_ALL, SHARES)


class Shares(Base):
    def test_idle_space_is_lent_and_returned_for_a_guaranteed_admission(self):
        self.machine(8 * GIB, 3 * GIB)
        models = resources.kept("models", size)
        results = resources.cache("results", size)
        for index in range(8):
            self.assertTrue(models.put(index, 120 * MIB))
        self.assertGreater(models.bytes(), resources.cache_limit("models"))
        self.assertTrue(results.put("current", 200 * MIB))
        self.assertEqual(results.bytes(), 200 * MIB)
        self.assertLessEqual(models.bytes() + results.bytes(), GIB)
        self.assertEqual(list(models), list(range(2, 8)))
        # A second cache of this kind shares the same guarantee.
        with mock.patch.dict(os.environ, {"MY_APP_MEMORY_LOANS": "0"}):
            another = resources.kept("results", size)
            self.assertFalse(another.put("too big", 100 * MIB))
            self.assertTrue(another.put("fits", 50 * MIB))
    def test_pressure_shares_one_guarantee_and_destroys_values_on_the_owner(self):
        machine = self.machine(8 * GIB, 4 * GIB)
        posted = []
        first = resources.cache("images", size, post=posted.append)
        second = resources.kept("tiles", size, post=posted.append)
        for key in range(10):
            first.put(key, 16 * MIB)
            second.put(key, 16 * MIB)
        machine.free = 3 * GIB
        guard = threading.Thread(target=lambda: (resources.give_back(), resources.give_back()))
        guard.start()
        guard.join(2)
        self.assertFalse(guard.is_alive())
        self.assertEqual(len(posted), 2)
        self.assertEqual(first.bytes() + second.bytes(), 320 * MIB)
        for call in posted:
            call()
        self.assertLessEqual(first.bytes() + second.bytes(), resources.cache_limit("images"))

    def test_watch_snapshot_serves_cache_limits_until_the_next_read(self):
        memory = mock.Mock(return_value=(8 * GIB, 4 * GIB))
        with (mock.patch.object(resources, "system_memory", memory),
              mock.patch.object(resources, "memory_is_short", return_value=False),
              mock.patch.object(resources, "_WATCH", [True])):
            resources.look()
            for _ in range(25):
                self.assertEqual(resources.cache_limit("results"), GIB // 2)
            self.assertEqual(memory.call_count, 1)
            memory.return_value = (8 * GIB, 3 * GIB)
            resources.look()
            self.assertEqual(resources.cache_limit("results"), GIB // 4)
            self.assertEqual(memory.call_count, 2)

    def test_new_workers_cannot_spend_the_bytes_existing_caches_are_using(self):
        with mock.patch.dict(os.environ, {"MY_APP_MEMORY_FAKE": "8192,3072"}):
            cache = resources.Kept(lambda: 4 * GIB, size)
            cache["kept"] = 2 * GIB
            self.assertEqual(resources.budget().bytes(), 3 * GIB)
            self.assertEqual(resources.room(), GIB)
    def test_worker_quota_follows_each_job_and_limits_real_cache_admission(self):
        self.machine(32 * GIB, 20 * GIB)
        self.addCleanup(resources.ceiling, None)
        free = resources.budget().bytes()
        resources.ceiling(716 * MIB)
        self.assertEqual(resources.budget().bytes(), 716 * MIB)
        cache = resources.Cache(lambda: resources.cache_limit("results"), size)
        cache.put("big", 300 * MIB)
        self.assertEqual(cache.bytes(), 0)
        with mock.patch.object(resources, "system_memory", return_value=None):
            resources.ceiling(8 * MIB)
            self.assertEqual(resources.budget().bytes(), 8 * MIB)
            self.assertLessEqual(resources.cache_limit("results"), 8 * MIB)
        resources.ceiling(None)
        self.assertEqual(resources.budget().bytes(), free)

    def test_the_shares_and_the_old_names(self):
        self.machine(32 * GIB, 20 * GIB)
        self.assertEqual(resources.cache_limit("tiles"), resources.cache_limit("images"))   # an old name
        self.assertEqual(resources.cache_limit("images"), int(18 * GIB * 0.12))
        self.assertEqual(resources.cache_limit("unnamed"), int(18 * GIB * resources.DEFAULT_SHARE))
        resources.configure("all")
        self.assertEqual(resources.cache_limit("models"), int(19 * GIB * 0.20))


class Modes(Base):
    def test_the_three_choices_and_what_each_may_spend(self):
        machine = (32 * GIB, 20 * GIB)
        # what the caches of this process hold counts as available; none here
        with mock.patch.object(resources, "system_memory", lambda: machine), \
                mock.patch.object(resources, "held", lambda: 0), \
                mock.patch.object(resources, "memory_is_short", lambda: False):
            self.assertEqual(resources.Budget(mode="auto").bytes(), 18 * GIB)
            self.assertEqual(resources.Budget(mode="all").bytes(), 19 * GIB)
            self.assertEqual(resources.Budget(mode="save").bytes(), int(32 * GIB * resources.SAVE_SHARE))
            self.assertEqual(resources.Budget(mode="nonsense").mode, "auto")
            with mock.patch.dict(os.environ, {"MY_APP_PRELOAD": ""}), \
                    mock.patch.object(resources, "on_battery", lambda: False):
                for mode, ahead in (("save", False), ("auto", True), ("all", True)):
                    resources.configure(mode)
                    self.assertEqual((resources.mode(), resources.preload()), (mode, ahead))
                    self.assertEqual(os.environ["MY_APP_MEMORY_MODE"], mode)   # what a process started takes
                resources.configure("all")
                self.assertGreater(resources.cache_limit("results"), 0.3 * 19 * GIB)
                resources.configure("auto")
                self.assertEqual(resources.cache_limit("results"), int(18 * GIB * 0.25))
                with mock.patch.object(resources, "on_battery", lambda: True):
                    self.assertFalse(resources.preload())      # on battery only «all» prepares ahead
                    resources.configure("all")
                    self.assertTrue(resources.preload())
        # a PC with little free: everything down to a quarter, nothing ahead
        with mock.patch.object(resources, "system_memory", lambda: (8 * GIB, 5 * GIB)), \
                mock.patch.object(resources, "held", lambda: 0), \
                mock.patch.object(resources, "memory_is_short", lambda: True), \
                mock.patch.dict(os.environ, {"MY_APP_PRELOAD": ""}):
            resources.configure("auto")
            self.assertEqual(resources.budget().bytes(), 3 * GIB // 4)
            self.assertFalse(resources.preload())

    def test_the_trials_fix_a_share_or_what_is_prepared_ahead(self):
        with mock.patch.object(resources, "system_memory", lambda: (32 * GIB, 20 * GIB)), \
                mock.patch.object(resources, "memory_is_short", lambda: False):
            with mock.patch.dict(os.environ, {"MY_APP_MEMORY_SHARE": "0.25"}):
                resources.configure("all")
                self.assertEqual(resources.budget().bytes(), 8 * GIB)
            resources.configure(0.5)                    # an old setting that was a share
            self.assertEqual((resources.mode(), resources.budget().bytes()), ("auto", 16 * GIB))
            for forced, ahead in (("0", False), ("1", True)):
                with mock.patch.dict(os.environ, {"MY_APP_PRELOAD": forced}):
                    resources.configure("save")
                    self.assertEqual(resources.preload(), ahead)

    def test_what_is_in_use_is_read(self):
        use = resources.in_use()
        self.assertGreater(use["window"], 0)
        self.assertGreaterEqual(use["helpers"], 0)
        self.assertGreater(use["total"], 0)


class Counted(Base):
    def test_a_budget_that_counts_what_is_held_does_not_shrink_by_itself(self):
        # read on the available memory alone, the caches full, the budget fell to S/(1+S) of the free memory
        self.machine(32 * GIB, 20 * GIB)
        caches = [resources.Cache(lambda k=kind: resources.cache_limit(k), size) for kind in ("results", "parts")]
        start = resources.budget().bytes()
        for _round in range(30):                        # every cache filled again and again up to its limit
            for cache in caches:
                cache.put(_round, 256 * MIB)
        self.assertEqual(resources.budget().bytes(), start)
        self.assertGreater(resources.held(), 0.30 * start)             # 0,25 + 0,10 of the budget, nearly
        with mock.patch.object(resources, "held", lambda: 0):           # what the budget would be otherwise
            self.assertLess(resources.budget().bytes(), 0.75 * start)

    def test_what_is_held_never_makes_more_than_the_machine(self):
        self.machine(8 * GIB, 8 * GIB)
        kept = resources.Kept(lambda: 8 * GIB, size)
        kept["a"] = 1 * MIB
        with mock.patch.object(resources, "held", lambda: 6 * GIB):
            self.assertEqual(resources.Budget(mode="auto").bytes(), 6 * GIB)    # 8 GB less the reserve, no more
            self.assertEqual(resources.Budget(mode="save").bytes(), int(8 * GIB * resources.SAVE_SHARE))


class GiveBack(Base):
    def test_another_program_takes_memory_and_every_cache_gives_back(self):
        machine = self.machine(32 * GIB, 20 * GIB)
        costly = resources.Cache(lambda: resources.cache_limit("results"), size)
        images = resources.Kept(lambda: resources.cache_limit("images"), size)
        costly.put("year", 1 * GIB, cost=60)
        for n in range(8):
            costly.put(n, 512 * MIB, cost=0.1)
            images[n] = 256 * MIB
        self.assertFalse(resources.look())               # the first look only sets the mark
        held = resources.held()
        machine.free -= 2 * GIB                          # a little: under the hysteresis, nothing
        self.assertFalse(resources.look())
        machine.free -= 10 * GIB                         # another program took 12 GB: the budget fell by 70 %
        self.assertTrue(resources.look())
        given = resources.give_back()
        self.assertGreater(given, 0)
        self.assertEqual(resources.held(), held - given)
        self.assertLessEqual(costly.bytes(), resources.cache_limit("results"))
        self.assertLessEqual(images.bytes(), resources.cache_limit("images"))
        self.assertIn("year", costly)                    # the costly result stays
        self.assertFalse(resources.look())               # the new mark: the next look is quiet

    def test_the_system_says_it_is_short_once_and_the_caches_give_back(self):
        machine = self.machine(16 * GIB, 10 * GIB)
        self.assertFalse(resources.look())
        machine.short = True
        self.assertTrue(resources.look())                # a quarter of the budget, and the system said it
        self.assertFalse(resources.look())               # still short: once
        machine.short = False
        self.assertFalse(resources.look())               # back: the mark only goes up

    def test_early_pressure_signal_reduces_the_budget_before_the_average_is_high(self):
        self.machine(8 * GIB, 4 * GIB)
        self.assertFalse(resources.look())
        with mock.patch.object(resources, "_WATCH", [True]):
            self.assertTrue(resources.look(pressure=True))
            self.assertEqual(resources.budget().bytes(), GIB // 2)
            self.assertFalse(resources.look(pressure=True))

    def test_document_release_runs_the_allocator_on_the_guard_thread(self):
        completed = threading.Event()
        threads = []

        def reclaim():
            threads.append(threading.get_ident())
            completed.set()

        with mock.patch.object(resources, "_WATCH", []), mock.patch.object(
                resources.procmem, "can_trim_heap", return_value=True), mock.patch.object(
                resources.procmem, "trim_heap", side_effect=reclaim), mock.patch.dict(
                os.environ, {"MY_APP_MEMORY_WATCH": "1"}):
            resources.release_unused()
            try:
                self.assertTrue(completed.wait(2))
                self.assertNotEqual(threads[0], threading.get_ident())
            finally:
                resources._WATCH[0].set()

    def test_guard_wakes_for_pressure_without_waiting_for_its_poll(self):
        from contextlib import nullcontext
        wake = threading.Event()
        sleeping = threading.Event()
        trimmed = threading.Event()

        def pressure(seconds):
            sleeping.set()
            return wake.wait(seconds)

        self.machine(8 * GIB, 4 * GIB)
        cache = resources.kept("results", size)
        cache["model"] = GIB
        with mock.patch.object(resources, "_WATCH", []), mock.patch.object(
                resources.procmem, "pressure_wait", return_value=nullcontext(pressure)), mock.patch.dict(
                os.environ, {"MY_APP_MEMORY_WATCH": "1"}), mock.patch.object(
                resources, "give_back", wraps=resources.give_back) as give:
            def return_memory():
                result = give._mock_wraps()
                trimmed.set()
                return result
            give.side_effect = return_memory
            resources.watch(every=60)
            try:
                self.assertTrue(sleeping.wait(2))
                wake.set()
                self.assertTrue(trimmed.wait(2))
                self.assertEqual(cache.bytes(), 0)
            finally:
                resources._WATCH[0].set()
                wake.set()

    def test_the_watch_runs_in_a_thread_of_its_own_once(self):
        machine = self.machine(32 * GIB, 20 * GIB)
        cache = resources.Kept(lambda: resources.cache_limit("models"), size)
        for n in range(20):
            cache[n] = 128 * MIB
        trimmed = threading.Event()
        real = cache.trim

        def trim():
            real()
            trimmed.set()
        cache.trim = trim
        self.assertFalse(resources.look())              # the mark of a machine with 20 GB free
        self.addCleanup(lambda: [stop.set() for stop in resources._WATCH] and None)
        self.addCleanup(resources._WATCH.clear)
        with mock.patch.dict(os.environ, {"MY_APP_MEMORY_WATCH": "0"}):
            self.assertFalse(resources.watch(0.01))      # off when the environment says so
        with mock.patch.object(resources, "_WATCH", []), mock.patch.dict(os.environ, {"MY_APP_MEMORY_WATCH": "1"}):
            self.assertTrue(resources.watch(0.01))
            self.assertFalse(resources.watch(0.01))      # once per process
            watcher = next(t for t in threading.enumerate() if t.name == "my-app-memory-watch")
            self.assertTrue(watcher.daemon)
            machine.free = 4 * GIB
            self.assertTrue(trimmed.wait(5))
            for stop in resources._WATCH:
                stop.set()
        self.assertLessEqual(cache.bytes(), resources.cache_limit("models"))


class Small(Base):
    def test_a_pc_with_8_gb_stays_prudent(self):
        # 8 GB with 3 free: about 1 GB of budget, a little more counting what is held, nothing prepared ahead
        machine = self.machine(8 * GIB, 3 * GIB)
        scenes = resources.Kept(lambda: resources.cache_limit("scenes"), size)
        for n in range(10):
            scenes[n] = 20 * MIB
        self.assertEqual(resources.budget().bytes(), 1 * GIB)          # the 200 MB held are this budget's already
        self.assertEqual(resources.cache_limit("scenes"), int(GIB * 0.05))
        self.assertLessEqual(scenes.bytes(), resources.cache_limit("scenes"))
        with mock.patch.dict(os.environ, {"MY_APP_PRELOAD": ""}), \
                mock.patch.object(resources, "on_battery", lambda: False):
            self.assertFalse(resources.preload())
            resources.configure("save")
            self.assertLessEqual(resources.budget().bytes(), int(8 * GIB * resources.SAVE_SHARE))
            self.assertFalse(resources.preload())
            resources.configure("all")
            self.assertEqual(resources.budget().bytes(), 2 * GIB)        # 3 GB less the 1 GB of «all»
            self.assertTrue(resources.preload())
            machine.short = True                         # the system short: a quarter, nothing ahead
            self.assertEqual(resources.budget().bytes(), 2 * GIB // 4)
            self.assertFalse(resources.preload())
            self.assertEqual(resources.cache_limit("scenes"), int(GIB // 2 * 0.08))
            resources.configure("auto")
            self.assertEqual(resources.cache_limit("scenes"), 32 * MIB)  # 512 MB / 4 x 0,05 under the floor


class KeptAndCache(unittest.TestCase):
    def test_kept_counts_its_bytes_and_lets_the_oldest_go(self):
        limit = [100]
        kept = resources.Kept(lambda: limit[0], len, most=3)
        self.assertEqual(kept, {})
        kept["a"], kept["b"], kept["c"] = b"x" * 40, b"y" * 40, b"z" * 30
        self.assertEqual(list(kept), ["b", "c"])         # over 100 bytes: the oldest went
        kept.get("b")                                    # asked for: now the last to go
        kept["d"], kept["e"] = b"1", b"22"
        self.assertEqual(list(kept), ["b", "d", "e"])    # at most three
        self.assertEqual(kept.bytes(), 43)
        kept["big"] = b"w" * 101                         # larger than the limit alone: not kept
        self.assertNotIn("big", kept)
        self.assertEqual(kept.pop("b"), b"y" * 40)
        self.assertEqual((kept.bytes(), kept.pop("none", None)), (3, None))
        kept["d"] = b"1234"                              # put again: counted once
        self.assertEqual((list(kept), kept.bytes()), (["e", "d"], 6))
        limit[0] = 4
        kept.trim()
        self.assertEqual((list(kept), kept.bytes()), (["d"], 4))
        kept.clear()
        self.assertEqual((kept, kept.bytes()), ({}, 0))
        self.assertIn(kept, resources.registered())

    def test_a_value_waited_for_is_kept_whatever_its_size(self):
        kept = resources.Kept(lambda: 10, len)
        self.assertTrue(kept.put("page", b"p" * 50, force=True))
        kept["small"] = b"s"
        self.assertEqual(list(kept), ["page"])           # the waited for stays, the limit lets the rest go
        kept.pop("page")
        self.assertEqual(kept.bytes(), 0)

    def test_the_cache_keeps_its_total_and_gives_once(self):
        cache = resources.Cache(lambda: 1000, len)
        cache.put("a", b"x" * 300)
        cache.put("a", b"x" * 200)                       # the same key again: counted once
        cache.put("b", b"y" * 500)
        self.assertEqual(cache.bytes(), 700)
        self.assertEqual(cache.pop("a"), b"x" * 200)
        self.assertEqual((cache.bytes(), cache.pop("a")), (500, None))
        for n in range(400):                             # a trim of many entries: one sort
            cache.put(n, b"z" * 5)
        self.assertLessEqual(cache.bytes(), 1000)

    def test_eviction_weighs_the_cost_of_remaking_each_byte(self):
        for enabled, survives in (("1", "small"), ("0", "large")):
            with self.subTest(enabled=enabled), mock.patch.dict(os.environ, {"MY_APP_MEMORY_COST_PER_BYTE": enabled}):
                cache = resources.Cache(lambda: 1000, size)
                cache.put("small", 25, cost=4)
                cache.put("large", 500, cost=8)
                cache.trim_to(500)
                self.assertEqual(len(cache), 1)
                self.assertIn(survives, cache)

    def test_the_cache_lets_the_cheap_go_before_the_costly_and_the_pinned_last(self):
        cache = resources.Cache(lambda: 300, len)
        cache.put("costly", b"c" * 100, cost=60)
        cache.pinned.add("shown")
        cache.put("shown", b"s" * 100, cost=0.1)
        for n in range(5):
            cache.put(n, b"x" * 100, cost=0.1)
        self.assertIn("costly", cache)
        self.assertIn("shown", cache)
        self.assertLessEqual(cache.bytes(), 300)


if __name__ == "__main__":
    unittest.main()
