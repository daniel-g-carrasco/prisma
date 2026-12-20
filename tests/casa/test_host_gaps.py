# SPDX-License-Identifier: GPL-3.0-or-later
"""What Quotario found missing in the kit (P10c, 20/11/2026), each with its proof."""
import unittest
from pathlib import Path

import _setup
from PySide6.QtCore import QUrl

from ._surface_probe import APP, class_name, until
from .shell_fixtures.services import Documents
from .shell_fixtures.workbench import WorkbenchFixture


class HostGaps(WorkbenchFixture, unittest.TestCase):
    def status_button(self, window, name):
        return self.find(window, name)

    def test_viewer_leaves_file_once_and_cannot_create_documents(self):
        viewer = self.module('files').ReadOnlyDocuments(lambda path: {'status': 'success'})
        ctl, window, _ = self.make(service=viewer)
        ctl.show_view('file')
        until(lambda: self.find(window, 'fileNav_back') is not None)
        closed = []
        ctl.scaffold.filePage.closed.connect(lambda: closed.append(ctl.activeView))
        self.find(window, 'fileNav_back').click()
        self.assertEqual(closed, ['pages'])
        ctl.show_view('file')
        self.assertFalse(self.find(window, 'fileNav_new').isEnabled())
        ctl.scaffold.filePage.back()
        self.assertEqual(closed, ['pages', 'pages'])

    def test_b_a_failed_open_in_a_viewer_offers_no_save_as(self):
        files = self.module('files')
        reader = {'result': {'status': 'error', 'message': 'Synthetic file not readable'}}
        viewer = files.ReadOnlyDocuments(lambda path: reader['result'], save_reason='A viewer does not save.')
        ctl, window, _ = self.make(service=viewer)
        self.assertTrue(ctl.files.request('open', 'synthetic.bin'))
        APP.processEvents()
        self.assertEqual(ctl.scaffold.property('noticeKind'), 'error-open')
        until(lambda: self.status_button(window, 'statusNoticeClose').isVisible())
        self.assertFalse(self.status_button(window, 'statusSaveAs').isVisible(), 'no Save as after a failed opening')

    def test_b_a_failed_save_still_offers_save_as(self):
        docs = Documents()
        docs.outcome = 'error'
        ctl, window, _ = self.make(service=docs)
        self.assertTrue(ctl.files.request('save', 'synthetic.txt'))
        APP.processEvents()
        self.assertEqual(ctl.scaffold.property('noticeKind'), 'error')
        until(lambda: self.status_button(window, 'statusSaveAs').isVisible())

    def test_c_done_is_translated(self):
        resources = _setup.shared('gui.casa.resources')
        controls = _setup.shared('gui.casa.controls')
        translate = resources.Resources(Path(controls.__file__).parent).translator('it')
        self.assertEqual(translate('Done'), 'Fatto')

    def test_d_recent_entries_follow_the_host(self):
        entries = [{'title': 'First synthetic', 'path': 'a'}]
        docs = Documents()
        ctl, window, _ = self.make(service=docs, extra_services={'recent': lambda: list(entries)})
        self.assertEqual([e['title'] for e in ctl.files.recent], ['First synthetic'])
        entries.insert(0, {'title': 'Opened just now', 'path': 'b'})
        self.assertTrue(ctl.files.request('open', 'b'))
        APP.processEvents()
        self.assertEqual([e['title'] for e in ctl.files.recent], ['Opened just now', 'First synthetic'])
        ctl.show_view('file')
        from ._surface_matrix import walk
        until(lambda: any(item.property('text') == 'Opened just now' for item in walk(window.contentItem())))
        ctl.files.set_recent([{'title': 'Given as a list', 'path': 'c'}])
        self.assertEqual([e['title'] for e in ctl.files.recent], ['Given as a list'])

    def test_e_a_short_name_for_the_bar_the_whole_one_for_the_menu(self):
        Command = self.module('commands').Command
        commands = [Command('export', 'Export to Excel with the formulas…', callback=lambda: None, icon='download',
                            label='Excel', tip='The workbook keeps the formulas.')]
        ctl, _, _ = self.make(commands=commands, extra_services={
            'toolbar_groups': {'first': [{'title': 'Export', 'commands': ['export']}],
                               'second': [{'title': 'Export', 'commands': ['export']}]},
            'menus': [{'title': 'File', 'commands': ['export']}]})
        tool = ctl.scaffold.property('phases')[0]['groups'][0]['tools'][0]
        self.assertEqual(tool['label'], 'Excel')
        self.assertTrue(tool['tip'].startswith('Export to Excel with the formulas…'))
        self.assertIn('The workbook keeps the formulas.', tool['tip'])
        self.assertEqual(ctl.scaffold.property('menus')[0]['commands'][0]['text'], 'Export to Excel with the formulas…')
        ctl.command('export').set_state(label='Workbook')
        self.assertEqual(ctl.scaffold.property('phases')[0]['groups'][0]['tools'][0]['label'], 'Workbook')
        self.assertEqual(Command('plain', 'Plain').label, 'Plain', 'without a label the bar shows the text')

    def test_a_narrow_window_says_what_the_bar_shows(self):
        """The showcase (20/11/2026): in a narrow window the status bar said «the icons alone» and the words stayed."""
        ctl, window, _ = self.make()
        window.resize(1600, 1000)
        until(lambda: window.property('arrangementInfo').toVariant().get('shape') == 'wide'
              if hasattr(window.property('arrangementInfo'), 'toVariant') else window.property('arrangementInfo').get('shape') == 'wide',
              timeout=10)
        window.resize(820, 760)

        def info():
            value = window.property('arrangementInfo')
            return value.toVariant() if hasattr(value, 'toVariant') else value
        until(lambda: info().get('shape') == 'medium', timeout=10)
        self.assertEqual(window.property('toolbarMode'), 'under', 'the host fixed the words under the icons')
        self.assertEqual(info().get('bar'), 'under', 'the arrangement keeps the bar the host fixed')
        notice = ctl.scaffold.property('notice')
        self.assertNotIn('icone', notice)
        self.assertNotIn('icons alone', notice)

    def test_the_appearance_preview_shows_the_kits_list(self):
        """The showcase (20/11/2026): the preview drew a list of its own in full bands, a shape the window no longer has."""
        ctl, window, _ = self.make()
        ctl.show_view('settings')
        until(lambda: self.find(window, 'settingsPreviewList') is not None, timeout=10)
        preview = self.find(window, 'settingsPreviewList')
        self.assertTrue(class_name(preview).startswith('List'), class_name(preview))
        self.assertEqual(preview.property('count'), 3)
        self.assertEqual(preview.property('currentIndex'), 1)
        self.assertIsNone(self.find(window, 'settingsPreviewSelection'), 'no drawn band any more')

    def test_f_icons_for_search_print_checks_notes(self):
        resources = _setup.shared('gui.casa.resources')
        controls = _setup.shared('gui.casa.controls')
        icons = resources.Resources(Path(controls.__file__).parent)
        for name in ('search', 'printer', 'list-checks', 'sticky-note'):
            path = icons.icon(name)
            self.assertTrue(path.read_text(encoding='utf8').lstrip().startswith('<svg'), name)
            self.assertTrue(QUrl.fromLocalFile(str(path)).isValid())


