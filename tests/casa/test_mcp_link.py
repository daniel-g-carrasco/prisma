# SPDX-License-Identifier: GPL-3.0-or-later
"""«Connect an assistant» (MC4): the command, the grants, the channel, and a window that never waits.

From the gesture: the command opens the choice of the grants, a click on one opens the channel and copies
the line for the client. A client of the common channel (app/mcp_link.WindowClient, in a thread of its own
as the MCP process would be) reads, proposes and applies; while the operator decides the window goes on
(its timers tick, a page changes). Allow for this session trusts the next change; the command takes the
trust back and disconnects. The code serves one client, the clipboard forgets it, a new file is written
away from the window's thread."""
import itertools
import os
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

import _setup
from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QGuiApplication

from . import _pointer as gesture
from ._clipboard import KeptClipboard, kept
from ._surface_probe import APP, until
from .shell_fixtures.services import Documents
from .shell_fixtures.workbench import WorkbenchFixture

try:
    import _mcp_document
    contracts = _setup.shared('app.mcp_contracts')
    channel = _setup.shared('app.mcp_link')
    files = _setup.shared('app.mcp_files')
    _setup.shared('app.mcp_session')          # jsonschema: the optional MCP extra
except ImportError:
    raise unittest.SkipTest('the app has no common MCP modules or no jsonschema') from None
link_module = _setup.shared('gui.casa.mcp_link')
Level = contracts.Level
APP_ID = 'org.example.casa-link-test'
POOL = ThreadPoolExecutor(4)


def center(item):
    return item.mapToScene(item.boundingRect().center()).toPoint()


