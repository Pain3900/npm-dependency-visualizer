"""Проверки обхода графа зависимостей."""

import unittest
from pathlib import Path

from src.graph import build_graph, test_repository


REPO = Path(__file__).with_name("repository.json")


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.repo = test_repository(REPO)

    def test_diamond_and_filter(self):
        graph, cycles, order = build_graph("A", self.repo.__getitem__)
        self.assertEqual(order, ["D", "B", "C", "A"])
        self.assertEqual(list(graph), ["A", "B", "D", "C"])
        self.assertEqual(graph["C"], ("D",))
        self.assertEqual(cycles, [])
        graph, _, _ = build_graph("A", self.repo.__getitem__, "D")
        self.assertEqual(graph, {"A": ("B", "C"), "B": (), "C": ()})

    def test_cycle_and_self_loop(self):
        for root, expected in (("E", ["E", "F", "G", "E"]),
                               ("I", ["I", "I"])):
            with self.subTest(root=root):
                _, cycles, _ = build_graph(root, self.repo.__getitem__)
                self.assertEqual(cycles, [expected])

    def test_deep_graph(self):
        depth = 2000

        def fetch(node):
            return [node + 1] if node < depth else []

        graph, cycles, order = build_graph(0, fetch)
        self.assertEqual(len(graph), depth + 1)
        self.assertEqual(order[0], depth)
        self.assertEqual(cycles, [])
