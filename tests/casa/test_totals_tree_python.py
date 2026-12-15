# SPDX-License-Identifier: GPL-3.0-or-later
"""TotalsTree.expandTo with nodes that come from Python (Quotario 21/11/2026: a list converted from Python is not an
Array for Array.isArray, and nothing opened)."""
import unittest

import _setup  # noqa: F401
from PySide6.QtCore import Q_ARG, Property, QMetaObject, QObject

from ._surface_probe import APP, scene

NODES = [{'id': 'a', 'text': 'A', 'children': [{'id': 'a1', 'text': 'A1', 'children': [{'id': 'x', 'text': 'x'}]}]},
         {'id': 'b', 'text': 'B', 'children': [{'id': 'b1', 'text': 'B1'}]}]


class Book(QObject):
    nodes = Property('QVariantList', lambda self: NODES, constant=True)


class TotalsTreePythonTests(unittest.TestCase):
    def test_expand_to_with_python_lists(self):
        book = Book()
        view, root, _engine, _component = scene('import QtQuick\nimport Casa.Controls as C\nC.TotalsTree { width: 400; height: 300 }')
        try:
            root.setProperty('model', book.nodes)
            for _ in range(5):
                APP.processEvents()
            for level, expected in ((0, {'a', 'a1', 'b'}), (1, set()), (2, {'a', 'b'})):
                QMetaObject.invokeMethod(root, 'expandTo', Q_ARG('QVariant', level))
                ids = root.property('expandedIds')
                ids = ids.toVariant() if hasattr(ids, 'toVariant') else ids
                self.assertEqual(set(ids), expected, f'level {level}')
        finally:
            view.close()


if __name__ == '__main__':
    unittest.main()
