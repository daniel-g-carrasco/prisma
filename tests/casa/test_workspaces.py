# SPDX-License-Identifier: GPL-3.0-or-later
"""services['workspaces']: each page its own workspace (Daniel 21/11/2026: «in ogni fase dev'essere possibile creare un
workspace indipendente»), with the real Workbench and synthetic pages and panels."""
import time
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import QPoint, QPointF, QRectF, QUrl

from . import _pointer as pointer
from ._geometry import visible
from ._surface_probe import APP
from ._surface_probe import test_screen as chosen_screen
from .shell_fixtures.workbench import FIXTURES, WorkbenchFixture

PAGE = QUrl.fromLocalFile(str(FIXTURES / 'page.qml'))
PANEL = QUrl.fromLocalFile(str(FIXTURES / 'panel.qml'))
PANELS = [{'id': 'project', 'title': 'Synthetic tree', 'source': PANEL},
          {'id': 'checks', 'title': 'Synthetic description', 'source': PANEL}]
WORKSPACES = {'one': {'panels': ['project', 'checks']},
              'two': {'panels': []},
              'three': {'panels': ['project'], 'sizes': {'left': 200}, 'bottom_span': 'center'}}


def wait(seconds=1.5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        APP.processEvents()


class WorkspaceTests(WorkbenchFixture, unittest.TestCase):
    def open(self, workspaces=WORKSPACES, memory=None):
        Page = self.module('pages').Page
        pages = [Page(key, key.title(), PAGE) for key in ('one', 'two', 'three')]
        extra = {'panels': PANELS, 'layout_pins': {'checks_open': True}}
        if workspaces is not None:
            extra['workspaces'] = workspaces
        ctl, window, _ = self.make(pages=pages, extra_services=extra, memory=memory)
        screen = chosen_screen()
        width = min(1600, screen.availableGeometry().width() - 36) if screen else 1600
        window.resize(width, 850)
        wait()
        self.ctl, self.window = ctl, window
        return ctl, window

    def shown(self, name):
        item = self.find(self.window, name)
        return bool(item and item.isVisible() and item.opacity() > 0.5)

    def page(self, key):
        self.ctl.select_page(key)
        wait()

    def test_panel_parts_survive_hidden_preparation(self):
        page = self.module('pages').Page
        panels = [dict(PANELS[0], source=QUrl.fromLocalFile(str(FIXTURES / 'parts.qml')), flush=True)]
        self.ctl, self.window, _ = self.make(
            pages=[page(key, key.title(), PAGE) for key in ('two', 'three')],
            extra_services={'panels': panels, 'workspaces': {k: WORKSPACES[k] for k in ('two', 'three')}})
        wait(.4)
        self.assertFalse(self.shown('leftPanel'))
        self.page('three')
        panel = self.find(self.window, 'leftPanel')
        body = panel.property('flushItem')
        for _ in range(2):
            self.assertTrue(self.shown('panelSearch') and self.shown('panelApply'))
            self.assertTrue(panel.property('faceItem').property('showJob'))
            self.assertLess(self.find(self.window, 'panelSearch').mapToItem(body, QPointF()).y(), 0)
            self.assertGreaterEqual(self.find(self.window, 'panelApply').mapToItem(body, QPointF()).y(), body.height())
            self.page('two')
            self.assertFalse(self.shown('panelSearch'))
            self.page('three')

    def test_each_page_shows_its_own_panels_and_side_buttons(self):
        ctl, _window = self.open()
        self.assertEqual(ctl.scaffold.property('panelMemory'), 'page')
        self.assertTrue(self.shown('leftPanel') and self.shown('checksPanel'))
        self.assertTrue(self.shown('statusPanelLeft') and self.shown('statusPanelBottom'))
        self.assertFalse(self.shown('statusPanelRight'), 'no panel of this page lives on the right')
        self.page('two')
        self.assertFalse(self.shown('leftPanel') or self.shown('checksPanel'), 'a page without panels shows none')
        self.assertFalse(self.shown('statusPanelLeft') or self.shown('statusPanelBottom'), 'nor their buttons')
        workspace = self.find(self.window, 'workspace')
        central = self.find(self.window, 'centralPanel')
        self.assertEqual(round(central.width()), round(workspace.width()), 'the page has the whole width')
        self.page('three')
        self.assertTrue(self.shown('leftPanel'))
        self.assertFalse(self.shown('checksPanel'))
        self.assertEqual(round(self.find(self.window, 'leftPanel').width()), 200, 'the declared width')
        left = self.find(self.window, 'leftPanel')
        self.assertEqual(round(left.y() + left.height()), round(workspace.height()), "bottom_span 'center' of the page")

    def test_a_page_declares_its_first_stack_and_the_share_of_its_left_side(self):
        spaces = {'one': {'panels': ['project', 'checks'], 'zones': {'checks': 'left'},
                          'stacks': {'left': ['project', 'checks']}, 'left_fraction': 0.25},
                  'two': {'panels': []}, 'three': {'panels': ['project']}}
        _ctl, window = self.open(spaces)
        workspace, left, checks = (self.find(window, name) for name in ('workspace', 'leftPanel', 'checksPanel'))
        self.assertTrue(self.shown('leftPanel') and self.shown('checksPanel'), 'both at once, not one behind a tab')
        self.assertAlmostEqual(left.width(), workspace.width() * 0.25, delta=1)
        self.assertEqual(round(checks.x()), round(left.x()))
        self.assertGreaterEqual(round(checks.y()), round(left.y() + left.height()), 'the second under the first')
        self.page('three')
        self.assertNotAlmostEqual(self.find(window, 'leftPanel').width(), workspace.width() * 0.25, delta=1)

    def test_closing_or_resizing_on_one_page_leaves_the_others(self):
        _ctl, window = self.open()
        workspace = self.find(window, 'workspace')
        self.find(window, 'leftPanel').setProperty('opened', False)
        workspace.setProperty('bottomExtent', 300)
        wait()
        self.assertFalse(self.shown('leftPanel'))
        self.page('three')
        self.assertTrue(self.shown('leftPanel'), 'closed on page one, open on page three')
        workspace.setProperty('leftExtent', 260)
        wait()
        self.page('one')
        self.assertFalse(self.shown('leftPanel'), 'page one remembers its panel closed')
        self.assertEqual(round(workspace.property('bottomExtent')), 300)
        self.page('three')
        self.assertTrue(self.shown('leftPanel'))
        self.assertEqual(round(self.find(window, 'leftPanel').width()), 260, 'page three remembers its width')

    def test_a_hidden_card_never_reflows_for_the_next_workspace(self):
        controller, window = self.open()
        checks = self.find(window, 'checksPanel')
        widths = []
        checks.widthChanged.connect(lambda: widths.append(checks.width()))
        controller.select_page('two')
        window.setWidth(window.width() - 150)
        controller.select_page('three')
        APP.processEvents()
        self.assertEqual(widths, [])
        controller.select_page('one')
        APP.processEvents()
        self.assertEqual(len(widths), 1)
        self.assertGreater(checks.width(), 0)

    def test_a_page_coming_is_laid_out_once_at_its_own_size(self):
        """Quotario 27/11/2026: the panels of the page coming moved the centre, then its workspace moved it again, and
        the page in view was laid out at each width; a page left lost its size. Now a page left keeps its size, the
        page coming takes the size of its own workspace at once, and no frame shows it at another size."""
        _ctl, window = self.open()
        for key in ('two', 'three', 'one'):
            self.page(key)                                    # every page made once
        central = self.find(window, 'centralPanel')
        loaders = {key: self.find(window, 'page_' + key) for key in ('one', 'two', 'three')}
        widths = {key: [] for key in loaders}
        for key, loader in loaders.items():
            loader.widthChanged.connect(lambda key=key, loader=loader: widths[key].append(round(loader.width())))
        frames = []
        current = ['one']

        def frame():
            loader = loaders[current[0]]
            frames.append((current[0], round(loader.width()), round(central.width() - 2 * loader.x())))
        window.frameSwapped.connect(frame)
        for key in ('two', 'three', 'one', 'three', 'two'):
            before = {other: round(loaders[other].width()) for other in loaders if other != key}
            for values in widths.values():
                values.clear()
            current[0] = key
            self.page(key)
            loader = loaders[key]
            self.assertEqual(round(loader.width()), round(central.width() - 2 * loader.x()), key)
            self.assertLessEqual(len(widths[key]), 1, f'{key} laid out at {widths[key]}')
            for other, width in before.items():
                self.assertEqual(widths[other], [], f'{other}, not in view, changed its size')
                self.assertEqual(round(loaders[other].width()), width)
        # the window changes size while a page is out of view: that page keeps its size until it comes back, and comes
        # back at the new size at once, in one layout and in every frame
        hidden = round(loaders['one'].width())
        for values in widths.values():
            values.clear()
        window.setWidth(window.width() - 240)
        wait()
        self.assertEqual((widths['one'], round(loaders['one'].width())), ([], hidden), 'one, not in view, followed')
        self.assertEqual(round(loaders['two'].width()), round(central.width() - 2 * loaders['two'].x()))
        for values in widths.values():
            values.clear()
        current[0] = 'one'
        self.page('one')
        self.assertEqual(round(loaders['one'].width()), round(central.width() - 2 * loaders['one'].x()))
        self.assertNotEqual(round(loaders['one'].width()), hidden, 'the narrower window gives the page another width')
        self.assertEqual(len(widths['one']), 1, f"one laid out at {widths['one']}")
        window.frameSwapped.disconnect(frame)
        self.assertEqual([f for f in frames if f[1] != f[2]], [], 'a frame showed a page at the size of another')

    def test_the_pages_workspaces_survive_the_saved_layout(self):
        ctl, window = self.open()
        self.find(window, 'leftPanel').setProperty('opened', False)
        wait()
        state = ctl.capture_layout()
        del state['geometry']
        self.page('three')
        self.page('one')
        self.find(window, 'leftPanel').setProperty('opened', True)
        wait()
        ctl.restore_layout(state)
        wait()
        self.assertFalse(self.shown('leftPanel'), 'page one as saved')
        self.page('three')
        self.assertTrue(self.shown('leftPanel'))

    def test_without_workspaces_the_window_has_one_as_meridiana(self):
        ctl, window = self.open(workspaces=None)
        self.assertEqual(ctl.scaffold.property('panelMemory'), 'window')
        self.find(window, 'leftPanel').setProperty('opened', False)
        wait()
        self.page('two')
        self.assertFalse(self.shown('leftPanel'), 'closed in one page, closed in all')
        self.assertTrue(self.shown('checksPanel'))


    def test_the_title_drags_to_each_edge_and_reopens(self):
        # Daniel 18/12/2026: the title's words carry the card, the rest of the head does not (test_head_grip.py)
        from .shell_fixtures.services import Memory

        ctl, window = self.open()
        card = self.find(window, 'leftPanel')
        area = self.find(window, 'workspace')
        title = self.find(window, 'projectTitleDrag')
        for side, x, y in (('right', 1, .5), ('left', 0, .5), ('bottom', .5, 1)):
            start = title.mapToScene(QPointF(4, title.height() / 2)).toPoint()
            end = area.mapToScene(QPointF(5 + x * (area.width() - 10), 5 + y * (area.height() - 10))).toPoint()
            pointer.press(window, start)
            try:
                for step in range(1, 9):
                    pointer.move(window, start + (end - start) * step / 8)
                wait(.6)
                self.assertEqual(area.property('draggedPanel'), 'project')
                self.assertTrue(self.shown('dropZone'))
            finally:
                pointer.release(window, end)
            wait(.5)
            self.assertEqual(card.property('zone'), side)
        saved = Memory()
        saved.data['layout'] = ctl.capture_layout()
        window.hide()
        self.open(memory=saved)
        self.assertEqual(self.find(self.window, 'leftPanel').property('zone'), 'bottom')

    def test_panel_drop_tabs_and_legacy_layout(self):
        from .shell_fixtures.services import Memory

        workspaces = {'one': {'panels': ['project', 'checks'], 'zones': {'checks': 'right'}}}
        ctl, window = self.open(workspaces)
        project, checks = [self.find(window, name) for name in ('leftPanel', 'checksPanel')]
        title = self.find(window, 'checksTitleDrag')
        start = title.mapToScene(title.boundingRect().center()).toPoint()
        target = project.mapToScene(project.boundingRect().center()).toPoint()

        def carry(where, *, tabs=False):
            height = project.height()
            pointer.press(window, start)
            try:
                for i in range(1, 9):
                    at = start + (where - start) * i / 8
                    pointer.move(window, at)
                if tabs:
                    with pointer.hold_alt(window):
                        pointer.move(window, where)
                        wait(0.35)
                        pointer.release(window, where)
                    return
                wait(0.5)
                drop = self.find(window, 'dropZone')
                self.assertTrue(drop.isVisible())
                self.assertLess(drop.height(), height)
                self.assertEqual(project.height(), height, 'keep the receiving card still until release')
            finally:
                # If an assertion or the input guard interrupts a drag, release on its own window.
                if self.find(window, 'workspace').property('draggedPanel') and not tabs:
                    pointer.release(window, where)
            wait(0.55)

        carry(target + QPoint(0, 20))
        self.assertEqual(checks.property('zone'), 'left')
        self.assertTrue(self.shown('leftPanel') and self.shown('checksPanel'))
        self.assertFalse(QRectF(project.x(), project.y(), project.width(), project.height())
                         .intersects(QRectF(checks.x(), checks.y(), checks.width(), checks.height())))
        self.assertTrue(self.shown('sliceHandle'))

        ctl.scaffold.trigger('default_layout')
        wait(0.5)
        carry(target, tabs=True)
        wait(0.55)
        self.assertEqual(checks.property('zone'), 'left')
        self.assertTrue(self.shown('checksGroupTabsGrip'))
        self.assertFalse(self.shown('leftPanel'))
        tabs = self.find(window, 'checksGroupTabs')
        for width in (window.width(), 900):
            window.setWidth(width)
            wait(0.2)
            # the tabs are the title bar's row, from its first to its last box (Daniel 18/12/2026, ControlMetrics.headInset)
            head = checks.property('headRow')
            self.assertEqual(tabs.mapToItem(head, 0, 0).x(), 0)
            self.assertAlmostEqual(tabs.width(), head.width(), delta=.5)
            buttons = [button for button in visible(tabs) if button.property('textCut') is not None]
            self.assertEqual(len(buttons), 2)
            for button in buttons:
                # one line, a control high: a word that does not fit is cut and whole in the tip
                label = button.property('contentItem')
                self.assertLessEqual(label.property('contentHeight'), label.height() + 1)
                self.assertEqual(button.property('textCut'), label.property('truncated'))
                self.assertEqual(button.property('tip'), label.property('text'))
            body = checks.property('contentItem')
            self.assertLessEqual(tabs.mapToItem(body, 0, tabs.height()).y(), 0)
        grip = self.find(window, 'checksGroupTabsGrip')
        pointer.click(window, grip.mapToScene(QPointF(15, grip.height() / 2)).toPoint())
        wait(0.3)
        self.assertTrue(self.shown('leftPanel'))
        self.assertFalse(self.shown('checksPanel'))

        state = ctl.capture_layout()
        state.pop('geometry')
        legacy = Memory()
        legacy.data['layout'] = dict(state, workbench=dict(state['workbench'], version=1))
        ctl.restore_layout(legacy.data['layout'])
        wait(0.4)
        self.assertEqual((project.property('zone'), checks.property('zone')), ('left', 'right'))

        # The same current arrangement survives a reopening and its tabs still choose a single card.
        saved = Memory()
        saved.data['layout'] = state
        window.hide()
        self.open(workspaces, memory=saved)
        self.assertTrue(self.shown('projectGroupTabsGrip'))
        self.assertFalse(self.shown('checksPanel'))

    def test_withdrawn_cards_leave_old_layouts_and_their_heir_takes_the_place(self):
        # Quotario 18/12/2026: four tabs of a group became one card of sections (M.AccordionPage). A layout saved with
        # the old cards stays valid: the old ones leave it, the new card takes the place of the one it names, and the
        # rest (a side's width, another card's place) is kept, never the default layout instead.
        from .shell_fixtures.services import Memory

        Page = self.module('pages').Page
        pages = [Page(key, key.title(), PAGE) for key in ('one', 'two', 'three')]
        old = [*PANELS, {'id': 'build', 'title': 'Synthetic build', 'zone': 'bottom', 'source': PANEL, 'newDock': True},
               {'id': 'uses', 'title': 'Synthetic uses', 'zone': 'bottom', 'source': PANEL, 'newDock': True}]
        spaces = {'one': {'panels': ['project', 'checks', 'build', 'uses'], 'zones': {'checks': 'right'}},
                  'two': {'panels': []}, 'three': {'panels': ['project']}}
        memory = Memory()
        ctl, window, _ = self.make(pages=pages, memory=memory,
                                   extra_services={'panels': old, 'workspaces': spaces, 'layout_pins': {'checks_open': True}},
                                   window_size=(1500, 860))
        wait()
        area = self.find(window, 'workspace')
        area.setProperty('leftExtent', 333)
        wait(.3)
        memory.data['layout'] = ctl.capture_layout()
        window.hide()
        new = [*PANELS, {'id': 'entry', 'title': 'Synthetic entry', 'zone': 'bottom', 'source': PANEL,
                         'newDock': True, 'groupWith': 'build'}]
        spaces['one']['panels'] = ['project', 'checks', 'entry']
        ctl, window, _ = self.make(pages=pages, memory=memory,
                                   extra_services={'panels': new, 'workspaces': spaces, 'layout_pins': {'checks_open': True}},
                                   window_size=(1500, 860))
        wait()
        area = self.find(window, 'workspace')
        self.assertAlmostEqual(area.property('leftExtent'), 333, delta=1, msg='the saved layout is kept')
        self.assertEqual(self.find(window, 'checksPanel').property('zone'), 'right')
        entry = self.find(window, 'panel_entry')
        self.assertEqual(entry.property('zone'), 'bottom')
        self.assertTrue(entry.isVisible() and entry.opacity() > .5)
        saved = ctl.capture_layout()['workbench']
        ids = {p['id'] for p in saved['layout']['panels']}
        self.assertIn('entry', ids)
        self.assertFalse({'build', 'uses'} & ids)

    def test_unknown_page_or_panel_is_an_error_at_start(self):
        shell, Page = self.module('shell'), self.module('pages').Page
        pages = [Page('one', 'One', PAGE)]
        for bad in ({'nowhere': {}}, {'one': {'panels': ['ghost']}}, {'one': {'zones': {'project': 'top'}}},
                    {'one': {'colour': 'red'}}, {'one': {'stacks': {'top': []}}},
                    {'one': {'stacks': {'left': ['ghost']}}}, {'one': {'stacks': {'left': ['project', 'project']}}},
                    {'one': {'left_fraction': 0.5}}):
            with self.assertRaises(ValueError):
                shell.ShellController(pages=pages, services={'panels': PANELS, 'workspaces': bad})


if __name__ == '__main__':
    unittest.main()
