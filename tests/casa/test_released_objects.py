# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows opened and closed in one process, with the software compositor (offscreen): what stays behind.

Quotario P10c (20/11/2026): after every window closed 92 Python objects of destroyed elements stayed alive, more at
each window, and the next window of the same process had QML errors or crashed. The cause found: PySide 6.12 never
frees the Python object of a type the QML engine made (qmlRegisterType), even a type with nothing in it; so those
objects kept alive what they held (timers, watched items, the window, the models). The kit cannot give the object
back to PySide; after the destruction it empties it (surface.release_when_destroyed). This test opens and closes the
table scene, which has every registered type, several times and checks that only empty shells stay."""
import collections
import gc
import unittest
from itertools import pairwise

import _setup  # noqa: F401
from PySide6.QtCore import QEvent, QtMsgType, qInstallMessageHandler
from shiboken6 import isValid

from ._surface_probe import APP
from .table_fixtures import TableScene

REGISTERED = {'RasterSurface', 'TableProjection', 'RowExtension', 'TableText', 'CellTextGuard'}


def dead_objects(before=frozenset()):
    gc.collect()
    found = []
    for obj in gc.get_objects():
        if id(obj) in before:
            continue
        try:
            if hasattr(obj, 'metaObject') and not isValid(obj):
                found.append(obj)
        except (RuntimeError, TypeError):
            continue
    return found


class WindowsClosedInOneProcess(unittest.TestCase):
    def test_only_empty_shells_stay_and_the_next_window_has_no_errors(self):
        messages = []
        previous = qInstallMessageHandler(lambda kind, context, text: messages.append(text)
                                          if kind in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg) else None)
        try:
            # what other tests of the same process made, alive or not, is not this test's
            gc.collect()
            before = frozenset(id(obj) for obj in gc.get_objects())
            counts = []
            for _ in range(4):
                scene = TableScene(False)
                scene.root.setProperty('wholeText', True)
                scene.wait()
                scene.call('scrollBy', 400)
                scene.wait()
                scene.close()
                del scene
                for _ in range(10):
                    APP.processEvents()
                    APP.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
                left = dead_objects(before)
                counts.append(len(left))
                kinds = collections.Counter(type(obj).__name__ for obj in left)
                self.assertLessEqual(set(kinds), REGISTERED, f'a destroyed object kept alive: {dict(kinds)}')
                for obj in left:
                    self.assertEqual(vars(obj), {}, f'{type(obj).__name__} still holds something')
            self.assertEqual(messages, [], 'the windows after the first have no QML errors')
            # The empty shells are PySide's: each window adds at most what the first one left, nothing that grows
            self.assertTrue(all(0 <= b - a <= counts[0] for a, b in pairwise(counts)), counts)
        finally:
            qInstallMessageHandler(previous)


if __name__ == '__main__':
    unittest.main()
