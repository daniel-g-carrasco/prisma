# SPDX-License-Identifier: GPL-3.0-or-later
"""The gestures of the scenes: QTest offscreen, the system's own pointer and keys in the acceptance on the graphics
card (CASA_COLLAUDO, tools/collaudo_scheda.py). On a real Windows window QTest's clicks did not come back (21/11/2026:
the combo box and the text menu stopped for minutes, Quotario's scenes too), while the system's input, the method of
Quotario's tools/collaudo_quick_scheda.py, went through: the cursor set where the item is, the buttons and keys of
user32, the events turned before the next step."""
import os
import sys
import time
from contextlib import contextmanager

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from ._surface_probe import APP

REAL = os.environ.get('CASA_COLLAUDO') == '1' and sys.platform == 'win32'
BUTTONS = {Qt.MouseButton.LeftButton: (0x0002, 0x0004), Qt.MouseButton.RightButton: (0x0008, 0x0010)}
KEYS = {Qt.Key.Key_Alt: 0x12, Qt.Key.Key_Return: 0x0D, Qt.Key.Key_Enter: 0x0D, Qt.Key.Key_Escape: 0x1B, Qt.Key.Key_Down: 0x28,
        Qt.Key.Key_Up: 0x26, Qt.Key.Key_Tab: 0x09, Qt.Key.Key_F2: 0x71}
# the modifiers held by the system's keys: Ctrl, Shift
HELD = {Qt.KeyboardModifier.ControlModifier: 0x11, Qt.KeyboardModifier.ShiftModifier: 0x10,
        Qt.KeyboardModifier.AltModifier: 0x12}
NONE = Qt.KeyboardModifier.NoModifier


def _hold(modifiers, down):
    for flag, code in HELD.items():
        if modifiers & flag:
            _user32().keybd_event(code, 0, 0 if down else 2, 0)



@contextmanager
def hold_alt(window):
    modifier = Qt.KeyboardModifier.AltModifier
    if REAL:
        _ours(window)
        _hold(modifier, True)
    else:
        QTest.keyPress(window, Qt.Key.Key_Alt, modifier)
    try:
        yield
    finally:
        if REAL:
            _ours(window)
            _hold(modifier, False)
        else:
            QTest.keyRelease(window, Qt.Key.Key_Alt)


def pump(ms):
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        APP.processEvents()


def _user32():
    import ctypes
    return ctypes.windll.user32


def _front(window):
    window.raise_()
    window.requestActivate()
    _user32().SetForegroundWindow(int(window.winId()))
    pump(60)


def _ours(window):
    """No key and no button of the system unless the scene's window is the one in front (21/11/2026: an acceptance's
    clicks and keys went to another program's window that stayed in front)."""
    if _user32().GetForegroundWindow() != int(window.winId()):
        _front(window)
        pump(200)
    if _user32().GetForegroundWindow() != int(window.winId()):
        raise AssertionError("the scene's window is not in front: no input sent to another program")



def _physical(window, point):
    """`point` (in the window, Qt's logical pixels) as a point of the screen in the system's own pixels, the ones
    WindowFromPoint takes: the window's client origin by ClientToScreen, the offset scaled by the window's pixel ratio
    (11/12/2026, the Dell at scale 2: Qt's `mapToGlobal` gave half the real place and good points were refused)."""
    import ctypes
    from ctypes import wintypes

    ratio = window.devicePixelRatio()
    native = wintypes.POINT(round(point.x() * ratio), round(point.y() * ratio))
    convert = _user32().ClientToScreen
    convert.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.POINT))
    convert.restype = wintypes.BOOL
    if not convert(int(window.winId()), ctypes.byref(native)):
        raise AssertionError("the window has no place on the screen: no input sent")
    return native