TIPS = """
import QtQuick
import Casa.Controls as C
Item {
    width: 400; height: 200
    C.Button { text: "Off"; enabled: false
        C.ToolTip { objectName: "offTip"; text: "Off: the reason" } }
    Item { enabled: false; y: 80; width: 200; height: 60
        C.Button { text: "Out of sight"
            C.ToolTip { objectName: "hiddenTip"; text: "Not shown" } } }
}
"""


class TipOfAControlOff(unittest.TestCase):
    """The showcase (20/11/2026): the tooltip of a control that is off closed at once, and the reason of a command
    off could not be read. A control off in a place that is on keeps it; one in a place off (R659) does not."""
    def test_the_reason_stays_readable(self):
        from ._surface_probe import scene
        view, root, _engine, _component = scene(TIPS)
        try:
            from PySide6.QtCore import QObject
            off, hidden = root.findChild(QObject, 'offTip'), root.findChild(QObject, 'hiddenTip')
            off.setProperty('visible', True)
            until(lambda: off.property('opened'))
            hidden.setProperty('delay', 0)
            hidden.setProperty('visible', True)
            for _ in range(20):
                APP.processEvents()
            self.assertTrue(off.property('opened'), 'the tooltip of a control off stays open')
            self.assertFalse(hidden.property('visible'), 'the tooltip of a control in a place off does not open')
        finally:
            view.close()


if __name__ == '__main__':
    unittest.main()
