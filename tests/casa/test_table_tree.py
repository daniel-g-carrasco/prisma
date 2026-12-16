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
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest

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
        pointer = s.root.findChild(QObject, 'dataPointer')
        start = cell.mapToScene(QPointF(cell.width() / 2, cell.height() / 2)).toPoint()
        QTest.mousePress(s.window, Qt.MouseButton.LeftButton, pos=start)
        during = []
        for step in range(1, 13):
            QTest.mouseMove(s.window, start - QPointF(0, rows_up * cell.height() * step / 12).toPoint())
            s.app.processEvents()
            during.append(pointer.property('cursorShape'))
        QTest.mouseRelease(s.window, Qt.MouseButton.LeftButton,
                           pos=start - QPointF(0, rows_up * cell.height()).toPoint())
        s.wait()
        return during, pointer.property('cursorShape')

    def test_pixel_scroll_with_no_button_keeps_the_arrow(self):
        with self.scene() as s:
            view = s.root.findChild(QObject, 'dataViewport')
            pointer = s.root.findChild(QObject, 'dataPointer')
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
                cursors.append(pointer.property('cursorShape'))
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
