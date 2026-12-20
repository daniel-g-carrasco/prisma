# SPDX-License-Identifier: GPL-3.0-or-later
"""Portable DataTable acceptance tests; real Quick scenes run offscreen."""
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import _setup
from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QFontMetricsF, QGuiApplication
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QSignalSpy, QTest

from ._surface_probe import capture, until
from .table_fixtures import KEYS, SyntheticModel, TableScene, columns
from .test_core import messages


class DataTableTests(unittest.TestCase):
    def test_a_source_move_keeps_projected_indices_and_selection_by_key(self):
        from PySide6.QtCore import QModelIndex, QPersistentModelIndex

        model = SyntheticModel()
        projection = self.kit().TableProjection()
        columns = self.controller()
        projection.columns = columns
        projection.setSourceModel(model)
        original = model.keys[1]
        persistent = QPersistentModelIndex(projection.index(1, 0))
        moved = QSignalSpy(projection.rowsMoved)
        self.assertTrue(model.beginMoveRows(QModelIndex(), 1, 1, QModelIndex(), 5))
        model.keys.insert(4, model.keys.pop(1))
        model.lookup = {key: i for i, key in enumerate(model.keys)}
        model.endMoveRows()
        self.assertEqual(moved.count(), 1)
        self.assertEqual((persistent.row(), model.rowKey(persistent.row())), (4, original))

    def test_long_branch_reuses_visible_positions_and_refreshes_both_roles(self):
        from PySide6.QtCore import QModelIndex

        model = SyntheticModel()
        projection = self.kit().TableProjection()
        columns = self.controller()
        projection.columns = columns
        projection.setSourceModel(model)
        projection.viewportUpdatesOnly = projection.keepVisibleSlots = True
        projection.firstVisibleRow, projection.lastVisibleRow = 0, 5
        initial = projection.rowCount()
        updated = QSignalSpy(projection.dataChanged)
        added = QSignalSpy(projection.rowsInserted)
        removed = QSignalSpy(projection.rowsRemoved)
        model.beginInsertRows(QModelIndex(), 2, 11)
        model.keys[2:2] = [f"child:{n}" for n in range(10)]
        model.endInsertRows()
        self.assertEqual(added.at(0)[1:], [initial, initial + 9])
        self.assertEqual(projection.rowCount(), initial + 10)
        model.beginRemoveRows(QModelIndex(), 2, 11)
        del model.keys[2:12]
        model.endRemoveRows()
        self.assertEqual(removed.at(0)[1:], [initial, initial + 9])
        self.assertEqual(projection.rowCount(), initial)
        self.assertEqual(updated.count(), 2)
        for i in range(2):
            start, end, roles = updated.at(i)
            self.assertEqual((start.row(), end.row(), roles), (2, 5, [0, 256]))

    def test_short_branch_keeps_cells_and_follows_selection_by_key(self):
        with self.scene() as s:
            s.root.setProperty('rowMotion', False)
            s.state.choose('e:4', 0)
            s.wait()
            first = s.cell(2, 0)
            created = s.root.property('createdDelegates')
            for opened in (True, False):
                s.model.toggle('e:1')
                s.wait()
                self.assertIs(s.cell(2, 0), first)
                self.assertEqual(s.root.property('createdDelegates'), created)
                self.assertEqual(s.model.rowKey(2), 'e:1/m:0' if opened else 'e:2')
                self.assertEqual(first.property('display'), 'T001' if opened else 'T002')
                self.assertEqual(first.property('depth'), int(opened))
                self.assertTrue(s.cell(s.model.rowForKey('e:4'), 0).property('selected'))
                self.assertFalse(s.cell(4 if opened else 6, 0).property('selected'))

    def test_fold_reads_remapped_cells_without_rebuilding_source_indices(self):
        class Direct(SyntheticModel):
            def cell_data(self, row, column, role):
                return super().data(super().index(row, column), role)

        model = Direct()
        projection = self.kit().TableProjection()
        columns = self.controller()
        projection.columns = columns
        projection.setSourceModel(model)
        columns.move('description', 'code')
        model.toggle('e:1')
        with patch.object(model, 'index', side_effect=AssertionError('second source index')):
            self.assertEqual(projection.index(2, 0).data(), model.text('e:1/m:0'))
            self.assertEqual(projection.index(2, 1).data(), 'T001')
            self.assertEqual(projection.index(2, 1).data(256), 3)
        ordinary = SyntheticModel()
        projection.setSourceModel(ordinary)
        self.assertEqual(projection.index(2, 1).data(), 'T002')

    def test_full_sort_remaps_persistent_projected_indices(self):
        from PySide6.QtCore import QPersistentModelIndex

        model = SyntheticModel()
        projection = self.kit().TableProjection()
        columns = self.controller()
        projection.columns = columns
        projection.setSourceModel(model)
        key = model.keys[1]
        persistent = QPersistentModelIndex(projection.index(1, 0))
        changed = QSignalSpy(projection.layoutChanged)
        model.layoutAboutToBeChanged.emit()
        old = model.persistentIndexList()
        model.keys.reverse()
        model.lookup = {key: row for row, key in enumerate(model.keys)}
        model.changePersistentIndexList(old, [model.index(len(model.keys)-1-i.row(), i.column()) for i in old])
        model.layoutChanged.emit()
        self.assertEqual(changed.count(), 1)
        self.assertEqual(model.rowKey(persistent.row()), key)
        # The view has not followed its anchor yet. Its remapped cell is
        # still alive and must receive the new band at its destination.
        projection.viewportUpdatesOnly = True
        projection.firstVisibleRow, projection.lastVisibleRow = 0, 5
        visible = QSignalSpy(projection.dataChanged)
        model.dataChanged.emit(model.index(0, 0), model.index(len(model.keys)-1, 0), [256])
        spans = [(top.row(), bottom.row(), roles) for top, bottom, roles in
                 (visible.at(i) for i in range(visible.count()))]
        self.assertEqual(spans, [(0, 5, [256]), (persistent.row(), persistent.row(), [256])])

    def test_inserting_rows_above_the_viewport_preserves_the_top_key_and_pixel_offset(self):
        with self.scene() as s:
            viewport = s.root.findChild(QObject, 'dataViewport')
            viewport.setProperty('contentY', 1503)
            s.wait()
            s.root.captureAnchor()
            before = s.state.capture_view()
            s.model.toggle('e:1')
            s.wait()
            s.root.captureAnchor()
            after = s.state.capture_view()
            self.assertEqual((after['anchor'], after['offset']), (before['anchor'], before['offset']))

    def test_bulk_changes_update_loaded_rows_and_scrolled_cells_read_the_current_text(self):
        with self.scene(True) as s:
            view = s.root.property('view')
            projection = view.property('model')
            independent = self.kit().TableProjection()
            independent.columns = s.columns
            independent.setSourceModel(s.model)
            independent.firstVisibleRow, independent.lastVisibleRow = 0, 5
            visible = QSignalSpy(projection.dataChanged)
            all_rows = QSignalSpy(independent.dataChanged)
            s.model.text = lambda key: 'Updated ' + key
            last = 5999
            s.model.dataChanged.emit(s.model.index(0, 1), s.model.index(last, 1), [0])
            self.assertEqual(all_rows.at(0)[1].row(), last)
            self.assertEqual(visible.count(), 1)
            first, final, roles = visible.at(0)
            self.assertEqual((first.column(), final.column(), roles), (1, 1, [0]))
            self.assertEqual((first.row(), final.row()), (0, projection.lastVisibleRow))
            s.wait()
            self.assertEqual(s.cell(0, 1).property('display'), 'Updated ' + s.model.rowKey(0))
            before = visible.count()
            distant = s.model.index(last, 1)
            s.model.dataChanged.emit(distant, distant, [0])
            self.assertEqual(visible.count(), before)
            s.call('jump', last)
            s.wait()
            distant_key = s.model.rowKey(last)
            self.assertEqual(s.cell(last, 1).property('display'), 'Updated ' + distant_key)
            s.call('jump', 0)
            s.wait()
            s.model.text = lambda key: 'Revised ' + key
            s.model.dataChanged.emit(distant, distant, [0])
            s.call('jump', last)
            s.wait()
            self.assertEqual(s.cell(last, 1).property('display'), 'Revised ' + distant_key)
            s.model.reset_rows(query=distant_key)
            s.model.sortRows('number0', 'descending')
            s.wait()
            selected = s.model.rowForKey(distant_key)
            self.assertGreaterEqual(selected, 0)
            self.assertEqual(s.cell(selected, 1).property('display'), 'Revised ' + distant_key)

    def test_renumbering_a_bill_does_not_visit_every_row_to_drop_two_heights(self):
        with self.scene(large=True) as s:
            expression = QQmlExpression(QQmlEngine.contextForObject(s.root), s.root,
                                        "naturalHeights = ({'e:2':120, 'e:200':200, 'e:3000':180})")
            expression.evaluate()
            self.assertFalse(expression.hasError())
            with patch.object(s.model, 'rowKey', wraps=s.model.rowKey) as lookup:
                s.model.dataChanged.emit(s.model.index(10, 0), s.model.index(2999, 0), [0])
                self.assertLess(lookup.call_count, 100)
            heights = s.root.property('naturalHeights').toVariant()
            self.assertNotIn('e:200', heights)
            self.assertEqual((heights.get('e:2'), heights.get('e:3000')), (120, 180))

    def test_one_changed_row_preserves_other_cached_heights(self):
        with self.scene() as s:
            # Offscreen rows with measured heights must survive an unrelated visible edit.
            untouched = s.model.rowKey(200)
            expression = QQmlExpression(QQmlEngine.contextForObject(s.root), s.root,
                                        "naturalHeights = ({'e:200':200, 'e:2':120})")
            expression.evaluate()
            self.assertFalse(expression.hasError())
            cell = s.model.index(2, 1)
            s.model.dataChanged.emit(cell, cell, [0])
            heights = s.root.property('naturalHeights').toVariant()
            self.assertEqual(heights.get(untouched), 200)
            self.assertNotIn(s.model.rowKey(2), heights)

    def test_edge_shadow_tracks_overflow_and_respects_the_bar_lane(self):
        with self.scene() as s:
            fade = s.root.findChild(QObject, 'edgeFades')
            viewport = s.root.findChild(QObject, 'dataViewport')
            # The GNOME shadow is the kit's choice (Daniel, 18/11/2026).
            # Meridiana's dissolve stays one option away.
            self.assertEqual(s.tokens.options['edgeFades'], 'shadow')
            s.tokens.configure({'edgeFades': 'dissolve'})
            s.wait()
            self.assertFalse(fade.property('undershoot'))
            self.assertEqual(fade.findChild(QObject, 'bottomUndershoot').opacity(), 0)
            s.tokens.configure({'edgeFades': 'shadow'})
            s.wait()
            until(lambda: fade.findChild(QObject, 'bottomUndershoot').opacity() == 1)
            self.assertTrue(fade.property('undershoot'))
            top = fade.findChild(QObject, 'topUndershoot')
            bottom = fade.findChild(QObject, 'bottomUndershoot')
            self.assertEqual((top.opacity(), bottom.opacity()), (0, 1))
            self.assertEqual(bottom.width(), min(viewport.width(), s.root.property('rowsEnd')))
            self.assertEqual(bottom.height(), 6)       # level 1 (ControlMetrics.shadeDepth, Daniel 21/11/2026)
            self.assertEqual(bottom.y(), viewport.height() - 6)
            origin = viewport.property('originY')
            viewport.setProperty('contentY', origin + 0.5)
            self.assertGreater(top.opacity(), 0)
            self.assertLess(top.opacity(), 1)
            first = top.opacity()
            viewport.setProperty('contentY', origin + 2)
            self.assertGreater(top.opacity(), first)
            self.assertEqual(top.height(), 6)
            s.call('jump', 200)
            s.wait()
            self.assertEqual((top.opacity(), bottom.opacity()), (1, 1))
            s.call('jump', s.model.rowCount() - 1)
            s.wait()
            self.assertEqual((top.opacity(), bottom.opacity()), (1, 0))
            end = viewport.property('contentY')
            viewport.setProperty('contentY', end - 0.5)
            self.assertGreater(bottom.opacity(), 0)
            self.assertLess(bottom.opacity(), 1)
            last = bottom.opacity()
            viewport.setProperty('contentY', end - 2)
            self.assertGreater(bottom.opacity(), last)
            s.model.reset_rows(query='Entry e:1:')
            s.wait()
            self.assertEqual((top.opacity(), bottom.opacity()), (0, 0))
            with self.assertRaises(ValueError):
                s.tokens.configure({'edgeFades': 'invalid'})

    def test_edge_shadow_ends_with_the_rows(self):
        # P1b3: the shadow stopped 2 px before the end of the rows, on the
        # bar's side. Measured on the items and on the drawn pixels.
        with self.scene() as s:
            fade = s.root.findChild(QObject, 'edgeFades')
            viewport = s.root.findChild(QObject, 'dataViewport')
            s.call('jump', 200)
            s.wait()
            top = fade.findChild(QObject, 'topUndershoot')
            bottom = fade.findChild(QObject, 'bottomUndershoot')

            def row_end():
                cell = s.cell(viewport.property('topRow') + 1, viewport.property('rightColumn'))
                return cell.x() + cell.width() - viewport.property('contentX')

            end = row_end()
            self.assertEqual(viewport.width() - end, s.root.property('scrollbarWidth'))
            # The shadow follows the contents; the frame and the bar lane keep their own ground.
            for shadow in (top, bottom):
                self.assertEqual(shadow.opacity(), 1)
                self.assertAlmostEqual(shadow.x() + shadow.width(), end, delta=0.01)
            image = capture(s.root)
            head = round(s.root.property('headerHeight'))
            last, lane = round(end) - 1, round(end) + 2
            # The frame of the surface covers the last line of the viewport.
            foot = head + round(viewport.height()) - 2
            for line, clear in ((head, head + 6), (foot, foot - 6)):
                self.assertNotEqual(image.pixelColor(last, line), image.pixelColor(last, clear),
                                    'The last pixel of the row is under the shadow')
                self.assertEqual(image.pixelColor(lane, line), image.pixelColor(lane, clear),
                                 'the bar lane is outside the row shadow')
            s.tokens.configure({'edgeFades': 'dissolve'})
            s.wait()
            self.assertEqual(fade.property('barRoom'), 0)
            s.tokens.configure({'edgeFades': 'shadow'})
            # Rows wider than the view run under the bar: so does the shadow.
            metadata = columns()
            for column in metadata:
                column.visible = True
            s.columns.configure(metadata)
            s.wait()
            self.assertGreater(s.root.property('rowsEnd'), viewport.width())
            self.assertEqual((top.width(), bottom.width()), (viewport.width(), viewport.width()))

    def test_list_edge_shadow_spans_the_rows(self):
        from ._surface_probe import scene
        view, root, _engine, _component = scene("""import QtQuick
import Casa.Controls as C
C.List { width: 240; height: 120; model: Array.from({length: 40}, (_, i) => "Row " + i)
    function prepare() { view.contentY = 60 }
}""", {'theme': 'light', 'reducedMotion': True})
        try:
            fade = root.findChild(QObject, 'edgeFades')
            rows = root.findChild(QObject, 'surfaceScroll')
            until(lambda: fade.findChild(QObject, 'topUndershoot').opacity() == 1)
            row = next(item for item in rows.property('contentItem').childItems() if item.property('index') is not None)
            for name in ('topUndershoot', 'bottomUndershoot'):
                shadow = fade.findChild(QObject, name)
                self.assertEqual(shadow.opacity(), 1)
                self.assertEqual((shadow.x(), shadow.width()), (row.x(), row.width()))
        finally:
            view.close()

    def test_benchmark_protocol(self):
        import runpy
        benchmark = runpy.run_path(str(_setup.ROOT / 'tools/bench_table.py'))
        self.assertEqual([benchmark['sort_order'](i) for i in range(1,7)],
                         ['ascending','descending','none','ascending','descending','none'])
        self.assertEqual(benchmark['scroll_order'](0), ['scroll','page'])
        self.assertEqual(benchmark['scroll_order'](1), ['page','scroll'])
        stats = benchmark['summarize'](list(range(1,121)))
        self.assertEqual((stats['samples'],stats['median'],stats['p95'],stats['max']), (120,60.5,114,120))
        budget = benchmark['frame_budget']([10, 20, 40])
        self.assertEqual(budget['60']['over_one_period'], 2)
        self.assertEqual(budget['60']['over_two_periods'], 1)
        self.assertEqual(budget['120']['over_one_period'], 3)
        self.assertEqual(budget['120']['over_two_periods'], 2)

    def test_gpu_gate_uses_maximum_private_bytes(self):
        import runpy

        benchmark = runpy.run_path(str(_setup.ROOT / 'tools/bench_table.py'))
        samples = [{'operation': operation, 'warmup': False, 'elapsed_ms': limit}
                   for operation, limit in benchmark['LIMITS'].items()]
        steady = {'p95': 33, 'max': 50, 'flashes': 0, 'redraws': 0, 'leaves': 10, 'pixels': 28}
        rows = [{'samples': samples, 'memory': {'all': private}, 'pid': pid, 'evidence': str(pid),
                 'scroll_frames': {'wheel': steady, 'touchpad': steady}}
                for pid, private in enumerate((448_000_000, 449_000_000, 450_000_001))]
        report = benchmark['assess_gate'](rows)
        # Daniel, 18/11/2026: 450 MB for the whole process.
        self.assertEqual(report['failures'], ['private bytes 450000001 > 450000000'])
        rows[-1]['memory']['all'] = 450_000_000
        self.assertEqual(benchmark['assess_gate'](rows)['failures'], [])
        for direction in ('left', 'right'):
            for jumps, arrows in ((1, 25), (0, 0), (0, 25)):
                sample = dict(steady, jumps=jumps, arrows=arrows)
                rows[0]['scroll_frames'][direction] = sample
                self.assertEqual(len(benchmark['assess_gate'](rows)['failures']), int(jumps or not arrows))
        for field, value in (('p95', 34), ('max', 51), ('flashes', 1), ('redraws', 1), ('leaves', 0), ('pixels', 0)):
            with self.subTest(field=field):
                rows[0]['scroll_frames']['touchpad'] = dict(steady, **{field: value})
                failures = benchmark['assess_gate'](rows)['failures']
                self.assertEqual(len(failures), 1)
                self.assertTrue(failures[0].startswith('touchpad:'))

    @contextmanager
    def scene(self, large=False, source=None):
        with messages() as warnings:
            scene = TableScene(large, source)
            try:
                yield scene
            finally:
                scene.close()
        self.assertEqual(warnings, [])

    def kit(self):
        return _setup.shared('gui.casa.columns')

    def controller(self):
        c = self.kit().ColumnsController()
        c.configure(columns())
        return c

    def test_columns_empty_single_full(self):
        module = self.kit()
        c = module.ColumnsController()
        for count in (0, 1, 21):
            c.configure(columns()[:count])
            self.assertEqual(len(c.layout(1000, 16)), min(count, 9))

    def test_columns_identity_resize_reorder(self):
        c = self.controller()
        with self.assertRaises(ValueError):
            c.configure(columns() + columns()[:1])
        c.move('description', 'code')
        c.layout(1280, 16)
        changed = QSignalSpy(c.changed)
        c.resize('description', 391)
        self.assertEqual(changed.count(), 1)
        self.assertEqual(c.capture()['columns'][0]['key'], 'description')
        self.assertEqual(c.capture()['columns'][0]['preferred'], 391)
        self.assertEqual(c.items[0]['width'], 391)
        with self.scene() as s:
            s.columns.move('description', 'code')
            s.columns.resize('description', 400)
            s.wait()
            QTest.mousePress(s.window, Qt.MouseButton.LeftButton, pos=QPoint(399,16))
            QTest.mouseMove(s.window, QPoint(419,16), delay=20)
            QTest.mouseMove(s.window, QPoint(439,16), delay=20)
            QTest.mouseRelease(s.window, Qt.MouseButton.LeftButton, pos=QPoint(439,16))
            preferences = {row['key']: row['preferred'] for row in s.columns.capture()['columns']}
            self.assertGreaterEqual(preferences['description'], 435)
            self.assertEqual(preferences['code'], 90)

    def test_column_preferences_roundtrip(self):
        c = self.controller()
        self.assertEqual(c.capture()['columns'][1]['preferred'], 260)
        wide = c.layout(3000, 16)
        self.assertEqual(wide[1]['width'], 2984 - 8 * 90)
        other_flex = self.kit().ColumnsController()
        other_flex.configure([self.kit().Column('other', 'Other', preferred=900, flexible=True)])
        self.assertEqual(other_flex.layout(1000, 0)[0]['width'], 1000)
        c.resize('description', 700)
        c.layout(300, 16)
        saved = c.capture()
        other = self.controller()
        other.restore(saved)
        self.assertEqual(other.capture(), saved)
        self.assertEqual(saved['columns'][1]['preferred'], 700)
        self.assertGreaterEqual(c.layout(300, 16)[1]['width'], 200)

    def test_numeric_cells_fit_after_a_change(self):
        with self.scene() as s:
            value = '-1.234.567.890,12'
            original = s.model.data
            index = s.model.index(0, 2)
            with patch.object(s.model, 'data', side_effect=lambda i, role=0:
                              value if i == index and role == 0 else original(i, role)):
                s.model.dataChanged.emit(index, index, [0])
                s.wait()
                label = s.cell(0, 2).property('textItem')
                self.assertEqual(label.property('text'), value)
                self.assertFalse(label.property('truncated'))
                s.columns.resize('number0', 72)
                s.wait()
                self.assertFalse(label.property('truncated'))

    def test_width_updates_keep_the_total_delegates(self):
        with self.scene() as s:
            s.root.setProperty('totals', {'number0': '123.45'})
            s.wait()

            def total():
                pending = [s.root]
                while pending:
                    obj = pending.pop()
                    if obj.property('text') == '123.45':
                        return obj
                    pending.extend(obj.childItems())
                self.fail('Missing total')

            label = total()
            s.columns.set_natural_widths({'number0': 150})
            s.wait()
            self.assertIs(total(), label)
            self.assertGreater(label.width(), 100)
            s.root.setProperty('totals', {'number0': '-123.456.789.012.345.678,90'})
            s.wait()
            self.assertGreaterEqual(label.width(), label.implicitWidth())

    def test_only_flexible_text_columns_fill_spare_width(self):
        # Daniel 21/11/2026: in Quotario's price list the columns ended halfway, half the table empty on the right
        kit = self.kit()
        def total(rows):
            return round(sum(r['width'] for r in rows), 2)
        few = kit.ColumnsController()
        few.configure(columns()[:3])
        for width in (900, 1600, 3000, 5000):
            rows = few.layout(width, 16)
            self.assertEqual(total(rows), width - 16)
            self.assertEqual([r['width'] for r in rows][::2], [90, 90])
        # A capped description leaves the spare room beyond the last column.
        capped = kit.ColumnsController()
        capped.configure([kit.Column('code', 'Code'), kit.Column('description', 'Description', max_width=500),
                          kit.Column('total', 'Total', numeric=True, flexible=True)])
        rows = capped.layout(2000, 16)
        widths = {r['key']: r['width'] for r in rows}
        self.assertEqual(widths, {'code': 90, 'description': 500, 'total': 90})
        capped.move('total', 'code')
        self.assertEqual([r['key'] for r in capped.items], ['total', 'code', 'description'])
        self.assertEqual({r['key']: r['width'] for r in capped.items}, widths)
        capped.set_natural_widths({'total': 104})
        self.assertEqual(capped.items[0]['width'], 104)
        capped.resize('total', 132)
        self.assertEqual(capped.items[0]['width'], 132)
        with self.assertRaises(ValueError):
            capped.configure([kit.Column('code', 'Code', minimum=80, max_width=60)])
        # No flexible column: every column keeps its width.
        fixed = kit.ColumnsController()
        fixed.configure([kit.Column('a', 'A'), kit.Column('b', 'B')])
        self.assertEqual([r['width'] for r in fixed.layout(1000, 0)], [90, 90])
        # narrow: the flexible column at its minimum, the rest scrolls sideways
        rows = few.layout(300, 16)
        self.assertEqual([r['width'] for r in rows], [90, 200, 90])
        # Widths dragged by hand stay as given.
        few.layout(1600, 16)
        few.resize('description', 391)
        rows = few.items
        self.assertEqual(rows[1]['width'], 391)
        self.assertEqual(total(rows), 571)
        few.resize('code', 140)
        self.assertEqual([r['width'] for r in few.items][:2], [140, 391])
        self.assertEqual(total(few.items), 621)
        # in the real view: no empty strip on the right, a scroll when it does not fit
        with self.scene() as s:
            s.columns.configure(columns()[:3])
            s.wait()
            available = s.root.width() - s.root.property('scrollbarWidth')
            self.assertAlmostEqual(sum(s.root.property('columnWidths').toVariant()), available, places=1)
            s.root.setWidth(300)
            s.wait()
            available = s.root.width() - s.root.property('scrollbarWidth')
            self.assertGreater(sum(s.root.property('columnWidths').toVariant()), available)

    def test_header_and_scrollbar_geometry(self):
        c = self.controller()
        rows = c.layout(1300, 16)
        self.assertLessEqual(sum(r['width'] for r in rows), 1284)
        self.assertEqual(rows[-1]['key'], KEYS[8])
        with self.scene() as s:
            viewport = s.root.findChild(QObject, 'dataViewport')
            header = s.root.findChild(QObject, 'dataHeader')
            self.assertEqual(header.width(), s.root.width())
            self.assertEqual(viewport.width(), s.root.width())
            # the bar's lane and the air before it (ControlMetrics: scrollLane + scrollBreath)
            self.assertEqual(s.root.property('scrollbarWidth'), 16)
            s.columns.move('description', 'code')
            s.wait()
            cell = s.cell(0, 0)
            self.assertIn('Entry e:0', str(cell.property('display')))
            for count in (0, 1, 21):
                s.columns.configure(columns()[:count])
                s.wait()

    def test_bands_and_selection_pixels(self):
        self.kit()
        m = SyntheticModel()
        m.toggle('e:1')
        parent = m.data(m.index(1, 0), 256) & 1
        self.assertEqual(parent, m.data(m.index(2, 0), 256) & 1)
        with self.scene() as s:
            s.state.choose('e:1', 0)
            s.root.setProperty('selectionActive', True)
            s.wait()
            image = capture(s.root)
            expected = s.root.property('selectionColor')
            self.assertEqual(image.pixelColor(30, 32+28+24).rgba(), expected.rgba())
            cell = s.cell(1, 0)
            self.assertEqual(cell.property('lead'), 9)
            self.assertEqual(cell.property('textItem').x(), 9)
            for x in range(1,4):
                self.assertEqual(image.pixelColor(x, 32+28+24).name(), s.root.property('accent').name())
            self.assertEqual(image.pixelColor(4, 32+28+24).rgba(), expected.rgba())
            s.root.setProperty('selectionActive', False)
            s.wait()
            self.assertEqual(capture(s.root).pixelColor(30, 32+28+24).rgba(), s.root.property('inactiveSelectionColor').rgba())

    def test_stable_identity_and_groups(self):
        self.kit()
        a, b = SyntheticModel(), SyntheticModel()
        self.assertEqual(a.keys, b.keys)
        self.assertNotEqual(a.rowKey(0), a.rowKey(17))
        self.assertEqual(a.data(a.index(0, 0)), a.data(a.index(17, 0)))
        self.assertEqual(a.group_key(['a', 'b']), b.group_key(['a', 'b']))
        b.sortRows('code', 'ascending')
        self.assertEqual(b.keys[:2], ['e:0', 'e:17'])
        b.sortRows('number0', 'descending')
        self.assertEqual(b.keys[0], 'e:599')
        state = _setup.shared('gui.casa.table_state').TableState()
        state.bind_model(a)
        a.regroup()
        group = a.group_key(['tariff', 'T000'])
        a.toggle(group)
        state.choose('e:17', 0)
        state.set_anchor(group, 0)
        a.regroup()
        self.assertEqual(state.currentKey, 'e:17')
        self.assertIn(group, a.expanded)
        self.assertEqual(a.rowForKey(group), 0)

    def test_reset_from_bottom_and_filter_return(self):
        state = _setup.shared('gui.casa.table_state').TableState()
        m = SyntheticModel()
        state.bind_model(m)
        state.choose('e:599', 0)
        state.set_anchor('e:599', 7)
        state.capture_view()
        state.set_filter_active(True)
        m.reset_rows(query='Entry e:1:')
        self.assertEqual(state.anchorKey, 'e:599')
        state.set_filter_active(False)
        m.reset_rows(query='')
        self.assertEqual(state.currentKey, 'e:599')
        with self.scene() as s:
            s.call('jump', 570)
            s.call('scrollBy', 7)
            s.state.choose('e:575', 0)
            s.wait()
            s.call('captureAnchor')
            anchor = s.state.capture_view()
            s.model.reset_rows(query='Entry e:1:')
            s.wait()
            self.assertEqual(s.state.currentKey, 'e:1')
            s.model.reset_rows(query='')
            s.wait()
            self.assertEqual(s.state.currentKey, 'e:575')
            self.assertEqual(s.state.anchorKey, anchor['anchor'])
            s.call('captureAnchor')
            self.assertAlmostEqual(s.state.capture_view()['offset'], anchor['offset'], delta=1)
            s.model.removed.add(anchor['anchor'])
            s.model.reset_rows()
            s.wait()
            self.assertNotEqual(s.state.anchorKey, anchor['anchor'])
            s.call('captureAnchor')
            filtered_anchor = s.state.anchorKey
            previous = s.model.rowKey(s.model.rowForKey(filtered_anchor)-1)
            s.model.reset_rows(query='Entry e:1:')
            s.wait()
            s.model.removed.add(filtered_anchor)
            s.model.reset_rows(query='')
            s.wait()
            self.assertEqual(s.state.anchorKey, previous)
            s.state.bind_model(SyntheticModel())
            self.assertEqual(s.state.selectedKeys, [])

    def test_reset_releases_transient_view_state(self):
        from unittest.mock import patch

        state = _setup.shared('gui.casa.table_state').TableState()
        model = SyntheticModel()
        model.reset_rows(expanded=True)
        state.bind_model(model)
        state.set_anchor(model.rowKey(model.rowCount() - 1), 7)
        with patch.object(model, 'capture_expansions', wraps=model.capture_expansions) as capture:
            model.reset_rows(expanded=False)
            capture.assert_not_called()
            self.assertIsNone(state._saved)
            self.assertEqual(state._order, [])
            self.assertEqual(state.anchorKey, 'e:599')
            self.assertEqual(state.capture_view()['expansions'], [])
            capture.assert_called_once()

    def test_removal_only_reads_the_replacement_and_held_keys(self):
        state = _setup.shared('gui.casa.table_state').TableState()
        model = SyntheticModel()
        state.bind_model(model)
        model.toggle('e:0')
        state.choose('e:0/m:299', 0)
        state.set_anchor('e:0/m:150', 7)
        with patch.object(model, 'rowKey', wraps=model.rowKey) as key:
            model.toggle('e:0')
            self.assertLessEqual(key.call_count, 2)
        self.assertEqual((state.currentKey, state.anchorKey, state.selectedKeys), ('e:0', 'e:0', ['e:0']))

    def test_expand_300_and_reopen(self):
        self.kit()
        m = SyntheticModel()
        for _ in range(2):
            m.toggle('e:0')
            self.assertEqual(m.rowForKey('e:0/m:299'), 300)
            m.toggle('e:0')
            self.assertEqual(m.rowForKey('e:0/m:299'), -1)
        with self.scene() as s:
            s.model.toggle('e:0')
            s.state.choose('e:0/m:299', 0)
            s.model.toggle('e:0')
            self.assertEqual(s.state.currentKey, 'e:0')
            self.assertEqual(s.state.selectedKeys, ['e:0'])
            s.model.toggle('e:0')
            s.wait()
            self.assertEqual(s.model.rowCount(), 900)

    def test_keyboard_and_multiselection(self):
        state = _setup.shared('gui.casa.table_state').TableState()
        m = SyntheticModel()
        state.bind_model(m)
        state.choose('e:1', 0)
        state.choose('e:4', 0x02000000)
        self.assertEqual(len(state.selectedKeys), 4)
        state.choose('e:8', 0x04000000)
        self.assertIn('e:8', state.selectedKeys)
        state.choose('e:10', 0x06000000)
        self.assertEqual(len(state.selectedKeys), 7)
        with self.scene() as s:
            s.root.forceActiveFocus()
            QTest.keyClick(s.window, Qt.Key.Key_Down)
            self.assertEqual(s.state.currentKey, 'e:0')
            self.assertTrue(s.root.property('selectionActive'))
            QTest.keyClick(s.window, Qt.Key.Key_Down, Qt.KeyboardModifier.ShiftModifier)
            self.assertEqual(s.state.selectedKeys, ['e:0', 'e:1'])
            QTest.keyClick(s.window, Qt.Key.Key_End)
            self.assertEqual(s.state.currentKey, 'e:599')
            QTest.keyClick(s.window, Qt.Key.Key_Home)
            QTest.keyClick(s.window, Qt.Key.Key_Right)
            self.assertEqual(s.model.rowCount(), 900)
            QTest.keyClick(s.window, Qt.Key.Key_Down)
            self.assertEqual(s.state.currentKey, 'e:0/m:0')
            QTest.keyClick(s.window, Qt.Key.Key_Left)
            self.assertEqual(s.state.currentKey, 'e:0')
            QTest.keyClick(s.window, Qt.Key.Key_Left)
            self.assertEqual(s.model.rowCount(), 600)
            QTest.keyClick(s.window, Qt.Key.Key_PageDown)
            self.assertGreater(s.model.rowForKey(s.state.currentKey), 0)
            QTest.keyClick(s.window, Qt.Key.Key_PageUp)
            self.assertEqual(s.state.currentKey, 'e:0')
            spy = QSignalSpy(s.root.activateRequested)
            QTest.keyClick(s.window, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
            self.assertEqual(spy.count(), 1)
            QTest.keyClick(s.window, Qt.Key.Key_Tab)
            self.assertEqual(s.state.currentColumn, 'description')
            QTest.keyClick(s.window, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
            self.assertTrue(s.root.property('copied').startswith('Code\tDescription'))

    def test_tab_leaves_for_the_next_control_and_shift_tab_for_the_previous(self):
        # Tab past the last column reaches the control after the table, Shift+Tab before the first
        # column the one before it; Tab from before and Shift+Tab from after come back in.
        around = '''import QtQuick
import Casa.Controls as C
Item { width:1280; height:800
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    property bool rasterReady: table.rasterReady
    function focusTable() { table.forceActiveFocus() }
    Column { anchors.fill: parent
        Rectangle { objectName: "before"; width: 200; height: 30; activeFocusOnTab: true }
        C.DataTable { id:table; objectName: "table"; width:1000; height:600
            model:fixtureModel; columns:fixtureColumns; state:fixtureState }
        Rectangle { objectName: "after"; width: 200; height: 30; activeFocusOnTab: true }
    }
}'''
        with self.scene(source=around) as s:
            focused = lambda: s.window.activeFocusItem().objectName() if s.window.activeFocusItem() else ''
            table = s.root.findChild(QObject, 'table')

            def inside():
                item = s.window.activeFocusItem()
                while item is not None and item != table:
                    item = item.parentItem()
                return item is not None

            s.window.requestActivate()
            self.assertTrue(QTest.qWaitForWindowActive(s.window))
            s.state.choose('e:0', 0)
            s.call('focusTable')
            self.assertTrue(inside())
            for _ in range(20):
                QTest.keyClick(s.window, Qt.Key.Key_Tab)
                if not inside():
                    break
            self.assertEqual(focused(), 'after')
            QTest.keyClick(s.window, Qt.Key.Key_Backtab, Qt.KeyboardModifier.ShiftModifier)
            self.assertTrue(inside())
            for _ in range(20):
                QTest.keyClick(s.window, Qt.Key.Key_Backtab, Qt.KeyboardModifier.ShiftModifier)
                if not inside():
                    break
            self.assertEqual(focused(), 'before')
            QTest.keyClick(s.window, Qt.Key.Key_Tab)
            self.assertTrue(inside())

    def test_inline_word_selection(self):
        module = _setup.shared('gui.casa.table_text')
        full = 'alpha ' + 'middle ' * 30 + 'tailword'
        rendered = 'alpha …tailword'
        position = module.full_position(full, rendered, rendered.index('tailword')+2)
        self.assertEqual(position, full.index('tailword')+2)
        with self.scene() as s:
            s.state.choose('e:0', 0)
            s.state.set_column('description')
            before = len(QGuiApplication.allWindows())
            s.root.findChild(QObject, 'dataViewport').forceActiveFocus()
            QTest.keyClick(s.window, Qt.Key.Key_F2)
            self.assertTrue(s.root.property('editing'))
            field = s.root.findChild(QObject, 'cellTextField')
            self.assertEqual(field.property('text'), s.model.fullText('e:0', 'description'))
            self.assertEqual(len(QGuiApplication.allWindows()), before)
            QTest.keyClick(s.window, Qt.Key.Key_Escape)
            s.wait()
            cell = s.cell(0, 1)
            label = cell.property('textItem')
            from PySide6.QtCore import Q_RETURN_ARG, QMetaObject
            rendered = QMetaObject.invokeMethod(cell, 'renderedText', Q_RETURN_ARG('QVariant'))
            self.assertIn('tailword', rendered)
            from PySide6.QtGui import QFontMetricsF
            x = QFontMetricsF(s.root.property('font')).horizontalAdvance(rendered[:rendered.index('tailword')+3])
            point = label.mapToScene(QPoint(round(x), round(label.height()/2))).toPoint()
            QTest.mouseClick(s.window, Qt.MouseButton.LeftButton, pos=point)
            QTest.mouseDClick(s.window, Qt.MouseButton.LeftButton, pos=point)
            self.assertTrue(s.root.property('editing'))
            self.assertEqual(s.root.findChild(QObject, 'cellTextField').property('selectedText'), 'tailword')
            s.call('closeText')
            s.state.choose('e:599', 0)
            s.call('inlineCurrent')
            s.wait()
            self.assertTrue(s.root.property('editing'))

    def test_inline_close_and_copy(self):
        with self.scene() as s:
            s.state.choose('e:0', 0)
            s.state.set_column('description')
            original = s.model.fullText('e:0', 'description')
            for key in (Qt.Key.Key_Escape, Qt.Key.Key_Return):
                s.call('inlineCurrent')
                QTest.keyClick(s.window, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
                QTest.keyClick(s.window, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
                self.assertEqual(QGuiApplication.clipboard().text(), original)
                QTest.keyClick(s.window, key)
                self.assertFalse(s.root.property('editing'))
            s.call('inlineCurrent')
            s.call('scrollBy', 20)
            self.assertFalse(s.root.property('editing'))
            s.call('inlineCurrent')
            QTest.mouseClick(s.window, Qt.MouseButton.LeftButton, pos=QPoint(30, 140))
            self.assertFalse(s.root.property('editing'))
            self.assertEqual(s.model.fullText('e:0', 'description'), original)
        outside = '''import QtQuick
import Casa.Controls as C
Item { width:1280; height:800
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    property bool rasterReady: table.rasterReady
    property bool editing: table.editing
    function inlineCurrent() { table.openText(0, 1, 0) }
    C.DataTable { id:table; width:1000; height:600
        model:fixtureModel; columns:fixtureColumns; state:fixtureState }
    MouseArea { x:1000; y:600; width:280; height:200 }
}'''
        with self.scene(source=outside) as s:
            s.state.choose('e:0', 0)
            s.state.set_column('description')
            s.wait()
            s.call('inlineCurrent')
            self.assertTrue(s.root.property('editing'))
            QTest.mouseClick(s.window, Qt.MouseButton.LeftButton, pos=QPoint(1100, 700))
            self.assertFalse(s.root.property('editing'))

    def test_copy_modes_full_text(self):
        self.kit()
        m = SyntheticModel()
        self.assertIn('\n', m.fullText('e:0', 'description'))
        self.assertIn('café', m.fullText('e:0', 'description'))
        from PySide6.QtGui import QTextDocument
        tools = _setup.shared('gui.casa.table_text').TableText()
        document = QTextDocument()
        literal = 'alpha <b>literal</b> & café\nsecond paragraph'
        document.setHtml(tools.tooltip(literal))
        self.assertEqual(document.toPlainText(), literal)
        with self.scene() as s:
            s.state.choose('e:0', 0)
            s.state.set_column('description')
            for mode in ('cell', 'rows', 'description', 'with_headers'):
                s.call('copy', mode)
                self.assertIn('tailword', s.root.property('copied'))
                self.assertIn('\n', s.root.property('copied'))
            self.assertTrue(s.root.property('copied').startswith('Code\tDescription'))

    def test_whole_text_motion_and_budget(self):
        motion = _setup.shared('gui.casa.style.design').Motion
        with self.scene() as s:
            extension = s.root.property('extension')
            self.assertEqual(extension.animation.duration(), motion.FAST)
            self.assertEqual(extension.animation.easingCurve().type().name, motion.EASE)
            extension.transition({'a': 32}, {'a': 100}, False, 17)
            self.assertFalse(extension.running)
            self.assertEqual(extension.heights['a'], 100)
            extension.transition({'a': 28}, {'a': 100})
            until(lambda: extension.heights.get('a', 28) > 28)
            extension.transition({'a': 28}, {'a': 28})
            until(lambda: not extension.running)
            self.assertEqual(extension.heights['a'], 28)
            extension.transition({'e:0': 28}, {'e:0': 100})
            s.call('scrollBy', 28)
            until(lambda: not extension.running, timeout=.05)
            original_data = s.model.data
            s.model.data = lambda index, role=0: ('Short summary' if role == 0 and index.column() == 1 else original_data(index, role))
            s.model.dataChanged.emit(s.model.index(0,0), s.model.index(s.model.rowCount()-1,20), [0])
            s.call('jump', 0)
            s.root.setProperty('reducedMotion', False)
            s.root.setProperty('wholeText', True)
            until(lambda: not s.root.property('extension').property('busy'))
            s.wait()
            self.assertIn('tailword', s.cell(0,1).property('textItem').property('text'))
            self.assertLess(len(s.root.property('extension').natural), 1000)
            s.root.setWidth(1100)
            s.root.setProperty('wholeText', False)
            s.wait()

    def test_whole_text_chevron_stays_on_the_first_line_and_still_toggles(self):
        with self.scene() as s:
            original = s.model.text
            s.model.text = lambda key: 'Short description' if key == 'e:1' else original(key)
            s.model.reset_rows()
            s.wait()

            def geometry(row):
                cell = s.cell(row, 0)
                chevron = next(child for child in cell.childItems() if child.property('active') is True)
                label = cell.property('textItem')
                centre = chevron.y() + chevron.height() / 2
                line = label.y() + QFontMetricsF(label.property('font')).height() / 2
                return cell, chevron, centre, line

            cell, _, centre, _ = geometry(0)
            self.assertAlmostEqual(centre, cell.height() / 2, delta=0.1)
            s.root.setProperty('wholeText', True)
            s.wait()
            tall, _, centre, first = geometry(0)
            short, _, short_centre, short_first = geometry(1)
            self.assertGreater(tall.height(), short.height())
            self.assertAlmostEqual(centre, first, delta=0.1)
            self.assertAlmostEqual(short_centre, short_first, delta=0.1)

            previous_height = tall.height()
            s.columns.resize('description', 580)
            s.wait()
            tall, chevron, centre, first = geometry(0)
            self.assertNotEqual(tall.height(), previous_height)
            self.assertAlmostEqual(centre, first, delta=0.1)

            toggle = QSignalSpy(s.root.toggleRequested)
            outside = tall.mapToScene(QPointF(chevron.x() - 4, centre)).toPoint()
            QTest.mouseClick(s.window, Qt.MouseButton.LeftButton, pos=outside)
            self.assertEqual(toggle.count(), 0)
            click = tall.mapToScene(QPointF(chevron.x() + chevron.width() / 2, centre)).toPoint()
            QTest.mouseClick(s.window, Qt.MouseButton.LeftButton, pos=click)
            s.wait()
            self.assertIn('e:0', s.model.expanded)
            QTest.mouseClick(s.window, Qt.MouseButton.LeftButton, pos=click)
            s.wait()
            self.assertNotIn('e:0', s.model.expanded)
            self.assertEqual(toggle.count(), 2)

            s.call('jump', 500)
            s.wait()
            _, _, centre, first = geometry(500)
            self.assertAlmostEqual(centre, first, delta=0.1)

    def test_whole_text_only_lays_out_live_cells_and_restores_reused_labels(self):
        from shiboken6 import isValid

        with self.scene() as s:
            view = s.root.property('view')
            def loaded_descriptions():
                return [s.cell(row, 1) for row in range(view.property('topRow'), view.property('bottomRow') + 1)]

            before = loaded_descriptions()
            s.root.setProperty('wholeText', True)
            s.wait()
            active = loaded_descriptions()
            pooled = [cell for cell in before if isValid(cell) and cell not in active]
            self.assertTrue(pooled)
            self.assertTrue(all(not cell.property('textItem').property('text') for cell in pooled))
            self.assertIn('tailword', active[0].property('textItem').property('text'))
            s.call('jump', 500)
            s.wait()
            reused = next(cell for cell in loaded_descriptions() if cell in pooled)
            row = reused.property('row')
            self.assertEqual(reused.property('textItem').property('text'),
                             s.model.fullText(s.model.rowKey(row), 'description'))

    def test_font_dpr_highlight_cache(self):
        module = _setup.shared('gui.casa.row_extension')
        extension = module.RowExtension()
        extension.natural[('text', 'font', 1, 200)] = 90
        extension.invalidate()
        self.assertEqual(extension.natural, {})
        extension.transition({'a': 28}, {'a': 100}, True)
        extension.invalidate()
        extension.finish()
        self.assertEqual(extension.heights, {})
        with self.scene() as s:
            font = s.root.property('font')
            from PySide6.QtGui import QFontMetricsF
            tools = _setup.shared('gui.casa.table_text').TableText()
            spans = tools.spans('a Straße alpha', 'alpha', 500, font, False)
            self.assertAlmostEqual(spans[0]['x'], QFontMetricsF(font).horizontalAdvance('a Straße '), delta=1)
            one = extension.measure('alpha words ' * 20, 200, font, 1)
            extension.measure('alpha words ' * 20, 200, font, 2)
            self.assertEqual(len(extension.natural), 2)
            font.setPixelSize(23)
            self.assertGreater(extension.measure('alpha words ' * 20, 200, font, 1), one)
            s.root.setProperty('font', font)
            s.wait()
            self.assertGreaterEqual(s.root.property('rowHeight'), QFontMetricsF(font).height()+8)
            self.assertGreaterEqual(s.root.property('headerHeight'), s.root.property('rowHeight'))
            s.root.setProperty('wholeText', True)
            s.root.setProperty('highlight', '<tag>')
            s.root.setWidth(900)
            s.wait()
            self.assertGreater(s.root.property('liveDelegates'), 0)
            cell = s.cell(0,1)
            self.assertEqual(cell.height(), cell.property('textItem').property('contentHeight')+8)

    def test_elision_reuses_measurements_and_invalidates(self):
        from unittest.mock import patch

        from PySide6.QtGui import QFont
        module = _setup.shared('gui.casa.table_text')
        tools = module.TableText()
        font = QFont('sans', 10)
        with patch.object(module, 'QFontMetricsF', wraps=module.QFontMetricsF) as metrics:
            first = tools.elide('alpha middle words tailword', 80, font, 'middle')
            self.assertEqual(tools.elide('alpha middle words tailword', 80, font, 'middle'), first)
            self.assertEqual(metrics.call_count, 1)
            tools.elide('alpha middle words tailword', 90, font, 'middle')
            tools.invalidate()
            tools.elide('alpha middle words tailword', 90, font, 'middle')
            self.assertEqual(metrics.call_count, 3)

    def test_native_elision_keeps_python_out_of_compact_rendering(self):
        from unittest.mock import patch
        module = _setup.shared('gui.casa.table_text')
        with patch.object(module, 'QFontMetricsF', wraps=module.QFontMetricsF) as metrics, self.scene() as s:
            s.model.reset_rows(expanded=True)
            s.wait()
            self.assertEqual(metrics.call_count, 0)

    def test_large_virtualization(self):
        self.kit()
        m = SyntheticModel(True)
        m.reset_rows(expanded=True)
        self.assertEqual(m.rowCount(), 50000)
        self.assertEqual(m.calls, 0)
        self.assertEqual(len(m.roleNames()), 2)
        with self.scene(True) as s:
            raster_type = _setup.shared('gui.casa.surface').RasterSurface
            # the table's own raster, in the deck of its surface (Surface.qml)
            raster = next(item for item in s.root.findChildren(raster_type) if item.parentItem().parentItem() is s.root)
            self.assertLess(len(raster._watched), 100, 'Virtual cells must not create per-property Python observers')
            s.model.reset_rows(expanded=True)
            s.wait()
            self.assertGreater(s.root.property('liveDelegates'), 0)
            self.assertLess(s.root.property('liveDelegates'), 600)
            self.assertLess(s.model.calls, 10000)
            s.root.setProperty('wholeText', True)
            s.wait()
            self.assertLess(len(s.root.property('extension').natural), 1000)

    def test_source_reset_reuses_cells_and_refreshes_roles(self):
        with self.scene(True) as s:
            view = s.root.property('view')
            projection = view.property('model')
            resets = QSignalSpy(projection.modelReset)
            changes = QSignalSpy(projection.dataChanged)
            first = s.cell(0, 0)
            s.model.reset_rows(expanded=True)
            s.wait()
            self.assertEqual(view.property('rows'), 50000)
            self.assertLess(changes.at(0)[1].row()-changes.at(0)[0].row(), 1000,
                            'Do not walk unloaded indices on a source reset')
            self.assertEqual(resets.count(), 0, 'Source resets must retain the visible cell pool')
            self.assertIs(s.cell(0, 0), first)
            self.assertEqual(s.cell(0, 0).property('decor') & 1024, 1024)
            s.model.reset_rows(expanded=False)
            s.model.sortRows('number0', 'descending')
            s.wait()
            self.assertEqual(view.property('rows'), 20000)
            s.call('jump', 0)
            s.wait()
            self.assertEqual(s.cell(0, 0).property('display'), 'T007')

            s.model.reset_rows(query='absent synthetic row')
            s.wait()
            self.assertEqual(view.property('rows'), 0)
            self.assertEqual(s.root.property('restoreRow'), -1)
            s.model.reset_rows(query='')
            s.wait()
            self.assertEqual(view.property('rows'), 20000)
            self.assertEqual(s.cell(0, 0).property('display'), 'T007')

    def test_repeated_filter_return_from_large_bottom(self):
        with self.scene(True) as s:
            view = s.root.property('view')
            for order in ('ascending', 'descending', 'none'):
                s.model.sortRows('number0', order)
                s.model.reset_rows(expanded=True)
                s.call('jump', s.model.rowCount()-1)
                s.wait()
                s.model.reset_rows(expanded=False)
                s.wait()
                s.call('jump', s.model.rowCount()-1)
                s.wait()
                s.model.reset_rows(query='Entry e:1:')
                s.wait()
                s.model.reset_rows(query='Entry e:1:')
                s.wait()
                s.model.reset_rows(query='')
                s.wait()
                until(lambda: s.root.property('restoreRow') < 0)
                self.assertEqual(view.property('rows'), 20000)
                self.assertGreater(view.property('topRow'), 19000)

    def test_reset_anchor_with_first_column_scrolled_out(self):
        with self.scene() as s:
            metadata = columns()
            for column in metadata:
                column.visible = True
            s.columns.configure(metadata)
            # Without this frame the jump was lost and the test started
            # from row 0, whose key the sort moves onto the last page.
            s.wait()
            view = s.root.property('view')
            view.setProperty('contentX', 400)
            s.call('jump', 550)
            s.call('scrollBy', 7)
            s.wait()
            self.assertGreater(view.property('leftColumn'), 0)
            self.assertEqual(view.property('topRow'), 550)
            key = s.model.rowKey(view.property('topRow'))
            s.model.sortRows('number0', 'descending')
            s.wait()
            until(lambda: s.root.property('restoreRow') < 0)
            row = view.property('topRow')
            self.assertEqual(s.model.rowKey(row), key)
            cell = s.cell(row, view.property('leftColumn'))
            self.assertAlmostEqual(view.property('contentY')-cell.y(), 7, delta=1)

    def test_reset_loads_the_view_once_and_stays_within_the_rows(self):
        # P1b3: a reset drew the top of the table, then the saved row (two
        # or three loads of every visible cell), and a row saved on the
        # last page left the view past the end, half empty.
        with self.scene() as s:
            view = s.root.property('view')

            def reset(action):
                before = s.model.calls, s.root.property('createdDelegates')
                action()
                s.wait()
                until(lambda: s.root.property('restoreRow') < 0)
                cells = (view.property('bottomRow') - view.property('topRow') + 2) * 9
                self.assertLessEqual(s.model.calls - before[0], 2 * cells, 'One read per visible cell and role')
                self.assertEqual(s.root.property('createdDelegates'), before[1], 'The cell pool survives')
                self.assertLessEqual(view.property('contentY'),
                                     max(0, view.property('contentHeight') - view.property('height')) + 0.01)

            s.model.reset_rows(expanded=True)
            s.wait()
            s.call('jump', s.model.rowCount() - 1)
            s.wait()
            self.assertEqual(view.property('bottomRow'), 1499)
            reset(lambda: s.model.reset_rows(expanded=False))
            self.assertEqual(view.property('bottomRow'), 599)
            reset(lambda: s.model.sortRows('number0', 'descending'))
            reset(lambda: s.model.sortRows('number0', 'ascending'))
            self.assertEqual(view.property('bottomRow'), 599)
            reset(lambda: s.model.reset_rows(expanded=True))
            reset(lambda: s.model.reset_rows(query='Entry e:1:'))
            reset(lambda: s.model.reset_rows(query=''))
            self.assertEqual(view.property('rows'), 1500)

    def test_two_tables_isolation_and_imports(self):
        module = _setup.shared('gui.casa.table_state')
        a, b = module.TableState(), module.TableState()
        a.bind_model(SyntheticModel())
        a.choose('e:0', 0)
        self.assertEqual(b.selectedKeys, [])
        root = Path(self.kit().__file__).parent
        for name in ('columns.py', 'table_state.py', 'row_extension.py'):
            text = (root / name).read_text(encoding='utf8')
            for forbidden in ('import quotario', 'import meridiana', 'QTreeView', 'qtkit'):
                self.assertNotIn(forbidden, text)
        with self.scene() as first, self.scene() as second:
            first.state.choose('e:1', 0)
            first.columns.resize('description', 400)
            self.assertEqual(second.state.selectedKeys, [])
            self.assertNotEqual(first.columns.capture(), second.columns.capture())
            from PySide6.QtGui import QAccessible
            interface = QAccessible.queryAccessibleInterface(first.root)
            self.assertIsNotNone(interface)
            self.assertEqual(interface.role(), QAccessible.Role.Table)
            self.assertEqual(interface.childCount(), first.model.rowCount())
            row_interface = interface.child(1)
            self.assertEqual(row_interface.role(), QAccessible.Role.Row)
            self.assertTrue(row_interface.state().selected)
            self.assertTrue(row_interface.state().expandable)
            self.assertEqual(row_interface.childCount(), 9)
            self.assertEqual(row_interface.child(1).role(), QAccessible.Role.Cell)
            cell_interface = QAccessible.queryAccessibleInterface(first.cell(1, 1))
            self.assertEqual(cell_interface.role(), QAccessible.Role.Cell)
            self.assertIn('Description', cell_interface.text(QAccessible.Text.Name))
            first.state.choose('e:0', 0)
            first.state.set_column('description')
            first.call('requestSort', 'number0')
            first.root.setProperty('wholeText', True)
            first.wait()
            first.call('inlineCurrent')
            self.assertTrue(first.root.property('editing'))
            replacement = SyntheticModel()
            replacement.text = lambda key: ('replacement ' + key + '\n') * 40
            first.root.setProperty('fixtureModel', replacement)
            first.wait()
            self.assertFalse(first.root.property('editing'))
            self.assertEqual(first.state.selectedKeys, [])
            self.assertEqual(first.root.property('sortOrder'), 'none')
            cell = first.cell(0,1)
            self.assertEqual(cell.height(), cell.property('textItem').property('contentHeight')+8)
        self.assertFalse(row_interface.isValid())
