"""Estimate line values from a small trusted price history."""
from datetime import date
import json
import re
import sys


def unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError
    return result


def require(condition):
    if not condition:
        raise ValueError


def rows(items, fields):
    require(isinstance(items, list))
    for row in items:
        require(isinstance(row, dict) and set(row) == set(fields))
        for field in ("sku", "id"):
            if field in row:
                key = row[field]
                require(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_-]+", key))
        yield row


def day(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value))
    return date.fromisoformat(value)


def report(data):
    require(isinstance(data, dict) and set(data) == {"prices", "sales"})
    history = {}
    for p in rows(data["prices"], ("sku", "since", "kopecks")):
        amount = p["kopecks"]
        require(type(amount) is int and amount >= 0)
        rates = history.setdefault(p["sku"], {})
        rates.setdefault(day(p["since"]), set()).add(amount)

    lines = {}
    for sale in rows(data["sales"], ("id", "sku", "day", "qty")):
        key, sku, qty = sale["id"], sale["sku"], sale["qty"]
        require(key not in lines and type(qty) is int and qty > 0)
        when = day(sale["day"])
        rates = history.get(sku, {})
        since = max((d for d in rates if d <= when), default=None)
        if since is None:
            value = "MISSING"
        elif len(rates[since]) > 1:
            value = f"CONFLICT {since}"
        else:
            price, = rates[since]
            value = f"OK {since} {price} {price * qty}"
        lines[key] = f"{key} {sku} {value}"
    return [lines[k] for k in sorted(lines)]


def main(args):
    try:
        require(len(args) == 1)
        with open(args[0], encoding="utf-8") as stream:
            lines = report(json.load(stream, object_pairs_hook=unique))
    except (ValueError, OSError, RecursionError):
        print("input error", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    return int(any(line.split()[2] != "OK" for line in lines))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
