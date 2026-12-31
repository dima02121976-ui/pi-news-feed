"""Compare two small UTF-8 material summaries by exact SKU."""
import csv
from decimal import Decimal
import re
import sys


def read_sheet(stream):
    rows = {}
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["sku", "mass", "unit"]:
        raise ValueError("header")
    for line, row in enumerate(reader, 2):
        if len(row) != 3:
            raise ValueError(f"record {line}")
        sku, mass, unit = row
        if not (re.fullmatch(r"[0-9]{1,32}", sku)
                and re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,6})?", mass)
                and unit in ("г", "кг")):
            raise ValueError(f"record {line}")
        grams = Decimal(mass) * (1000 if unit == "кг" else 1)
        rows[sku] = None if sku in rows else grams
    if not rows:
        raise ValueError("empty sheet")
    return rows


def compare(plan, actual):
    for sku in sorted(plan.keys() | actual.keys()):
        if any(sku in sheet and sheet[sku] is None for sheet in (plan, actual)):
            yield sku, "CONFLICT"
        elif sku not in plan:
            yield sku, "NO_PLAN"
        elif sku not in actual:
            yield sku, "NO_ACTUAL"
        else:
            delta = actual[sku] - plan[sku]
            yield sku, f"{delta:+.6f} g" if delta else "OK"


def main(paths):
    if len(paths) != 2:
        print("usage: python3 compare.py PLAN ACTUAL", file=sys.stderr)
        return 2
    sheets = []
    for number, path in enumerate(paths, 1):
        try:
            with open(path, encoding="utf-8-sig", newline="") as stream:
                sheets.append(read_sheet(stream))
        except (ValueError, OSError, csv.Error):
            print(f"input error: file {number}", file=sys.stderr)
            return 2
    different = False
    for sku, status in compare(*sheets):
        print(sku, status)
        different |= status != "OK"
    return int(different)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
