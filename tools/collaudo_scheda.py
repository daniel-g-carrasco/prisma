#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The acceptance on the graphics card: the kit's scenes in real windows, with real events and the frames measured.

Daniel, 21/11/2026: nothing the user sees or touches is called done with the offscreen tests alone. This command runs
the scenes (unittest modules of tests/) in visible windows on a screen of the machine, one acceptance at a time on
that screen (a lock folder), and writes a report with green or red for each scene, its time and its frames.

    python tools/collaudo_scheda.py                      # a screen that is not the main one, the kit's scenes
    python tools/collaudo_scheda.py --allow-primary      # the only screen, when its owner allows it
    python tools/collaudo_scheda.py --screen primary --allow-primary   # the main screen, chosen explicitly
    python tools/collaudo_scheda.py --screen "DELL P2415Q" --allow-primary   # a screen by its name
    python tools/collaudo_scheda.py --scenes casa.test_menu_clicks --report <folder>

The host adds its scenes, one module a line, in tests/collaudo_scenes.txt. Never on the main screen without
--allow-primary; never offscreen (it would prove nothing more than the suite).
"""
import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / 'tests'
# The kit's own scenes: menus and dialogs clicked and scrolled, a workspace for each page, the table's bars and its
# column edge dragged, the bottom panel's span, the data and summary pages and the bar of small buttons
SCENES = ['casa.test_menu_clicks', 'casa.test_workspaces', 'casa.test_table_bars_columns', 'casa.test_bottom_span',
          'casa.test_table_header_align', 'casa.test_panel_edges', 'casa.test_checked_commands',
          'casa.test_split_cards', 'casa.test_table_sort_arrow', 'casa.test_frame_theme_live',
          'casa.test_shade_levels', 'casa.test_panel_drag', 'casa.test_field_help',
          # the data page, the summary and the bar of small buttons, clicked (docs/27, docs/28)
          'casa.test_pages_small_bar', 'casa.test_cell_editing', 'casa.test_close_gesture',
          'casa.test_panel_drag_frames', 'casa.test_pages_shown',
          'casa.test_cell_text_place', 'casa.test_lanes_ground', 'casa.test_phase_motion',
          # the compact data sheet and a column moved by its title (docs/27); the sample's empty states in its own list
          'casa.test_data_sheet_compact', 'casa.test_column_drag', 'casa.test_table_selection', 'casa.test_alt_tap_keys',
          # a border under the point taken at every step, with the resizing sign; the numbers at the right of their fields
          'casa.test_border_follows', 'casa.test_number_fields',
          # the bar at the foot and the form's row: one line for the words, Cancel clicked (plan of 10/12/2026)
          'casa.test_status_bar',
          # the assistant's request and «Connect an assistant», answered by clicks (MCP plan of 10/12/2026, MC3 and MC4)
          'casa.test_mcp_review', 'casa.test_mcp_link']
LOCK = Path.home() / 'dev' / 'meridiana-prove' / 'schermo-2.lock'
STALE = 20 * 60
SLOW = 33.4       # ms: a frame past two refreshes at 60 Hz is a visible jump


def screens():
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication.instance() or QGuiApplication([])
    primary = app.primaryScreen()
    return [{'index': i, 'name': s.name(), 'size': list(s.size().toTuple()), 'scale': s.devicePixelRatio(),
             'primary': s == primary} for i, s in enumerate(app.screens())]


def where(screen):
    """A screen in words: its name, its logical size, its scale, main or second."""
    if not screen:
        return 'nessuna finestra'
    return (f"{screen['name']}, {screen['size'][0]} x {screen['size'][1]} logici, scala {screen['scale']}, "
            f"{'principale' if screen['primary'] else 'secondario'}")


def choose(found, wanted=None, allow_primary=False):
    """The screen of the acceptance, with one or two screens in any order: `wanted` is primary, secondary, a name or an
    index (None: the first that is not the main one, else the main one with `allow_primary`). The main screen only with
    its owner's leave. Returns (screen, '') or (None, why)."""
    if wanted is None or wanted == 'secondary':
        chosen = next((s for s in found if not s['primary']), None)
        if chosen is None and allow_primary and wanted is None:
            chosen = next((s for s in found if s['primary']), None)
    elif wanted == 'primary':
        chosen = next((s for s in found if s['primary']), None)
    else:
        chosen = next((s for s in found if s['name'] == wanted or str(s['index']) == wanted), None)
    if chosen is None:
        return None, f'No screen {wanted or "for the acceptance"!r}: ' + '; '.join(where(s) for s in found)
    if chosen['primary'] and not allow_primary:
        return None, 'The main screen only with its owner\'s leave: --allow-primary (or a second screen).'
    return chosen, ''


