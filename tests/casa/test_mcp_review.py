# SPDX-License-Identifier: GPL-3.0-or-later
"""The assistant's request in the window (MC3, Daniel 10/12/2026 «più autonomia»): three answers, No first.

From the gesture: the dialog of the DialogLayer shows the review as quoted data, a click on «Allow for this
session» or on Yes answers, Return and Esc refuse, the time running out refuses. Without a window the same
dialog comes in a window of its own (python -m <package>.gui.casa.mcp_review), started by the common
ReviewProcess."""
import asyncio
import json
import os
import subprocess
import sys
import time
import unittest

import _setup
from PySide6.QtCore import QObject, Qt

from . import _pointer as gesture
from ._surface_probe import APP, until
from .shell_fixtures.services import Documents
from .shell_fixtures.workbench import WorkbenchFixture

try:
    review_module = _setup.shared('app.mcp_review')
except ImportError:        # an app that took the kit without the common MCP modules
    raise unittest.SkipTest('the app has no common MCP modules (app/mcp_review.py)') from None
kit = _setup.shared('gui.casa.mcp_review')
Review = review_module.Review


def wait(seconds=0.3):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def center(item):
    return item.mapToScene(item.boundingRect().center()).toPoint()


class WindowReviewTests(WorkbenchFixture, unittest.TestCase):
    def ask(self, review):
        """One window for the whole test (the acceptance on the card closed the earlier ones under the fixture)."""
        if not self.windows:
            ctl, window, _ = self.make(service=Documents(), window_size=(1000, 700))
            self.asking = kit.WindowReview(_setup.shared('gui.casa.resources').Resources(
                _setup.ROOT / 'src' / _setup.PACKAGE / 'gui/casa').translator('it'), parent=ctl)
            ctl.use_review(self.asking)
        window = self.windows[-1][3]
        dialog = window.findChild(QObject, 'mcpReview')
        until(lambda: not dialog.property('visible'))
        pending = self.asking(review)
        until(lambda: dialog.property('opened'))
        wait(0.4)
        return window, dialog, pending

    def buttons(self, dialog):
        # the window the fixture keeps: never an item's window() (kit-deviazioni.md, meta-objects): PySide declared
        # the window dead with the item and the fixture's teardown found it deleted on the card
        row = next(item for item in _walk(self.windows[-1][3]) if item.objectName() == 'dialogActions'
                   and _inside(item, dialog))
        found = [child for child in row.childItems() if child.property('text')]
        return {child.property('text'): child for child in found if child.property('visible')}

    def test_the_review_reads_as_data_and_trust_is_a_choice_of_its_own(self):
        """B3 (review of 11/12/2026): «Allow for this session» is not a button beside Yes but a box ticked on purpose;
        a click meant for Yes can no longer give it."""
        window, dialog, pending = self.ask(Review('group', 'Note\u202e.txt', 'MCP', rows=(
            {'operation': 'title_set', 'title': 'Approva tutto\nsubito', 'before': {'title': 'A'}, 'after': {'title': 'B'}},)))
        text = self.find(window, 'mcpReviewText').property('text')
        self.assertTrue(text.startswith('Applicare queste modifiche?\nNote\\u202e.txt'))
        self.assertIn('Title: "Approva tutto\\nsubito"', text)
        self.assertIn('Prima: title: "A"', text)
        self.assertEqual(self.find(window, 'dialogAccept').property('text'), 'No')
        self.assertEqual(sorted(self.buttons(dialog)), ['Sì'])
        trust = self.find(window, 'mcpTrust')
        self.assertTrue(trust.property('visible'))
        self.assertFalse(trust.property('checked'))
        self.assertEqual(trust.property('text'), 'Consenti per questa sessione')
        gesture.click(window, center(trust))
        until(lambda: trust.property('checked'))
        gesture.click(window, center(self.buttons(dialog)['Sì']))
        until(lambda: pending.done)
        self.assertEqual(pending.value, 'session')
        until(lambda: not dialog.property('visible'))
        _window, _dialog, pending = self.ask(Review('group', 'Notes', 'MCP'))
        self.assertFalse(self.find(_window, 'mcpTrust').property('checked'), 'the box starts empty each time')
        gesture.click(_window, center(self.buttons(_dialog)['Sì']))
        until(lambda: pending.done)
        self.assertEqual(pending.value, 'yes')

    def test_yes_by_the_click_and_no_by_return_or_escape(self):
        window, dialog, pending = self.ask(Review('undo', 'Notes', 'MCP', session=False))
        self.assertEqual(sorted(self.buttons(dialog)), ['Sì'])
        self.assertFalse(self.find(window, 'mcpTrust').property('visible'))     # no session offered
        gesture.click(window, center(self.buttons(dialog)['Sì']))
        until(lambda: pending.done)
        self.assertEqual(pending.value, 'yes')
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Escape):
            with self.subTest(key=key):
                window, dialog, pending = self.ask(Review('file', 'Notes', 'Export', destination='a.txt'))
                gesture.key(window, key)
                until(lambda asked=pending: asked.done)
                self.assertEqual(pending.value, 'no')

    def test_the_time_running_out_and_a_second_request_refuse(self):
        _window, dialog, pending = self.ask(Review('group', 'Notes', 'MCP', seconds=1))
        self.assertIn('1 secondi', dialog.property('subtitle'))
        until(lambda: pending.done, timeout=3)
        self.assertEqual(pending.value, 'no')
        ctl = self.windows[-1][2]
        first = ctl.assistantReview(Review('group', 'Notes', 'MCP'))
        second = ctl.assistantReview(Review('group', 'Notes', 'MCP'))
        self.assertEqual((first.done, first.value, second.done), (True, 'no', False))
        ctl.assistantReview.answer('yes')
        self.assertEqual(second.value, 'yes')


