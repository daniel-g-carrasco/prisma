# SPDX-License-Identifier: GPL-3.0-or-later
"""The tree of a row's leaves and the pointer while the view is dragged (Daniel 28/11/2026 on Quotario's measure lines:
«rametti corti», the stem from the exact point of the open arrow without a gap and a short twig to each leaf;
«quella croce con 4 frecce quando sto tenendo premuto», only while the view scrolls). Real Quick scene, offscreen."""
import unittest
from contextlib import contextmanager

import _setup  # noqa: F401
from PySide6.QtCore import (
    Q_ARG,
    Q_RETURN_ARG,
    QMetaObject,
    QObject,
    QPoint,
    QPointF,
    Qt,
)
from PySide6.QtGui import QFont, QWheelEvent
from PySide6.QtTest import QTest

from ._surface_matrix import walk
from ._surface_probe import until
from .table_fixtures import TableScene, arrow_of
from .test_core import messages


def child(cell, name):
    return cell.findChild(QObject, name)


class TableTreeTests(unittest.TestCase):
    @contextmanager
    def scene(self):
        with messages() as warnings:
            scene = TableScene()
            try:
                yield scene
            finally:
                scene.close()
        self.assertEqual(warnings, [])

    def tree(self, cell):
        value = cell.property('tree')
        return value.toVariant() if hasattr(value, 'toVariant') else value

    def wheel(self, s, dx, dy):
        view = s.root.property('view')
        point = view.mapToScene(QPointF(200, 190))
        # Release after a pause so the platform does not add a kinetic tail.
        phases = [Qt.ScrollBegin] + [Qt.ScrollUpdate] * 4 + [Qt.ScrollEnd]
        for i, phase in enumerate(phases):
            delta = QPoint(dx, dy) if phase == Qt.ScrollUpdate else QPoint()
            event = QWheelEvent(point, s.window.mapToGlobal(point), delta, delta * 8, Qt.NoButton, Qt.NoModifier,
                                phase, False, Qt.MouseEventSynthesizedBySystem)
            event.setTimestamp(1000 + i*16 + (250 if phase == Qt.ScrollEnd else 0))
            s.app.sendEvent(s.window, event)
            s.app.processEvents()
        s.wait()

    def test_sideways_motion_never_moves_the_closed_arrow_down(self):
        with self.scene() as s:
            s.root.setWidth(540)
            s.wait()
            view = s.root.property('view')
            self.wheel(s, -13, 0)
            self.assertGreater(view.property('contentX'), 0)
            self.wheel(s, 1000, 0)
            dpr = s.window.devicePixelRatio()
            top = []
            ink = []
            for offset in (0, .25, .5, .75, 4.5, 120, 4.5, .75, .5, .25, 0):
                view.setProperty('contentX', offset / dpr)
                s.wait()
                c = s.cell(0, 0)
                if c is None or offset == 120:
                    continue
                image = arrow_of(c).property('item').childItems()[0].childItems()[0]
                centre = image.mapToScene(QPointF(image.width()/2, image.height()/2)) * dpr
                self.assertAlmostEqual(centre.y(), c.mapToScene(QPointF(0, c.property('expanderMiddle'))).y() * dpr, delta=.51)
                top.append(centre.y())
                result = s.window.contentItem().grabToImage()
                until(lambda result=result: not result.image().isNull())
                frame = result.image()
                x, y = round(centre.x()), round(centre.y())
                w, h = round(5*dpr), round(8*dpr)
                ink.append([min(frame.pixelColor(i, j).red() for i in range(x-w, x+w))
                            for j in range(y-h, y+h)])
            self.assertGreaterEqual(len(top), 9)
            self.assertAlmostEqual(max(top), min(top), delta=.01)
            self.assertGreater(max(ink[0])-min(ink[0]), 30)
            self.assertTrue(all(band == ink[0] for band in ink))

    def test_numeric_total_follows_the_column_with_or_without_the_vertical_bar(self):
        with self.scene() as s:
            s.root.setWidth(540)
            s.root.setProperty('totals', {'number0': '908.122,46', 'number6': '17.023,19'})
            s.wait()
            view = s.root.property('view')
            for few in (False, True):
                if few:
                    s.model.reset_rows(query='Entry e:1:')
                    s.wait()
                self.assertEqual(view.property('contentHeight') > view.height(), not few)
                self.wheel(s, -13, 0)
                self.assertGreater(view.property('contentX'), 0)
                total = next(item for item in walk(s.root) if item.property('text') == '908.122,46')
                number = s.cell(0, 2).property('textItem')
                def right_aligned(item):
                    from PySide6.QtQml import QQmlExpression, qmlContext
                    return QQmlExpression(qmlContext(item), item, 'horizontalAlignment === Text.AlignRight').evaluate()[0]
                self.assertTrue(right_aligned(total) and right_aligned(number))
                self.assertEqual(total.property('font'), number.property('font'))
                self.assertEqual(total.property('font').featureValue(QFont.Tag('tnum')), 1)
                self.assertAlmostEqual(total.mapToScene(QPointF(total.width(), 0)).x(),
                                       number.mapToScene(QPointF(number.width(), 0)).x(), delta=.01)
                # TableView may estimate the unloaded widths on a jump to
                # the right edge, even with a columnWidthProvider.
                self.wheel(s, -500, 0)
                final = next(item for item in walk(s.root) if item.property('text') == '17.023,19')
                last = s.cell(0, 8).property('textItem')
                self.assertAlmostEqual(final.mapToScene(QPointF(final.width(), 0)).x(),
                                       last.mapToScene(QPointF(last.width(), 0)).x(), delta=.01)
                self.assertAlmostEqual(view.property('contentWidth'), sum(item['width'] for item in s.columns.items))
                self.wheel(s, 1000, 0)

    def test_wheel_keeps_the_live_draft_and_its_frame(self):
        with self.scene() as s:
            s.root.setWidth(540)
            s.root.setX(.5/s.window.devicePixelRatio())
            s.root.setProperty('editable', s.engine.evaluate('() => true'))
            s.wait()
            view = s.root.property('view')
            cell = s.cell(3, 1)
            QTest.mouseClick(s.window, Qt.LeftButton, pos=cell.mapToScene(QPointF(30, 10)).toPoint())
            QTest.keyClick(s.window, Qt.Key_F2)
            QTest.keyClick(s.window, Qt.Key_A, Qt.ControlModifier)
            QTest.keyClick(s.window, Qt.Key_Q)
            s.wait()
            editor = child(s.root, 'cellText')
            self.assertEqual(editor.property('text'), 'q')
            self.wheel(s, -13, 0)
            self.assertGreater(view.property('contentX'), 0)
            self.assertTrue(editor.isVisible())
            # A newly exposed numeric column reports its natural width
            # during horizontal scrolling, sometimes after delegate reuse.
            before = view.property('contentWidth')
            s.root.fitNumber('number6', 315)
            until(lambda: view.property('contentWidth') > before)
            s.wait()
            self.assertTrue(editor.isVisible())
            self.assertTrue(child(editor, 'cellTextField').hasActiveFocus())
            self.assertEqual(editor.property('text'), 'q')
            view.setProperty('contentX', 32.4)
            s.wait()
            self.assertAlmostEqual(editor.mapToScene(QPointF()).x(), s.cell(3, 1).mapToScene(QPointF()).x(), delta=.51)
            frame = child(editor, 'cellEditFrame')
            result = s.window.contentItem().grabToImage()
            until(lambda: not result.image().isNull())
            image = result.image()
            scale = image.width() / s.window.width()
            origin = frame.mapToScene(QPointF()) * scale
            self.assertAlmostEqual(origin.x(), round(origin.x()), delta=.01)
            x, y = round(origin.x()), round(origin.y())
            w, h = round(frame.width()*scale), round(frame.height()*scale)
            ink = image.pixelColor(x+w//2, y)
            self.assertNotEqual(ink, image.pixelColor(x+w//2, y+h//2))
            for a, b, dx, dy in ((x, y+h//2, 1, 0), (x+w-1, y+h//2, -1, 0),
                                 (x+w//2, y, 0, 1), (x+w//2, y+h-1, 0, -1)):
                count = 0
                while count < h//2 and image.pixelColor(a+count*dx, b+count*dy) == ink:
                    count += 1
                self.assertEqual(count, round(2*scale))
            self.wheel(s, 0, -950)
            self.assertGreater(view.property('topRow'), 3)
            self.assertEqual(editor.opacity(), 0)
            self.wheel(s, 0, 3000)
            self.assertEqual(view.property('topRow'), 0)
            self.assertEqual(editor.opacity(), 1)
            QTest.keyClick(s.window, Qt.Key_Z)
            self.assertEqual(editor.property('text'), 'qz')
            self.assertEqual(s.root.property('editKey'), 'e:3')
            QTest.keyClick(s.window, Qt.Key_Escape)
            self.assertFalse(editor.isVisible())

    def test_click_turns_then_traces_and_reverses_without_resetting(self):
        with self.scene() as s:
            s.root.setProperty('reducedMotion', False)
            row = s.cell(1, 0)
            point = row.mapToScene(QPointF(row.property('stemX'), row.property('expanderMiddle'))).toPoint()

            def click():
                QTest.mouseClick(s.window, Qt.LeftButton, pos=point)

            click()
            self.assertEqual(s.model.rowKey(2), 'e:1/m:0')
            clock = child(s.root, 'branchMotion')
            self.assertIsNotNone(clock)
            self.assertEqual(clock.property('row'), 1)
            self.assertLessEqual(2 * clock.property('half'), 200)
            # The release may already have painted another frame. Check
            # continuity at the instant the direction actually changes.
            reversals = []
            clock.openingChanged.connect(lambda: reversals.append(clock.property('phase')))
            until(lambda: clock.property('angle') > 0)
            self.assertEqual(clock.property('length'), 0)
            until(lambda: clock.property('length') > 0)
            self.assertEqual(clock.property('angle'), 1)
            phase = clock.property('phase')
            click()
            self.assertAlmostEqual(reversals[-1], phase)
            self.assertEqual(s.model.rowKey(2), 'e:2')
            until(lambda: clock.property('angle') < 1)
            self.assertEqual(clock.property('length'), 0)
            phase = clock.property('phase')
            click()
            self.assertAlmostEqual(reversals[-1], phase)
            until(lambda: clock.property('row') < 0)
            self.assertEqual(clock.property('phase'), 2)
            s.root.setProperty('reducedMotion', True)
            click()
            self.assertEqual(clock.property('row'), -1)

    def test_fractional_vertical_scroll_keeps_the_same_branch_raster(self):
        with self.scene() as s:
            s.model.toggle('e:0')
            s.wait()
            view = s.root.property('view')
            cell = s.cell(5, 0)
            branch = child(cell, 'treeBranch')
            origin = branch.property('origin')
            start = branch.mapToScene(QPointF())
            for offset in (0.25, 4.5, 19.75, 38.125):
                view.setProperty('contentY', offset)
                s.wait()
                self.assertIs(child(s.cell(5, 0), 'treeBranch'), branch)
                self.assertEqual(branch.property('origin'), origin)
                self.assertAlmostEqual(branch.mapToScene(QPointF()).y(), start.y() - offset, delta=0.01)
                self.assertEqual(branch.property('revealed'), 1)

    def test_the_stem_leaves_the_arrows_point_and_each_leaf_has_its_twig(self):
        with self.scene() as s:
            s.model.toggle('e:0')
            s.wait()
            row = s.cell(0, 0)
            arrow = arrow_of(row)
            self.assertEqual(self.tree(row), {'leaf': False, 'opens': True, 'last': False})
            stem = child(row, 'treeBranch')
            self.assertTrue(stem.isVisible())
            middle = arrow.x() + arrow.width() / 2
            self.assertAlmostEqual(stem.mapToItem(row, QPointF()).x() + s.root.property('treeLine') / 2, middle, delta=0.01)
            point = arrow.y() + (arrow.height() - 20) / 2 + 13.25          # the round end of the open arrow's point
            start = stem.mapToItem(row, QPointF()).y()
            self.assertAlmostEqual(start, point - stem.property('line') / 2, delta=0.01)
            self.assertEqual(stem.property('ink'), arrow.childItems()[0].property('color'))
            self.assertAlmostEqual(start + stem.height(), row.height(), delta=0.01)
            self.assertTrue(child(row, 'treeRail').isVisible())
            # a leaf: the stem goes on, its twig to the middle of its text
            leaf = s.cell(1, 0)
            self.assertEqual(self.tree(leaf), {'leaf': True, 'opens': False, 'last': False})
            twig = child(leaf, 'treeBranch')
            self.assertTrue(twig.isVisible())
            self.assertAlmostEqual(twig.mapToItem(leaf, QPointF()).x() + 0.75, middle, delta=0.01)
            self.assertAlmostEqual(twig.property('base') - 0.75, leaf.property('twigY'), delta=0.01)
            self.assertGreater(twig.property('tangent'), 0)
            # the last leaf: no stem below, its twig from the top of the row
            last = s.model.rowCount() and s.model.keys.index('e:0') + len(s.model.children['e:0'])
            s.call('jump', last)
            s.wait()
            end = s.cell(last, 0)
            self.assertEqual(self.tree(end), {'leaf': True, 'opens': False, 'last': True})
            self.assertTrue(child(end, 'treeBranch').isVisible())
            self.assertEqual(child(end, 'treeBranch').y(), 0)
            # a row that is closed, and a row below the group: nothing
            after = s.cell(last + 1, 0)
            self.assertEqual(self.tree(after), {'leaf': False, 'opens': False, 'last': False})
            self.assertFalse(child(after, 'treeRail').isVisible())
            self.assertIsNone(child(after, 'treeBranch'))
            self.assertIsNone(child(s.cell(last, 1), 'treeBranch'))

    def test_the_last_branch_continues_on_the_same_physical_pixels(self):
        with self.scene() as s:
            s.model.children['e:0'] = s.model.children['e:0'][:2]
            s.model.toggle('e:0')
            s.wait()
            image = s.window.grabWindow()
            scale = image.width() / s.window.width()

            def ink(cell, height):
                point = cell.mapToScene(QPointF(cell.property('stemX'), height))
                x, y = round(point.x() * scale), round(point.y() * scale)
                background = image.pixelColor(x - 6, y).red()
                return [abs(background - image.pixelColor(i, y).red()) for i in range(x - 4, x + 5)]

            parent, leaf, last = (s.cell(i, 0) for i in range(3))
            line = ink(parent, parent.height() - 2)
            self.assertGreater(sum(line), 0)
            self.assertEqual(line, ink(leaf, leaf.height() - 2))
            self.assertEqual(line, ink(last, 2))

    def test_selected_and_plain_forks_have_one_neutral_ink_across_the_join(self):
        with self.scene() as s:
            s.model.children['e:0'] = s.model.children['e:0'][:2]
            s.model.toggle('e:0')
            s.wait()
            for selected in (False, True):
                if selected:
                    s.state.choose(s.model.rowKey(1), 0)
                    s.state.choose(s.model.rowKey(2), 0x04000000)
                    s.wait()
                image = s.window.grabWindow()
                scale = image.width() / s.window.width()
                ink = s.root.property('treeInk').getRgb()[:3]
                for row in (1, 2):
                    cell = s.cell(row, 0)
                    self.check_fork(cell, image, scale, ink, row, selected)

    def check_fork(self, cell, image, scale, ink, row, selected):
        self.assertEqual(cell.property('selected'), selected)
        branch = child(cell, 'treeBranch')
        origin = cell.mapToScene(QPointF(cell.property('stemX'), 0))
        x = round(origin.x() * scale)
        y = round(origin.y() * scale)
        middle = round((origin.y() + cell.property('twigY')) * scale)
        bottom = round((origin.y() + cell.height()) * scale)
        tip = round((origin.x() + branch.width() - 3) * scale)
        def pixels(yy):
            return [image.pixelColor(xx, yy).getRgb()[:3] for xx in range(x - 3, tip + 1)]
        steady = pixels(y + 2)
        # Even a selected elbow is drawn with the neutral table ink. Every antialiased pixel
        # lies on its blend with the local row colour (two integer channel roundings).
        ground = steady[0]
        channel = max(range(3), key=lambda k: abs(ground[k] - ink[k]))
        def coverage(pixel):
            return (pixel[channel] - ground[channel]) / (ink[channel] - ground[channel])
        for yy in range(y + 1, middle + round(2 * scale)):
            for pixel in pixels(yy):
                alpha = coverage(pixel)
                self.assertGreaterEqual(alpha, -0.02)
                self.assertLessEqual(alpha, 1.02)
                for k in range(3):
                    self.assertAlmostEqual(pixel[k], ground[k] + alpha * (ink[k] - ground[k]), delta=2)
        # The outside of the through stem keeps the same subpixel coverage through the
        # joint and right down to the next row; a second edge would darken those pixels.
        if row == 1:
            for yy in range(y + 1, bottom - 1):
                self.assertEqual(pixels(yy)[:3], steady[:3])
            self.assertEqual(pixels(bottom - 2), pixels(bottom + 1))
        else:
            self.assertEqual(pixels(bottom - 2), [ground] * len(steady))
        self.assertGreater(max(coverage(pixels(yy)[-1]) for yy in range(middle - 2, middle + 2)), .4)

    def test_the_indent_is_asked_in_one_place(self):
        with self.scene() as s:
            s.model.toggle('e:0')
            s.wait()
            for row, column in ((0, 0), (1, 0), (1, 1)):
                cell = s.cell(row, column)
                lead = QMetaObject.invokeMethod(s.root, 'leadOf', Q_RETURN_ARG('QVariant'),
                                                Q_ARG('QVariant', column), Q_ARG('QVariant', cell.property('depth')))
                self.assertEqual(cell.property('lead'), lead)
                self.assertEqual(cell.property('textItem').x(), lead)

    def drag(self, s, cell, rows_up):
        start = cell.mapToScene(QPointF(cell.width() / 2, cell.height() / 2)).toPoint()
        QTest.mousePress(s.window, Qt.MouseButton.LeftButton, pos=start)
        during = []
        for step in range(1, 13):
            QTest.mouseMove(s.window, start - QPointF(0, rows_up * cell.height() * step / 12).toPoint())
            s.app.processEvents()
            during.append(s.window.cursor().shape())
        QTest.mouseRelease(s.window, Qt.MouseButton.LeftButton,
                           pos=start - QPointF(0, rows_up * cell.height()).toPoint())
        s.wait()
        return during, s.window.cursor().shape()

    def test_pixel_scroll_with_no_button_keeps_the_arrow(self):
        with self.scene() as s:
            view = s.root.findChild(QObject, 'dataViewport')
            pos = s.cell(5, 1).mapToScene(QPointF(30, 10))
            start = view.property('contentY')
            cursors = []
            steps = [(Qt.ScrollBegin, 0)] + [(Qt.ScrollUpdate, -16)] * 6 + [(Qt.ScrollEnd, 0)]
            for index, (phase, delta) in enumerate(steps):
                event = QWheelEvent(pos, s.window.mapToGlobal(pos), QPoint(0, delta), QPoint(0, delta * 8),
                                    Qt.NoButton, Qt.NoModifier, phase, False, Qt.MouseEventSynthesizedBySystem)
                event.setTimestamp(1000 + index * 16)
                s.app.sendEvent(s.window, event)
                s.app.processEvents()
                cursors.append(s.window.cursor().shape())
            self.assertGreater(view.property('contentY'), start)
            self.assertNotIn(Qt.CursorShape.SizeAllCursor, cursors)

    def test_the_four_arrows_while_the_view_is_dragged_and_only_then(self):
        size_all = Qt.CursorShape.SizeAllCursor
        with self.scene() as s:
            s.call('jump', 40)
            s.wait()
            during, after = self.drag(s, s.cell(45, 1), 5)                   # rows that do not move: the view scrolls
            self.assertIn(size_all, during)
            self.assertNotEqual(after, size_all)
            # rows that move (an editable bill): label and line, the pointer as it was
            s.root.setProperty('rowsMovable', True)
            s.call('jump', 40)
            s.wait()
            during, after = self.drag(s, s.cell(45, 1), 3)
            self.assertNotIn(size_all, during)
            self.assertNotEqual(after, size_all)


if __name__ == '__main__':
    unittest.main()
