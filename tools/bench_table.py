#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Repeatable synthetic Quick table measurements in fresh isolated processes."""
import argparse
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import time
from itertools import pairwise
from pathlib import Path

LIMITS = {'scroll': 20, 'page': 90, 'expand_all': 150, 'collapse_bottom': 200,
          'search': 150, 'sort': 300, 'whole_text': 150}
# Daniel, 18/11/2026: 450 MB for the whole process. 300 MB stays a goal.
MEMORY_LIMIT = 450_000_000
TEMPLATE = Path(__file__).resolve().parents[1]
GATE_LOGS = 'qt.scenegraph.time.renderloop=true;qt.scenegraph.general=true;qt.rhi.general=true'


def sort_order(iteration):
    return ('none', 'ascending', 'descending')[iteration % 3]


def scroll_order(run):
    return ['scroll', 'page'] if run % 2 == 0 else ['page', 'scroll']


def summarize(values):
    ordered = sorted(values)
    return {'samples': len(values), 'median': statistics.median(values),
            'p95': ordered[max(0, math.ceil(len(ordered)*.95)-1)], 'max': max(values)}


def frame_budget(intervals):
    return {str(hz): {'period_ms': 1000/hz, 'intervals': len(intervals),
                      'over_one_period': sum(ms > 1000/hz for ms in intervals),
                      'over_two_periods': sum(ms > 2000/hz for ms in intervals)}
            for hz in (60, 120)}


def opening_frames(window, viewport):
    """Time the real press, the first swap and the decorative turn on a collapsed, settled bill."""
    from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, Qt, QTimer
    from PySide6.QtQml import QQmlExpression, qmlContext
    from PySide6.QtGui import QMouseEvent

    probe = QQmlExpression(qmlContext(viewport), viewport, """
        (function() {
            for (let r = topRow; r <= bottomRow; ++r) {
                const c = itemAtCell(Qt.point(0, r))
                if (c?.hasExpander && !c.expanded)
                    return c.mapToItem(null, c.stemX, c.expanderMiddle)
            }
            return null
        })()
    """)
    point, _ = probe.evaluate()
    if probe.hasError() or point is None:
        raise RuntimeError('No closed item in the benchmark viewport')
    before = viewport.property('rows')
    frames = []
    loop = QEventLoop()

    def swapped():
        frames.append(time.perf_counter())

    window.frameSwapped.connect(swapped, Qt.ConnectionType.DirectConnection)
    try:
        frames.append(time.perf_counter())
        # Queue both events through Qt's dispatcher. The synchronous QtTest
        # mouse helper can wait for a render thread that itself needs Python.
        for kind, buttons in ((QEvent.MouseButtonPress, Qt.LeftButton), (QEvent.MouseButtonRelease, Qt.NoButton)):
            event = QMouseEvent(kind, point, window.mapToGlobal(point), Qt.LeftButton, buttons, Qt.NoModifier)
            QCoreApplication.postEvent(window, event)
        QTimer.singleShot(240, loop.quit)
        loop.exec()
    finally:
        window.frameSwapped.disconnect(swapped)
    added = viewport.property('rows') - before
    if len(frames) < 3 or added < 1:
        raise RuntimeError(f'Opening did not render: {added} rows, {len(frames)-1} frames')
    intervals = [(b-a)*1000 for a, b in pairwise(frames)]
    return dict(summarize(intervals), first_ms=intervals[0], over16=sum(t > 16 for t in intervals), added=added)


def horizontal_frames(window, viewport, columns, settle):
    """Drive the first column out of view and back on fractional device pixels."""
    original = columns.capture()
    try:
        # Even the widest screen must recycle column zero on the outward pass.
        columns.resize('description', viewport.width() + 200)
        viewport.setProperty('contentX', 0)
        settle()
        return scroll_frames(window, viewport, span=columns.items[0]['width'] + 12)
    finally:
        viewport.setProperty('contentX', 0)
        columns.restore(original)
        settle()


