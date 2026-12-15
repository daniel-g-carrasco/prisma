# SPDX-License-Identifier: GPL-3.0-or-later
"""A page that comes and goes with the open document (Daniel 21/11/2026: Quotario's «Contabilità» only for a SAL): its
tab goes, the others' numbers count again, the current page gives way, the page cannot be chosen while it is gone, and
it comes back in its place."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QUrl, qInstallMessageHandler

from ._surface_probe import APP
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))


def wait(seconds=1.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


class PagesShownTests(WorkbenchFixture, unittest.TestCase):
    def tabs(self, window):
        return sorted((i.x(), i.objectName()) for i in walk(window.contentItem())
                      if i.objectName().endswith('Tab') and i.isVisible() and i.width() > 0)

    def test_a_page_goes_and_comes_back(self):
        Page = self.module('pages').Page
        errors = []

        def capture(_kind, _context, message):
            if 'TypeError' in message:
                errors.append(message)

        self.addCleanup(qInstallMessageHandler, qInstallMessageHandler(capture))
        ctl, window, _ = self.make(pages=[Page(key, key.title(), PAGE) for key in ('bill', 'sal', 'summary')])
        window.resize(1200, 700)
        wait()
        self.assertTrue(ctl.select_page('sal'))
        self.assertEqual([p['number'] for p in ctl.scaffold.property('phases')], ['1', '2', '3'])
        self.assertTrue(ctl.set_page_shown('sal', False))
        wait()
        phases = ctl.scaffold.property('phases')
        self.assertEqual([(p['id'], p['number']) for p in phases], [('bill', '1'), ('summary', '2')], 'numbers again')
        self.assertEqual(ctl.currentPage, 'bill', 'the current page gave way')
        self.assertEqual([name for _x, name in self.tabs(window)], ['billTab', 'summaryTab'])
        self.assertFalse(ctl.select_page('sal'), 'a page gone cannot be chosen')
        self.assertTrue(ctl.set_page_shown('sal', True))
        wait()
        self.assertEqual([(p['id'], p['number']) for p in ctl.scaffold.property('phases')],
                         [('bill', '1'), ('sal', '2'), ('summary', '3')], 'back in its place')
        self.assertEqual([name for _x, name in self.tabs(window)], ['billTab', 'salTab', 'summaryTab'])
        self.assertFalse(ctl.set_page_shown('sal', True), 'already shown')
        self.assertFalse(ctl.set_page_shown('ghost', False))
        self.assertEqual(errors, [], "a page's bar, still alive while its page goes, reads no missing plan")


if __name__ == '__main__':
    unittest.main()
