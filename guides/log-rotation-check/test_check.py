import subprocess
import sys
import unittest
from pathlib import Path


class CheckCLI(unittest.TestCase):
    def check_case(self, second, code, out, err):
        p = subprocess.run([sys.executable, "check.py", "old.txt", second],
                           cwd=Path(__file__).resolve().parent,
                           text=True, capture_output=True, timeout=5)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (code, out, err))

    def test_overlap(self):
        self.check_case("new.txt", 0, "unique=4 repeats=1\nA/1\nA/2\nA/3\nB/1\n", "")

    def test_conflict(self):
        self.check_case("conflict.txt", 1, "", "conflict A/2 1:2 2:2\n")

    def test_wrong_format(self):
        self.check_case("check.py", 2, "", "input error\n")
