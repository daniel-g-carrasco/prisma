# SPDX-License-Identifier: GPL-3.0-or-later
"""The registry's split buttons, two-state commands, reasons of what is off, pages off and a read-only service."""
import unittest
from pathlib import Path

from PySide6.QtCore import Q_ARG, QMetaObject, QObject, QPoint, Qt, QUrl
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from . import _pointer as gesture
from ._surface_matrix import walk
from ._surface_probe import has_property, until
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

APP = QApplication.instance() or QApplication([])
PAGE = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))
WIDGETS = 'Disponibile nella versione Widgets'
EDIT_FIRST = 'Attiva Modifica per cambiare il computo'


class CommandTests(WorkbenchFixture, unittest.TestCase):
    def registry(self):
        Command = self.module('commands').Command
        record = self.calls.append

        def toggle():
            record('whole')
            whole.set_state(checked=not whole.checked)
        whole = Command('whole', 'Testo intero', 'Ctrl+Shift+T', callback=toggle, icon='list-plus')
        return [Command('copy', 'Copia', 'Ctrl+C', callback=lambda: record('copy'), more=['copy_heads'],
                        tip='Le righe scelte'),
                Command('copy_heads', 'Copia con intestazioni', callback=lambda: record('copy_heads')),
                whole,
                Command('move_down', 'Sposta giù', 'Alt+Down', callback=lambda: record('down'), icon='arrow-down'),
                Command('excel', 'Excel', enabled=False, callback=lambda: record('excel'), reason=WIDGETS)]

    def make_commands(self, **options):
        services = {'toolbar_groups': {'first': [{'title': 'Modifica', 'commands': ['copy', 'whole', 'move_down', 'excel']}]},
                    'menus': [{'title': 'Modifica', 'mnemonic': 'M', 'commands': ['copy', 'copy_heads', 'whole', 'excel']}]}
        Page = self.module('pages').Page
        resources = self.module('resources').Resources(Path(self.module('shell').__file__).parent)
        services['translate'] = resources.translator('it')
        return self.make(commands=self.registry(), pages=[Page('first', 'Computo', PAGE)],
                         extra_services=dict(services, **options))

    def menu_entry(self, window, text):
        return next((item for item in walk(window.contentItem())
                     if has_property(item, 'shortcutText') and item.property('text') == text), None)

    def open_menu(self, window):
        button = self.find(window, 'mainMenu_0')
        window.setProperty('menuOpen', True)
        QMetaObject.invokeMethod(button, 'click')
        until(lambda: self.menu_entry(window, 'Excel') is not None)

    def test_split_button_alternatives_come_from_the_registry(self):
        ctl, window, _theme = self.make_commands()
        copy = ctl.scaffold.phases[0]['groups'][0]['tools'][0]
        self.assertEqual([t['command'] for t in copy['more']], ['copy_heads'])
        self.assertEqual(copy['tip'], 'Copia (Ctrl+C)\nLe righe scelte')
        self.assertEqual(copy['faceTip'], 'Copia (Ctrl+C)\nLe righe scelte\nancora 1 nella freccia')
        self.assertEqual(copy['stripTip'], 'Tutti: Copia, Copia con intestazioni (anche col tasto destro)')
        for mode in ('under', 'icons'):
            window.setProperty('toolbarMode', mode)
            APP.processEvents()
            button = self.find(window, 'tool_copy')
            self.assertTrue(has_property(button, 'stripTip'), mode)
            QMetaObject.invokeMethod(button, 'chosen', Q_ARG(int, 1))
            QMetaObject.invokeMethod(button, 'clicked')
        self.assertEqual(self.calls, ['copy_heads', 'copy'] * 2)
        self.assertIn('copy_heads', [c['id'] for c in ctl.scaffold.menus[0]['commands']])
        Command = self.module('commands').Command
        Shell = self.module('shell').ShellController
        for more in (['missing'], ['self']):
            with self.assertRaises(ValueError):
                Shell(commands=[Command('self', 'Self', callback=print, more=more)])

    def test_declared_table_capabilities_show_registered_commands_in_each_phase(self):
        group = self.module('scaffold').table_command_group
        Page = self.module('pages').Page
        actions = {'long_text': ('whole',), 'editable': ('move_down',)}
        capabilities = {'first': {'long_text'}, 'new': {'long_text', 'editable'}, 'flat': set()}
        tools = {key: group('View', options, actions) for key, options in capabilities.items()}
        ctl, window, _theme = self.make(commands=self.registry(),
                                        pages=[Page(key, key, PAGE) for key in capabilities],
                                        extra_services={'toolbar_groups': tools})
        for phase, expected in (('first', ['whole']), ('new', ['whole', 'move_down']), ('flat', [])):
            with self.subTest(phase=phase):
                entries = next(page for page in ctl.scaffold.phases if page['id'] == phase)
                self.assertEqual([t['command'] for g in entries['groups'] for t in g['tools']], expected)
        self.assertTrue(ctl.select_page('new'))
        until(lambda: self.find(window, 'tool_whole') is not None)
        button = self.find(window, 'tool_whole')
        self.assertEqual(button.property('tip'), 'Testo intero (Ctrl+Shift+T)')
        QTest.keyClick(window, Qt.Key.Key_T, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        until(lambda: button.property('active'))
        self.assertEqual(self.calls, ['whole'])

    def test_two_state_command_is_lit_in_bar_side_bar_and_menu(self):
        ctl, window, _theme = self.make_commands()
        whole = ctl.command('whole')
        self.assertFalse(self.find(window, 'tool_whole').property('active'))
        self.assertTrue(ctl.trigger('whole'))
        APP.processEvents()
        for mode in ('under', 'icons'):
            window.setProperty('toolbarMode', mode)
            APP.processEvents()
            self.assertTrue(self.find(window, 'tool_whole').property('active'), mode)
        window.setProperty('toolbarPosition', 'left')
        until(lambda: self.find(window, 'sideTool_whole') is not None)
        self.assertTrue(self.find(window, 'sideTool_whole').property('active'))
        window.setProperty('toolbarPosition', 'top')
        self.open_menu(window)
        self.assertTrue(self.menu_entry(window, 'Testo intero').property('checked'))
        self.assertFalse(self.menu_entry(window, 'Copia').property('checked'))
        whole.set_state(checked=False)
        APP.processEvents()
        self.assertFalse(self.menu_entry(window, 'Testo intero').property('checked'))
        self.assertFalse(self.find(window, 'tool_whole').property('active'))
        self.assertEqual(ctl.scaffold.command_map('checked')['whole'], False)

    def test_command_maps_are_one_js_object_per_change_and_never_stale(self):
        """Quotario 27/11/2026: some two thousand bindings read the four maps at each change of a command, and each
        read converted the whole Python dict (about 150 ms). Now each map is made once per change, by the window's
        engine; QML reads the same values as the dict, at once after a change, and nothing stays after the closing."""
        from PySide6.QtQml import QJSValue
        ctl, window, _theme = self.make_commands()
        scaffold = ctl.scaffold
        made = []
        plain = scaffold.command_map
        scaffold.command_map = lambda key: made.append(key) or plain(key)
        excel, whole = ctl.command('excel'), ctl.command('whole')
        excel.set_state(enabled=True, reason='')
        APP.processEvents()
        self.assertTrue(self.find(window, 'tool_excel').property('enabled'))
        self.assertEqual(sorted(made), sorted(set(made)))          # each map at most once for the change
        for key, name in (('enabled', 'commandEnabled'), ('checked', 'commandChecked'), ('note', 'commandNote'),
                          ('currentIcon', 'commandIcon')):
            value = scaffold.property(name)
            self.assertIsInstance(getattr(scaffold, name), QJSValue)
            self.assertEqual(value.toVariant() if isinstance(value, QJSValue) else value, plain(key), name)
        made.clear()
        whole.set_state(checked=True)
        APP.processEvents()
        self.assertTrue(self.find(window, 'tool_whole').property('active'))
        excel.set_state(enabled=False, reason=WIDGETS)
        APP.processEvents()
        self.assertFalse(self.find(window, 'tool_excel').property('enabled'))
        self.assertEqual(scaffold.commandNote.toVariant(), {'excel': WIDGETS})
        self.assertLessEqual(len(made), 8)                         # two changes, four maps each at most
        ctl.close()
        self.assertEqual(scaffold._command_values, {})
        self.assertIsInstance(scaffold.commandEnabled, dict)

    def test_a_switch_on_can_always_be_turned_off(self):
        """Daniel 22/11/2026 (Quotario without a bill: Edit lit and off together, a click and the keys did nothing): a
        switch that is on stays enabled whatever the host says, so the click on the bar turns it off; off and disabled,
        it does not turn on."""
        ctl, window, _theme = self.make_commands()
        whole = ctl.command('whole')
        whole.set_state(checked=True, enabled=False, reason=WIDGETS)
        APP.processEvents()
        self.assertEqual([c.id for c in ctl._commands.values() if c.checked and not c.enabled], [])
        button = self.find(window, 'tool_whole')
        self.assertTrue(button.property('enabled'))
        self.assertNotIn('whole', ctl.scaffold.command_map('note'))
        centre = button.mapToScene(button.boundingRect().center()).toPoint()
        QTest.mouseMove(window, centre - QPoint(3, 3))
        QTest.mouseMove(window, centre)
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=centre)
        until(lambda: not whole.checked)
        self.assertEqual(self.calls, ['whole'])
        self.assertFalse(whole.enabled)
        self.assertEqual(ctl.scaffold.command_map('note')['whole'], WIDGETS)
        self.assertFalse(ctl.trigger('whole'))
        self.assertEqual(self.calls, ['whole'])

    def test_command_off_says_why_in_tooltip_and_menu(self):
        ctl, window, _theme = self.make_commands()
        excel = ctl.command('excel')
        self.assertEqual(ctl.scaffold.command_map('note'), {'excel': WIDGETS})
        button = self.find(window, 'tool_excel')
        self.assertFalse(button.property('enabled'))
        # the tooltip is made when the pointer first comes (half of the button's cost): the pointer over it, then the
        # tooltip looked for
        self.assertIsNone(button.findChild(QObject, 'commandTip_tool_excel'))
        centre = button.mapToScene(button.boundingRect().center()).toPoint()
        QTest.mouseMove(window, centre - QPoint(3, 3))
        QTest.mouseMove(window, centre)
        until(lambda: button.findChild(QObject, 'commandTip_tool_excel') is not None)
        tip = button.findChild(QObject, 'commandTip_tool_excel')
        self.assertEqual(tip.property('text'), 'Excel\n' + WIDGETS)
        until(lambda: tip.property('opened'))
        window.setProperty('toolbarPosition', 'left')
        until(lambda: self.find(window, 'sideTool_excel') is not None)
        side = self.find(window, 'sideTool_excel')
        point = side.mapToScene(side.boundingRect().center()).toPoint()
        QTest.mouseMove(window, point - QPoint(3, 3))
        QTest.mouseMove(window, point)
        until(lambda: side.findChild(QObject, 'commandTip_sideTool_excel') is not None)
        self.assertEqual(side.findChild(QObject, 'commandTip_sideTool_excel').property('text'), 'Excel\n' + WIDGETS)
        window.setProperty('toolbarPosition', 'top')
        self.open_menu(window)
        entry = self.menu_entry(window, 'Excel')
        self.assertFalse(entry.property('enabled'))
        self.assertEqual(entry.property('shortcutText'), WIDGETS)
        self.assertEqual(self.menu_entry(window, 'Testo intero').property('shortcutText'), 'Ctrl+Shift+T')
        excel.set_state(enabled=True)
        APP.processEvents()
        self.assertEqual(ctl.scaffold.command_map('note'), {})
        self.assertEqual(entry.property('shortcutText'), '')
        self.assertTrue(entry.property('enabled'))
        self.assertTrue(ctl.trigger('excel'))

    def test_one_command_tooltip_tracks_the_state_under_the_pointer(self):
        ctl, window, _theme = self.make_commands()
        command = ctl.command('move_down')
        button = self.find(window, 'tool_move_down')
        face = button.property('contentItem')
        point = face.mapToScene(face.boundingRect().center()).toPoint()
        out = QPoint(20, window.height() - 20)

        def bubbles():
            return [item for item in walk(window.contentItem())
                    if item.objectName() == 'tipGround' and item.isVisible() and item.opacity() > 0]

        gesture.move(window, out)
        gesture.move(window, point)
        until(lambda: len(bubbles()) == 1)
        bubble, = bubbles()
        command.set_state(enabled=False, reason=EDIT_FIRST)
        gesture.pump(800)
        self.assertEqual(bubbles(), [bubble], 'the same bubble updates under the stationary pointer')
        labels = [item.property('text') for item in walk(bubble.parentItem()) if item.property('text')]
        self.assertTrue(any('Sposta giù' in text and 'Alt+↓' in text and EDIT_FIRST in text for text in labels), labels)
        gesture.key(window, Qt.Key.Key_Down, Qt.KeyboardModifier.AltModifier)
        self.assertEqual(self.calls, [])
        command.set_state(enabled=True)
        gesture.pump(800)
        self.assertEqual(bubbles(), [bubble])
        gesture.key(window, Qt.Key.Key_Down, Qt.KeyboardModifier.AltModifier)
        self.assertEqual(self.calls, ['down'])
        gesture.move(window, out)
        until(lambda: not bubbles())

    def test_disabled_split_arrow_ignores_hover_and_click_without_building_its_menu(self):
        ctl, window, _theme = self.make_commands()
        face = self.find(window, 'tool_copyFace')
        arrow = self.find(window, 'tool_copyArrow')
        split = self.find(window, 'tool_copy')
        ctl.command('copy').set_state(enabled=False, reason=EDIT_FIRST)
        ctl.command('copy_heads').set_state(enabled=False, reason=EDIT_FIRST)
        until(lambda: not arrow.isEnabled())
        point = arrow.mapToScene(arrow.boundingRect().center()).toPoint()
        gesture.move(window, point)
        gesture.click(window, point)
        gesture.click(window, point, Qt.MouseButton.RightButton)
        self.assertFalse(arrow.property('hovered'))
        self.assertIsNone(arrow.findChild(QObject, 'controlTip'))
        self.assertIsNone(split.property('menu'))
        self.assertFalse(face.isEnabled())
        ctl.command('copy_heads').set_state(enabled=True)
        until(arrow.isEnabled)
        gesture.click(window, point)
        until(lambda: split.property('menuOpened'))
        self.assertFalse(face.isEnabled())

    def test_split_arrow_owns_its_tooltip_and_keeps_opening_its_menu(self):
        ctl, window, _theme = self.make_commands()
        face = self.find(window, 'tool_copyFace')
        arrow = self.find(window, 'tool_copyArrow')
        ctl.command('copy').set_state(enabled=False, reason=EDIT_FIRST)
        # each tooltip is made when the pointer first comes over its half, the menu with the arrow's
        self.assertIsNone(face.findChild(QObject, 'commandTip_tool_copyFace'))
        self.assertIsNone(arrow.findChild(QObject, 'controlTip'))
        self.assertIsNone(self.find(window, 'tool_copy').property('menu'))
        gesture.move(window, face.mapToScene(face.boundingRect().center()).toPoint())
        until(lambda: face.findChild(QObject, 'commandTip_tool_copyFace') is not None)
        face_tip = face.findChild(QObject, 'commandTip_tool_copyFace')
        until(lambda: face_tip.property('opened'))
        self.assertTrue(face_tip.property('text').endswith(EDIT_FIRST))
        self.assertIsNone(arrow.findChild(QObject, 'controlTip'), "the face's tooltip open, the arrow's is not")
        point = arrow.mapToScene(arrow.boundingRect().center()).toPoint()
        gesture.move(window, point)
        until(lambda: arrow.findChild(QObject, 'controlTip') is not None)
        arrow_tip = arrow.findChild(QObject, 'controlTip')
        until(lambda: arrow_tip.property('opened') and not face_tip.property('visible'))
        gesture.click(window, point)
        until(lambda: self.find(window, 'tool_copy').property('menuOpened'))
        self.assertFalse(arrow_tip.property('opened'))
        self.assertFalse(face_tip.property('opened'))

    def test_page_off_does_not_open_and_views_have_no_number(self):
        Page = self.module('pages').Page
        later = 'Disponibile nella versione Widgets'
        ctl, window, _theme = self.make(pages=[
            Page('general', 'Dati generali', PAGE, enabled=False, reason=later),
            Page('compute', 'Computo', PAGE, numbered=False),
            Page('prices', 'Elenco prezzi', PAGE, enabled=False, reason=later),
            Page('summary', 'Riepilogo', PAGE)])
        self.assertEqual(ctl.currentPage, 'compute')
        self.assertEqual([p['number'] for p in ctl.scaffold.phases], ['1', '', '2', '3'])
        self.assertFalse(ctl.select_page('general'))
        self.assertEqual(ctl.currentPage, 'compute')
        header = self.find(window, 'phaseBar')
        QMetaObject.invokeMethod(header, 'wheelPhases', Q_ARG('QVariant', {'phase': 0, 'angleDelta': {'x': 0, 'y': -120}}))
        self.assertEqual(ctl.currentPage, 'summary')
        QMetaObject.invokeMethod(header, 'wheelPhases', Q_ARG('QVariant', {'phase': 0, 'angleDelta': {'x': 0, 'y': 120}}))
        self.assertEqual(ctl.currentPage, 'compute')
        tab = self.find(window, 'generalTab')
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=tab.mapToScene(tab.boundingRect().center()).toPoint())
        APP.processEvents()
        self.assertEqual(ctl.currentPage, 'compute')
        self.assertEqual(tab.property('reason'), later)
        self.assertEqual(self.find(window, 'summaryTab').property('reason'), '')
        self.assertTrue(self.find(window, 'generalTab').isVisible())
        self.assertFalse(self.find(window, 'phaseCard').isVisible())

    def test_one_page_hides_the_row_only_when_the_host_asks(self):
        Page = self.module('pages').Page
        _ctl, window, _theme = self.make(pages=[Page('only', 'Computo', PAGE)])
        self.assertTrue(self.find(window, 'onlyTab').isVisible())
        self.assertFalse(self.find(window, 'phaseCard').isVisible())
        ctl, window, _theme = self.make(pages=[Page('only', 'Computo', PAGE)], extra_services={'page_tabs': 'several'})
        self.assertFalse(ctl.scaffold.pageTabs)
        self.assertFalse(self.find(window, 'onlyTab').isVisible())
        self.assertTrue(self.find(window, 'phaseCard').isVisible())
        self.assertTrue(self.find(window, 'fileButton').isVisible())
        two, _window, _theme = self.make(extra_services={'page_tabs': 'several'})
        self.assertTrue(two.scaffold.pageTabs)


