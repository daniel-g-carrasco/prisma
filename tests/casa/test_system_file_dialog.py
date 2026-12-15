# SPDX-License-Identifier: GPL-3.0-or-later
"""The system's selector of a file or a folder is one component of the kit, Dialogs/SystemFileDialog.qml.

A selector is never used twice. Qt's selector through the portal (a Flatpak, QXdgDesktopPortalFileDialog in Qt 6.12)
keeps what the requests before gave it: it adds every name to the earlier ones and proposes the first, it writes the
answer's spaces again as %20 at every turn, and once it has saved it asks the portal to save for ever. Quotario,
04/12/2026: the exports after the first were offered the first one's name (Excel and PDF named «.csv», refused for
the extension). The portal cannot run here; what is held:

- every request has a new selector, with its own kind, name, folder and filters, and the one before is gone;
- a save begins in the folder of the name proposed (the portal takes the folder only when it is told);
- a path becomes the URL Qt reads back as the same path, of Windows, of Linux and of a network share;
- the File page, the feedback page and the sample ask this selector: no other QML of the package declares one.
"""
import tempfile
import unittest
from pathlib import Path

import _ceilings
import _setup
from PySide6.QtCore import QMetaObject, QObject, QUrl
from PySide6.QtQml import QQmlExpression, qmlContext
from PySide6.QtTest import QTest
from shiboken6 import isValid

from ._surface_probe import scene, until

GUI = _setup.ROOT / 'src' / _setup.PACKAGE / 'gui'
SELECTOR = GUI / 'casa/qml/Casa/Dialogs/SystemFileDialog.qml'
USE = 'SystemFileDialog (Casa.Dialogs), a new selector for every request'
OPEN_FILE, SAVE_FILE = 0, 2         # FileDialog.OpenFile, FileDialog.SaveFile

SOURCE = '''import QtQuick; import Casa.Dialogs as D
Item { id: r; width: 640; height: 480
  property var request: ({}); property var answers: []; property string path: ""
  readonly property string url: picker.fileUrl(path)
  D.SystemFileDialog { id: picker
    onAccepted: (purpose, chosen) => { r.answers = r.answers.concat([purpose + " accepted " + chosen]) }
    onRejected: purpose => { r.answers = r.answers.concat([purpose + " rejected"]) } }
  function ask() { picker.ask(request) }
}'''


def selectors(owner):
    """The system's selectors alive under owner."""
    return [obj for obj in owner.findChildren(QObject)
            if isValid(obj) and (obj.inherits('QQuickFileDialog') or obj.inherits('QQuickFolderDialog'))]


def mode(dialog):
    """A file selector's fileMode as a number (PySide has no converter for the enumeration itself)."""
    return QQmlExpression(qmlContext(dialog), dialog, 'fileMode + 0').evaluate()[0]


def local(value):
    """A selector's URL as a path with forward slashes and no slash at its end."""
    return QUrl(value).toLocalFile().rstrip('/')


class SystemFileDialogTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()
        self.scene = scene(SOURCE)          # kept whole: the root lives as long as its engine and component
        self.view, self.root = self.scene[:2]
        self.addCleanup(self.view.close)

    def ask(self, **request):
        self.root.setProperty('request', request)
        QMetaObject.invokeMethod(self.root, 'ask')
        QTest.qWait(30)                     # a real turn of the events: the selector of the request before is deleted
        found = selectors(self.root)
        self.assertEqual(len(found), 1, 'one selector, the one of this request')
        until(lambda: found[0].property('visible'))
        return found[0]

    def url(self, path):
        return QUrl.fromLocalFile(str(path)).toString()

    def answers(self):
        return list(self.root.property('answers').toVariant())

    def test_every_request_has_a_new_selector_with_its_own_name(self):
        first = self.ask(purpose='export_csv', kind='save', title='Export', filters=['CSV files (*.csv)'],
                         name=self.url(self.folder / 'Bill one.csv'))
        self.assertEqual(QUrl(first.property('selectedFile')).fileName(), 'Bill one.csv')
        second = self.ask(purpose='export_xlsx', kind='save', title='Export', filters=['Excel workbooks (*.xlsx)'],
                          name=self.url(self.folder / 'Bill two.xlsx'))
        self.assertFalse(isValid(first), 'the selector of the first request was used again')
        self.assertEqual(second.property('purpose'), 'export_xlsx')
        self.assertEqual(mode(second), SAVE_FILE)
        self.assertEqual(QUrl(second.property('selectedFile')).fileName(), 'Bill two.xlsx')
        self.assertEqual(list(second.property('nameFilters')), ['Excel workbooks (*.xlsx)'])

    def test_an_open_after_a_save_is_a_selector_that_opens(self):
        saved = self.ask(purpose='save', kind='save', name=self.url(self.folder / 'a.txt'))
        opened = self.ask(purpose='open', kind='open', title='Open', folder=self.url(self.folder))
        self.assertFalse(isValid(saved))
        self.assertTrue(opened.inherits('QQuickFileDialog'))
        self.assertEqual(mode(opened), OPEN_FILE)
        self.assertEqual(opened.property('title'), 'Open')
        self.assertEqual(local(opened.property('currentFolder')), self.folder.as_posix())

    def test_a_save_begins_in_the_folder_of_the_name_proposed(self):
        (self.folder / 'inner').mkdir()
        dialog = self.ask(purpose='save', kind='save', name=self.url(self.folder / 'inner' / 'new name.txt'))
        self.assertEqual(local(dialog.property('currentFolder')), (self.folder / 'inner').as_posix())
        self.assertEqual(QUrl(dialog.property('selectedFile')).fileName(), 'new name.txt')

    def test_a_folder_is_asked_of_the_folder_selector(self):
        self.ask(purpose='save', kind='save', name=self.url(self.folder / 'a.txt'))
        dialog = self.ask(purpose='folder', kind='folder', title='Choose folder', folder=self.url(self.folder))
        self.assertTrue(dialog.inherits('QQuickFolderDialog'))
        self.assertEqual(dialog.property('title'), 'Choose folder')
        self.assertEqual(local(dialog.property('currentFolder')), self.folder.as_posix())

    def test_the_answer_names_its_request(self):
        dialog = self.ask(purpose='notes_save', kind='save', name=self.url(self.folder / 'notes.txt'), suffix='txt')
        self.assertEqual(dialog.property('defaultSuffix'), 'txt')
        QMetaObject.invokeMethod(dialog, 'reject')
        until(self.answers)
        self.assertEqual(self.answers(), ['notes_save rejected'])
        dialog = self.ask(purpose='logo', kind='open', folder=self.url(self.folder))
        QMetaObject.invokeMethod(dialog, 'accept')
        until(lambda: len(self.answers()) == 2)
        self.assertTrue(self.answers()[1].startswith('logo accepted '))

    def test_a_path_becomes_the_url_qt_reads_back_as_the_same_path(self):
        # the host and the path Qt reads in the URL, the same on every system (a drive's path begins with a slash)
        for path, host, read in ((r'C:\Fixtures\One\Bill one #2 100%.csv', '', '/C:/Fixtures/One/Bill one #2 100%.csv'),
                                 ('/tmp/one/Città?/a b [1].txt', '', '/tmp/one/Città?/a b [1].txt'),
                                 (r'\\server\share\a.txt', 'server', '/share/a.txt'),
                                 ('C:/', '', '/C:/'), ('/', '', '/')):
            with self.subTest(path=path):
                self.root.setProperty('path', path)
                url = QUrl(self.root.property('url'))
                self.assertEqual((url.scheme(), url.host(), url.path()), ('file', host, read))
                self.assertFalse(url.hasFragment() or url.hasQuery(), 'a part of the name read as something else')
        self.root.setProperty('path', '')
        self.assertEqual(self.root.property('url'), '', 'no path, no place asked of the selector')


