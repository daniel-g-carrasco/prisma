#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Branch openings and scrolling of the kit's DataTable and Tree, from the press to the changed frame.

Daniel 18/12/2026: «tutte queste azioni devono essere ultra rapide e quasi istantanee». From the gesture to its
frame the aim is 16 to 33 ms, never above 50 ms: every first opening, reopening and closing of a branch of 10 to 600
children in a table with immediate rows (the hosts' tables, rowMotion: false) and in a tree, and the wheel and
touchpad gestures of bench_table.scroll_frames on a table with every entry open.

Offscreen by default, the platform of the run otherwise (QT_QPA_PLATFORM and the renderer stay as given).
    python tools/bench_branches.py [--sizes 10 50 100 300 600] [--repeat 3] [--json out.json]
Exit 1 when a gesture is over the budget, every outlier listed.
"""
import argparse
import json
import os
import platform
import sys
import time
from itertools import pairwise
from pathlib import Path

TARGET_MS, CEILING_MS = 33, 50
SIZES = (10, 50, 100, 300, 600)
TEMPLATE = Path(__file__).resolve().parents[1]

TREE = """
import QtQuick
import Casa.Controls as C
C.Tree {
    width: 420; height: 940
    required property var fixtureModel
    required property var fixtureColumns
    required property var fixtureState
    readonly property bool rasterReady: true
    rowMotion: false
}
"""


def changed_frame(window, point, changed, timeout=3000, motion_ms=240):
    """Post a real press and release at `point`; the time to the frameSwapped of the first frame prepared after
    `changed()` holds, and the longest interval between the frames that follow it for `motion_ms`: the arrow turning
    and the branch drawn (TreeBranch.Motion) must not cost frames either. Both events go through Qt's queue: a
    synchronous click can wait on the render thread."""
    from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QPointF, Qt, QTimer
    from PySide6.QtGui import QMouseEvent
    state = {'start': None, 'ready': False, 'stop': None, 'frames': []}
    loop = QEventLoop()

    def animated():
        if state['start'] is not None and changed():
            state['ready'] = True

    def swapped():
        if not state['ready']:
            return
        now = time.perf_counter()
        if state['stop'] is None:
            state['stop'] = now
            QTimer.singleShot(motion_ms, loop.quit)
        state['frames'].append(now)

    window.afterAnimating.connect(animated)
    window.frameSwapped.connect(swapped, Qt.ConnectionType.DirectConnection)
    try:
        state['start'] = time.perf_counter()
        for kind, buttons in ((QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton),
                              (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton)):
            QCoreApplication.postEvent(window, QMouseEvent(kind, QPointF(point), window.mapToGlobal(QPointF(point)),
                                                           Qt.MouseButton.LeftButton, buttons,
                                                           Qt.KeyboardModifier.NoModifier))
        window.update()
        QTimer.singleShot(timeout, lambda: state['stop'] is None and loop.quit())
        loop.exec()
    finally:
        window.afterAnimating.disconnect(animated)
        window.frameSwapped.disconnect(swapped)
    if state['stop'] is None:
        raise RuntimeError('No changed frame after the press')
    frames = state['frames']
    gaps = [(b - a) * 1000 for a, b in pairwise(frames)]
    return {'ms': round((state['stop'] - state['start']) * 1000, 2), 'motion_frames': len(gaps),
            'motion_max': round(max(gaps, default=0), 2)}


def settle(scene, ms=150):
    from PySide6.QtCore import QEventLoop, QTimer
    scene.wait()
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def table_openings(sizes, repeat):
    from casa.table_fixtures import TableScene
    from PySide6.QtCore import QObject
    from PySide6.QtQml import QQmlExpression, qmlContext
    scene = TableScene(False)
    samples = []
    try:
        root, model, window = scene.root, scene.model, scene.window
        # the hosts' tables: rows immediate, the arrow and the branch turning (turnMotion, on unless less motion)
        root.setProperty('rowMotion', False)
        root.setProperty('reducedMotion', False)
        window.resize(1540, 960)
        for i, size in enumerate(sizes, start=1):
            model.children[f'e:{i}'] = [f'e:{i}/m:{j}' for j in range(size)]
        scene.call('jump', 0)
        settle(scene)
        viewport = root.findChild(QObject, 'dataViewport')
        where = QQmlExpression(qmlContext(viewport), viewport, """(function(r) {
            const c = itemAtCell(Qt.point(0, r)); return c ? c.mapToItem(null, c.stemX, c.expanderMiddle) : null })""")
        arrow, _ = where.evaluate()
        for i, size in enumerate(sizes, start=1):
            for attempt in range(repeat):
                for action in ('open', 'close'):
                    before = model.rowCount()
                    point = arrow.call([model.rowForKey(f'e:{i}')]).toVariant()
                    timed = changed_frame(window, point, lambda b=before: viewport.property('rows') != b)
                    samples.append(dict(timed, view='table', size=size, action=action,
                                        first=attempt == 0, delta=model.rowCount() - before))
                    settle(scene)
    finally:
        scene.close()
    return samples


def tree_openings(sizes, repeat):
    from casa.table_fixtures import TableScene
    from PySide6.QtCore import QObject, QPointF
    scene = TableScene(False, TREE)
    samples = []
    try:
        tree, window = scene.root, scene.window
        window.resize(420, 940)
        tree.setProperty('model', [{'id': f'c{size}', 'text': f'Category of {size}', 'amount': '1.234,56',
                                    'children': [{'id': f'c{size}/{j}', 'text': f'Leaf {j} of {size}', 'amount': f'{j},00'}
                                                 for j in range(size)]} for size in sizes])
        settle(scene)
        view = tree.findChild(QObject, 'surfaceScroll')
        for size in sizes:
            for attempt in range(repeat):
                for action in ('open', 'close'):
                    rows = tree.property('flattened')
                    rows = rows.toVariant() if hasattr(rows, 'toVariant') else rows
                    index = next(i for i, row in enumerate(rows) if row['node']['id'] == f'c{size}')
                    row = next(item for item in view.property('contentItem').childItems()
                               if item.property('index') == index and item.isVisible())
                    box = row.property('contentItem').childItems()[0]
                    point = box.mapToScene(QPointF(box.width() / 2, box.height() / 2))
                    before = tree.property('count')
                    timed = changed_frame(window, point, lambda b=before: tree.property('count') != b)
                    samples.append(dict(timed, view='tree', size=size, action=action,
                                        first=attempt == 0, delta=tree.property('count') - before))
                    settle(scene)
    finally:
        scene.close()
    return samples


def scrolling():
    from bench_table import scroll_frames
    from casa.table_fixtures import TableScene
    from PySide6.QtCore import QObject
    scene = TableScene(False)
    try:
        scene.root.setProperty('rowMotion', False)
        scene.window.resize(1540, 960)
        scene.model.reset_rows(expanded=True)
        scene.call('jump', 0)
        settle(scene)
        return scroll_frames(scene.window, scene.root.findChild(QObject, 'dataViewport'))
    finally:
        scene.close()


def failures(samples, scroll):
    """Every gesture over the ceiling, every one over the target, and the scrolling budget of bench_table."""
    from bench_table import scroll_failures
    out = [f"{s['view']} {s['size']} {s['action']}{' (first)' if s['first'] else ''}: {s['ms']} ms,"
           f" motion frames up to {s['motion_max']} ms"
           for s in samples if s['ms'] > TARGET_MS or s['motion_max'] > TARGET_MS or not s['delta']]
    return out + (scroll_failures(scroll) if scroll else [])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--sizes', type=int, nargs='+', default=list(SIZES))
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--no-scroll', action='store_true')
    parser.add_argument('--json', type=Path)
    args = parser.parse_args(argv)
    sys.path[:0] = [str(TEMPLATE / 'tests'), str(TEMPLATE / 'tools')]
    import _setup  # noqa: F401  (isolated folders and the platform, before Qt)
    from casa._surface_probe import APP
    samples = table_openings(args.sizes, args.repeat) + tree_openings(args.sizes, args.repeat)
    scroll = {} if args.no_scroll else scrolling()
    failed = failures(samples, scroll)
    report = {'target_ms': TARGET_MS, 'ceiling_ms': CEILING_MS, 'machine': platform.platform(),
              'qpa': APP.platformName(), 'renderer': os.environ.get('QSG_RHI_BACKEND', ''),
              'samples': samples, 'scroll': scroll, 'failures': failed}
    for s in samples:
        print(f"{s['view']:5} {s['size']:4} {s['action']:5} {'first' if s['first'] else 'again':5} {s['ms']:8.2f} ms"
              f"  motion {s['motion_frames']:2} frames, max {s['motion_max']:6.2f} ms")
    for name, row in scroll.items():
        print(f"{name:8} median {row['median']:.2f} p95 {row['p95']:.2f} max {row['max']:.2f} ms")
    if args.json:
        args.json.write_text(json.dumps(report, indent=1) + '\n', encoding='utf8')
    for line in failed:
        print('over budget:', line)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
