# SPDX-License-Identifier: GPL-3.0-or-later
"""The Workbench prepares opt-in pages while keeping navigation in charge."""
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

import _setup  # noqa: F401
from PySide6.QtCore import QEvent, Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QKeyEvent
from PySide6.QtQml import QQmlComponent, QQmlIncubator
from PySide6.QtTest import QTest

from ._surface_probe import APP, show_on_test_screen, until
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))


class PreloadFixture(WorkbenchFixture):
    def loader(self, window, page):
        return self.find(window, 'page_' + page)

    def large_page(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        source = Path(temporary.name) / 'ManyItems.qml'
        # Explicit objects give the QML incubator work it can split between turns.
        source.write_text('import QtQuick\nItem {\n' + 'Item { width: parent.width }\n' * 4000 + '}\n',
                          encoding='utf-8')
        return QUrl.fromLocalFile(str(source))


class PhasePreloadTests(PreloadFixture, unittest.TestCase):
    def make(self, **options):
        made = super().make(**options)
        # This fixture also exercises Casa's own controller when the engine starts without one.
        self.assertIsNone(made[0].parent().incubationController(),
                          'the engine already has an incubation controller (a QQmlApplicationEngine earlier here?)')
        return made

    def create_window(self, **options):
        Page = self.module('pages').Page
        pages = [Page('current', 'Current', PAGE), Page('first', 'First', PAGE, preload=True),
                 Page('second', 'Second', PAGE, preload=True), Page('manual', 'Manual', PAGE),
                 Page('disabled', 'Disabled', PAGE, enabled=False, preload=True),
                 Page('hidden', 'Hidden', PAGE, preload=True)]
        controller, window, _theme = self.make(pages=pages, **options)
        controller.set_page_shown('hidden', False)
        return controller, window

    def test_application_engine_preload(self):
        # Loading a QQmlApplicationEngine changes how later QML windows install
        # their controller, even on a plain QQmlEngine. Keep that in a child.
        # Loading the Workbench from a Windows mount in WSL can take over a minute.
        result = subprocess.run(
            [sys.executable, '-m', 'casa.test_phase_preload', '-v'],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=180, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_waits_for_a_frame_then_keeps_prepared_pages(self):
        binding_warnings = []

        def capture(_kind, _context, message):
            if 'Binding loop detected for property "wanted"' in message:
                binding_warnings.append(message)

        previous = qInstallMessageHandler(capture)
        self.addCleanup(qInstallMessageHandler, previous)
        controller, window = self.create_window(shown=False)
        first = self.loader(window, 'first')
        second = self.loader(window, 'second')
        self.assertFalse(first.property('wanted'))
        self.assertFalse(second.property('wanted'))
        scheduler = self.find(window, 'pagePreloader')
        self.assertIsNone(scheduler.property('item'))
        starts = []
        requested = []
        window.pagePreparing.connect(requested.append)

        def begin(loader, other):
            if loader.property('wanted'):
                starts.append((loader.objectName(), not other.property('wanted') or other.property('contentReady'),
                               monotonic()))

        first.wantedChanged.connect(lambda: begin(first, second))
        second.wantedChanged.connect(lambda: begin(second, first))
        window.show()
        until(lambda: window.isExposed() and self.loader(window, 'current').property('contentReady'))
        QTest.qWait(900)
        self.assertEqual(starts, [], 'start only after a quiet interval following a usable frame')
        self.assertIsNone(scheduler.property('item'))
        until(lambda: second.property('contentReady'), 6)
        self.assertGreater(controller.preload_steps, 0)
        self.assertGreater(controller.longest_preload_step_ms, 0)
        self.assertEqual([start[:2] for start in starts], [('page_first', True), ('page_second', True)])
        self.assertGreaterEqual(starts[1][2] - starts[0][2], 0.30)
        for key in ('manual', 'disabled', 'hidden'):
            self.assertFalse(self.loader(window, key).property('wanted'))
        self.assertFalse(first.isVisible())
        self.assertEqual(requested, ['first', 'second'])
        bar = self.find(window, 'phaseBar_first')
        prepared_bar = bar.property('item')
        self.assertIsNotNone(prepared_bar)
        self.assertFalse(self.find(window, 'phaseBar_manual').property('active'))
        loaded = first.property('item')
        controller.select_page('first')
        self.assertTrue(first.isVisible())
        self.assertIs(first.property('item'), loaded)
        self.assertIs(bar.property('item'), prepared_bar)
        self.assertEqual(binding_warnings, [])

    def test_input_restarts_idle_wait_and_file_view_suspends_it(self):
        controller, window = self.create_window()
        loader = self.loader(window, 'first')
        controller.show_view('file')
        APP.processEvents()
        self.assertFalse(loader.property('wanted'))
        controller.select_page('current')
        until(lambda: self.loader(window, 'current').property('contentReady'))
        APP.sendEvent(window, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.NoModifier))
        QTest.qWait(900)
        self.assertFalse(loader.property('wanted'))
        until(lambda: loader.property('contentReady'), 6)

    def test_input_stops_steps_with_the_loader_still_constructing(self):
        Page = self.module('pages').Page
        source = self.large_page()
        controller, window, _theme = self.make(pages=[
            Page('current', 'Current', PAGE),
            Page('many', 'Many', source, preload=True),
        ], shown=False)
        # The large fixture is slow to compile on Windows. Warm the engine's
        # cache before showing the window so the idle wait measures incubation.
        compiled = QQmlComponent(controller.parent(), source)
        self.assertTrue(compiled.isReady(), compiled.errorString())
        loader = self.loader(window, 'many')
        show_on_test_screen(window)
        until(lambda: window.property('preloadPresented'))
        until(lambda: controller.preload_steps, 6)
        self.assertIsNone(loader.property('item'))
        steps = controller.preload_steps
        APP.sendEvent(window, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.NoModifier))
        self.assertIsNone(controller.parent().incubationController())
        QTest.qWait(900)
        self.assertTrue(loader.property('wanted'))
        self.assertIsNone(loader.property('item'))
        self.assertEqual(controller.preload_steps, steps)
        until(lambda: loader.property('contentReady'), 6)
        self.assertGreater(controller.preload_steps, steps)

    def test_a_visited_page_keeps_its_component_when_left_during_preparation(self):
        Page = self.module('pages').Page
        source = self.large_page()
        controller, window, _theme = self.make(pages=[
            Page('current', 'Current', PAGE),
            Page('many', 'Many', source, preload=True),
        ], shown=False)
        component = QQmlComponent(controller.parent(), source)
        self.assertTrue(component.isReady(), component.errorString())
        loader = self.loader(window, 'many')
        show_on_test_screen(window)
        until(lambda: controller.preload_steps, 8)
        self.assertTrue(loader.property('budgetedPreparation'))
        self.assertTrue(controller.select_page('many'))
        self.assertFalse(loader.property('budgetedPreparation'))
        self.assertTrue(controller.select_page('current'))
        until(lambda: loader.property('contentReady'), 8)
        self.assertFalse(loader.property('preloadFailed'))
        self.assertIsNotNone(loader.property('preloadComponent'))

    def test_input_parks_an_incomplete_page_then_resumes_or_promotes_it(self):
        Page = self.module('pages').Page
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        source = Path(temporary.name) / 'Waiting.qml'
        source.write_text('import QtQuick\nItem { property bool prepared: false }\n', encoding='utf-8')
        controller, window, _theme = self.make(pages=[
            Page('current', 'Current', PAGE),
            Page('waiting', 'Waiting', QUrl.fromLocalFile(str(source)), preload=True),
        ])
        loader = self.loader(window, 'waiting')
        until(lambda: loader.property('item') is not None, 6)
        self.assertFalse(loader.property('contentReady'))
        item = loader.property('item')
        steps = controller.preload_steps
        APP.sendEvent(window, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.NoModifier))
        self.assertIsNone(controller.parent().incubationController())
        QTest.qWait(900)
        self.assertTrue(loader.property('wanted'), 'park the loader without destroying its page')
        self.assertIs(loader.property('item'), item)
        self.assertEqual(controller.preload_steps, steps)
        until(lambda: controller.parent().incubationController() is not None, 6)
        self.assertTrue(controller.select_page('waiting'))
        until(lambda: loader.property('item') is not None, 6)
        self.assertTrue(loader.property('wanted'))