class FilePageTests(unittest.TestCase):
    """The File page asks the kit's selector: what Save as, Open and the sample's folder go through."""

    def setUp(self):
        from .shell_fixtures.services import Documents
        from .test_shell import ShellTests

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()
        self.helper = ShellTests()
        self.helper.setUp()
        self.addCleanup(self.helper.tearDown)
        self.controller, self.window, _theme = self.helper.make(service=Documents())
        self.controller.show_view('file')

    def choose(self, kind, start, filters=()):
        files = self.controller.files
        for dialog in selectors(self.window):       # the answer to the request before: the page is free again
            if dialog.property('visible'):
                QMetaObject.invokeMethod(dialog, 'reject')
        until(lambda: not files.busy)
        files.choose(kind, kind.title(), str(start), list(filters))
        QTest.qWait(30)
        found = selectors(self.window)
        self.assertEqual(len(found), 1, 'one selector, the one of this request')
        until(lambda: found[0].property('visible'))
        return found[0]

    def test_two_saves_and_an_open_have_each_their_selector(self):
        first = self.choose('save', self.folder / 'Bill one.csv', ['CSV files (*.csv)'])
        self.assertEqual(QUrl(first.property('selectedFile')).fileName(), 'Bill one.csv')
        self.assertEqual(local(first.property('currentFolder')), self.folder.as_posix())
        second = self.choose('save', self.folder / 'Bill two.xlsx', ['Excel workbooks (*.xlsx)'])
        self.assertFalse(isValid(first), 'the selector of the first save was used again')
        self.assertEqual(QUrl(second.property('selectedFile')).fileName(), 'Bill two.xlsx')
        self.assertEqual(list(second.property('nameFilters')), ['Excel workbooks (*.xlsx)'])
        opened = self.choose('open', self.folder, ['All files (*)'])
        self.assertFalse(isValid(second), 'the selector that saved was used to open')
        self.assertEqual(mode(opened), OPEN_FILE)
        self.assertEqual(local(opened.property('currentFolder')), self.folder.as_posix())
        folder = self.choose('folder', self.folder)
        self.assertTrue(folder.inherits('QQuickFolderDialog'))
        self.assertEqual(local(folder.property('currentFolder')), self.folder.as_posix())

    def test_the_answer_reaches_the_document_service(self):
        dialog = self.choose('save', self.folder / 'Bill one.csv', ['CSV files (*.csv)'])
        QMetaObject.invokeMethod(dialog, 'accept')
        until(lambda: not self.controller.files.busy)
        operation, path = self.controller.files.service.calls[-1]
        self.assertEqual((operation, Path(path).name), ('save', 'Bill one.csv'))


class OneSelectorTests(unittest.TestCase):
    def test_no_other_qml_of_the_package_declares_a_selector(self):
        self.assertTrue(SELECTOR.is_file(), 'the kit has no SystemFileDialog.qml')
        files = [path for path in sorted(GUI.rglob('*.qml')) if path != SELECTOR]
        own = _ceilings.scan(GUI, files, r'\b(FileDialog|FolderDialog)\s*\{', USE)
        self.assertEqual(own, [], "a selector of its own, used again at every request:\n" + "\n".join(own))
        text = SELECTOR.read_text(encoding='utf8')
        self.assertNotIn('DontUseNativeDialog', text)


if __name__ == '__main__':
    unittest.main()
