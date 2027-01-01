from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from weight import report

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "sample.json").read_text(encoding="utf-8"))


class Parcel(unittest.TestCase):
    def test_orders_and_permutations(self):
        for rows in permutations(DATA):
            self.assertEqual(report(list(rows)), ["007 4000 3000 2000 1000 1000",
                                                  "7 500 500 500 0 0"])

    def test_step(self):
        for grams, expected in [(499, 500), (500, 500), (501, 1000)]:
            row = dict(DATA[-1], grams=grams, cm=[1, 1, 1])
            self.assertEqual(report([row]), [f"7 {expected} {expected} {expected} 0 0"])

    def test_fractional_grams(self):
        for volume, expected in [(2499, 500), (2500, 500), (2501, 1000)]:
            row = dict(DATA[-1], grams=1, cm=[1, 1, volume])
            self.assertEqual(report([row]), [f"7 {expected} {expected} {expected} 0 0"])

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            report(DATA + [dict(DATA[0], grams=1)])

    def test_fields(self):
        for patch in ({"cm": [0, 1, 1]}, {"cm": [1, 1]}, {"cm": [True, 1, 1]},
                      {"cm": [-1, 1, 1]}, {"cm": [1.5, 1, 1]}, {"grams": True},
                      {"grams": 0}, {"order": 7}, {"box": ""}, {"extra": 1}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                report([dict(DATA[0], **patch)])

    def test_no_partial_output(self):
        valid = json.dumps(DATA)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            for raw in (valid.replace('"grams": 500', '"grams": 500, "grams": 500'),
                        json.dumps(DATA + DATA[:1]), valid[:-1], "[]"):
                path.write_text(raw, encoding="utf-8")
                p = subprocess.run([sys.executable, str(ROOT / "weight.py"), str(path)],
                                   capture_output=True, text=True, timeout=5)
                self.assertEqual((p.returncode, p.stdout, p.stderr), (2, "", "input error\n"))