def holder(lock):
    """Who holds the screen and since when: the first line of chi.txt (`<token> <owner> <date time>`), and the age of the
    lock's last sign of life in seconds."""
    try:
        first = (lock / 'chi.txt').read_text(encoding='utf8').splitlines()[0]
    except (OSError, IndexError):
        first = ''
    try:
        newest = max((p.stat().st_mtime for p in lock.iterdir()), default=lock.stat().st_mtime)
    except OSError:
        newest = time.time()
    return first, time.time() - newest


def take_lock(lock, token, wait):
    """The screen for this acceptance alone (21/11/2026: another worker started his acceptance on the same screen while
    this one ran, and at its end removed this one's lock). Held by another: refused at once, with his name and for how
    long (or waited for up to `wait` seconds); a lock with no sign of life for STALE seconds is hung, and taken."""
    deadline = time.monotonic() + wait
    while True:
        try:
            lock.mkdir(parents=True)
            (lock / 'chi.txt').write_text(f'{token} {time.strftime("%Y-%m-%d %H:%M:%S")}\n', encoding='utf8')
            return True, ''
        except FileExistsError:
            first, age = holder(lock)
            if age > STALE:
                shutil.rmtree(lock, ignore_errors=True)
                continue
            if time.monotonic() >= deadline:
                return False, f'The screen is taken ({lock}): {first or "unknown"}, last sign {round(age)} s ago.'
            time.sleep(15)


def ours(lock, token):
    first, _age = holder(lock)
    return first.startswith(token + ' ') or first == token


def beat(lock, token, scene):
    """A sign of life in the lock, only while it is ours: taken by someone else in the meantime, the acceptance stops."""
    if not lock.is_dir() or not ours(lock, token):
        first, _age = holder(lock)
        raise RuntimeError(f'The screen was taken away ({lock}): {first or "the lock is gone"}')
    with open(lock / 'chi.txt', 'a', encoding='utf8') as file:
        file.write(f'{time.strftime("%H:%M:%S")} {scene}\n')


