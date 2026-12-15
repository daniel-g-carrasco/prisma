# SPDX-License-Identifier: GPL-3.0-or-later
"""The acceptance's screen chosen with one or two screens, in any order (21/11/2026: with a second screen connected
and the main one chosen, nothing was named and Windows opened the windows on the second screen)."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[2] / 'tools' / 'collaudo_scheda.py'
SPEC = importlib.util.spec_from_file_location('collaudo_scheda', TOOL)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)

DELL = {'name': 'DELL', 'size': [1920, 1080], 'scale': 2.0, 'primary': True}
LAPTOP = {'name': 'LAPTOP', 'size': [1536, 864], 'scale': 2.5, 'primary': False}


def screens(*items):
    return [dict(item, index=i) for i, item in enumerate(items)]


class ChooseTests(unittest.TestCase):
    def test_one_screen(self):
        found = screens(DELL)
        self.assertIsNone(tool.choose(found)[0], 'the main screen not without leave')
        self.assertEqual(tool.choose(found, None, True)[0]['name'], 'DELL')
        self.assertEqual(tool.choose(found, 'primary', True)[0]['name'], 'DELL')
        self.assertIsNone(tool.choose(found, 'secondary', True)[0], 'no second screen: said, not the main one')

    def test_two_screens_in_both_orders(self):
        for found in (screens(DELL, LAPTOP), screens(LAPTOP, DELL)):
            with self.subTest(order=[s['name'] for s in found]):
                self.assertEqual(tool.choose(found)[0]['name'], 'LAPTOP', 'the second screen by default')
                self.assertEqual(tool.choose(found, None, True)[0]['name'], 'LAPTOP')
                self.assertEqual(tool.choose(found, 'primary', True)[0]['name'], 'DELL')
                self.assertIsNone(tool.choose(found, 'primary')[0], 'the main one only with leave')
                self.assertEqual(tool.choose(found, 'DELL', True)[0]['name'], 'DELL', 'by name')
                index = next(s['index'] for s in found if s['name'] == 'LAPTOP')
                self.assertEqual(tool.choose(found, str(index))[0]['name'], 'LAPTOP', 'by index')
                chosen, why = tool.choose(found, 'NONE', True)
                self.assertIsNone(chosen)
                self.assertIn('DELL', why, 'the screens there are, said')

    def test_the_screen_beside_every_result(self):
        self.assertEqual(tool.where(DELL), 'DELL, 1920 x 1080 logici, scala 2.0, principale')
        self.assertEqual(tool.where(None), 'nessuna finestra')



class LockTests(unittest.TestCase):
    """One acceptance at a time: another's lock refuses at once, with his name and its age; ours is removed, his never
    (21/11/2026: another worker ran on the same screen and removed this one's lock)."""
    def test_refused_and_left_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            lock = Path(folder) / 'schermo.lock'
            taken, _why = tool.take_lock(lock, 'quotario#1@1', 0)
            self.assertTrue(taken)
            taken, why = tool.take_lock(lock, 'kit#2@2', 0)
            self.assertFalse(taken)
            self.assertIn('quotario#1@1', why, 'who holds it')
            self.assertIn('s ago', why, 'since when')
            self.assertFalse(tool.ours(lock, 'kit#2@2'))
            with self.assertRaises(RuntimeError):
                tool.beat(lock, 'kit#2@2', 'casa.test_menu_clicks')
            tool.beat(lock, 'quotario#1@1', 'casa.test_menu_clicks')
            self.assertTrue(tool.ours(lock, 'quotario#1@1'), 'still his after a sign of life')


if __name__ == '__main__':
    unittest.main()