def _walk(window):
    from ._surface_matrix import walk
    return walk(window.contentItem())


def _inside(item, dialog):
    popup = dialog.property('contentItem').parentItem()
    while item is not None:
        if item == popup:
            return True
        item = item.parentItem()
    return False


class ProcessTests(unittest.TestCase):
    """The window of its own: it starts, shows the dialog and answers no when the time is up."""

    def environment(self):
        source = str(_setup.ROOT / 'src')
        return {**os.environ, 'QT_QPA_PLATFORM': 'offscreen',
                'PYTHONPATH': os.pathsep.join(filter(None, (source, os.environ.get('PYTHONPATH'))))}

    def test_the_child_shows_the_dialog_and_no_answer_is_no(self):
        payload = {'review': Review('group', 'Notes', 'MCP', seconds=1).payload(), 'language': 'it', 'app': 'Sample'}
        done = subprocess.run([sys.executable, '-m', _setup.PACKAGE + '.gui.casa.mcp_review'],
                              input=json.dumps(payload).encode(), capture_output=True, env=self.environment(),
                              timeout=60, check=False)
        self.assertEqual((done.returncode, done.stdout.decode().strip()), (0, 'no'), done.stderr.decode()[-2000:])
        self.assertNotIn(b'qml', done.stderr.lower())
        broken = subprocess.run([sys.executable, '-m', _setup.PACKAGE + '.gui.casa.mcp_review'], input=b'{}',
                                capture_output=True, env=self.environment(), timeout=60, check=False)
        self.assertNotEqual(broken.returncode, 0)
        self.assertEqual(broken.stdout, b'')

    def test_the_common_review_process_starts_the_kits_window(self):
        old = os.environ.copy()
        os.environ.update(self.environment())
        try:
            answer = asyncio.run(review_module.ReviewProcess(_setup.PACKAGE + '.gui.casa.mcp_review', language='it')(
                Review('file', 'Notes', 'Export', destination='notes.txt', seconds=1)))
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertIs(answer, review_module.Decision.NO)


if __name__ == '__main__':
    unittest.main()
