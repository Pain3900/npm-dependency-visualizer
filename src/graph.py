"""Чтение тестового репозитория и обход зависимостей."""

import json
import re
from pathlib import Path


TEST_NAME = r"[A-Z]+"


def test_repository(path):
    """Проверить и вернуть JSON-словарь списков зависимостей."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ожидался JSON-объект с пакетами")
    for package, children in data.items():
        if not re.fullmatch(TEST_NAME, package):
            raise ValueError(f"{package}: ожидалось имя из букв A–Z")
        if not isinstance(children, list):
            raise ValueError(f"{package}: ожидался список зависимостей")
        for child in children:
            if not isinstance(child, str) or child not in data:
                raise ValueError(f"{package}: неизвестная зависимость {child}")
    return data


def package_children(package, fetch, excluded):
    """Отсортировать зависимости, убрав дубли и исключённые пакеты."""
    return tuple(
        child for child in sorted(set(fetch(package)))
        if excluded is None or excluded not in child
    )


def build_graph(root, fetch, excluded=None):
    """Обойти граф явным стеком DFS и обнаружить обратные рёбра."""
    graph = {}
    cycles = []
    order = []
    active = {}

    def enter(package):
        active[package] = len(stack)
        graph[package] = package_children(package, fetch, excluded)
        stack.append((package, iter(graph[package])))

    if excluded is not None and excluded in root:
        raise ValueError("имя исходного пакета совпадает с фильтром")
    stack = []
    enter(root)
    while stack:
        package, children = stack[-1]
        child = next(children, None)
        if child is None:
            stack.pop()
            order.append(package)
            del active[package]
        elif child in active:
            start = active[child]
            cycles.append([node for node, _ in stack[start:]] + [child])
        elif child not in graph:
            enter(child)
    return graph, cycles, order
