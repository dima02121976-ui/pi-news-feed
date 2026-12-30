"""Compare two network prefixes offline."""
import argparse
import ipaddress
import json
import re


def network(value):
    if not re.fullmatch(r'[0-9A-Fa-f:.]+/(0|[1-9][0-9]{0,2})', value):
        raise ValueError("expected address/prefix, e.g. 192.0.2.0/24")
    return ipaddress.ip_network(value, strict=True)


def compare(left, right):
    a, b = network(left), network(right)
    if a.version != b.version:
        raise ValueError("use two networks of the same IP version")
    if a == b:
        relation, common = "equal", a
    elif a.subnet_of(b):
        relation, common = "a_inside_b", a
    elif b.subnet_of(a):
        relation, common = "b_inside_a", b
    else:
        relation, common = "disjoint", None
    return dict(a=str(a), b=str(b), relation=relation,
                intersection=str(common) if common else None,
                addresses=str(common.num_addresses if common else 0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a")
    parser.add_argument("b")
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.a, args.b), indent=2))
    except ValueError as error:
        parser.error(str(error))