def _over(window, point):
    """No button of the system unless both places belong to this test window: `point`, the place asked for, in the
    system's pixels by `_physical`, and the place where the cursor really is (GetCursorPos), where the button lands.
    Qt's global point is logical: on a screen at 200 % or 250 % WindowFromPoint with it named another place
    (prove-dal-vero-primo-piano-20261211_R00.md, modello-puntatore-scala-20261212_R00.md)."""
    import ctypes
    from ctypes import wintypes

    cursor = wintypes.POINT()
    if not _user32().GetCursorPos(ctypes.byref(cursor)):
        raise AssertionError("the cursor's place is unknown: no input sent")
    locate = _user32().WindowFromPoint
    locate.argtypes = (wintypes.POINT,)
    locate.restype = wintypes.HWND
    ancestor = _user32().GetAncestor
    ancestor.argtypes = (wintypes.HWND, wintypes.UINT)
    ancestor.restype = wintypes.HWND
    owner = int(window.winId())
    for place in (_physical(window, point), cursor):
        target = locate(place)
        if target != owner and ancestor(target, 3) != owner:
            raise AssertionError("the pointer target is outside the scene's window: no input sent")


def move(window, point):
    if not REAL:
        QTest.mouseMove(window, point)
        return
    from PySide6.QtGui import QCursor
    QCursor.setPos(window.screen(), window.mapToGlobal(point))
    pump(120)
    _over(window, point)


def press(window, point, button=Qt.MouseButton.LeftButton):
    if not REAL:
        QTest.mousePress(window, button, Qt.KeyboardModifier.NoModifier, point)
        return
    _front(window)
    move(window, point)
    _ours(window)
    _over(window, point)
    _user32().mouse_event(BUTTONS[button][0], 0, 0, 0, 0)
    pump(80)


def release(window, point, button=Qt.MouseButton.LeftButton):
    if not REAL:
        QTest.mouseRelease(window, button, Qt.KeyboardModifier.NoModifier, point)
        return
    move(window, point)
    _ours(window)
    _over(window, point)
    _user32().mouse_event(BUTTONS[button][1], 0, 0, 0, 0)
    pump(200)


def click(window, point, button=Qt.MouseButton.LeftButton, modifiers=NONE):
    """A click, with Ctrl or Shift held when `modifiers` says so."""
    if not REAL:
        QTest.mouseClick(window, button, modifiers, point)
        return
    if modifiers != NONE:
        _front(window)
        _ours(window)
        _hold(modifiers, True)
    press(window, point, button)
    release(window, point, button)
    if modifiers != NONE:
        _hold(modifiers, False)
        pump(60)


def double_click(window, point):
    if not REAL:
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        QTest.mouseDClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        return
    _front(window)
    move(window, point)
    _ours(window)
    for _ in range(2):
        _user32().mouse_event(0x0002, 0, 0, 0, 0)
        _user32().mouse_event(0x0004, 0, 0, 0, 0)
        pump(60)
    pump(200)


def key(window, which, modifiers=NONE):
    """A key (Qt.Key) or a character, with Ctrl or Shift held when `modifiers` says so (Ctrl+A: key(w, 'a', CTRL))."""
    if not REAL:
        QTest.keyClick(window, which, modifiers)
        return
    _ours(window)
    _hold(modifiers, True)
    code = KEYS.get(which) if not isinstance(which, str) else _user32().VkKeyScanW(ord(which)) & 0xFF
    shifted = isinstance(which, str) and _user32().VkKeyScanW(ord(which)) & 0x100
    if shifted:
        _user32().keybd_event(0x10, 0, 0, 0)
    _user32().keybd_event(code, 0, 0, 0)
    _user32().keybd_event(code, 0, 2, 0)
    if shifted:
        _user32().keybd_event(0x10, 0, 2, 0)
    _hold(modifiers, False)
    pump(60)


def wheel(window, point, notches=-1):
    if not REAL:
        from PySide6.QtGui import QWheelEvent
        event = QWheelEvent(QPointF(point), QPointF(window.mapToGlobal(point)), QPoint(0, 0), QPoint(0, 120 * notches),
                            Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
        APP.sendEvent(window, event)
        return
    import ctypes
    move(window, point)
    _ours(window)
    _over(window, point)
    _user32().mouse_event(0x0800, 0, 0, ctypes.c_uint32((120 * notches) & 0xFFFFFFFF).value, 0)
    pump(60)
