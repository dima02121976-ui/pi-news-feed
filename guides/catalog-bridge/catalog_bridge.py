"""Reconcile the sums of two small price lists, one unit per row."""
import json
import sys


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON field")
    return obj


def load_catalog(path):
    with open(path, encoding="utf-8") as source:
        rows = json.load(source, object_pairs_hook=unique_fields)
    if not isinstance(rows, list):
        raise ValueError("expected an array")
    prices = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"supplier", "sku", "unit_price"}:
            raise ValueError("invalid fields")
        key = (row["supplier"], row["sku"])
        if any(not isinstance(s, str) or not s.strip() or s != s.strip() for s in key):
            raise ValueError("invalid identifier")
        if key in prices:
            raise ValueError("duplicate position")
        price = row["unit_price"]
        if type(price) is not int or price < 0:
            raise ValueError("invalid price")
        prices[key] = price
    return prices


def bridge(old, new):
    common = old.keys() & new.keys()
    change = sum(new[k] - old[k] for k in common)
    added = sum(new[k] for k in new.keys() - old.keys())
    removed = sum(old[k] for k in old.keys() - new.keys())
    total = sum(new.values()) - sum(old.values())
    if change + added - removed != total:
        raise ArithmeticError("balance mismatch")
    return dict(price_change=change, added=added, removed=removed, total_change=total)


def main(args):
    try:
        before, after = args
        result = bridge(load_catalog(before), load_catalog(after))
        output = json.dumps(result)
    except (ValueError, OSError, RecursionError):
        print("Invalid input. Usage: python3 catalog_bridge.py OLD NEW", file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
