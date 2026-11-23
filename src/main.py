"""Командная строка анализатора зависимостей npm."""

import argparse
import re
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlsplit

from graph import TEST_NAME, build_graph, test_repository
from registry import npm_dependencies
from visual import ascii_tree, mermaid, svg


NPM_NAME = r"(?:@[a-z0-9._-]+/)?[a-z0-9][a-z0-9._-]*"


def valid_url(value):
    """Проверить URL HTTP(S) с необязательным префиксом пути."""
    try:
        parts = urlsplit(value)
        parts.port
    except ValueError:
        return False
    return (
        parts.scheme in ("http", "https")
        and bool(parts.hostname)
        and not any(char.isspace() for char in value)
        and parts.username is None
        and not parts.query
        and not parts.fragment
    )


def parse_args(argv=None):
    """Прочитать и проверить параметры пользователя."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True, help="имя пакета")
    parser.add_argument("--repo", required=True, help="URL или путь к JSON")
    parser.add_argument("--test", action="store_true", help="тестовый JSON")
    parser.add_argument("--filter", metavar="TEXT", help="исключить по имени")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--order", action="store_true", help="порядок загрузки")
    modes.add_argument("--ascii", action="store_true", help="ASCII-дерево")
    parser.add_argument(
        "--no-open", action="store_true", help="сохранить SVG без браузера"
    )
    args = parser.parse_args(argv)
    pattern = TEST_NAME if args.test else NPM_NAME
    if not re.fullmatch(pattern, args.package):
        parser.error("--package: недопустимое имя пакета")
    if args.test and not Path(args.repo).is_file():
        parser.error("--repo: файл тестового репозитория не найден")
    if not args.test and not valid_url(args.repo):
        parser.error("--repo: требуется корректный URL HTTP(S)")
    if args.filter is not None and not args.filter.strip():
        parser.error("--filter: подстрока должна быть непустой")
    return args


def repository_fetch(args):
    """Подготовить источник списков зависимостей."""
    if args.test:
        packages = test_repository(args.repo)
        if args.package not in packages:
            raise ValueError(f"пакет {args.package} отсутствует в репозитории")
        return packages.__getitem__
    return lambda package: npm_dependencies(args.repo, package)


def print_load_order(cycles, order):
    """Вывести зависимости перед пакетами, которым они нужны."""
    if cycles:
        chain = " -> ".join(cycles[0])
        raise SystemExit(f"Порядок загрузки невозможен: цикл {chain}")
    print(" -> ".join(order))


def visualize(args, graph):
    """Сохранить граф и показать его в браузере или в терминале."""
    source = mermaid(graph)
    output = Path("graph.svg").resolve()
    Path("graph.mmd").write_text(source, encoding="utf-8")
    output.write_text(svg(graph, args.package), encoding="utf-8")
    if args.ascii:
        print(ascii_tree(args.package, graph))
    else:
        print(source, end="")
        print(f"SVG: {output}")
        if not args.no_open and not webbrowser.open(output.as_uri()):
            print("Откройте SVG по указанному пути.", file=sys.stderr)


def main():
    """Построить и вывести граф."""
    args = parse_args()
    try:
        graph, cycles, order = build_graph(
            args.package, repository_fetch(args), args.filter,
        )
        if args.order:
            print_load_order(cycles, order)
            return
        visualize(args, graph)
    except (OSError, ValueError) as error:
        raise SystemExit(f"Ошибка: {error}") from None
    for cycle in cycles:
        chain = " -> ".join(cycle)
        print(f"Цикл: {chain}", file=sys.stderr)


if __name__ == "__main__":
    main()