class _ApplicationEngineScenarios(PreloadFixture):
    def make_pages(self, source=PAGE, *, shown=True):
        Page = self.module('pages').Page
        controller, window, _theme = self.make(
            pages=[Page('current', 'Current', PAGE), Page('next', 'Next', source, preload=True)],
            shown=shown, application_engine=True,
        )
        engine = controller.parent()
        host = engine.incubationController()
        self.assertIsNotNone(host)
        return controller, window, host

    def test_waits_until_after_the_first_frame_and_reuses_the_prepared_item(self):
        controller, window, host = self.make_pages(shown=False)
        loader = self.loader(window, 'next')
        scheduler = self.find(window, 'pagePreloader')
        window.show()
        until(lambda: self.loader(window, 'current').property('contentReady'))
        QTest.qWait(900)
        self.assertIsNone(scheduler.property('item'))
        self.assertFalse(loader.property('wanted'))
        until(lambda: loader.property('contentReady'), 6)
        self.assertIs(controller.parent().incubationController(), host)
        self.assertFalse(loader.isVisible())
        loaded = loader.property('item')
        self.assertTrue(controller.select_page('next'))
        self.assertTrue(loader.property('contentReady'))
        self.assertIs(loader.property('item'), loaded)

    def test_input_cancels_only_hidden_incubation_and_retries_after_quiet(self):
        controller, window, host = self.make_pages(self.large_page())
        loader = self.loader(window, 'next')
        other_component = QQmlComponent(controller.parent())
        other_component.setData(b'import QtQuick\nItem {}', QUrl())
        until(lambda: loader.property('wanted') and host.incubatingObjectCount(), 6)
        self.assertIsNone(loader.property('item'))

        other_work = QQmlIncubator(QQmlIncubator.IncubationMode.Asynchronous)
        other_component.create(other_work)
        self.assertTrue(other_work.isLoading())
        # The toolbar and the page are prepared together. The smaller toolbar
        # can already be ready by the time the event loop returns.
        bar = self.find(window, 'phaseBar_next')
        self.assertTrue(bar.property('preparing'))
        hidden = 1 + int(bar.property('item') is None)
        self.assertEqual(host.incubatingObjectCount(), hidden + 1)
        compiled = loader.property('sourceComponent')
        APP.sendEvent(window, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.NoModifier))
        self.assertIs(controller.parent().incubationController(), host)
        self.assertFalse(loader.property('wanted'))
        self.assertFalse(bar.property('preparing'))
        self.assertEqual(host.incubatingObjectCount(), 1, 'only the unrelated task remains')
        self.assertTrue(other_work.isLoading())
        self.assertIs(loader.property('sourceComponent'), compiled)
        until(other_work.isReady)
        QTest.qWait(900)
        self.assertIsNone(loader.property('item'))
        until(lambda: loader.property('contentReady') and bar.property('item') is not None, 6)
        self.assertIs(controller.parent().incubationController(), host)


if __name__ == '__main__':
    class ApplicationEnginePreloadTests(_ApplicationEngineScenarios, unittest.TestCase):
        pass

    unittest.main(defaultTest='ApplicationEnginePreloadTests')
