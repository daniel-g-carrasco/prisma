#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify the Casa inventory, sources and reviewed transformations offline.

In the model's sample: every kit file has its origin and every difference
from it is written down. In an app that took the kit the same, and more:
the kit is the model's. A kit file changed only in the app fails, and so
do a manifest row written by hand and a kit file named in
impronte/locali.json: the kit has no local variants.

    python tools/check_telaio.py
    python tools/check_telaio.py --model <the model's checkout>

With --model (or the APP_TEMPLATE environment variable) the app's manifest
is also held against the model itself: the commit it names is on the
model's main and every row is the model's file at that commit
(tools/impronte.py --verify, which only reads). Without it this check
cannot tell a manifest somebody rewrote: say so before a release.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from casa.source_check import adoption, check_sources


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--model', type=Path, default=os.environ.get('APP_TEMPLATE') or None,
                        help="the model's checkout: the app's kit manifest is verified against it")
    args = parser.parse_args()
    errors = check_sources(ROOT) + adoption(ROOT)
    for gui in (() if errors else (ROOT / 'src').glob('*/gui')):
        # The source guard is pure Python; the package name varies in generated apps.
        import importlib.util
        spec = importlib.util.spec_from_file_location('surface_rules', gui / 'casa/surface_rules.py')
        if spec and spec.loader:
            rules = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(rules)
            errors.extend(rules.scrolling_violations(gui / 'qml'))
    adopted = (ROOT / 'impronte/kit.json').is_file()
    if adopted and args.model:
        result = subprocess.run([sys.executable, str(Path(args.model) / 'tools/impronte.py'), '--source', str(args.model),
                                 '--target', str(ROOT), '--group', 'kit', '--verify'],
                                capture_output=True, text=True, encoding='utf8', errors='replace', check=False)
        if result.returncode:
            errors += [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
    if errors:
        print('\n'.join(errors))
        return 1
    print('All Casa file origins and documented transformations match.')
    if adopted and not args.model:
        print('The manifest was not held against the model: give --model before a release.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
