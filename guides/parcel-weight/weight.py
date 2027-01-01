"""Compare three educational parcel rules. All output masses are grams."""
import json
from math import prod
import re
import sys


def require(condition):
    if not condition:
        raise ValueError


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def rounded(fifths):
    return ((fifths + 2499) // 2500) * 500


def report(rows):
    require(isinstance(rows, list) and rows)
    orders = {}
    for row in rows:
        require(isinstance(row, dict) and set(row) == {"order", "box", "grams", "cm"})
        order, box = row["order"], row["box"]
        for key in (order, box):
            require(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_-]+", key))
        boxes = orders.setdefault(order, {})
        require(box not in boxes)
        dims = row["cm"]
        require(isinstance(dims, list) and len(dims) == 3)
        for n in [row["grams"], *dims]:
            require(type(n) is int and 0 < n <= 10**9)
        boxes[box] = (5 * row["grams"], prod(dims))

    lines = []
    for order in sorted(orders):
        boxes = orders[order].values()
        maxima = [max(pair) for pair in boxes]
        a = sum(map(rounded, maxima))
        b = rounded(sum(maxima))
        c = rounded(max(sum(axis) for axis in zip(*boxes)))
        lines.append(f"{order} {a} {b} {c} {a-b} {b-c}")
    return lines


def main(args):
    try:
        require(len(args) == 1)
        with open(args[0], encoding="utf-8") as stream:
            lines = report(json.load(stream, object_pairs_hook=unique))
    except (ValueError, OSError, RecursionError):
        print("input error", file=sys.stderr)
        return 2
    print("order A_g B_g C_g rounding_g mixing_g")
    print(*lines, sep="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
