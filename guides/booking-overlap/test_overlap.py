import json
from pathlib import Path
import unittest

from overlap import conflicts, unique_fields

DATA = json.loads(Path(__file__).with_name("sample.json").read_text(encoding="utf-8"))
EXPECTED = """A 01 02 [2026-12-30,2027-01-01)
A 01 03 [2027-01-02,2027-01-04)
B 05 06 [2027-01-02,2027-01-05)
B 05 07 [2027-01-03,2027-01-04)
B 06 07 [2027-01-03,2027-01-04)
""".splitlines()


class Booking(unittest.TestCase):
    def test_nested(self):
        self.assertEqual(list(conflicts(DATA[:4])), EXPECTED[:2])

    def test_triple(self):
        self.assertEqual(list(conflicts(DATA[4:7])), EXPECTED[2:])

    def test_touching(self):
        self.assertEqual(list(conflicts([DATA[0], DATA[3]])), [])

    def test_cancelled(self):
        self.assertEqual(list(conflicts([DATA[4], DATA[-1]])), [])

    def test_order_and_units(self):
        self.assertEqual(list(conflicts(DATA[::-1])), EXPECTED)

    def test_bad_dates(self):
        for value in ("2027-02-29", "20270103", "2027-01-06", "2027-01-07", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                list(conflicts([dict(DATA[0], arrival=value)]))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            list(conflicts(DATA + [dict(DATA[0], active=False)]))
        with self.assertRaises(ValueError):
            unique_fields([("unit", "A"), ("unit", "B")])

    def test_types(self):
        for patch in ({"active": 1}, {"active": "false"}, {"ref": 1}, {"unit": ""}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                list(conflicts([dict(DATA[0], **patch)]))
