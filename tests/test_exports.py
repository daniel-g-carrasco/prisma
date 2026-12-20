# SPDX-License-Identifier: GPL-3.0-or-later
"""Check failures and collisions at the actual export boundary."""
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import _setup  # noqa: F401

from prisma.data.exports import write_export
from prisma.data.revision_csv import export


class Exports(unittest.TestCase):
    def test_completion_waits_for_exclusive_publication(self):
        from PySide6.QtWidgets import QApplication

        from prisma.gui.printing import Printouts
        from prisma.gui.viewer import Viewer

        self.app = QApplication.instance() or QApplication([])
        viewer = Viewer()
        self.addCleanup(viewer.close)
        status = []
        viewer.ended.connect(lambda _job, state: status.append(state))
        job = SimpleNamespace(id=1, state="done")
        with TemporaryDirectory() as folder, patch.object(viewer._center, "submit", return_value=job) as submit:
            path = Path(folder) / "view.pdf"

            def finish(event):
                return Printouts._done(SimpleNamespace(viewer=viewer), path, event)

            def complete():
                with patch.object(viewer, "_refresh_work"):
                    viewer._submit(None, (), "Export", finish)
                    before = list(status)
                    viewer._process_ended(job)
                    self.assertEqual(status, before)
                    submit.call_args.kwargs["on_event"]({"kind": "completed", "result": b"document"})

            with patch("prisma.gui.printing.write_export", side_effect=OSError("interrupted")):
                complete()
            self.assertFalse(path.exists())
            complete()
            complete()
            viewer._process_ended(SimpleNamespace(id=2, state="cancelled"))
            self.assertEqual(status, ["failed", "done", "failed", "cancelled"])
            self.assertEqual(path.read_bytes(), b"document")

    def test_interrupted_table_and_retry(self):
        def rows():
            yield ("first",)
            raise OSError("interrupted")

        with TemporaryDirectory() as folder:
            target = Path(folder) / "table.csv"
            with self.assertRaises(OSError):
                export(target, ["Name"], rows())
            self.assertEqual(list(target.parent.iterdir()), [])
            export(target, ["Name"], [("retry",)])
            self.assertEqual(target.read_text(encoding="utf-8-sig"), "Name\nretry\n")

    def test_interrupted_binary_then_two_writers(self):
        fdopen = os.fdopen

        def halfway(*args, **kwargs):
            output = fdopen(*args, **kwargs)
            write = output.write

            def short(data):
                write(data[:len(data) // 2])
                raise OSError("full")

            output.write = short
            return output

        with TemporaryDirectory() as folder:
            target = Path(folder) / "view.pdf"
            with patch("os.fdopen", halfway), self.assertRaises(OSError):
                write_export(target, b"document")
            self.assertEqual(list(target.parent.iterdir()), [])
            with ThreadPoolExecutor(2) as pool:
                tasks = [pool.submit(write_export, target, data) for data in (b"one", b"two")]
            self.assertCountEqual([type(t.exception()) for t in tasks], [type(None), FileExistsError])
            self.assertIn(target.read_bytes(), (b"one", b"two"))
            self.assertEqual(list(target.parent.iterdir()), [target])
