from io import StringIO
from pathlib import Path
import subprocess
import sys
import unittest

from compare import compare, read_sheet


def sheet(rows):
    return read_sheet(StringIO("sku,mass,unit\n" + rows))


class Balance(unittest.TestCase):
    def cli(self, left, right):
        p = subprocess.run([sys.executable, "compare.py", left, right],
                           cwd=Path(__file__).resolve().parent,
                           capture_output=True, text=True, timeout=5)
        return p.returncode, p.stdout, p.stderr

    def test_example(self):
        self.assertEqual(self.cli("plan.csv", "actual.csv"), (1, """007 OK
015 -0.100000 g
020 NO_ACTUAL
031 CONFLICT
040 NO_PLAN
7 +0.100000 g
""", ""))

    def test_equal(self):
        self.assertEqual(self.cli("plan.csv", "plan.csv")[0], 0)

    def test_invalid_second(self):
        self.assertEqual(self.cli("plan.csv", "compare.py"),
                         (2, "", "input error: file 2\n"))

    def test_precision(self):
        left = sheet("1,999999999999.999999,кг")
        right = sheet("1,0.000001,г")
        self.assertEqual(dict(compare(left, right))["1"],
                         "-999999999999999.998999 g")

    def test_repeated_zero(self):
        rows = sheet("01,0,г\n01,0,г\n01,0,г")
        self.assertEqual(dict(compare(rows, sheet("1,0,г"))),
                         {"01": "CONFLICT", "1": "NO_PLAN"})

    def test_reject(self):
        for row in ("", "1,,г", "1,2,л", "1,NaN,г", "1,-1,г", "1,1e3,г",
                    "1,0.0000001,г", "1,2,3,г", ",1,г", " 1,1,г"):
            with self.subTest(row=row), self.assertRaises(ValueError):
                sheet(row)
