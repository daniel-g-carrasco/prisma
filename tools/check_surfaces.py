#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Command G: isolated process per renderer/scale; exit 0 only for a full matrix."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def choices(value, allowed, parser):
    result = value.split(',')
    if len(result) != len(set(result)) or not result or set(result) - set(allowed):
        parser.error(f'expected unique comma-separated values from {allowed}')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--renderer', choices=('software', 'd3d11', 'opengl'), required=True)
    parser.add_argument('--themes', default='light,dark')
    parser.add_argument('--scales', default='1,1.25,2')
    parser.add_argument('--positions', default='top,middle,bottom')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--registry', type=Path)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    themes = choices(args.themes, ('light', 'dark'), parser)
    scales = choices(args.scales, ('1', '1.25', '1.5', '2'), parser)
    positions = choices(args.positions, ('top', 'middle', 'bottom'), parser)
    output = args.output.resolve()
    if not args.worker:
        output.mkdir(parents=True, exist_ok=True)
        reports = []
        for scale in scales:
            command = [sys.executable, __file__, '--worker', '--renderer', args.renderer,
                       '--themes', args.themes, '--scales', scale, '--positions', args.positions,
                       '--output', str(output / scale)]
            if args.registry:
                command.extend(('--registry', str(args.registry.resolve())))
            env = dict(os.environ, QT_SCALE_FACTOR=scale, QML_DISABLE_DISK_CACHE='1')
            env['QT_QUICK_BACKEND'] = 'software' if args.renderer == 'software' else 'rhi'
            env['QSG_RHI_BACKEND'] = args.renderer if args.renderer != 'software' else 'null'
            result = subprocess.run(command, env=env, capture_output=True, text=True, check=False, timeout=240)
            print(result.stdout, end='')
            print(result.stderr, end='', file=sys.stderr)
            if result.returncode:
                return 2 if result.returncode == 2 else 1
            reports.append(json.loads((output / scale / 'result.json').read_text(encoding='utf8')))
        summary = {'renderer': args.renderer, 'scales': reports,
                   'observations': sum(r['observations'] for r in reports)}
        (output / 'result.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf8')
        print(f'PASS: {summary["observations"]} verified corner observations')
        return 0

    # Bootstrap the profile guard before importing Qt. Preserve the caller's
    # platform for authorized hardware runs; tests otherwise default offscreen.
    platform = os.environ.get('QT_QPA_PLATFORM', 'offscreen' if args.renderer == 'software' else '')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
    import _setup  # noqa: F401
    if platform:
        os.environ['QT_QPA_PLATFORM'] = platform
    else:
        os.environ.pop('QT_QPA_PLATFORM', None)
    app_qml = _setup.ROOT / 'src' / _setup.PACKAGE / 'gui/qml'
    problems = _setup.shared('gui.casa.surface_rules').scrolling_violations(app_qml)
    if problems:
        print('\n'.join(problems), file=sys.stderr)
        return 1
    from casa._surface_matrix import APP, registry, render_row
    from PySide6.QtCore import qInstallMessageHandler
    from PySide6.QtQuick import QQuickWindow
    messages = []
    previous = qInstallMessageHandler(lambda kind, context, message: messages.append(message))
    try:
        actual = QQuickWindow().rendererInterface().graphicsApi().name
        expected = {'software': 'Software', 'd3d11': 'Direct3D11', 'opengl': 'OpenGL'}[args.renderer]
        print(f'platform={APP.platformName()} renderer={actual} requested={args.renderer} scale={args.scales}')
        if actual != expected or (platform and APP.platformName() != platform):
            print('backend/platform unavailable', file=sys.stderr)
            return 2
        rows = registry(args.registry)
        results = []
        for theme in themes:
            for row in rows:
                observations, api = render_row(row, theme, positions, output)
                if api != expected:
                    return 2
                results.extend(observations)
        assert not messages, '\n'.join(messages)
        total = sum(len(r['observations']) for r in results)
        expected_total = sum(len(r.get('surfaceIds', ())) for r in rows)*4*len(themes)*len(positions)
        assert total == expected_total
        workbench_checks = sum(bool(r.get('checks')) for r in results)
        assert workbench_checks == sum('workbench' in r for r in rows)*len(themes)
        output.mkdir(parents=True, exist_ok=True)
        report = {'platform': APP.platformName(), 'api': actual, 'scale': args.scales,
                  'scenes': len(rows), 'observations': total, 'workbench_checks': workbench_checks, 'results': results}
        (output / 'result.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
        print(f'PASS: scale {args.scales}, {total} verified corner observations and {workbench_checks} Workbench checks')
        return 0
    except (AssertionError, KeyError, ValueError, OSError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        return 1
    finally:
        qInstallMessageHandler(previous)


if __name__ == '__main__':
    raise SystemExit(main())