def pump(seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


def wait_for(future, timeout=30):
    """The client works in its thread; the window's events go on here."""
    until(future.done, timeout=timeout)
    return future.result()


class LinkTests(KeptClipboard, WorkbenchFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.notes = _mcp_document.Notes()
        self.note = ''
        translate = _setup.shared('gui.casa.resources').Resources(
            _setup.ROOT / 'src' / _setup.PACKAGE / 'gui/casa').translator('it')
        self.link = link_module.AssistantLink(app_id=APP_ID, document=lambda: self.notes,
                                              catalogue=lambda _document: _mcp_document.make_catalogue(),
                                              name=lambda: 'Note', translate=translate,
                                              clients=lambda: {'claude-code': 'claude mcp add note -- x',
                                                               'codex': 'codex mcp add note -- x'},
                                              note=lambda _document: self.note)
        self.ctl, self.window, _ = self.make(service=Documents(), window_size=(1000, 700),
                                             commands=[self.link.command])
        self.link.bind(self.ctl)

    def tearDown(self):
        self.link.stop()
        super().tearDown()

    def code(self):
        return self.link.door.code

    def client(self):
        return wait_for(POOL.submit(channel.WindowClient, APP_ID, self.code()))

    def call(self, client, name, arguments=None):
        return POOL.submit(client.exchange, name, arguments or {})

    def dialog_buttons(self, name):
        """The dialog of that name, opened, and its visible action buttons by their text."""
        from ._surface_matrix import walk

        dialog = self.window.findChild(QObject, name)
        until(lambda: dialog.property('opened'))
        pump(0.3)
        popup = dialog.property('contentItem').parentItem()
        buttons = {}
        for row in (item for item in walk(popup) if item.objectName() == 'dialogActions'):
            for child in row.childItems():
                if child.property('visible') and child.property('text'):
                    buttons[child.property('text')] = child
        return dialog, buttons

    def connect_by_gesture(self, label='Lettura, navigazione e modifiche'):
        self.assertTrue(self.ctl.trigger('assistant'))
        dialog, buttons = self.dialog_buttons('shellCommandDialog')
        self.assertIn('Sola lettura', buttons)
        gesture.click(self.window, center(buttons[label]))
        until(lambda: self.link.linked)
        return dialog

    def test_the_command_connects_with_the_chosen_grants_and_copies_the_line(self):
        self.assertEqual(self.link.command.text, 'Collega un assistente')
        self.connect_by_gesture()
        self.assertEqual(self.link.command.text, 'Scollega assistente')
        self.assertTrue(self.link.command.checked)
        line = '--mcp --window ' + self.code()
        self.assertNotEqual(QGuiApplication.clipboard().text(), line)
        _dialog, copies = self.dialog_buttons('shellCommandDialog')
        self.assertEqual(sorted(copies), ['Copia il codice', 'Copia per Claude Code', 'Copia per Codex'])
        gesture.click(self.window, center(copies['Copia per Codex']))
        until(lambda: QGuiApplication.clipboard().text() == 'codex mcp add note -- x')
        self.assertTrue(self.ctl.trigger('assistant'))
        _dialog, copies = self.dialog_buttons('shellCommandDialog')
        gesture.click(self.window, center(copies['Copia il codice']))
        until(lambda: QGuiApplication.clipboard().text() == line)
        client = self.client()
        self.assertTrue({'open_document', 'entries', 'entry_select', 'propose_group', 'apply_change', 'undo'}
                        <= set(client.registry))
        self.assertNotIn('export_text', client.registry)          # no folder granted
        self.assertNotIn('fetch', client.registry)                # no network granted
        self.assertEqual(QGuiApplication.clipboard().text(), '--mcp --window ' + self.code(), 'listing takes nothing')
        wait_for(self.call(client, 'open_document'))
        self.assertEqual(QGuiApplication.clipboard().text(), '', 'the code serves one client: the clipboard forgets it')
        other = channel.WindowClient.__new__(channel.WindowClient)
        other.endpoint, other.code, other.wait, other.client = client.endpoint, client.code, 5, 'f' * 32
        with self.assertRaises(contracts.AccessError) as refused:
            wait_for(self.call(other, 'open_document'))
        self.assertEqual(refused.exception.code, 'session_taken')
        wrong = channel.WindowClient.__new__(channel.WindowClient)
        wrong.endpoint, wrong.code, wrong.wait, wrong.client = client.endpoint, '0' * 48, 5, client.client
        with self.assertRaises(contracts.AccessError) as refused:
            wait_for(self.call(wrong, 'open_document'))
        self.assertEqual(refused.exception.code, 'permission_denied')

    def test_the_window_never_waits_for_the_operator(self):
        self.connect_by_gesture()
        client = self.client()
        context = wait_for(self.call(client, 'open_document'))['context']
        proposal = wait_for(self.call(client, 'propose_group', {**context, 'operations': [
            {'operation': 'title_set', 'title': 'Rinominato'}, {'operation': 'entry_add', 'text': 'Seconda'}]}))
        applying = self.call(client, 'apply_change', {**context, 'proposal_id': proposal['data']['proposal_id']})
        review, buttons = self.dialog_buttons('mcpReview')
        # the operator decides: meanwhile the window's own timer ticks every 20 ms and a page changes
        ticks = []
        timer = QTimer()
        timer.timeout.connect(lambda: ticks.append(time.monotonic()))
        timer.start(20)
        started = time.monotonic()
        self.ctl.select_page('second')
        pump(1.0)
        timer.stop()
        gaps = [later - earlier for earlier, later in itertools.pairwise(ticks)]
        self.assertGreater(len(ticks), 30, 'the window went on while the confirmation was open')
        self.assertLess(max(gaps), 0.25, 'no turn of the window waited for the operator')
        self.assertLess(time.monotonic() - started, 2)
        self.assertEqual(self.ctl.currentPage, 'second')
        self.assertFalse(applying.done(), 'the client waits for the operator, the window does not')
        gesture.click(self.window, center(buttons['Sì']))
        applied = wait_for(applying)
        self.assertEqual(applied['data']['outcome'], 'applied')
        self.assertEqual(self.notes.value['title'], 'Rinominato')
        self.assertFalse(review.property('visible'))
        # the stale context of before is refused
        with self.assertRaises(contracts.AccessError) as stale:
            wait_for(self.call(client, 'entries', context))
        self.assertEqual(stale.exception.code, 'stale_context')

    def test_allow_for_the_session_trusts_until_the_command_takes_it_back(self):
        self.connect_by_gesture()
        client = self.client()

        def change(title):
            context = wait_for(self.call(client, 'open_document'))['context']
            proposal = wait_for(self.call(client, 'title_set', {**context, 'title': title}))
            return self.call(client, 'apply_change', {**context, 'proposal_id': proposal['data']['proposal_id']})

        first = change('Uno')
        _review, buttons = self.dialog_buttons('mcpReview')
        gesture.click(self.window, center(self.find(self.window, 'mcpTrust')))
        gesture.click(self.window, center(buttons['Sì']))
        wait_for(first)
        self.assertTrue(self.link.trusted)
        self.assertIn('fiducia', self.link.command.tip)
        self.assertEqual(wait_for(change('Due'))['data']['outcome'], 'applied')       # asked nothing
        self.assertEqual(self.notes.value['title'], 'Due')
        self.assertTrue(self.ctl.trigger('assistant'))
        _dialog, buttons = self.dialog_buttons('shellCommandDialog')
        gesture.click(self.window, center(buttons['Togli la fiducia']))
        until(lambda: not self.link.trusted)
        self.assertEqual(self.link.command.tip, '')
        third = change('Tre')
        _review, buttons = self.dialog_buttons('mcpReview')
        gesture.click(self.window, center(buttons['Sì']))
        wait_for(third)
        self.assertTrue(self.ctl.trigger('assistant'))
        _dialog, buttons = self.dialog_buttons('shellCommandDialog')
        gesture.click(self.window, center(buttons['Scollega']))
        until(lambda: not self.link.linked)
        self.assertEqual(self.link.command.text, 'Collega un assistente')
        with self.assertRaises(contracts.AccessError) as gone:
            wait_for(self.call(client, 'open_document'))
        self.assertEqual(gone.exception.code, 'window_unavailable')

    def test_disconnecting_during_a_confirmation_refuses_it(self):
        self.connect_by_gesture()
        client = self.client()
        context = wait_for(self.call(client, 'open_document'))['context']
        proposal = wait_for(self.call(client, 'title_set', {**context, 'title': 'Mai'}))
        applying = self.call(client, 'apply_change', {**context, 'proposal_id': proposal['data']['proposal_id']})
        review, _buttons = self.dialog_buttons('mcpReview')
        self.link.stop()
        until(lambda: not review.property('visible'))
        with self.assertRaises(contracts.AccessError):
            wait_for(applying)
        self.assertEqual(self.notes.value['title'], 'Example')

    def test_a_new_file_is_written_away_from_the_windows_thread(self):
        threads = []
        publish = files.publish

        def recorded(target, writer):
            threads.append(threading.current_thread() is threading.main_thread())
            return publish(target, writer)

        with tempfile.TemporaryDirectory() as folder, mock.patch.object(files, 'publish', recorded):
            self.assertTrue(self.link.start({Level.READ, Level.WRITE}, folder=folder))
            client = self.client()
            context = wait_for(self.call(client, 'open_document'))['context']
            saving = self.call(client, 'export_text', {**context, 'name': 'note.txt'})
            _review, buttons = self.dialog_buttons('mcpReview')
            gesture.click(self.window, center(buttons['Sì']))
            self.assertEqual(wait_for(saving)['data'], {'name': 'note.txt', 'saved': True})
            self.assertEqual((Path(folder) / 'note.txt').read_text(encoding='utf-8'), 'First')
            self.assertEqual(threads, [False])
            self.link.stop()

    def test_b3_a_sign_in_the_status_bar_while_trusted_and_a_click_ends_it(self):
        self.connect_by_gesture()
        client = self.client()
        sign = self.find(self.window, 'assistantTrust')
        self.assertFalse(sign.property('visible'))
        context = wait_for(self.call(client, 'open_document'))['context']
        proposal = wait_for(self.call(client, 'title_set', {**context, 'title': 'Uno'}))
        applying = self.call(client, 'apply_change', {**context, 'proposal_id': proposal['data']['proposal_id']})
        _review, buttons = self.dialog_buttons('mcpReview')
        gesture.click(self.window, center(self.find(self.window, 'mcpTrust')))
        gesture.click(self.window, center(buttons['Sì']))
        wait_for(applying)
        until(lambda: sign.property('visible') and sign.property('width') > 0)
        self.ctl.dialogs.dismiss()                                        # the operator closed «Assistant connected»
        pump(0.3)                                                         # the bar laid out before the click
        self.assertEqual(sign.property('text'), '', 'a sign, no words')
        gesture.click(self.window, center(sign))
        until(lambda: not self.link.trusted)
        until(lambda: not sign.property('visible'))

    def test_m6_the_trust_and_its_sign_end_after_a_while_without_calls(self):
        import dataclasses

        self.connect_by_gesture()
        self.link.session.limits = dataclasses.replace(self.link.session.limits, trust_idle=1.5)
        client = self.client()
        sign = self.find(self.window, 'assistantTrust')
        context = wait_for(self.call(client, 'open_document'))['context']
        proposal = wait_for(self.call(client, 'title_set', {**context, 'title': 'Uno'}))
        applying = self.call(client, 'apply_change', {**context, 'proposal_id': proposal['data']['proposal_id']})
        _review, buttons = self.dialog_buttons('mcpReview')
        gesture.click(self.window, center(self.find(self.window, 'mcpTrust')))
        gesture.click(self.window, center(buttons['Sì']))
        wait_for(applying)
        until(lambda: sign.property('visible'))
        self.assertTrue(self.link.trusted)
        until(lambda: not self.link.trusted, timeout=6)                   # no call for 1.5 s: the trust ends
        until(lambda: not sign.property('visible'))
        self.assertEqual(self.link.command.tip, '')

    def test_pairing_waits_for_permission_before_disclosing_the_document(self):
        self.link._confirm_pairing = True
        for answer in ('no', 'yes'):
            self.assertTrue(self.link.start([contracts.Level.READ]))
            client = self.client()
            first = self.call(client, 'open_document')
            until(lambda: self.link.review.shown)
            self.assertFalse(first.done())
            with self.assertRaises(contracts.AccessError):
                wait_for(self.call(client, 'open_document'))
            self.link.review.answer(answer)
            if answer == 'no':
                until(lambda: not self.link.linked)
                with self.assertRaises(contracts.AccessError):
                    wait_for(first)
            else:
                wait_for(first)
                wait_for(self.call(client, 'open_document'))
                self.assertFalse(self.link.review.shown)

    def test_stop_forgets_only_our_clipboard_text(self):
        for later in ('', 'keep me'):
            self.assertTrue(self.link.start([contracts.Level.READ]))
            self.link._copy()
            if later:
                QGuiApplication.clipboard().setText(later)
            self.link.stop()
            self.assertEqual(QGuiApplication.clipboard().text(), later)
            self.assertFalse(self.link.copied)

    def test_c6_a_new_code_after_the_first_client_keeps_the_session(self):
        self.connect_by_gesture()
        client = self.client()
        context = wait_for(self.call(client, 'open_document'))['context']     # the first call takes the code
        session, old = self.link.session, self.code()
        self.assertTrue(self.ctl.trigger('assistant'))
        _dialog, copies = self.dialog_buttons('shellCommandDialog')
        gesture.click(self.window, center(copies['Copia il codice']))
        until(lambda: self.code() != old)
        self.assertIs(self.link.session, session, 'the same grants and the same session')
        self.assertEqual(QGuiApplication.clipboard().text(), '--mcp --window ' + self.code())
        again = self.client()                                                # a restarted server: a new process
        self.assertEqual(wait_for(self.call(again, 'open_document'))['context']['document_handle'],
                         context['document_handle'])
        with self.assertRaises(contracts.AccessError) as gone:
            wait_for(self.call(client, 'open_document'))
        self.assertEqual(gone.exception.code, 'window_unavailable')

    def test_c7_a_client_gone_during_the_confirmation_closes_it_as_no(self):
        self.connect_by_gesture()
        client = self.client()
        context = wait_for(self.call(client, 'open_document'))['context']
        proposal = wait_for(self.call(client, 'title_set', {**context, 'title': 'Mai'}))
        hasty = channel.WindowClient.__new__(channel.WindowClient)
        hasty.endpoint, hasty.code, hasty.wait, hasty.client = client.endpoint, client.code, 1, client.client
        applying = self.call(hasty, 'apply_change', {**context, 'proposal_id': proposal['data']['proposal_id']})
        review, _buttons = self.dialog_buttons('mcpReview')
        with self.assertRaises(contracts.AccessError):
            wait_for(applying)                                                # the client gave up after 1 s
        until(lambda: not review.property('visible'), timeout=10)
        self.assertEqual(self.notes.value['title'], 'Example')

    def test_c8_disconnecting_stops_a_download_under_way(self):
        with tempfile.TemporaryDirectory() as folder:
            pids = Path(folder) / 'pid'
            with mock.patch.dict(os.environ, {'MCP_JOB_PIDS': str(pids), 'PYTHONPATH': os.pathsep.join(
                    filter(None, (str(_setup.ROOT / 'tests'), os.environ.get('PYTHONPATH'))))}):
                self.assertTrue(self.link.start({Level.READ, Level.NETWORK}))
                client = self.client()
                context = wait_for(self.call(client, 'open_document'))['context']
                fetching = self.call(client, 'fetch', {**context, 'key': 'slow'})
                _review, buttons = self.dialog_buttons('mcpReview')
                gesture.click(self.window, center(buttons['Sì']))
                until(lambda: pids.exists() and pids.read_text(encoding='ascii').strip(), timeout=30)
                pid = int(pids.read_text(encoding='ascii'))
                self.assertTrue(alive(pid))
                self.link.stop()
                until(lambda: not alive(pid), timeout=10)
                with self.assertRaises(contracts.AccessError):
                    wait_for(fetching)

    def test_c8_old_staging_folders_are_swept_when_a_folder_is_granted(self):
        with tempfile.TemporaryDirectory() as folder:
            old, young = Path(folder) / '.mcp-old', Path(folder) / '.mcp-young'
            for staged in (old, young):
                staged.mkdir()
                (staged / 'half.txt').write_text('x', encoding='utf-8')
            past = time.time() - 2 * 3600
            os.utime(old, (past, past))
            self.assertTrue(self.link.start({Level.READ, Level.WRITE}, folder=folder))
            self.assertEqual(sorted(path.name for path in Path(folder).iterdir()), ['.mcp-young'])

    def test_c3_a_heavy_read_runs_away_from_the_window(self):
        threads = []
        heavy = _mcp_document.catalogue.Operation(
            'heavy_title', 'A heavy read.', {}, lambda document: threads.append(
                threading.current_thread() is threading.main_thread()) or {'title': document.value['title']},
            heavy=True)
        self.link._catalogue = lambda _document: _mcp_document.make_catalogue([heavy])
        self.assertTrue(self.link.start({Level.READ}))
        client = self.client()
        context = wait_for(self.call(client, 'open_document'))['context']
        self.assertEqual(wait_for(self.call(client, 'heavy_title', context))['data'], {'title': 'Example'})
        self.assertEqual(threads, [False])

    def test_q4_a_heavy_read_in_a_child_runs_away_from_the_window_and_stops_with_the_link(self):
        operation = _mcp_document.catalogue.Operation
        children = [operation('entries_child', 'Read the entries in a child.', {'times': contracts.INDEX}, '_mcp_job',
                              kind='rows', heavy=True, prepare=lambda document, _arguments: document.value['entries']),
                    operation('slow_child', 'A read that never ends.', {}, '_mcp_job', heavy=True)]
        self.link._catalogue = lambda _document: _mcp_document.make_catalogue(children)
        with tempfile.TemporaryDirectory() as folder:
            pids = Path(folder) / 'pid'
            with mock.patch.dict(os.environ, {'MCP_JOB_PIDS': str(pids), 'PYTHONPATH': os.pathsep.join(
                    filter(None, (str(_setup.ROOT / 'tests'), os.environ.get('PYTHONPATH'))))}):
                self.assertTrue(self.link.start({Level.READ}))
                client = self.client()
                context = wait_for(self.call(client, 'open_document'))['context']
                rows = wait_for(self.call(client, 'entries_child', {**context, 'times': 2}))['data']['rows']
                self.assertEqual(([row['text'] for row in rows], rows[0]['process'] != os.getpid()),
                                 (['FirstFirst'], True))
                reading = self.call(client, 'slow_child', context)
                until(lambda: pids.exists() and pids.read_text(encoding='ascii').strip(), timeout=30)
                pid = int(pids.read_text(encoding='ascii'))
                self.link.stop()
                until(lambda: not alive(pid), timeout=10)
                with self.assertRaises(contracts.AccessError):
                    wait_for(reading)

    def test_a_note_under_the_question_and_a_code_given_by_a_test(self):
        """note(adapter): a sentence of the host under the question (Meridiana: a reserved project); start(code=): the
        code an automated test gives (Meridiana's --mcp-session)."""
        self.note = 'Progetto riservato: la lettura va chiesta.'
        with mock.patch.object(self.ctl, 'tell', wraps=self.ctl.tell) as told:
            self.assertTrue(self.ctl.trigger('assistant'))
        self.assertTrue(told.call_args.args[1].endswith('\n\nProgetto riservato: la lettura va chiesta.'))
        self.ctl.dialogs.dismiss()
        self.assertTrue(self.link.start({Level.READ}, code='a' * 48))
        self.assertEqual(self.code(), 'a' * 48)
        client = wait_for(POOL.submit(channel.WindowClient, APP_ID, 'a' * 48))
        self.assertEqual(wait_for(self.call(client, 'open_document'))['data']['title'], 'Example')

    def test_new_buttons_of_an_open_dialog_never_stand_one_over_another(self):
        """Meridiana's window test (12/12/2026): a dialog given new actions while open made its new buttons at once, one
        over another until the next frame, and a click went to the last one. Before any event, what a click meets."""
        from ._surface_matrix import walk

        self.assertTrue(self.ctl.trigger('assistant'))
        dialog, _buttons = self.dialog_buttons('shellCommandDialog')
        self.ctl.tell('Assistente', 'x', [{'text': text, 'run': print} for text in (
            'Copia il codice', 'Copia per Claude Code', 'Copia per Codex', 'Togli la fiducia')])
        popup = dialog.property('contentItem').parentItem()
        buttons = [child for row in (item for item in walk(popup) if item.objectName() == 'dialogActions')
                   for child in row.childItems() if child.property('visible') and child.property('enabled')
                   and child.property('text')]
        self.assertEqual(len(buttons), 4)
        spans = sorted((button.mapToScene(button.boundingRect().topLeft()).x(), button.property('width'))
                       for button in buttons)
        for (left, width), (following, _) in itertools.pairwise(spans):
            self.assertLessEqual(left + width, following, f'buttons over one another: {spans}')

    def test_without_a_document_the_command_says_so(self):
        self.notes = None
        self.link._document = lambda: None
        self.assertTrue(self.ctl.trigger('assistant'))
        until(lambda: self.ctl.dialogs.current == 'message')
        self.assertEqual(self.ctl.dialogs.content['message'], 'Apri prima un documento.')
        self.assertFalse(self.link.linked)



def alive(pid):
    if os.name != 'nt':
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        return True
    import ctypes
    handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)      # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    code = ctypes.c_ulong()
    try:
        ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)
    return code.value == 259                                              # STILL_ACTIVE


if __name__ == '__main__':
    unittest.main()


class ClipboardKept(KeptClipboard, unittest.TestCase):
    """The scenes copy the code: the operator's clipboard comes back as it was (Quotario, 12/12/2026)."""

    def test_text_html_and_an_empty_clipboard_come_back(self):
        from PySide6.QtCore import QMimeData

        clipboard = QGuiApplication.clipboard()
        before = QMimeData()
        before.setText('il testo di Daniel')
        before.setHtml('<b>il testo di Daniel</b>')
        clipboard.setMimeData(before)
        with kept():
            clipboard.setText('--mcp --window ' + '0' * 48)
        self.assertEqual(clipboard.text(), 'il testo di Daniel')
        self.assertIn('<b>il testo di Daniel</b>', clipboard.mimeData().html())
        clipboard.clear()
        with kept():
            clipboard.setText('x')
        self.assertEqual(clipboard.text(), '')
        self.assertTrue(issubclass(LinkTests, KeptClipboard))
