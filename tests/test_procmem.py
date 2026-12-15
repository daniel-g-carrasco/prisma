# SPDX-License-Identifier: GPL-3.0-or-later
"""What the machine says: the memory of this process and its peak, the memory of a process with its children (on
Windows a venv's python.exe starts the interpreter as its child: the tree is what holds the memory), the memory of
the machine, and the two words of the system (short of memory, on battery)."""
import subprocess
import sys
import time
import unittest

import _setup

procmem = _setup.shared("core.compute.procmem")


class Memory(unittest.TestCase):
    def test_this_process_holds_some_memory_and_its_peak_is_not_below_it(self):
        now, top = procmem.rss(), procmem.peak()
        self.assertGreater(now, 1 << 20)
        self.assertGreaterEqual(top, now)
        self.assertGreater(procmem.physical(), 1 << 30)
        self.assertLessEqual(procmem.limit(), 8 * procmem.GIB)

    def test_commit_headroom_caps_available_ram_before_windows_refuses_allocations(self):
        mib = procmem.MIB
        self.assertEqual(procmem._available(4096*mib, 512*mib, 256*mib), 256*mib)
        self.assertEqual(procmem._available(4096*mib, 100*mib, 256*mib), 0)
        self.assertEqual(procmem._available(4096*mib, 100*mib, None), 4096*mib)
        self.assertEqual(procmem._available(100*mib, 512*mib, 256*mib), 100*mib)

    def test_the_machine_is_read_in_one_place(self):
        total, available = procmem.system_memory()
        self.assertGreater(total, 1 << 30)
        self.assertTrue(0 < available <= total)
        self.assertEqual(procmem.physical(), total)
        self.assertIsInstance(procmem.memory_is_short(), bool)
        self.assertIsInstance(procmem.on_battery(), bool)

    def test_the_memory_of_a_process_counts_its_children_when_asked(self):
        p = subprocess.Popen([sys.executable, "-c", "import time; x = bytearray(150 << 20); time.sleep(30)"])  # wait: the child process stays alive until the test ends it
        self.addCleanup(p.wait, 30)
        self.addCleanup(p.kill)
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline and (procmem.rss(p.pid, tree=True) or 0) < 150 << 20:
            time.sleep(0.1)  # wait: a breath between two looks at the condition
        self.assertGreaterEqual(procmem.rss(p.pid, tree=True), 150 << 20)
        self.assertGreaterEqual(procmem.rss(p.pid, tree=True), procmem.rss(p.pid))
        self.assertGreater(procmem.private(tree=True) - procmem.private(), 140 * procmem.MIB)


if __name__ == "__main__":
    unittest.main()