def frames(path):
    """Intervals between frames while something moved (a pause over 250 ms is the scene waiting, not a frame)."""
    if not path.is_file():
        return {'platform': ''}
    lines = path.read_text(encoding='utf8').splitlines()
    platform = lines[0].split(' ', 1)[1] if lines and lines[0].startswith('platform ') else ''
    # the screen the window opened on: name, logical size, scale, main or not
    shown = {}
    for line in lines[1:]:
        if line.startswith('screen '):
            name, width, height, scale, primary = line.split(' ', 1)[1].rsplit('|', 4)
            shown = {'name': name, 'size': [int(width), int(height)], 'scale': float(scale), 'primary': primary == '1'}
    stamps = [float(line) for line in lines[1:] if line.strip() and not line.startswith('screen ')]
    steps = [(b - a) * 1000 for a, b in zip(stamps, stamps[1:], strict=False) if 0 < (b - a) * 1000 < 250]
    if not steps:
        return {'platform': platform, 'shown_on': shown, 'frames': len(stamps)}
    steps.sort()
    return {'platform': platform, 'shown_on': shown, 'frames': len(stamps), 'median_ms': round(statistics.median(steps), 1),
            'p95_ms': round(steps[int(len(steps) * .95) - 1 if len(steps) > 1 else 0], 1),
            'max_ms': round(steps[-1], 1), 'over_33ms': sum(1 for s in steps if s > SLOW)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--scenes', help='comma-separated unittest modules of tests/ (default: the kit and the host)')
    parser.add_argument('--screen', help='the screen: primary, secondary, its name or its index (default: the first '
                        'that is not the main one, else the main one with --allow-primary)')
    parser.add_argument('--allow-primary', action='store_true', help='the main screen may be used (its owner said so)')
    parser.add_argument('--report', type=Path, help='folder for collaudo.json and collaudo.md')
    parser.add_argument('--lock', type=Path, default=LOCK)
    parser.add_argument('--owner', default=ROOT.name)
    parser.add_argument('--wait', type=int, default=0, help='seconds to wait for a screen held by another '
                        '(default: refuse at once, saying who holds it)')
    parser.add_argument('--scene-timeout', type=int, default=300, help='seconds a scene may take')
    args = parser.parse_args()
    if os.environ.get('QT_QPA_PLATFORM', '') == 'offscreen':
        os.environ.pop('QT_QPA_PLATFORM')
    found = screens()
    chosen, why = choose(found, args.screen, args.allow_primary)
    if chosen is None:
        print(why, file=sys.stderr)
        return 2
    scenes = args.scenes.split(',') if args.scenes else list(SCENES)
    print('Schermo scelto:', where(chosen), flush=True)
    extra = TESTS / 'collaudo_scenes.txt'
    if not args.scenes and extra.is_file():
        scenes += [line.strip() for line in extra.read_text(encoding='utf8').splitlines() if line.strip()
                   and not line.startswith('#')]
    # one acceptance at a time on the screen: a token of this run (owner, process, start) marks the lock as ours
    token = f'{args.owner}#{os.getpid()}@{int(time.time())}'
    taken, why = take_lock(args.lock, token, args.wait)
    if not taken:
        print(why, file=sys.stderr)
        return 3
    results = []
    try:
        with tempfile.TemporaryDirectory() as folder:
            for scene in scenes:
                beat(args.lock, token, scene)
                log = Path(folder) / (scene + '.frames')
                # CASA_COLLAUDO: tests/_setup.py keeps the real platform (it forces offscreen otherwise)
                env = dict(os.environ, CASA_FRAMES_LOG=str(log), PYTHONDONTWRITEBYTECODE='1', CASA_COLLAUDO='1')
                env.pop('QT_QPA_PLATFORM', None)
                # the screen always named, by name and index (21/11/2026: with the main screen chosen nothing was named,
                # and Windows opened the windows on the second screen); the main one with its owner's leave
                env['CASA_TEST_SCREEN'] = chosen['name']
                env['MERIDIANA_TEST_SCREEN'] = str(chosen['index'])
                if chosen['primary']:
                    env['CASA_ALLOW_PRIMARY'] = '1'
                else:
                    env.pop('CASA_ALLOW_PRIMARY', None)
                start = time.monotonic()
                try:
                    run = subprocess.run([sys.executable, '-m', 'unittest', scene], cwd=TESTS, env=env,
                                         capture_output=True, text=True, timeout=args.scene_timeout, check=False)
                    lines = (run.stdout + run.stderr).strip().splitlines()
                    # every failing test by name, then the end of the run
                    tail = [line for line in lines if line.startswith(('FAIL:', 'ERROR:'))] + lines[-12:]
                except subprocess.TimeoutExpired as late:
                    # a scene that stops answering is red, and the acceptance goes on with the next one
                    run = subprocess.CompletedProcess(late.cmd, 124)
                    tail = [f'blocked: no answer in {args.scene_timeout} s']
                measured = frames(log)
                # green only with real windows: a scene skipped, or one that ran offscreen, proves nothing here
                real = measured['platform'] not in ('', 'offscreen', 'minimal')
                skipped = bool(tail) and 'skipped' in tail[-1]
                # and on the screen chosen: a window Windows opened elsewhere proves nothing about this one
                elsewhere = bool(measured.get('shown_on')) and measured['shown_on']['name'] != chosen['name']
                if elsewhere:
                    tail = tail + [f"the window opened on {measured['shown_on']['name']}, not on {chosen['name']}"]
                results.append({'scene': scene, 'green': run.returncode == 0 and real and not skipped and not elsewhere,
                                'seconds': round(time.monotonic() - start, 1), **measured,
                                'tail': tail if run.returncode or not real or skipped or elsewhere else tail[-1:]})
                print(('VERDE ' if results[-1]['green'] else 'ROSSO ') + scene, '|', where(measured.get('shown_on')), '|',
                      json.dumps({k: v for k, v in measured.items() if k != 'shown_on'}))
    finally:
        # removed only if it is still ours: never another acceptance's lock
        if args.lock.is_dir() and ours(args.lock, token):
            shutil.rmtree(args.lock, ignore_errors=True)
    report = {'when': time.strftime('%Y-%m-%d %H:%M:%S'), 'screen': chosen, 'scenes': results}
    if args.report:
        args.report.mkdir(parents=True, exist_ok=True)
        (args.report / 'collaudo.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf8')
        rows = [f"| {r['scene']} | {'verde' if r['green'] else 'ROSSO'} ({r['platform'] or 'nessuna finestra'}) | "
                f"{where(r.get('shown_on'))} | {r['seconds']} | {r.get('frames', 0)} | "
                f"{r.get('p95_ms', '')} | {r.get('max_ms', '')} | {r.get('over_33ms', '')} |" for r in results]
        (args.report / 'collaudo.md').write_text(
            f"# Collaudo sulla scheda, {report['when']}\n\nSchermo scelto: {where(chosen)}.\n\n"
            "| Scena | Esito | Schermo della finestra | s | Fotogrammi | p95 ms | max ms | oltre 33 ms |\n"
            "|---|---|---|---|---|---|---|---|\n" + '\n'.join(rows) + '\n', encoding='utf8')
    return 0 if all(r['green'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