class ReadOnlyDocumentsTests(WorkbenchFixture, unittest.TestCase):
    def viewer(self, outcome='success'):
        files = self.module('files')
        opened = []

        def read(path):
            opened.append(path)
            return {'status': outcome, 'message': '' if outcome == 'success' else 'Il file non si legge'}
        service = files.ReadOnlyDocuments(read, save_reason='Un visualizzatore non salva')
        return service, opened

    def test_viewer_opens_never_saves_and_closes_without_asking(self):
        Command = self.module('commands').Command
        service, opened = self.viewer()
        commands = [Command(key, title, keys, enabled=False, callback=print, reason=service.reasons['save'])
                    for key, title, keys in (('save', 'Salva', 'Ctrl+S'), ('save_as', 'Salva con nome…', 'Ctrl+Shift+S'))]
        ctl, _window, _theme = self.make(service=service, commands=commands)
        self.assertEqual(dict(ctl.files.capabilities), {'new': False, 'open': True, 'save': False})
        self.assertEqual(ctl.files.notes, {'save': 'Un visualizzatore non salva'})
        self.assertEqual(ctl.scaffold.command_map('note'), {'save': 'Un visualizzatore non salva', 'save_as': 'Un visualizzatore non salva'})
        asked = []
        ctl.files.fileDialogRequested.connect(lambda *args: asked.append(args))
        self.assertTrue(ctl.files.request('open', 'computo.dcf'))
        self.assertEqual(opened, ['computo.dcf'])
        self.assertFalse(ctl.files.dirty)
        self.assertFalse(ctl.files.request('save', 'altro.dcf'))
        self.assertFalse(ctl.files.request('new'))
        for key in ('save', 'save_as'):
            ctl.scaffold.trigger(key)
            self.assertEqual(ctl.scaffold.notice, 'Un visualizzatore non salva')
        self.assertEqual(asked, [])
        tile = ctl.scaffold.filePage.sections['save']['tiles'][0]
        self.assertFalse(tile['enabled'])
        self.assertEqual(tile['description'], 'Un visualizzatore non salva')
        self.assertTrue(ctl.request_close())
        self.assertTrue(ctl.isClosed)
        self.assertEqual(ctl.dialogs.current, '')

    def test_failed_opening_is_reported_and_leaves_nothing_to_save(self):
        service, opened = self.viewer('error')
        ctl, _window, _theme = self.make(service=service)
        results = []
        ctl.files.finished.connect(lambda status, message: results.append((status, message)))
        self.assertTrue(ctl.files.request('open', 'rotto.dcf'))
        self.assertEqual(results, [('error', 'Il file non si legge')])
        self.assertEqual(opened, ['rotto.dcf'])
        self.assertFalse(ctl.files.dirty)
        self.assertFalse(ctl.files.busy)
        self.assertIsNone(service.picker('open'))
        self.assertTrue(ctl.request_close())


if __name__ == '__main__':
    unittest.main()
