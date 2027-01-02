"""Check accepted quantities against a small, trusted delivery plan."""
from datetime import date
import json
import re
import sys


def require(ok):
    if not ok:
        raise ValueError


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def rows(items, event):
    require(isinstance(items, list))
    fields = {"order", "sku", "qty"} | ({"id", "day"} if event else {"due"})
    for item in items:
        require(isinstance(item, dict) and set(item) == fields)
        for name in fields & {"order", "sku", "id"}:
            key = item[name]
            require(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_-]+", key))
        qty = item["qty"]
        require(type(qty) is int and qty > 0)
        day = item["day" if event else "due"]
        require(isinstance(day, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day))
        yield (item["order"], item["sku"]), qty, date.fromisoformat(day), item.get("id")


def report(data):
    require(isinstance(data, dict) and set(data) == {"plan", "receipts"})
    plan = {}
    for key, qty, due, _ in rows(data["plan"], False):
        require(key not in plan)
        plan[key] = (qty, due)
    require(plan)

    seen = set()
    timely = dict.fromkeys(plan, 0)
    total = dict.fromkeys(plan, 0)
    for key, qty, day, ref in rows(data["receipts"], True):
        require(key in plan and ref not in seen)
        seen.add(ref)
        total[key] += qty
        if day <= plan[key][1]:
            timely[key] += qty

    lines = ["order sku plan by_due total missing"]
    ranks = {}
    for key in sorted(plan):
        order, sku = key
        need, _ = plan[key]
        missing = max(0, need - total[key])
        rank = 2 if missing else int(timely[key] < need)
        ranks[order] = max(ranks.get(order, 0), rank)
        lines.append(f"{order} {sku} {need} {timely[key]} {total[key]} {missing}")
    labels = ["ON_TIME", "LATE", "INCOMPLETE"]
    return lines + [f"{order} {labels[rank]}" for order, rank in ranks.items()]


def main(args):
    try:
        require(len(args) == 1)
        with open(args[0], encoding="utf-8") as stream:
            result = report(json.load(stream, object_pairs_hook=unique))
    except (ValueError, OSError, RecursionError):
        print("input error", file=sys.stderr)
        return 2
    print(*result, sep="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
