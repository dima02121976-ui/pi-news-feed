"""Find all conflicting pairs in a small trusted JSON snapshot."""
from datetime import date
from itertools import combinations
import json
import re
import sys


def unique_fields(items):
    record = dict(items)
    if len(record) != len(items):
        raise ValueError
    return record


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError
    return date.fromisoformat(value)


def conflicts(rows):
    if not isinstance(rows, list):
        raise ValueError
    seen = set()
    groups = {}
    for row in rows:
        fields = {"ref", "unit", "arrival", "departure", "active"}
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError
        ref, unit = row["ref"], row["unit"]
        for key in (ref, unit):
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", key):
                raise ValueError
        if ref in seen or type(row["active"]) is not bool:
            raise ValueError
        seen.add(ref)
        start, end = day(row["arrival"]), day(row["departure"])
        if start >= end:
            raise ValueError
        if row["active"]:
            groups.setdefault(unit, []).append((ref, start, end))

    for unit in sorted(groups):
        for left, right in combinations(sorted(groups[unit]), 2):
            start = max(left[1], right[1])
            end = min(left[2], right[2])
            if start < end:
                yield f"{unit} {left[0]} {right[0]} [{start},{end})"


def main(args):
    if len(args) != 1:
        print("usage: python3 overlap.py FILE", file=sys.stderr)
        return 2
    try:
        with open(args[0], encoding="utf-8") as stream:
            rows = json.load(stream, object_pairs_hook=unique_fields)
        status = 0
        for pair in conflicts(rows):
            print(pair)
            status = 1
        return status
    except (ValueError, OSError, RecursionError):
        print("input error", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
