# SPDX-License-Identifier: GPL-3.0-or-later
"""The row of a job in the status bar: the bar stands one step after the job's words.

Daniel 27/11/2026 on Meridiana («Anteprima della relazione pagina 1 di 26», a wide gap, the bar, «81 %»: «dovrebbe
essere molto minore tra il testo di caricamento e la barra, come fanno altri caricamenti»): the phase had a fixed
column of ControlMetrics.workPhase (200 px). In line the phase is now as wide as its words, the digits of a count at
their widest, up to that measure; the bar comes a Theme.space.S after the words of every job, with a phase or
without, short or long, and a count that runs does not move it. The same rule as Meridiana's WorkRow."""
import unittest

import _setup
from PySide6.QtCore import Q_ARG, QMetaObject, QObject, QPointF
from PySide6.QtTest import QTest

from ._surface_probe import scene

Space = _setup.shared('gui.casa.style.design').Space

SOURCE = '''import QtQuick; import Casa.Controls as C
Item { id: r; width: 900; height: 80
  property var job: ({id: 1, title: "Report preview", phase: "page 1 of 26", percent: "4 %", determinate: true, fraction: 0.04})
  function progress(done, total, phase) {
    job = {id: 1, title: "Report preview", phase: phase, determinate: total > 0, fraction: total > 0 ? done / total : 0,
           percent: total > 0 ? Math.round(100 * done / total) + " %" : ""}
  }
  C.WorkRow { objectName: "row"; width: parent.width; inline: true; named: true; row: r.job }
}'''


class WordsAndBar(unittest.TestCase):
    def test_the_bar_stands_one_step_after_the_words_of_every_job(self):
        view, root, _engine, _component = scene(SOURCE)
        self.addCleanup(view.close)

        def part(name):
            return root.findChild(QObject, name)

        lefts = {}
        long = ('reading the file, with more processes together, then the roofs, the obstacles, the inner floors '
                'and the ground')
        for done, total, phase in ((1, 26, 'page 1 of 26'), (21, 26, 'page 21 of 26'), (3, 0, 'reading'),
                                   (5, 26, ''), (7, 26, long)):
            with self.subTest(phase=phase, total=total):
                QMetaObject.invokeMethod(root, 'progress', Q_ARG('QVariant', done), Q_ARG('QVariant', total),
                                         Q_ARG('QVariant', phase))
                QTest.qWait(80)             # a frame: the row is laid out again when it is drawn
                words = part('statusProgressPhase')
                if not words.isVisible():
                    words = part('statusProgressText')
                bar = part('statusProgressBar')
                left = bar.mapToScene(QPointF(0, 0)).x()
                # the bar one step after the words' own box, and the box no wider than the words: the digits of a
                # count are kept at their widest, a few pixels, where the fixed column left more than a hundred
                self.assertAlmostEqual(left - words.mapToScene(QPointF(words.width(), 0)).x(), Space.S, delta=1)
                self.assertLessEqual(words.width() - min(words.property('contentWidth'), words.width()), 12)
                lefts[phase] = round(left)
        self.assertEqual(lefts['page 1 of 26'], lefts['page 21 of 26'], 'a count that runs does not move the bar')


if __name__ == '__main__':
    unittest.main()
