import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from delivery import report

ROOT = Path(__file__).resolve().parent
RAW = (ROOT / "sample.json").read_text(encoding="utf-8")
EXPECTED = """order sku plan by_due total missing
007 A 10 12 12 0
007 B 5 3 3 2
008 A 6 4 6 0
009 C 1 0 0 1
7 A 5 5 5 0
007 INCOMPLETE
008 LATE
009 INCOMPLETE
7 ON_TIME
""".splitlines()


class Delivery(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(RAW)
        self.plan = self.data["plan"]
        self.events = self.data["receipts"]

    def test_sample_and_order(self):
        self.assertEqual(report(self.data), EXPECTED)
        self.plan.reverse()
        self.events.reverse()
        self.assertEqual(report(self.data), EXPECTED)

    def test_boundary(self):
        self.events[3]["day"] = "2026-12-31"
        self.assertIn("008 ON_TIME", report(self.data))
        self.assertIn("008 A 6 6 6 0", report(self.data))

    def test_individual_deadlines(self):
        self.events[1]["qty"] = 5
        self.plan[1]["due"] = "2026-12-30"
        self.assertIn("007 LATE", report(self.data))
        self.events[1]["qty"] = 3
        self.assertIn("007 INCOMPLETE", report(self.data))

    def test_empty_receipts(self):
        self.events.clear()
        lines = report(self.data)
        self.assertEqual(sum(s.endswith(" INCOMPLETE") for s in lines), 4)
        self.assertIn("007 A 10 0 0 10", lines)

    def test_invalid_rows(self):
        for items, changes in [
            (self.plan, [{"due": "2026-02-29"}, {"order": 7}, {"qty": True}]),
            (self.events, [{"day": "20270101"}, {"day": "2027-02-30"},
                           {"sku": "Z"}, {"order": "X"}, {"id": "01"},
                           {"qty": True}, {"qty": 1.0}, {"qty": 0}, {"qty": -1}]),
        ]:
            old = items[-1]
            for change in changes:
                items[-1] = dict(old, **change)
                with self.subTest(change=change), self.assertRaises(ValueError):
                    report(self.data)
            items[-1] = old

    def test_no_partial_output(self):
        self.plan.append(dict(self.plan[0], qty=99))
        cases = [json.dumps(self.data), RAW.replace('"id":"06"', '"id":"06","id":"06"'),
                 RAW.replace('"id":"06"', '"id":"01"'), RAW[:-3],
                 '{"plan":[],"receipts":[],"receipts":[]}']
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "case.json"
            for raw in cases:
                path.write_text(raw, encoding="utf-8")
                p = subprocess.run([sys.executable, str(ROOT / "delivery.py"), str(path)],
                                   capture_output=True, text=True, timeout=5)
                self.assertEqual((p.returncode, p.stdout, p.stderr), (2, "", "input error\n"))