def scroll_frames(window, viewport, *, span=0):
    """Drive wheel/touchpad gestures, or a deterministic, reversible horizontal sweep."""
    from PySide6.QtCore import QCoreApplication, QEventLoop, QPoint, Qt, QTimer
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtQml import QQmlExpression, qmlContext

    probe = QQmlExpression(qmlContext(viewport), viewport, """
        (function() {
            const result = []
            for (let r = topRow; r <= bottomRow; ++r) {
                const c = itemAtCell(Qt.point(0, r))
                if (!c || c.kind !== 0 || !c.depth) continue
                const b = c.children.find(x => x.item?.objectName === "treeBranch")?.item
                const image = b?.children[0]?.item?.children[0]
                const ready = !!b && b.visible && b.revealed === 1 && (!image || image.status === undefined || image.status === 1)
                result.push([r, ready, b?.last, image?.source?.toString() || ""])
            }
            return result
        })()
    """)
    if span:
        probe = QQmlExpression(qmlContext(viewport), viewport, """
            (function() {
                const result = []
                for (let r = topRow; r <= bottomRow; ++r) {
                    const c = itemAtCell(Qt.point(0, r))
                    if (!c?.hasExpander || c.pooled || c.row !== r) continue
                    const arrow = c.children.find(x => x.item?.open !== undefined)?.item
                    const image = arrow?.children[0]?.children[0]
                    if (image)
                        result.push([r, image.mapToItem(null, image.width/2, image.height/2).y])
                    else result.push([r, null])
                }
                return result
            })()
        """)
    axis = 'contentX' if span else 'contentY'
    scale = window.devicePixelRatio()
    centres = {}
    point = viewport.mapToScene(viewport.boundingRect().center())
    stamp = int(time.monotonic() * 1000)

    def measure(pad, reverse=False):
        loop = QEventLoop()
        deadline = QTimer()
        deadline.setSingleShot(True)
        deadline.timeout.connect(loop.quit)
        frames, snapshots = [], []
        start = viewport.property(axis)

        def send(phase):
            nonlocal stamp
            stamp += 16
            delta = -13 if phase == Qt.ScrollUpdate else 0
            event = QWheelEvent(point, window.mapToGlobal(point), QPoint(0, delta),
                                QPoint(0, delta * 8 if pad else -120), Qt.NoButton, Qt.NoModifier,
                                phase, False, Qt.MouseEventSynthesizedBySystem if pad else Qt.MouseEventNotSynthesized)
            event.setTimestamp(stamp)
            QCoreApplication.sendEvent(window, event)

        def snapshot():
            if not deadline.isActive():
                return
            value, _ = probe.evaluate()
            if probe.hasError():
                loop.quit()
                return
            snapshots.append(value.toVariant())

        def swapped():
            frames.append(time.perf_counter())

        ticks = 0

        def advance():
            nonlocal ticks
            ticks += 1
            if ticks > 40:
                loop.quit()
                return
            if span:
                # The last half-pixel of a kinetic scroll must be observed
                # in both directions, including after delegate reuse.
                step = 40 - ticks if reverse else ticks
                offset = step / (4 * scale) if step <= 8 else 2 / scale + (span - 2 / scale) * (step - 8) / 32
                viewport.setProperty(axis, offset)
            else:
                send(Qt.ScrollUpdate if pad else Qt.NoScrollPhase)
            window.update()

        if pad:
            send(Qt.ScrollBegin)
        timer = QTimer()
        timer.setTimerType(Qt.PreciseTimer)
        timer.timeout.connect(advance)
        window.afterAnimating.connect(snapshot)
        window.frameSwapped.connect(swapped, Qt.ConnectionType.DirectConnection)
        timer.start(16)
        deadline.start(8000)
        window.update()
        loop.exec()
        deadline.stop()
        timer.stop()
        window.afterAnimating.disconnect(snapshot)
        window.frameSwapped.disconnect(swapped)
        if pad:
            send(Qt.ScrollEnd)
        if probe.hasError() or ticks < 41 or len(frames) < 2:
            raise RuntimeError(probe.error().toString() if probe.hasError() else f'Incomplete scroll: {ticks} ticks, {len(frames)} frames')
        intervals = [(b - a) * 1000 for a, b in pairwise(frames)]
        distance = viewport.property(axis) - start
        result = dict(summarize(intervals), over16=sum(t > 16 for t in intervals),
                      pixels=-distance if reverse else distance)
        if span:
            arrows = jumps = 0
            maximum = 0
            for sample in snapshots:
                for row, y in sample:
                    if y is None:
                        jumps += 1
                        continue
                    arrows += 1
                    error = abs(y - centres.setdefault(row, y)) * scale
                    maximum = max(maximum, error)
                    jumps += error > .01
            return dict(result, arrows=arrows, jumps=jumps, max_dy_px=maximum)
        previous = {}
        flashes = redraws = leaves = 0
        for sample in snapshots:
            current = {}
            for row, ready, last, source in sample:
                leaves += 1
                current[row] = last, source
                flashes += int(not ready or row in previous and previous[row][0] != last)
                redraws += int(row in previous and previous[row][1] != source)
            previous = current
        return dict(result, leaves=leaves, flashes=flashes, redraws=redraws)
    if span:
        return {'right': measure(False), 'left': measure(False, reverse=True)}
    return {'wheel': measure(False), 'touchpad': measure(True)}


