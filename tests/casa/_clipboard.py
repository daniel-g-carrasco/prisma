# SPDX-License-Identifier: GPL-3.0-or-later
"""The operator's clipboard, kept: a scene that copies (the session code, a line for a client) puts back what was
there before.

Offscreen the clipboard is the test's own; on the card (the Dell) it is the operator's. On 12/12/2026 the MCP scenes
left Daniel's clipboard empty, and Windows keeps no history of it here (quotario-mq1-20261212_R01.md)."""
import sys
from contextlib import contextmanager

from PySide6.QtCore import QMimeData
from PySide6.QtGui import QGuiApplication


def saved():
    """A copy of what the clipboard holds now: every format, an image too."""
    data = QGuiApplication.clipboard().mimeData()
    copy = QMimeData()
    if data is None:
        return copy
    for name in data.formats():
        copy.setData(name, data.data(name))
    if data.hasImage():
        copy.setImageData(data.imageData())
    return copy


def put_back(copy):
    """The clipboard as `saved()` found it: the same formats, or empty."""
    clipboard = QGuiApplication.clipboard()
    if copy.formats():
        clipboard.setMimeData(copy)
        _render_now()
    else:
        clipboard.clear()


def _render_now():
    """On Windows what a process puts on the clipboard stays its own until it is rendered, which Qt does at a clean
    exit: a test process that ends otherwise (a crash at its end, a kill) leaves the clipboard empty. On the card,
    13/12/2026, the check sentence did not come back after the MCP scenes. OleFlushClipboard renders it now."""
    if sys.platform == "win32" and QGuiApplication.platformName() == "windows":
        import ctypes
        ctypes.windll.ole32.OleFlushClipboard()


@contextmanager
def kept():
    copy = saved()
    try:
        yield
    finally:
        put_back(copy)


class KeptClipboard:
    """A test case's mixin, first among its bases: after each test the clipboard is as it was before it."""

    def setUp(self):
        self.addCleanup(put_back, saved())
        super().setUp()
