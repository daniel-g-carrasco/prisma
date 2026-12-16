# SPDX-License-Identifier: GPL-3.0-or-later
"""The processes of the computations: how many a computation may use, one in the background put back, the pool's
workers set up as the process that made them and gone when it is killed (the hardest end: no atexit, no closing of
the pool; a run of tests on Linux, Python 3.14 whose default was forkserver, once left two trees of 12 workers alive
for an hour and a half with parent 1), and the priority classes of Windows.

The pool's workers are spawned: they import the shared modules by the package's name. The process that makes the
pool runs on a copy of core/compute under that name in a temporary folder, the same in the common folder (where the
package is loaded by hand, tests/_setup.py) and in an app."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import _setup

processes = _setup.shared("core.compute.processes")
resources = _setup.shared("core.compute.resources")

GIB = resources.GIB

MAKER = r'''
import concurrent.futures, importlib, json, os, sys, time
sys.path.insert(0, sys.argv[1])
resources = importlib.import_module(sys.argv[2] + ".core.compute.resources")
processes = importlib.import_module(sys.argv[2] + ".core.compute.processes")
import probe
os.environ["MY_APP_WORKERS"] = "2"
resources.setup("MY_APP", {"results": 0.25}, kinds={"old": "results"})
resources.configure("all")
concurrent.futures.wait(processes.warm(initializer=probe.started), timeout=120)
pool = processes._POOL
print(" ".join(str(p) for p in sorted(pool._processes)), flush=True)
original = pool.submit(resources.mode).result(60)
resources.configure("save")
deadline = time.monotonic() + 10
while pool.submit(resources.mode).result(10) != "save" and time.monotonic() < deadline:
    time.sleep(.02)
print(json.dumps([pool.submit(resources.setup_arguments).result(60), original,
                  pool.submit(probe.seen).result(60), pool.submit(resources.mode).result(60)]), flush=True)
time.sleep(600)  # wait: the maker stays alive until the test ends it
'''

PROBE = '''import os


def started():
    os.environ["MY_APP_PROBE"] = "started"


def seen():
    return os.environ.get("MY_APP_PROBE")
'''


def setUpModule():
    found = resources.setup_arguments()
    unittest.addModuleCleanup(lambda: resources.setup(*found))
    resources.setup("MY_APP", {})


def alive(pid: int) -> bool:
    """Whether process `pid` still runs (a zombie waiting for its parent does not)."""
    if sys.platform == "win32":
        import ctypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
            return code.value == 259                                # STILL_ACTIVE
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        with open(f"/proc/{pid}/stat", encoding="ascii") as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return True


def wait_gone(pids, seconds=20.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        left = [p for p in pids if alive(p)]
        if not left:
            return []
        time.sleep(0.2)  # wait: a breath between two looks at the condition, so the workers' threads run
    return [p for p in pids if alive(p)]


class Workers(unittest.TestCase):
    def test_how_many_processes_a_computation_may_use(self):
        with mock.patch.dict(os.environ, {"MY_APP_WORKERS": "3"}):
            self.assertEqual(processes.workers_for(10, 1), 3)          # fixed by the environment
            self.assertEqual(processes.workers_for(2, 1), 2)           # never more than the pieces
        with mock.patch.dict(os.environ), mock.patch.object(processes, "cpu_count", lambda: 12):
            os.environ.pop("MY_APP_WORKERS", None)
            with mock.patch.object(resources, "room", lambda: 1 * GIB):
                self.assertEqual(processes.workers_for(1), 1)
                self.assertEqual(processes.workers_for(10, processes.MIN_WEIGHT - 1), 1)   # small: one
                self.assertEqual(processes.workers_for(100), 1 * GIB // processes.WORKER_BYTES)   # the memory
            with mock.patch.object(resources, "room", lambda: 32 * GIB):
                self.assertEqual(processes.workers_for(100), 11)       # the processors less one
                self.assertEqual(processes.workers_for(5), 5)

    def test_a_computation_in_the_background_is_small_and_put_back(self):
        with mock.patch.dict(os.environ, {"MY_APP_WORKERS": "6"}), \
                mock.patch.object(processes, "_lower_thread", lambda: True):
            restore = processes.background(True, 2)
            self.assertEqual((processes._LOW, os.environ["MY_APP_WORKERS"]), (True, "2"))
            restore()
            self.assertEqual((processes._LOW, os.environ["MY_APP_WORKERS"]), (False, "6"))


class Pool(unittest.TestCase):
    def test_idle_service_can_join_workers_before_exiting(self):
        pool = mock.Mock(_broken=False, _max_workers=4)
        with mock.patch.object(processes, "_POOL", pool), mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(processes.size_for(2), 4)
            processes.shutdown(wait=True)
            pool.shutdown.assert_called_once_with(wait=True, cancel_futures=True)
            self.assertEqual(processes.size_for(2), 2)

    def maker(self):
        """A process that makes a pool of two workers on a copy of core/compute, and its workers' ids."""
        folder = Path(tempfile.mkdtemp(prefix="pool-"))
        self.addCleanup(shutil.rmtree, folder, True)
        compute = folder / _setup.PACKAGE / "core" / "compute"
        compute.mkdir(parents=True)
        for path in (folder / _setup.PACKAGE / "__init__.py", folder / _setup.PACKAGE / "core" / "__init__.py"):
            path.write_text("", encoding="utf-8")
        for path in Path(processes.__file__).parent.glob("*.py"):
            shutil.copy2(path, compute / path.name)
        (folder / "probe.py").write_text(PROBE, encoding="utf-8")
        maker = subprocess.Popen([sys.executable, "-c", MAKER, str(folder), _setup.PACKAGE], stdout=subprocess.PIPE,
                                 text=True)
        self.addCleanup(maker.stdout.close)
        self.addCleanup(maker.wait, 30)
        self.addCleanup(maker.kill)
        workers = [int(p) for p in maker.stdout.readline().split()]
        self.assertGreaterEqual(len(workers), 1, "the pool did not start")
        self.assertTrue(all(alive(p) for p in workers))
        return maker, workers

    def test_the_workers_are_set_up_as_their_maker(self):
        maker, _workers = self.maker()
        arguments, mode, seen, changed = json.loads(maker.stdout.readline())
        self.assertEqual(changed, "save")               # changed after the same workers had already started
        self.assertEqual(arguments, ["MY_APP", {"results": 0.25}, {"results": 0.25}, {"old": "results"}])
        self.assertEqual(mode, "all")                   # the choice, through the environment
        self.assertEqual(seen, "started")               # the program's initializer ran

    def test_the_workers_end_when_their_maker_is_killed(self):
        maker, workers = self.maker()
        maker.kill()
        maker.wait(30)
        self.assertEqual(wait_gone(workers), [], "workers of the pool outlived the process that made them")


class Priority(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "the priority classes are Windows'")
    def test_the_priority_classes_take(self):
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.GetPriorityClass.argtypes = (wintypes.HANDLE,)
        me = kernel.GetCurrentProcess()
        before = kernel.GetPriorityClass(me)
        try:
            self.assertTrue(processes.raise_priority())
            self.assertEqual(kernel.GetPriorityClass(me), 0x8000)
            self.assertTrue(processes.lower_priority())
            self.assertEqual(kernel.GetPriorityClass(me), 0x4000)
        finally:
            kernel.SetPriorityClass.argtypes = (wintypes.HANDLE, wintypes.DWORD)
            kernel.SetPriorityClass(me, before)


if __name__ == "__main__":
    unittest.main()
