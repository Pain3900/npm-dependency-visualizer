"""Вывод графа в Mermaid, ASCII и SVG."""

from collections import defaultdict, deque
from html import escape
import json


MARGIN = 40
H_GAP = 80
V_STEP = 80
BOX_HEIGHT = 36


def mermaid(graph):
    """Назначить вершинам безопасные идентификаторы Mermaid."""
    ids = {node: f"p{i}" for i, node in enumerate(graph)}
    lines = ["flowchart LR"]
    for node in graph:
        label = json.dumps(node, ensure_ascii=False)
        lines.append(f"    {ids[node]}[{label}]")
    for node, children in graph.items():
        lines.extend(f"    {ids[node]} --> {ids[c]}" for c in children)
    return "\n".join(lines) + "\n"


def ascii_tree(root, graph):
    """Печатать общую или циклическую вершину повторно без её потомков."""
    lines = [root]
    expanded = {root}
    stack = [(root, "", iter(enumerate(graph[root])))]
    while stack:
        node, prefix, children = stack[-1]
        item = next(children, None)
        if item is None:
            stack.pop()
            continue
        index, child = item
        last = index == len(graph[node]) - 1
        branch = "`-- " if last else "|-- "
        repeated = child in expanded
        suffix = " (see above)" if repeated else ""
        lines.append(f"{prefix}{branch}{child}{suffix}")
        if not repeated:
            expanded.add(child)
            indent = "    " if last else "|   "
            stack.append((child, prefix + indent,
                          iter(enumerate(graph[child]))))
    return "\n".join(lines)


def positions(graph, root, box_width):
    """Разместить вершины по расстоянию от корня."""
    depths = {root: 0}
    queue = deque([root])
    while queue:
        node = queue.popleft()
        for child in graph[node]:
            if child not in depths:
                depths[child] = depths[node] + 1
                queue.append(child)
    rows = defaultdict(int)
    coords = {}
    for node, column in depths.items():
        x = MARGIN + column * (box_width + H_GAP)
        y = MARGIN + rows[column] * V_STEP
        coords[node] = (x, y)
        rows[column] += 1
    return coords


def edge_path(source, target, box_width):
    """Описать кривую для обычного, обратного или петлевого ребра."""
    x, y = source
    tx, ty = target
    middle = BOX_HEIGHT // 2
    if tx > x:
        start, end = x + box_width, tx
        mid = (start + end) // 2
        y, ty = y + middle, ty + middle
        return f"M{start},{y} C{mid},{y} {mid},{ty} {end},{ty}"
    if source == target:
        right = x + box_width
        outside = right + H_GAP // 2
        return (
            f"M{right},{y + 10} C{outside},{y - 12} "
            f"{outside},{y + BOX_HEIGHT + 12} {right},{y + BOX_HEIGHT - 8}"
        )
    start, end = x + box_width // 2, tx + box_width // 2
    bend = max(y, ty) + BOX_HEIGHT + 22
    return (
        f"M{start},{y + BOX_HEIGHT} C{start + 18},{bend} "
        f"{end - 18},{bend} {end},{ty + BOX_HEIGHT}"
    )


def svg(graph, root):
    """Нарисовать SVG без внешнего рендерера и сетевых запросов."""
    box_width = max(120, max(map(len, graph)) * 9 + 24)
    coords = positions(graph, root, box_width)
    width = max(x for x, _ in coords.values()) + box_width + H_GAP
    height = max(y for _, y in coords.values()) + BOX_HEIGHT + MARGIN
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<title>Зависимости {escape(root)}</title>',
        '<defs><marker id="arrow" markerWidth="7" markerHeight="7" '
        'refX="6" refY="3" orient="auto" viewBox="0 0 7 6">',
        '<path d="M0,0 L7,3 L0,6 Z" fill="#64748b"/></marker></defs>',
        '<rect width="100%" height="100%" fill="#f1f5f9"/>',
    ]
    for node, children in graph.items():
        for child in children:
            path = edge_path(coords[node], coords[child], box_width)
            lines.append(
                f'<path d="{path}" fill="none" stroke="#64748b" '
                'stroke-width="1.5" marker-end="url(#arrow)"/>'
            )
    for node, (x, y) in coords.items():
        fill = "#dbeafe" if node == root else "#fff"
        lines.extend([
            f'<rect x="{x}" y="{y}" width="{box_width}" fill="{fill}" '
            f'height="{BOX_HEIGHT}" rx="7" stroke="#475569"/>',
            f'<text x="{x + box_width // 2}" y="{y + 23}" '
            'text-anchor="middle" fill="#0f172a" '
            f'font-family="monospace" font-size="14">{escape(node)}</text>',
        ])
    return "\n".join(lines + ["</svg>", ""])
