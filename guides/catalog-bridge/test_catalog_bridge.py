import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD, NEW = [json.loads((ROOT / name).read_text(encoding="utf-8"))
            for name in ("old.json", "new.json")]


def row(sku, price, supplier="A"):
    return dict(supplier=supplier, sku=sku, unit_price=price)


class CatalogTest(unittest.TestCase):
    def check(self, old, new, expected=None):
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp) / name for name in ("old.json", "new.json")]
            data = [x if isinstance(x, bytes) else json.dumps(x).encode()
                    for x in (old, new)]
            for path, raw in zip(files, data):
                path.write_bytes(raw)
            p = subprocess.run([sys.executable, ROOT / "catalog_bridge.py", *files],
                               cwd=tmp, capture_output=True, timeout=5)
            self.assertEqual([f.read_bytes() for f in files], data)
            if expected is None:
                self.assertEqual(p.returncode, 2)
                self.assertEqual(p.stdout, b"")
                self.assertTrue(p.stderr)
                return
            self.assertEqual((p.returncode, p.stderr), (0, b""))
            result = json.loads(p.stdout)
            self.assertEqual(result, dict(zip(
                ("price_change", "added", "removed", "total_change"), expected)))
            self.assertTrue(all(type(v) is int for v in result.values()))
            total = sum(r["unit_price"] for r in new) - sum(r["unit_price"] for r in old)
            self.assertEqual(result["total_change"], total)
            self.assertEqual(result["price_change"] + result["added"] - result["removed"], total)

    def test_example_and_order(self):
        for a in (OLD, OLD[::-1]):
            for b in (NEW, NEW[::-1]):
                self.check(a, b, (40, 610, 500, 150))
        self.check(NEW, OLD, (-40, 500, 610, -150))

    def test_empty(self):
        self.check([], [], (0, 0, 0, 0))
        self.check([], NEW, (0, 1100, 0, 1100))
        self.check(OLD, [], (0, 0, 950, -950))

    def test_zero_is_present(self):
        self.check([row("X", 0)], [row("X", 30)], (30, 0, 0, 30))
        self.check([row("X", 30)], [row("X", 0)], (-30, 0, 0, -30))

    def test_leading_zeroes(self):
        self.check([row("007", 4), row("7", 6)], [row("7", 5)], (-1, 0, 4, -5))

    def test_duplicates(self):
        self.check(OLD + OLD, NEW)
        self.check(OLD, NEW + [row("S100", 0)])
        self.check(OLD, b'[{"supplier":"A","sku":"7","sku":"8","unit_price":1}]')

    def test_identifiers(self):
        for field in ("sku", "supplier"):
            for bad in ("", "  ", " A", 7, None):
                self.check(OLD, [dict(NEW[0], **{field: bad})])

    def test_prices(self):
        for bad in (True, False, -1, 1.0, "5", None):
            self.check(OLD, NEW + [row("X", bad)])

    def test_invalid_end_and_shape(self):
        for bad in (json.dumps(NEW).encode() + b"x", b"[", b"\xff", {}, [{}], [1]):
            self.check(OLD, bad)


if __name__ == "__main__":
    unittest.main()
