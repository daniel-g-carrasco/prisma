# SPDX-License-Identifier: GPL-3.0-or-later
"""The operator's answer to an assistant's request: No, Yes, Allow for this session.

In the window the dialog is Casa.Dialogs.McpReview inside the DialogLayer and the window never waits
for it: the request is a Pending (the common app/mcp_link.py) the session awaits while the window goes on. Without a window
`python -m <package>.gui.casa.mcp_review` shows the same dialog in a window of its own (the common
ReviewProcess starts it): the review on stdin, the answer on stdout."""
import json
import sys
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot

ANSWERS = ('no', 'yes', 'session')


def labels(_):
    """The common review_text labels, in the kit's language (_: the kit's translator)."""
    return {'before': _('Before'), 'after': _('After'), 'totals': _('Totals'), 'destination': _('Destination'),
            'path': _('Where'), 'more': _('{n} more rows'), 'kinds': {
                'group': _('Apply these changes?'), 'undo': _('Undo the last change?'),
                'redo': _('Redo the change?'), 'file': _('Create this new file?'),
                'network': _('Download from the source?'),
                'consent': _('Allow the assistant to read this document?')}}


def review_texts(review, _, app=''):
    """What the dialog shows for a common Review."""
    from ...app.mcp_review import review_text

    return {'title': _('Assistant'), 'window': f'{app} · MCP' if app else 'MCP',
            'body': review_text(review, labels(_)), 'yes': _('Yes'), 'no': _('No'),
            'session': _('Allow for this session') if review.session else '',
            'note': _('No answer within {n} seconds is No.').format(n=review.seconds)}


class WindowReview(QObject):
    """The window's confirmation: a Confirm for the common Session. One request at a time; the
    session refuses a second one (busy). No answer by the review's time, a revoke or the window
    closing are No."""
    changed = Signal()

    def __init__(self, translate, parent=None):
        super().__init__(parent)
        self.translate = translate
        self._texts, self._pending = {}, None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(lambda: self.answer('no'))

    shown = Property(bool, lambda self: self._pending is not None, notify=changed)
    texts = Property('QVariantMap', lambda self: dict(self._texts), notify=changed)

    def __call__(self, review):
        from ...app.mcp_link import Pending

        self.answer('no')                      # never two at once: the older is refused
        self._pending = Pending()
        self._texts = review_texts(review, self.translate)
        self._timer.start(review.seconds * 1000)
        self.changed.emit()
        return self._pending

    @Slot(str)
    def answer(self, value):
        pending, self._pending = self._pending, None
        if pending is None:
            return
        self._timer.stop()
        self.changed.emit()
        pending.resolve(value if value in ANSWERS else 'no')


# --- a window of its own, for an MCP process without the app's window

WINDOW = b'''
import QtQuick
import Casa.Theme
import Casa.Dialogs as D
Window {
    id: window
    required property var review
    width: 640; height: 480; visible: true
    color: Theme.colors.window
    title: review.texts.window || ""
    D.McpReview { review: window.review }
    onClosing: review.answer("no")
}
'''


def main():
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlComponent, QQmlEngine

    from ...app.mcp_review import Review
    from .controls import install_controls
    from .resources import Resources

    request = json.loads(sys.stdin.buffer.read(256 * 1024))
    review = Review.from_payload(request['review'])
    app = QGuiApplication(sys.argv[:1])
    engine = QQmlEngine()
    resources = Resources(Path(__file__).resolve().parent)
    language = request.get('language') if isinstance(request.get('language'), str) else 'en'
    try:
        translate = resources.translator(language)
    except OSError:
        translate = resources.translator('en')
    install_controls(engine, resources=resources, translate=translate)
    asking = WindowReview(translate)
    decision = asking(review)
    asking._texts['window'] = review_texts(review, translate, str(request.get('app') or ''))['window']
    decision.then(lambda _pending: app.quit())
    component = QQmlComponent(engine)
    component.setData(WINDOW, QUrl.fromLocalFile(str(Path(__file__).resolve().parent / 'mcp_review_window.qml')))
    window = component.createWithInitialProperties({'review': asking})
    if window is None:
        return 1
    app.exec()
    sys.stdout.write((decision.value or 'no') + '\n')
    sys.stdout.flush()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
