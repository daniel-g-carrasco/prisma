# SPDX-License-Identifier: GPL-3.0-or-later
"""A command declared large (Command.large) is the large button with the icon alone in every form of the bar and at
every width, never in «More», its name in the tooltip (Daniel 28/11/2026, an app's Edit switch: «sempre visualizzato
grande, e magari senza la sua scritta sotto»). The scale of the screen is the process's: the test runs the same at
QT_SCALE_FACTOR 1, 1.25 and 1.5."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QUrl

from ._surface_matrix import walk
from ._surface_probe import APP, class_name, has_property
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

MODES = ('under', 'beside', 'icons', 'small')
WIDTHS = (1600, 1000, 700, 520)


def wait(seconds=0.8):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class LargeCommandTests(WorkbenchFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        Page, Command = self.module('pages').Page, self.module('commands').Command
        pages = [Page('data', 'Dati generali', QUrl.fromLocalFile(str(FIXTURES / 'data_page.qml'))),
                 Page('summary', 'Riepilogo', QUrl.fromLocalFile(str(FIXTURES / 'summary_page.qml')))]
        icons = ['undo-2', 'redo-2', 'eraser', 'search', 'layers', 'settings', 'info', 'printer', 'folder-open',
                 'list-checks', 'sticky-note', 'play']
        commands = [Command(f'c{i}', f'Comando {i}', callback=lambda: None, icon=icon) for i, icon in enumerate(icons)]
        commands += [Command('edit', 'Modifica il computo', 'Ctrl+Alt+E', callback=lambda: None, icon='lock',
                             checked=False, large=True),
                     Command('tail', 'Comando grande in fondo', callback=lambda: None, icon='info', large=True)]
        groups = [{'title': 'Modalità', 'commands': ['edit', 'c0']}]
        groups += [{'title': f'Gruppo {g}', 'commands': [f'c{(3 * g + k) % 12}' for k in range(4)]} for g in range(1, 7)]
        groups += [{'title': 'In fondo', 'commands': ['tail']}]
        self.ctl, self.window, _ = self.make(pages=pages, commands=commands,
                                             extra_services={'toolbar_groups': {'data': groups, 'summary': groups}})
        self.window.resize(1600, 1000)
        wait(1.2)

    def shown(self, name):
        return next((i for i in walk(self.window.contentItem()) if i.objectName() == name and i.isVisible()
                     and i.opacity() > 0.5 and (not i.parentItem() or i.parentItem().opacity() > 0.5)), None)

    def test_large_in_every_form_and_width_and_never_in_more(self):
        for page in ('data', 'summary'):
            self.ctl.select_page(page)
            for mode in MODES:
                self.window.setProperty('toolbarMode', mode)
                for width in WIDTHS:
                    with self.subTest(page=page, mode=mode, width=width):
                        self.window.resize(width, 800)
                        wait()
                        header = self.shown('phaseBar')
                        for name in ('tool_edit', 'tool_tail'):
                            button = self.shown(name)
                            self.assertIsNotNone(button, name)
                            self.assertEqual(button.property('mode'), 'icons', name)
                            self.assertFalse(button.property('textShown'), name)
                            self.assertAlmostEqual(button.height(), header.property('toolsHeight'), delta=0.5)
                            icon = next(i for i in walk(button) if i.objectName() == 'phaseFaceIcon')
                            self.assertEqual(round(icon.width()), 24, "the bar's largest icon, the word under's")
                        more = [i for i in walk(self.window.contentItem())
                                if has_property(i, 'groups') and i.isVisible()
                                and class_name(i).startswith('PhaseMore')]
                        titles = [g['title'] for m in more for g in (m.property('groups').toVariant() or [])]
                        self.assertNotIn('Modalità', titles)
                        self.assertNotIn('In fondo', titles)

    def test_the_name_and_the_keys_are_in_the_tooltip(self):
        self.ctl.select_page('data')
        wait()
        button = self.shown('tool_edit')
        self.assertIn('Modifica il computo', button.property('shownTip'))
        self.assertIn('Ctrl+Alt+E', button.property('shownTip'))

    def test_a_narrow_small_bar_still_sends_the_other_groups_to_more(self):
        self.ctl.select_page('data')
        self.window.setProperty('toolbarMode', 'small')
        self.window.resize(420, 800)
        wait()
        self.assertLess(self.shown('phaseBar').property('smallShown'), 8)
        more = [i for i in walk(self.window.contentItem()) if i.isVisible()
                and class_name(i).startswith('PhaseMore')]
        titles = [g['title'] for m in more for g in (m.property('groups').toVariant() or [])]
        self.assertTrue(titles, 'the groups past the room are in «More»')
        self.assertNotIn('Modalità', titles)
        self.assertNotIn('In fondo', titles)
        self.assertIsNotNone(self.shown('tool_tail'))


if __name__ == '__main__':
    unittest.main()