def scroll_failures(results):
    """Aim for 16 ms. Require p95 <= 33 ms, maximum <= 50 ms and no unstable visible branches."""
    return [f'{name}: {row}' for name, row in results.items()
            if row['p95'] > 33 or row['max'] > 50
            or name != 'opening' and row['pixels'] <= 0
            or name in ('right', 'left') and (row['jumps'] or not row['arrows'])
            or name in ('wheel', 'touchpad') and (row['flashes'] or row['redraws'] or not row['leaves'])]


def private_bytes():
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
                 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
                 'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL('psapi', use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        return counters.PrivateUsage
    lines = Path('/proc/self/smaps_rollup').read_text().splitlines()
    return sum(int(line.split()[1])*1024 for line in lines if line.startswith(('Private_Clean:', 'Private_Dirty:')))


def worker(args):
    if args.show and 'MERIDIANA_TEST_SCREEN' not in os.environ:
        raise RuntimeError('Set MERIDIANA_TEST_SCREEN to a secondary screen for visible tests')
    # Even the child imports the real bootstrap before Qt. Hardware runs retain
    # the explicitly authorized QPA, while ordinary runs always stay offscreen.
    qpa = os.environ.get('QT_QPA_PLATFORM', '' if args.show else 'offscreen')
    template = args.template.resolve()
    sys.path.insert(0, str(template / 'tests'))
    import _setup
    # Use the same synthetic data and test scene for the reference and candidates.
    sys.path.insert(0, str(TEMPLATE / 'tests'))
    if args.show:
        if qpa:
            os.environ['QT_QPA_PLATFORM'] = qpa
        else:
            os.environ.pop('QT_QPA_PLATFORM', None)
    from casa._fingerprints import fingerprint
    from casa._surface_probe import APP
    from casa.table_fixtures import TableScene
    from PySide6.QtCore import (
        QEventLoop,
        QObject,
        Qt,
        QTimer,
        Slot,
        qInstallMessageHandler,
        qVersion,
    )
    from PySide6.QtQml import QQmlProperty
    controls = _setup.shared('gui.casa.controls')
    memory_empty = private_bytes()
    warnings, polish, graphics = [], [], []
    def message(kind, context, text):
        if context.category and context.category.startswith('qt.scenegraph.time'):
            polish.append(text)
        elif context.category in ('qt.scenegraph.general', 'qt.rhi.general'):
            graphics.append(text)
            print(f'{context.category}: {text}', flush=True)
        elif kind.name in ('QtWarningMsg', 'QtCriticalMsg', 'QtFatalMsg'):
            warnings.append(text)
    previous = qInstallMessageHandler(message)
    scene = None
    try:
        if args.show:
            screen_index = int(os.environ['MERIDIANA_TEST_SCREEN'])
            screens = APP.screens()
            if not 0 <= screen_index < len(screens) or screens[screen_index] == APP.primaryScreen():
                raise RuntimeError('A secondary screen must be available before starting the benchmark')
        theme = None if args.edge_fades == 'baseline' else {'edgeFades': args.edge_fades}
        scene = TableScene(args.size == 'large', options=theme)
        actual = scene.window.rendererInterface().graphicsApi().name
        expected = {'software': 'Software', 'd3d11': 'Direct3D11', 'opengl': 'OpenGL'}[args.renderer]
        if actual != expected or (not args.show and APP.platformName() != 'offscreen'):
            raise RuntimeError(f'Backend mismatch: {actual}, {APP.platformName()}')
        if args.surface == 'diagnostic':
            # Deliberate external control: uncomposited same scene, same inputs.
            # No product switch or exception in Surface is introduced.
            raster_type = _setup.shared('gui.casa.surface').RasterSurface
            for item in scene.root.findChildren(raster_type):
                item.source = None
                item.setVisible(False)
            scene.call('uncompose')
        frames = []
        loop = QEventLoop()
        deadline = QTimer(loop)
        deadline.setSingleShot(True)
        frame_request = QTimer(loop)
        frame_request.setInterval(max(1, round(1000/scene.window.screen().refreshRate())))
        frame_request.timeout.connect(scene.window.update)
        timed_out = [False]
        def timeout():
            timed_out[0] = True
            loop.quit()
        deadline.timeout.connect(timeout)
        class FrameRecorder(QObject):
            @Slot()
            def swapped(self):
                frame = {'time': time.perf_counter(),
                         'ready': (args.surface == 'diagnostic' or scene.root.property('rasterReady')) and scene.root.property('restoreRow') < 0,
                         'busy': scene.root.property('extension').property('busy')}
                frames.append(frame)
                if loop.isRunning() and frame['ready'] and not frame['busy']:
                    loop.quit()
        recorder = FrameRecorder(loop)
        scene.window.frameSwapped.connect(recorder.swapped)
        gpu_times = []
        gpu_status = {'requested': args.gpu_timestamps, 'resource_available': False,
                      'timestamp_support': None, 'queries': 0}
        class GpuRecorder(QObject):
            @Slot()
            def rendered(self):
                # Run on the render thread. QRhi timestamps describe a previous
                # completed frame, not necessarily the current operation.
                from PySide6.QtGui import QRhi
                chain = scene.window.swapChain()
                gpu_status['queries'] += 1
                if chain is not None:
                    gpu_status['resource_available'] = True
                    rhi = scene.window.rhi()
                    if rhi is not None:
                        gpu_status['timestamp_support'] = rhi.isFeatureSupported(QRhi.Feature.Timestamps)
                    value = chain.currentFrameCommandBuffer().lastCompletedGpuTime()
                    if value > 0:
                        gpu_times.append(value*1000)
        gpu_recorder = GpuRecorder()
        if args.gpu_timestamps and args.renderer != 'software':
            scene.window.afterRendering.connect(gpu_recorder.rendered, Qt.ConnectionType.DirectConnection)
        viewport = scene.root.findChild(QObject, 'dataViewport')
        fade = scene.root.findChild(QObject, 'edgeFades')

        def surface_state():
            return {'viewport': [viewport.width(), viewport.height()],
                    'outer_layer': QQmlProperty(scene.root.property('clippingItem'), 'layer.enabled').read(),
                    'viewport_layer': QQmlProperty(viewport, 'layer.enabled').read(),
                    'dissolve_bands': fade.property('compact'), 'shadow': fade.property('undershoot'),
                    'overflow': [fade.property('above'), fade.property('below')]}

        memory_open = private_bytes()
        surface_open = surface_state()
        initial_columns = scene.columns.capture()
        samples = []

        def settle():
            start_frames = len(frames)
            timed_out[0] = False
            deadline.start(10000)
            frame_request.start()
            # Queue after pending model/layout notifications. A synchronous
            # update can be coalesced with the frame being finished already.
            QTimer.singleShot(0, scene.window.update)
            # Wait in the real Qt dispatcher, without charging a busy polling
            # loop to the product's CPU time. The final swapped frame must
            # contain the settled raster and completed row transition.
            loop.exec()
            frame_request.stop()
            deadline.stop()
            if timed_out[0] or len(frames) <= start_frames:
                raise RuntimeError(f'Timed out waiting for the final swapped frame: frames={len(frames)-start_frames}, '
                                   f'exposed={scene.window.isExposed()}, busy={scene.root.property("extension").property("busy")}, '
                                   f'restore={scene.root.property("restoreRow")}, '
                                   f'viewport={[(k, viewport.property(k)) for k in ("rows", "topRow", "bottomRow", "leftColumn", "rightColumn", "contentX", "contentY", "contentHeight")]}, '
                                   f'incubating={scene.engine.incubationController().incubatingObjectCount() if scene.engine.incubationController() else None}, warnings={warnings[-5:]}')
            if warnings:
                raise RuntimeError('\n'.join(warnings))

        def sample(name, action, warmup=False, prepare=None):
            if name not in ('scroll', 'page', 'whole_scroll', 'whole_page'):
                scene.root.setProperty('wholeText', False)
                scene.root.setProperty('highlight', '')
                settle()
            if prepare:
                prepare()
                settle()
            before_calls, before_frames = scene.model.calls, len(frames)
            before_polish = scene.root.property('polishCount')
            before_timing = len(polish)
            before_gpu = len(gpu_times)
            created, destroyed = scene.root.property('createdDelegates'), scene.root.property('destroyedDelegates')
            cpu = time.process_time()
            start = time.perf_counter()
            profiler = None
            if args.profile and not warmup:
                import cProfile
                profiler = cProfile.Profile()
                profiler.enable()
            action()
            action_ms = (time.perf_counter()-start)*1000
            settle()
            elapsed_ms = (time.perf_counter()-start)*1000
            cpu_ms = (time.process_time()-cpu)*1000
            if profiler:
                profiler.disable()
                args.output.mkdir(parents=True, exist_ok=True)
                profiler.dump_stats(str(args.output / f'{name}-{len(samples)}.prof'))
            result = {'operation': name, 'elapsed_ms': elapsed_ms,
                      'action_ms': action_ms,
                      'cpu_ms': cpu_ms,
                      'data_calls': scene.model.calls-before_calls,
                      'frameSwapped': len(frames)-before_frames,
                      'frame_times_ms': [(f['time']-start)*1000 for f in frames[before_frames:]],
                      'layout_changes': scene.root.property('polishCount')-before_polish,
                      'created_delegates': scene.root.property('createdDelegates')-created,
                      'destroyed_delegates': scene.root.property('destroyedDelegates')-destroyed,
                      'contentHeight': viewport.property('contentHeight'),
                      'delegates': scene.root.property('liveDelegates'), 'warmup': warmup}
            result['polish_ms'] = [int(value) for log in polish[before_timing:] for value in re.findall(r'polish=(\d+)', log)]
            result['scenegraph_ms'] = {stage: [int(value) for log in polish[before_timing:]
                for value in re.findall(stage+r'=(\d+)', log)] for stage in ('sync', 'render', 'swap')}
            times = result['frame_times_ms']
            result['response_intervals_ms'] = [b-a for a, b in zip([0]+times, times, strict=False)]
            result['frame_budget'] = frame_budget(result['response_intervals_ms'])
            result['gpu_completed_ms'] = gpu_times[before_gpu:]
            result['expanded_entries'] = len(scene.model.expanded)
            samples.append(result)
            print(f'{name}: {result["elapsed_ms"]:.3f} ms, {result["delegates"]} delegates, warmup={warmup}', flush=True)

        def jump_bottom():
            scene.call('jump', scene.model.rowCount()-1)

        def expand():
            scene.model.reset_rows(expanded=True)

        def collapse_bottom():
            scene.model.reset_rows(expanded=False)

        def search():
            scene.model.reset_rows(query='Entry e:1:')

        def clear_filter():
            scene.model.reset_rows(query='')

        counter = [0]
        sort_counter = [0]
        def sort():
            sort_counter[0] += 1
            scene.model.sortRows('number0', sort_order(sort_counter[0]))

        def prepare_branch(key, expanded):
            if (key in scene.model.expanded) != expanded:
                scene.model.toggle(key)
            scene.call('jump', 0)

        def highlight():
            scene.root.setProperty('highlight', '' if scene.root.property('highlight') else 'alpha')

        def resize():
            counter[0] += 1
            scene.columns.resize('description', 400 + counter[0] % 10*5)

        def copy():
            scene.call('copy', 'with_headers')

        def prepare_copy():
            scene.state.choose(scene.model.rowKey(max(0, viewport.property('topRow'))), 0)

        operations = [
            ('expand_all', expand, lambda: scene.model.reset_rows(expanded=False)),
            ('collapse_bottom', collapse_bottom, lambda: (expand(), settle(), jump_bottom())),
            ('search', search, jump_bottom),
            ('clear_filter', clear_filter, search), ('sort', sort, None), ('resize', resize, None),
            ('open_single', lambda: scene.model.toggle('e:1'), lambda: prepare_branch('e:1', False)),
            ('close_single', lambda: scene.model.toggle('e:1'), lambda: prepare_branch('e:1', True)),
            ('open_300', lambda: scene.model.toggle('e:0'), lambda: prepare_branch('e:0', False)),
            ('close_300', lambda: scene.model.toggle('e:0'), lambda: prepare_branch('e:0', True)),
            ('whole_text', lambda: scene.root.setProperty('wholeText', True), lambda: scene.root.setProperty('wholeText', False)),
            ('compact_text', lambda: scene.root.setProperty('wholeText', False), lambda: scene.root.setProperty('wholeText', True)),
            ('highlight', highlight, None), ('copy', copy, prepare_copy)]
        sample('warmup', lambda: scene.call('scrollBy', 28), True)
        scene.root.setProperty('reducedMotion', False)
        for name, action, prepare in operations:
            if scene.model.query:
                clear_filter()
                settle()
            sample(name, action, True, prepare)
        for _ in range(5):
            rotated = operations[args.run % len(operations):] + operations[:args.run % len(operations)]
            for name, action, prepare in rotated:
                if name != 'clear_filter' and scene.model.query:
                    clear_filter()
                    settle()
                sample(name, action, prepare=prepare)
        scene.root.setProperty('wholeText', False)
        scrolling_frames = {}
        if args.size == 'large' and args.surface == 'active':
            scene.model.reset_rows(query='', expanded=False, order='none')
            scene.call('jump', 0)
            settle()
            scrolling_frames.update(horizontal_frames(scene.window, viewport, scene.columns, settle))
            scrolling_frames['opening'] = opening_frames(scene.window, viewport)
        scene.model.reset_rows(query='', expanded=True)
        scene.call('jump', 0)
        settle()
        if scrolling_frames:
            scrolling_frames.update(scroll_frames(scene.window, viewport))
        memory_all = private_bytes()
        surface_all = surface_state()
        scrolling = {'scroll': lambda: scene.call('scrollBy', 3*28),
                     'page': lambda: scene.call('scrollBy', viewport.height()-28)}
        for name in scroll_order(args.run):
            scene.call('jump', 0)
            settle()
            for _ in range(40):
                sample(name, scrolling[name])
        scene.root.setProperty('wholeText', True)
        settle()
        for name in scroll_order(args.run):
            scene.call('jump', 0)
            settle()
            for _ in range(40 if name == 'scroll' else 5):
                sample('whole_'+name, scrolling[name])
        memory_end = private_bytes()
        measured = [row for row in samples if not row['warmup']]
        summary = {name: summarize([r['elapsed_ms'] for r in measured if r['operation'] == name])
                   for name in {r['operation'] for r in measured}}
        report = {'status': 'measured', 'size': args.size, 'entries': scene.model.entries,
                  'expanded_rows': scene.model.rowCount(), 'surface': args.surface, 'run': args.run,
                  'edge_fades': args.edge_fades, 'graphics': graphics, 'columns': scene.model.columnCount(),
                  'surface_state': {'open': surface_open, 'all': surface_all},
                  'machine': platform.platform(), 'processor': platform.processor(), 'qt': qVersion(),
                  'python': sys.version, 'renderer': actual, 'qpa': APP.platformName(),
                  'cpu_count': os.cpu_count(), 'pid': os.getpid(),
                  'clock': 'Wall clock to final frameSwapped; process_time CPU; waits use QEventLoop without busy polling.',
                  'window': [1280, 800], 'font': scene.root.property('font').toString(),
                  'initial_columns': initial_columns,
                  'dpr': scene.window.effectiveDevicePixelRatio(), 'seed': 731,
                  'screen': scene.window.screen().name(), 'refresh_hz': scene.window.screen().refreshRate(),
                  'geometry': scene.window.geometry().getRect(),
                  'gpu_note': 'Optional QRhi delayed completed GPU timestamps (ms), no action attribution; CPU is process time. Empty means unavailable/disabled.',
                  'gpu_status': gpu_status,
                  'frame_note': 'First interval starts at action dispatch (response lower bound); subsequent intervals are frameSwapped gaps. Idle preparation excluded. 60/120 Hz budgets are hypothetical on other refresh rates.',
                  'memory': {'empty': memory_empty, 'open': memory_open, 'all': memory_all, 'end': memory_end},
                  'scroll_frames': scrolling_frames, 'samples': samples, 'summary': summary, 'polish_log': polish,
                  'polish_note': 'Raw Qt renderloop timing messages; layout_changes counts TableView layoutChanged, not CPU polish.',
                  'controls': str(Path(controls.__file__).parent)}
        code = Path(controls.__file__).parent
        report['source_sha256'] = {p.relative_to(code).as_posix(): fingerprint(p.read_bytes())
                                   for p in sorted(code.rglob('*')) if p.is_file() and p.suffix in ('.py', '.qml') and '__pycache__' not in p.parts}
        report['benchmark_sha256'] = fingerprint(Path(__file__).read_bytes())
        fixture = TEMPLATE / 'tests/casa'
        report['fixture_sha256'] = {name: fingerprint((fixture/name).read_bytes())
                                    for name in ('table_fixtures.py', 'table_scene.qml')}
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / 'result.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
        return 0
    finally:
        if scene:
            # Queued frame notifications must not outlive the QML tree.
            if 'recorder' in locals():
                scene.window.frameSwapped.disconnect(recorder.swapped)
                from shiboken6 import delete
                delete(recorder)
            if 'gpu_recorder' in locals() and args.gpu_timestamps and args.renderer != 'software':
                scene.window.afterRendering.disconnect(gpu_recorder.rendered)
            scene.close()
        qInstallMessageHandler(previous)


