# SPDX-License-Identifier: GPL-3.0-or-later
"""The bar at the foot and the form's row (plan of Meridiana's touches of 10/12/2026, points 1, 8 and 9; Daniel:
«tutto come consigliato»).

The bar (Shell/StatusBar.qml): its words and its text buttons on one baseline, «Cancel» in the bar's words (it wrote
13 px semibold among words of 12 and 11 and stood a pixel higher); a rule (M.BarRule) only between two sections
shown, none left alone when a job ends; «Cancel» clicked stops the job. The form's row (Controls/FormRow.qml): the
label on the line of its field's words beside the field (Meridiana's PlantFormRow put it 6 px higher, PropertyEditor
1 px), above the field when the place is narrow."""
import time
import unittest

import _setup
from PySide6.QtCore import Property, QObject, QPointF, Signal

from . import _pointer as gesture
from ._surface_probe import APP, scene, until
from .shell_fixtures.workbench import WorkbenchFixture

Motion = _setup.shared('gui.casa.style.design').Motion
JOB = {'id': 1, 'title': 'Producibilità', 'phase': 'Gruppo 1 di 4', 'determinate': True, 'fraction': .09,
       'percent': '9 %', 'left': 'circa 2 min', 'cancellable': True}
WORDS = ('statusHint', 'statusProgressText', 'statusProgressPhase', 'statusProgressPercent', 'statusProgressLeft',
         'statusProgressCancel', 'statusMeasure')


class Jobs(QObject):
    """The host's jobs (services['work']): one in progress until it is cancelled."""
    changed = Signal()
    ended = Signal(str, str)

    def __init__(self, rows):
        super().__init__()
        self._rows, self.cancelled = list(rows), []

    rows = Property('QVariantList', lambda self: self._rows, notify=changed)

    def cancel(self, job_id):
        self.cancelled.append(job_id)
        self._rows = []
        self.changed.emit()


def baseline(item):
    return item.mapToScene(QPointF(0, item.property('baselineOffset'))).y()


