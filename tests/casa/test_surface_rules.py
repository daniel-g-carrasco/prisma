# SPDX-License-Identifier: GPL-3.0-or-later
"""No local substitutes for the surface or competing fade owners."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import _setup


class SurfaceRulesTests(unittest.TestCase):
    def test_inventory_and_radius_rule(self):
        rules = _setup.shared('gui.casa.surface_rules')
        with tempfile.TemporaryDirectory(dir=_setup.ROOT) as temporary:
            root = Path(temporary)
            (root / 'Fake.qml').write_text('Item {}', encoding='utf8')
            self.assertEqual(rules.violations(root, exceptions={}), [])
            (root / 'Fake.qml').write_text('Rectangle { radius: 7; Item {} }', encoding='utf8')
            self.assertIn('local radius', rules.violations(root, exceptions={})[0])
            (root / 'Fake.qml').write_text('Item {}', encoding='utf8')
            self.assertTrue(rules.violations(root, exceptions={'Fake.qml': ['radius: 7', 'obsolete']}))
        directory = Path(_setup.shared('gui.casa.controls').__file__).parent / 'qml/Casa/Controls'
        self.assertEqual(rules.violations(directory), [])
        self.assertEqual({p.name for p in directory.glob('*.frag')}, {'surface.frag', 'edgefade.frag'})

    def test_exceptions_cannot_hide_duplicate_drawings(self):
        rules = _setup.shared('gui.casa.surface_rules')
        with tempfile.TemporaryDirectory(dir=_setup.ROOT) as temporary:
            root = Path(temporary)
            code = 'Rectangle { radius: width / 2 }'
            exceptions = {'Circle.qml:' + code: {'reason': 'Circular indicator only', 'count': 1}}
            path = root / 'Circle.qml'
            path.write_text(code, encoding='utf8')
            self.assertEqual(rules.violations(root, exceptions), [])
            path.write_text(code+'\n'+code, encoding='utf8')
            self.assertTrue(rules.violations(root, exceptions))

    def test_application_scroll_masks(self):
        guard = _setup.shared('gui.casa.surface_rules').scrolling_violations
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / 'Page.qml'
            for code in ('Rectangle { radius: 8; clip: true; Flickable {} }',
                         'QQC.ScrollView { background: Rectangle { radius: 6 } }',
                         'Item { layer.effect: ShaderEffect {} }'):
                page.write_text(code, encoding='utf8')
                self.assertTrue(guard(folder), code)
            page.write_text('Item { Rectangle { radius: 8 } Flickable { clip: true } }', encoding='utf8')
            self.assertEqual(guard(folder), [])

    def test_command_exit_codes(self):
        tool = _setup.ROOT / 'tools/check_surfaces.py'
        with tempfile.TemporaryDirectory(dir=_setup.ROOT) as temporary:
            root = Path(temporary)
            invalid = root / 'empty.json'
            invalid.write_text('[]', encoding='utf8')
            command = [sys.executable, str(tool), '--worker', '--renderer', 'software',
                       '--output', str(root / 'output'), '--registry', str(invalid)]
            env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software')
            missing = subprocess.run(command, env=env, capture_output=True, text=True, check=False, timeout=30)
            self.assertEqual(missing.returncode, 1, missing.stdout+missing.stderr)
            self.assertIn('incomplete surface inventory', missing.stderr)
            command[command.index('software')] = 'd3d11'
            mismatch = subprocess.run(command, env=env, capture_output=True, text=True, check=False, timeout=30)
            self.assertEqual(mismatch.returncode, 2, mismatch.stdout+mismatch.stderr)
            self.assertIn('renderer=Software requested=d3d11', mismatch.stdout)
