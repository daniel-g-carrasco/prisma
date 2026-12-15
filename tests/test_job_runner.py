# SPDX-License-Identifier: GPL-3.0-or-later
"""Warm workers, job budgets and cooperative thread jobs across real process boundaries."""

import os
import queue
import threading
import time
import unittest
from unittest import mock

import _setup

runner = _setup.shared('app.workers.runner')
job = _setup.shared('app.workers.job')
resources = _setup.shared('core.compute.resources')


def describe(*, context):
    context.kept['visits'] = context.kept.get('visits', 0) + 1
    return os.getpid(), context.kept['visits'], resources.budget().bytes(), context.share


def wait_for_mode(expected, *, context):
    deadline = time.monotonic() + 6
    while resources.mode() != expected and time.monotonic() < deadline:
        context.checkpoint()
        time.sleep(.02)
    return os.getpid(), resources.mode()


def wait_for_cancel(*, context):
    while True:
        context.checkpoint()
        time.sleep(.02)


def calculate(parts, *, context):
    share = job.mine(parts, context.share)
    for done, part in enumerate(share, 1):
        context.partial(str(part), part * part)
        context.progress(done, len(share))
    return share


class Checkpoints(unittest.TestCase):
    def test_external_standalone_functions_and_app_layers(self):
        external = __name__ + ':describe'
        self.assertIs(job.resolve(external, standalone=True), describe)
        with self.assertRaises(ValueError):
            job.resolve(external)
        with self.assertRaises(ValueError):
            job.resolve(_setup.PACKAGE + '.gui.window:launch', standalone=True)

    def test_typed_jobs_can_report_progress_in_a_non_interruptible_section(self):
        stop = threading.Event()
        stop.set()
        events = []
        context = job.Context(1, (0, 1), {}, events.append, stop=stop)
        context.progress(1, 2)
        context.partial("row", 1)
        self.assertEqual([event[0] for event in events], ["progress", "partial"])
        with self.assertRaises(job.Cancelled):
            context.checkpoint()
        context.cancel_on_publish = True
        with self.assertRaises(job.Cancelled):
            context.progress(2, 2)


class SharedWorkers(unittest.TestCase):
    def setUp(self):
        self.messages = queue.Queue()
        self.runner = runner.Runner(self.messages.put)
        self.addCleanup(self.runner.close)

    def execute(self, kind, number, quota):
        request = (__name__, 'describe', ())
        process = self.runner.start(kind, number, request, (0, 1), quota)
        while True:
            event = self.messages.get(timeout=10)
            if event[0] == 'rss':
                continue
            self.assertEqual(event[:2], ('done', number), event)
            return process, event[2]

    def test_warm_family_reuses_its_process_and_applies_each_new_quota(self):
        entry = _setup.shared('app.workers.process').__name__ + ':call'
        one = job.Kind('one', 'First', entry, keep_warm=30)
        two = job.Kind('two', 'Second', entry, home='one', keep_warm=30)
        proc, first = self.execute(one, 1, 200 * resources.MIB)
        again, second = self.execute(two, 2, 100 * resources.MIB)
        self.assertIs(proc, again)
        self.assertNotEqual(first[0], os.getpid())
        self.assertEqual(first, (second[0], 1, 200 * resources.MIB, (0, 1)))
        self.assertEqual(second[1:], (2, 100 * resources.MIB, (0, 1)))
        self.runner.close()
        self.assertFalse(proc.popen.is_alive())

    def test_a_change_of_mode_reaches_an_already_running_job(self):
        old = resources.mode()
        self.addCleanup(resources.configure, old)
        resources.configure("auto")
        entry = _setup.shared('app.workers.process').__name__ + ':call'
        warm = job.Kind('warm', 'Warm', entry, keep_warm=30)
        proc, _ = self.execute(warm, 1, 200 * resources.MIB)
        self.runner.start(warm, 2, (__name__, 'wait_for_mode', ('save',)), (0, 1), 200 * resources.MIB)
        resources.configure("save")
        while True:
            event = self.messages.get(timeout=10)
            if event[0] != "rss":
                break
        self.assertEqual(event, ("done", 2, (proc.pid, "save")))

    def test_pressure_closes_the_idle_worker_and_keeps_the_running_worker(self):
        entry = _setup.shared('app.workers.process').__name__ + ':call'
        warm = job.Kind('warm', 'Warm', entry, keep_warm=30)
        proc, _ = self.execute(warm, 1, 200 * resources.MIB)
        self.assertGreater(self.runner.bytes(), resources.MIB)
        other = self.runner.start(job.Kind('busy', 'Busy', entry), 2,
                                  (__name__, 'wait_for_cancel', ()), (0, 1), 200 * resources.MIB)
        self.assertIn(self.runner, resources.registered())
        resources.give_back()
        self.assertTrue(proc.ended.wait(5))
        self.assertEqual(self.runner.bytes(), 0)
        self.assertTrue(other.alive)
        self.assertEqual(other.run, 2)

    def test_thread_job_runs_without_a_process(self):
        entry = _setup.shared('app.workers.process').__name__ + ':call'
        kind = job.Kind('waiting', 'Waiting', entry, where='thread')
        process, result = self.execute(kind, 1, 0)
        self.assertIsNone(process)
        self.assertEqual(result[0], os.getpid())


class SharedCenter(unittest.TestCase):
    def test_partitioned_results_and_partials_reach_the_owner_only_once(self):
        center_module = _setup.shared('app.work')
        wake = threading.Event()
        center = center_module.Center(wake.set)
        self.addCleanup(center.close)
        entry = _setup.shared('app.workers.process').__name__ + ':call'
        kind = job.Kind('pieces', 'Pieces', entry, processes=2)
        parts = list(range(8))
        partials, results = [], []
        with mock.patch.object(center_module.processes, 'workers_for', return_value=2):
            handle = center.submit(kind, (__name__, 'calculate', (parts,)),
                                   on_partial=lambda key, data: partials.append((key, data)),
                                   on_done=lambda value, stale: results.append((value, stale)))
        deadline = time.monotonic() + 10
        while handle.active and time.monotonic() < deadline:
            wake.wait(.1)
            wake.clear()
            center.pump()
        self.assertEqual(handle.state, 'done', handle.error)
        self.assertEqual(results, [([parts[::2], parts[1::2]], False)])
        self.assertEqual(sorted(partials), [(str(n), n * n) for n in parts])
        self.assertEqual(center.rows(), [])
        self.assertGreater(center.runner.worker_bytes(kind, 1), resources.MIB)
        larger = job.Kind('bigger', 'Bigger', entry, home=kind.family, worker_bytes=2 * resources.GIB)
        self.assertEqual(center.runner.worker_bytes(larger, 1), 2 * resources.GIB)

    def test_legacy_keywords_and_an_unserializable_request_report_an_error(self):
        center = _setup.shared('app.work').Center()
        self.addCleanup(center.close)
        events = []
        handle = center.submit(function=calculate, arguments=(threading.Lock(),), name='invalid', on_event=events.append)
        deadline = time.monotonic() + 10
        while handle.busy and time.monotonic() < deadline:
            center.pump()
            time.sleep(.005)
        self.assertEqual(handle.status, 'error')
        self.assertEqual([event['kind'] for event in events], ['error'])
