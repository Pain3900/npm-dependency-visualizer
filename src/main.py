"""Командная строка анализатора зависимостей npm."""

import argparse
import re
from pathlib import Path
from urllib.parse import urlsplit

from graph import TEST_NAME, build_graph, test_repository
from registry import npm_dependencies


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
    parser.add_argument("--ascii", action="store_true", help="ASCII-дерево")
    parser.add_argument("--filter", metavar="TEXT", help="исключить по имени")
    parser.add_argument("--order", action="store_true", help="порядок загрузки")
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


def main():
    """Построить и вывести граф."""
    args = parse_args()
    try:
        graph, cycles, order = build_graph(
            args.package, repository_fetch(args), args.filter,
        )
    except (OSError, ValueError) as error:
        raise SystemExit(f"Ошибка: {error}") from None
    if args.order:
        print_load_order(cycles, order)
        return
    for package, children in graph.items():
        print(f"{package}: {', '.join(children) or '—'}")
    for cycle in cycles:
        print(f"Цикл: {' -> '.join(cycle)}")


if __name__ == "__main__":
    main()
