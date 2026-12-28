#!/usr/bin/env python3
"""Pi News educational starter (CC0-1.0).
Fictional readings only; no files, network, OS changes or external dependencies.
"""
from statistics import median
import argparse
import unittest

def summarize(readings):
    if not readings:
        return None
    if any(not isinstance(value, int) or isinstance(value, bool) for value in readings):
        raise ValueError("readings must contain integers")
    return {"minimum": min(readings), "maximum": max(readings),
            "median": median(readings), "count": len(readings)}

class SummaryTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(summarize([18, 22, 24]), {"minimum":18,"maximum":24,"median":22,"count":3})
    def test_empty(self):
        self.assertIsNone(summarize([]))
    def test_bad_values(self):
        with self.assertRaises(ValueError):
            summarize([1, "x"])
    def test_even(self):
        self.assertEqual(summarize([1, 4])["median"], 2.5)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("readings", nargs="*", type=int)
    args = parser.parse_args()
    if args.selftest:
        unittest.main(argv=["starter"], exit=True)
    else:
        print(summarize(args.readings))

if __name__ == "__main__":
    main()
