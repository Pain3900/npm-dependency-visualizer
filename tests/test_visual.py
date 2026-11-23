"""Проверки форматов визуализации."""

import unittest
from xml.etree import ElementTree

from src.visual import ascii_tree, mermaid, svg


class VisualTests(unittest.TestCase):
    def test_graph_formats(self):
        graph = {"A": ("B", "C"), "B": ("A",), "C": ("B",)}
        tree = ascii_tree("A", graph)
        self.assertIn("A (see above)", tree)
        self.assertIn("B (see above)", tree)
        source = mermaid(graph)
        self.assertEqual(source.count("-->"), 4)
        self.assertIn("p1 --> p0", source)
        namespace = {"s": "http://www.w3.org/2000/svg"}
        root = ElementTree.fromstring(svg(graph, "A"))
        self.assertEqual(len(root.findall("s:text", namespace)), 3)
        self.assertEqual(len(root.findall("s:path", namespace)), 4)

    def test_leaf(self):
        self.assertEqual(ascii_tree("A", {"A": ()}), "A")
        self.assertIn('p0["A"]', mermaid({"A": ()}))
