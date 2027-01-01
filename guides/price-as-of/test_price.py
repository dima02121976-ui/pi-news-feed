import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from price import report

ROOT = Path(__file__).resolve().parent
EXPECTED = """01 007 OK 2026-12-01 1200 2400
02 007 OK 2027-01-01 1500 3000
03 7 MISSING
04 7 OK 2026-12-01 0 0
05 7 CONFLICT 2026-12-15
06 7 OK 2026-12-20 500 1000
""".splitlines()


class Price(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "sample.json").read_text(encoding="utf-8"))

    def test_boundary_and_ids(self):
        self.assertEqual(report(self.data), EXPECTED)

    def test_duplicate_price(self):
        self.data["prices"].pop(0)
        self.assertEqual(report(self.data), EXPECTED)

    def test_conflict_and_recovery(self):
        self.assertEqual(report(self.data)[4:], EXPECTED[4:])
        self.data["prices"].pop()
        self.assertEqual(report(self.data)[-1], "06 7 CONFLICT 2026-12-15")

    def test_missing_and_zero(self):
        self.assertEqual(report(self.data)[2:4], EXPECTED[2:4])
        self.data["prices"] = []
        self.assertTrue(all(s.endswith(" MISSING") for s in report(self.data)))

    def test_order(self):
        for group in ("prices", "sales"):
            self.data[group].reverse()
            self.assertEqual(report(self.data), EXPECTED)

    def test_validation(self):
        for group, field, bad in [
            ("sales", "qty", [True, False, 0, -1, 1.0]),
            ("prices", "kopecks", [True, False, -1, 0.0]),
            ("sales", "id", ["01", 7, ""]),
            ("prices", "sku", [7, None]),
            ("sales", "day", ["20260201", "2026-02-29", "2026-1-01"]),
            ("prices", "since", ["2026-13-01", None]),
        ]:
            row = self.data[group][-1]
            old = row[field]
            for value in bad:
                row[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    report(self.data)
            row[field] = old

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "case.json"
            for status in (1, 0, 2):
                if status == 0:
                    self.data["sales"] = self.data["sales"][:2]
                if status == 2:
                    self.data["sales"][-1]["qty"] = False
                path.write_text(json.dumps(self.data), encoding="utf-8")
                p = subprocess.run([sys.executable, str(ROOT / "price.py"), str(path)],
                                   capture_output=True, text=True, timeout=5)
                self.assertEqual(p.returncode, status)
                self.assertEqual(p.stdout.splitlines(), {1: EXPECTED, 0: EXPECTED[:2], 2: []}[status])
                self.assertEqual(p.stderr, "input error\n" if status == 2 else "")