def validate_gate_run(row, size, mode):
    if (row['renderer'], row['qpa'], row['dpr']) != ('Direct3D11', 'windows', 2.5):
        raise ValueError('The GPU gate requires Windows D3D11 at DPR 2.5')
    dimensions = {'small': (600, 1500, 21), 'large': (20000, 50000, 21)}
    if (row['entries'], row['expanded_rows'], row['columns']) != dimensions[size]:
        raise ValueError('Unexpected fixture size')
    graphics = row['graphics']
    adapter = next((a for a, b in pairwise(graphics) if b.strip() == 'using this adapter'), '')
    flags = re.search(r'flags (0x[0-9a-f]+)\)', adapter, re.IGNORECASE)
    if not flags or int(flags[1], 16) & 2 or 'vendor 0x1414' in adapter.lower():
        raise ValueError(f'No physical D3D11 adapter identified: {adapter}')
    for state in row['surface_state'].values():
        if not state['outer_layer'] or state['viewport'] != [1280, 768] or max(state['overflow']) <= 0:
            raise ValueError(f'The active surface must have a 1280 × 768 viewport with overflow: {state}')
        expected = {'baseline': (True, False, False), 'dissolve': (False, True, False),
                    'shadow': (False, False, True)}[mode]
        actual = (state['viewport_layer'], bool(state['dissolve_bands']), bool(state['shadow']))
        if actual != expected:
            raise ValueError(f'Unexpected edge composition for {mode}: {state}')
    return (row['screen'], row['refresh_hz'], tuple(row['geometry']), row['qt'], row['python'], adapter)


