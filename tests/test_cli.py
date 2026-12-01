"""Проверки параметров через командную строку."""

import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args):
    """Запустить CLI из корня проекта."""
    return subprocess.run(
        [sys.executable, "src/main.py", *args],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )


class CliTests(unittest.TestCase):
    def test_bad_arguments(self):
        cases = [
            (["--package", "!!", "--repo", "https://example.org"], "--package"),
            (["--package", "abc", "--repo", "oops"], "--repo"),
            (["--package", "A", "--repo", "absent.json", "--test"], "--repo"),
            (["--test=yes"], "--test"),
            (["--ascii=yes"], "--ascii"),
            (["--package", "abc", "--repo", "https://x", "--filter", ""],
             "--filter"),
        ]
        for args, option in cases:
            with self.subTest(args=args):
                result = run_cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn(option, result.stderr)

    def test_load_order(self):
        for root, order in (("A", "D -> B -> C -> A"), ("H", "H")):
            with self.subTest(root=root):
                result = run_cli(
                    "--package", root, "--repo", "tests/repository.json",
                    "--test", "--order",
                )
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout.strip(), order)
        result = run_cli(
            "--package", "E", "--repo", "tests/repository.json",
            "--test", "--order",
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("E -> F -> G -> E", result.stderr)