class StatusBarTests(WorkbenchFixture, unittest.TestCase):
    def bar(self, rows, measure=''):
        jobs = Jobs(rows)
        _controller, window, _theme = self.make(extra_services={'work': jobs, 'summary': lambda: 'Clic: seleziona'})
        bar = self.find(window, 'statusBar')
        bar.setProperty('measure', measure)
        if rows:
            until(lambda: self.find(window, 'statusProgress').isVisible())
        gesture.pump(100)
        return jobs, window, bar

    def shown(self, window, name):
        return self.find(window, name).isVisible()

    def test_the_words_and_cancel_stand_on_one_baseline_in_the_bar_words(self):
        _jobs, window, _bar = self.bar([JOB], measure='area 12 m²')
        # A tiling compositor can make the window too narrow for the optional time left.
        words = [name for name in WORDS if name != 'statusProgressLeft' or self.shown(window, name)]
        lines = {name: baseline(self.find(window, name)) for name in words}
        self.assertLess(max(lines.values()) - min(lines.values()), 0.01, lines)
        cancel, hint = self.find(window, 'statusProgressCancel'), self.find(window, 'statusHint')
        controller = self.windows[-1][2]
        for language, text in [('en', 'Cancel'), ('it', 'Annulla'), ('en', 'Cancel')]:
            controller.settings.set_value('language', language)
            self.assertEqual(cancel.property('text'), text, language)
        self.assertEqual(cancel.property('font').pixelSize(), hint.property('font').pixelSize(),
                         '«Cancel» in the size of the bar\'s words')

    def test_a_wide_bar_fits_the_full_selection_beside_a_job(self):
        _jobs, window, bar = self.bar([JOB])
        window.resize(1500, 900)
        until(lambda: bar.width() == 1500)
        bar.setProperty('hint', 'Clic: seleziona · Tab: ciò che sta sotto · Esc: livello sopra · Canc: elimina')
        label = self.find(window, 'statusMeasure')
        words = 'perimetro 36,00 m  ·  area 80,0 m²  ·  6 moduli  ·  2,70 kWp'
        bar.setProperty('measure', words)
        until(lambda: label.property('text') == words)
        gesture.pump(100)
        self.assertFalse(label.property('truncated'))
        self.assertFalse(self.find(window, 'statusHint').property('truncated'))
        job = self.find(window, 'statusProgress')
        self.assertLess(job.x() + job.width(), label.x())

    def test_short_file_and_worker_never_flash(self):
        jobs, window, bar = self.bar([])
        progress = self.find(window, 'statusProgress')
        changes = []
        progress.visibleChanged.connect(lambda: changes.append(progress.isVisible()))
        bar.setProperty('noticeKind', 'busy')
        jobs._rows = [JOB]
        jobs.changed.emit()
        # Finish after the local sign, but before the status bar's delay.
        gesture.pump((Motion.SIGN + Motion.PATIENCE) // 2)
        jobs.cancel(1)
        bar.setProperty('noticeKind', '')
        gesture.pump(Motion.PATIENCE + Motion.FAST)
        self.assertNotIn(True, changes)
        self.assertIsNone(self.find(window, 'statusSaving'))

    def test_long_open_between_frames_shows_one_bar_before_the_tick(self):
        jobs, window, bar = self.bar([])
        progress = self.find(window, 'statusProgress')
        bar.setProperty('noticeKind', 'busy')
        jobs._rows = [JOB]
        jobs.changed.emit()
        # The window is starting up. No animation tick until the worker is done.
        time.sleep((Motion.PATIENCE + Motion.SIGN) / 1000)
        jobs.ended.emit(str(JOB['id']), 'done')
        self.assertGreater(progress.opacity(), 0)  # usable even before the next animation tick
        jobs._rows = []
        jobs.changed.emit()
        bar.setProperty('noticeKind', 'done')
        gesture.pump(Motion.PATIENCE // 2)
        self.assertTrue(progress.isVisible())
        self.assertGreater(progress.opacity(), 0)
        self.assertEqual(self.find(window, 'statusProgressText').property('text'), JOB['title'])
        self.assertFalse(self.find(window, 'statusProgressCancel').isEnabled())
        self.assertEqual(self.find(window, 'statusProgressBar').property('value'), 1)
        self.assertFalse(self.shown(window, 'statusProgressDone'))
        self.assertIsNone(self.find(window, 'statusSaving'))
        until(lambda: self.shown(window, 'statusProgressDone'))

    def test_file_alone_waits_and_stays_for_a_minimum_then_fades(self):
        _jobs, window, bar = self.bar([])
        progress = self.find(window, 'statusProgress')
        bar.setProperty('noticeKind', 'busy')
        gesture.pump(Motion.PATIENCE // 2)
        self.assertFalse(progress.isVisible())
        opacities = []
        progress.opacityChanged.connect(lambda: opacities.append(progress.opacity()))
        until(progress.isVisible)
        bar.setProperty('noticeKind', '')
        gesture.pump(Motion.PATIENCE // 2)
        self.assertTrue(progress.isVisible())
        self.assertEqual(progress.opacity(), 1)
        self.assertTrue(any(0 < value < 1 for value in opacities))
        opacities.clear()
        until(lambda: not progress.isVisible())
        self.assertTrue(any(0 < value < 1 for value in opacities))
        self.assertEqual(progress.opacity(), 0)

    def test_one_bar_and_fixed_positions_through_file_measure_and_notice_changes(self):
        jobs, window, bar = self.bar([])
        bar.setProperty('noticeKind', 'busy')
        jobs._rows = [JOB]
        jobs.changed.emit()
        until(lambda: self.shown(window, 'statusProgress'))
        gesture.pump(Motion.NORMAL)
        self.assertTrue(self.shown(window, 'statusProgressBar'))
        self.assertIsNone(self.find(window, 'statusSaving'))

        def positions():
            return {key: self.find(window, key).mapToScene(QPointF()) for key in
                    ('statusHint', 'statusProgress', 'statusProgressBar', 'statusProgressCancel',
                     'statusPanelLeft', 'statusPanelBottom', 'statusPanelRight')}

        before = positions()
        bar.setProperty('measure', 'area 12 m²')
        bar.setProperty('noticeKind', 'done')
        gesture.pump(Motion.NORMAL)
        after = positions()
        hint = after.pop('statusHint')
        self.assertEqual(after, {k: v for k, v in before.items() if k != 'statusHint'})
        mark = self.find(window, 'statusNoticeIcon')
        self.assertEqual(mark.mapToScene(QPointF()).x(), before['statusHint'].x())
        self.assertGreater(hint.x(), before['statusHint'].x() + mark.width())
        self.assertEqual(hint.y(), before['statusHint'].y())
        measure = self.find(window, 'statusMeasure')
        spot = measure.mapToScene(QPointF())
        jobs.cancel(1)
        until(lambda: not self.shown(window, 'statusProgress'))
        bar.setProperty('measure', 'area 1.234,56 m²')
        bar.setProperty('noticeKind', '')
        gesture.pump(Motion.NORMAL)
        self.assertEqual(measure.mapToScene(QPointF()), spot)
        for key, value in positions().items():
            if not key.startswith('statusProgress'):
                self.assertEqual(value, before[key], key)

    def test_a_rule_stands_only_between_two_sections_shown(self):
        jobs, window, bar = self.bar([JOB])
        hint = baseline(self.find(window, 'statusHint'))
        self.assertTrue(self.shown(window, 'statusRuleJob'), 'hint | job')
        self.assertFalse(self.shown(window, 'statusRuleMeasures'), 'no measure: no rule before it')
        bar.setProperty('measure', 'area 12 m²')
        APP.processEvents()
        self.assertTrue(self.shown(window, 'statusRuleMeasures'), 'job | measure')
        cancel = self.find(window, 'statusProgressCancel')
        gesture.pump(100)
        gesture.click(window, cancel.mapToScene(cancel.boundingRect().center()).toPoint())
        until(lambda: [str(job) for job in jobs.cancelled] == ['1'])
        until(lambda: not self.shown(window, 'statusRuleJob'))
        self.assertTrue(self.shown(window, 'statusRuleMeasures'), 'hint | measure, the job gone')
        gesture.pump(100)
        self.assertEqual(baseline(self.find(window, 'statusHint')), hint, 'the hint stays where it was')
        bar.setProperty('hint', '')
        APP.processEvents()
        self.assertFalse(self.shown(window, 'statusRuleMeasures'), 'nothing at its left: no rule')


ROWS = """
import QtQuick
import Casa.Controls as C
Item {
    width: %d; height: 200
    Column { width: parent.width
        C.FormRow { objectName: "beside"; width: parent.width; label: "Inverter"; labelWidth: 110
            C.TextField { objectName: "besideField"; width: parent.width; text: "6 × ZCS Azzurro 3PH-6000" } }
        C.FormRow { objectName: "plain"; width: parent.width; label: "Tipologia"; labelWidth: 110
            Item { width: parent.width; implicitHeight: 28 } }
    }
}
"""


class FormRowTests(unittest.TestCase):
    def rows(self, width):
        view, root, engine, component = scene(ROWS % width)
        self.addCleanup(view.close)
        APP.processEvents()
        self.keep = (view, root, engine, component)
        named = {}
        stack = [root]
        while stack:
            item = stack.pop()
            if item.objectName():
                named[item.objectName()] = item
            stack.extend(item.childItems())
        return named

    @staticmethod
    def label(row):
        return next(item for item in row.childItems() if item.objectName() == 'formLabel')

    def test_the_label_stands_on_the_line_of_the_field_words(self):
        named = self.rows(420)
        row, field = named['beside'], named['besideField']
        self.assertFalse(row.property('stacked'))
        self.assertAlmostEqual(baseline(self.label(row)), baseline(field), delta=0.01)
        # a field that gives no baseline: the line a field of its height puts its words on (TextField's rule)
        plain = named['plain']
        self.assertAlmostEqual(baseline(self.label(plain)) - plain.mapToScene(QPointF(0, 0)).y(),
                               baseline(field) - row.mapToScene(QPointF(0, 0)).y(), delta=0.01)

    def test_narrow_the_field_goes_under_its_label(self):
        named = self.rows(150)
        row, field = named['beside'], named['besideField']
        self.assertTrue(row.property('stacked'))
        label = self.label(row)
        self.assertGreaterEqual(field.mapToScene(QPointF(0, 0)).y(), label.mapToScene(QPointF(0, label.height())).y())
        self.assertAlmostEqual(field.mapToScene(QPointF(0, 0)).x(), label.mapToScene(QPointF(0, 0)).x(), delta=0.01)


if __name__ == '__main__':
    unittest.main()