def assess_gate(rows):
    memory = [row['memory'] for row in rows]
    samples = [s for row in rows for s in row['samples'] if not s['warmup']]
    times = {name: summarize([s['elapsed_ms'] for s in samples if s['operation'] == name])
             for name in LIMITS}
    failures = [f'{name} median {times[name]["median"]:.3f} > {limit} ms'
                for name, limit in LIMITS.items() if times[name]['median'] > limit]
    if times['scroll']['p95'] > 35:
        failures.append(f'scroll p95 {times["scroll"]["p95"]:.3f} > 35 ms')
    for row in rows:
        failures.extend(scroll_failures(row['scroll_frames']))
    worst = max(m['all'] for m in memory)
    if worst > MEMORY_LIMIT:
        failures.append(f'private bytes {worst} > {MEMORY_LIMIT}')
    return {'memory': memory, 'timings': times, 'failures': failures,
            'pids': [row['pid'] for row in rows], 'evidence': [row['evidence'] for row in rows]}


def run_gate(args):
    reference = args.gate_reference.resolve()
    if not (reference / 'tests/casa/table_scene.qml').is_file() or reference == TEMPLATE:
        raise ValueError('Pass a separate T1 template export to --gate-reference')
    output = args.output.resolve()
    output.mkdir(parents=True)
    variants = {'baseline': reference, 'dissolve': TEMPLATE, 'shadow': TEMPLATE}
    env = dict(os.environ, QT_QPA_PLATFORM='windows', QT_QUICK_BACKEND='rhi', QSG_RHI_BACKEND='d3d11',
               QT_LOGGING_RULES=GATE_LOGS)
    sizes = ('small', 'large')
    groups = {(size, mode): [] for size in sizes for mode in variants}
    errors, environments = [], set()

    def measure(parent, size, mode, turn):
        target = output / parent / f'{turn}-{size}-{mode}'
        target.mkdir(parents=True)
        command = [sys.executable, __file__, '--synthetic', '--worker', '--renderer', 'd3d11', '--show',
                   '--size', size, '--run', str(turn), '--edge-fades', mode, '--template',
                   str(variants[mode]), '--output', str(target)]
        (target / 'command.json').write_text(json.dumps(command, indent=2) + '\n', encoding='utf8')
        try:
            with (target / 'process.log').open('wb') as log:
                subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=240, check=True)
            row = json.loads((target / 'result.json').read_text(encoding='utf8'))
            environments.add(validate_gate_run(row, size, mode))
            row['evidence'] = str(target)
            if parent == 'measured':
                groups[size, mode].append(row)
            print(target.name, row['pid'], row['memory'], flush=True)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            errors.append(f'{target}: {error}')
            print(errors[-1], flush=True)

    for mode in variants:
        measure('warmup', 'large', mode, 0)
    for turn in range(3):
        order = list(variants) if turn % 2 == 0 else list(reversed(variants))
        for size in sizes:
            for mode in order:
                measure('measured', size, mode, turn)
    if len(environments) != 1:
        errors.append(f'Expected identical hardware and viewport placement, got {environments}')
    summary = {}
    for (size, mode), rows in groups.items():
        if len(rows) != 3 or len({row['pid'] for row in rows}) != 3:
            errors.append(f'{size}/{mode}: expected three fresh processes')
        elif rows:
            summary[f'{size}/{mode}'] = assess_gate(rows)
    failed = errors or any(entry['failures'] for key, entry in summary.items() if not key.endswith('/baseline'))
    result = {'status': 'fail' if failed else 'pass', 'cases': summary, 'errors': errors,
              'environments': sorted(environments)}
    (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(result['status'], output / 'result.json', flush=True)
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--synthetic', action='store_true', required=True)
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--renderer', choices=('software', 'd3d11', 'opengl'), default='software')
    parser.add_argument('--output', type=Path, default=Path('build/k3/bench'))
    parser.add_argument('--show', action='store_true')
    parser.add_argument('--edge-fades', choices=('baseline', 'dissolve', 'shadow'), default='shadow')
    parser.add_argument('--gate-reference', type=Path, help='Run the D3D11 gate against a separate T1 template export')
    parser.add_argument('--template', type=Path, default=TEMPLATE, help=argparse.SUPPRESS)
    parser.add_argument('--profile', action='store_true', help='Write per-operation cProfile data (not for acceptance timing)')
    parser.add_argument('--gpu-timestamps', action='store_true', help='Collect delayed QRhi GPU durations separately from CPU')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--size', choices=('small', 'large'), default='small', help=argparse.SUPPRESS)
    parser.add_argument('--surface', choices=('active', 'diagnostic'), default='active', help=argparse.SUPPRESS)
    parser.add_argument('--run', type=int, default=0, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error('--runs must be positive')
    if args.renderer != 'software' and not args.show:
        parser.error('hardware requires explicit --show and authorization from Daniel')
    if args.worker:
        return worker(args)
    if args.gate_reference:
        if (args.renderer != 'd3d11' or not args.show or args.runs != 3
                or os.environ.get('MERIDIANA_TEST_SCREEN') != '1'):
            parser.error('The gate requires --renderer d3d11 --show, three runs and MERIDIANA_TEST_SCREEN=1')
        return run_gate(args)
    reports, errors = [], []
    args.output.mkdir(parents=True, exist_ok=True)
    for run in range(args.run, args.run+args.runs):
        variants = [('small', 'active'), ('large', 'active'), ('small', 'diagnostic'), ('large', 'diagnostic')]
        variants = variants[run % 4:] + variants[:run % 4]
        for size, surface in variants:
            output = args.output / f'{size}-{surface}-{run}'
            output.mkdir(parents=True, exist_ok=True)
            command = [sys.executable, __file__, '--synthetic', '--worker', '--renderer', args.renderer,
                       '--size', size, '--surface', surface, '--run', str(run), '--output', str(output),
                       '--edge-fades', args.edge_fades]
            if args.show:
                command.append('--show')
            if args.profile:
                command.append('--profile')
            if args.gpu_timestamps:
                command.append('--gpu-timestamps')
            env = dict(os.environ, QT_QUICK_BACKEND='software' if args.renderer == 'software' else 'rhi',
                       QSG_RHI_BACKEND='null' if args.renderer == 'software' else args.renderer,
                       QT_LOGGING_RULES=GATE_LOGS)
            if args.gpu_timestamps:
                env['CASA_BENCH_GPU'] = '1'
            if not args.show:
                env['QT_QPA_PLATFORM'] = 'offscreen'
            try:
                result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=240, check=False)
                (output / 'process.log').write_text(result.stdout+result.stderr, encoding='utf8')
                if result.returncode:
                    raise RuntimeError(f'child exit {result.returncode}: {result.stderr[-1200:]}')
                reports.append(json.loads((output / 'result.json').read_text(encoding='utf8')))
                print(f'MEASURED {size} {surface} run {run}', flush=True)
            except (subprocess.TimeoutExpired, RuntimeError, OSError, ValueError) as error:
                errors.append({'size': size, 'surface': surface, 'run': run, 'error': str(error)})
                print(f'ERROR {size} {surface} run {run}: {error}', flush=True)
    summary, failures = {}, []
    for size in ('small', 'large'):
        for surface in ('active', 'diagnostic'):
            selected = [r for r in reports if r['size'] == size and r['surface'] == surface]
            if len(selected) != args.runs:
                errors.append({'size': size, 'surface': surface, 'error': 'Missing fresh process results'})
            if not selected:
                continue
            rows = [sample for r in selected for sample in r['samples'] if not sample['warmup']]
            values = {name: summarize([r['elapsed_ms'] for r in rows if r['operation'] == name])
                      for name in {r['operation'] for r in rows}}
            summary[f'{size}-{surface}'] = values
            if surface == 'active':
                for row in selected:
                    failures.extend(scroll_failures(row['scroll_frames']))
                for name, limit in LIMITS.items():
                    if values[name]['median'] > limit:
                        failures.append(f'{size}: {name} median {values[name]["median"]:.3f} > {limit}')
                if values['scroll']['p95'] > 35:
                    failures.append(f'{size}: scroll p95 {values["scroll"]["p95"]:.3f} > 35')
                if max(r['memory']['all'] for r in selected) > MEMORY_LIMIT:
                    failures.append(f'{size}: private memory > {MEMORY_LIMIT}')
    result = {'status': 'fail' if errors or failures else 'pass', 'runs': args.runs,
              'summary': summary, 'errors': errors, 'failures': failures,
              'processes': len(reports), 'renderer': args.renderer, 'date': time.strftime('%Y-%m-%d %H:%M:%S%z')}
    result['surface_overhead_percent'] = {
        size: {name: (values['median']/summary[f'{size}-diagnostic'][name]['median']-1)*100
               for name, values in summary.get(f'{size}-active', {}).items()}
        for size in ('small', 'large') if f'{size}-diagnostic' in summary}
    (args.output / 'result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps(result, indent=2))
    return 1 if errors or failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
