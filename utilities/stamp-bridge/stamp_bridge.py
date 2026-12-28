#!/usr/bin/env python3
"""Offline, strict conversion of a single timestamp for publication logs."""
import argparse
import datetime as dt
import json
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

VERSION = "0.1.0"
UTC = dt.timezone.utc
EPOCH = dt.datetime(1970, 1, 1, tzinfo=UTC)
ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})?\Z")
INTEGER = re.compile(r"[+-]?[0-9]{1,18}\Z")
ZONE = re.compile(r"[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*\Z")

class StampError(ValueError):
    pass

def get_zone(name):
    if not isinstance(name, str) or len(name) > 80 or not ZONE.fullmatch(name):
        raise StampError("invalid_zone")
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise StampError("zone_unavailable") from None

def parse_iso(text, source_zone=None, fold=None):
    if not isinstance(text, str) or not ISO.fullmatch(text):
        raise StampError("invalid_iso")
    suffix = text[-6:]
    if re.fullmatch(r"[+-][0-9]{2}:[0-9]{2}", suffix):
        if int(suffix[1:3]) > 23 or int(suffix[4:6]) > 59 or suffix == "-00:00":
            raise StampError("invalid_offset")
    try:
        instant = dt.datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)
    except ValueError:
        raise StampError("invalid_iso") from None
    if instant.tzinfo is not None:
        if source_zone is not None or fold is not None:
            raise StampError("source_option_not_allowed")
        return instant.astimezone(UTC)
    if source_zone is None:
        raise StampError("source_zone_required")
    zone = get_zone(source_zone)
    candidates = {}
    for f in (0, 1):
        a = instant.replace(tzinfo=zone, fold=f)
        u = a.astimezone(UTC)
        back = u.astimezone(zone)
        if back.replace(tzinfo=None) == instant:
            candidates[f] = u
    if not candidates:
        raise StampError("nonexistent_local_time")
    if len(set(candidates.values())) == 1:
        if fold is not None:
            raise StampError("fold_not_needed")
        return next(iter(candidates.values()))
    if fold not in (0, 1):
        raise StampError("ambiguous_local_time")
    return candidates[fold]

def parse_unix(text, unit):
    if not isinstance(text, str) or not INTEGER.fullmatch(text):
        raise StampError("invalid_unix")
    n = int(text)
    if unit == "seconds":
        return EPOCH + dt.timedelta(seconds=n)
    if unit == "milliseconds":
        seconds, millis = divmod(n, 1000)
        return EPOCH + dt.timedelta(seconds=seconds, microseconds=millis * 1000)
    raise StampError("invalid_unit")

def convert(text, kind, target_zone, source_zone=None, fold=None):
    try:
        zone = get_zone(target_zone)
        if kind == "iso":
            utc = parse_iso(text, source_zone, fold)
        elif kind in ("seconds", "milliseconds"):
            if source_zone is not None or fold is not None:
                raise StampError("source_option_not_allowed")
            utc = parse_unix(text, kind)
        else:
            raise StampError("invalid_kind")
        delta = utc - EPOCH
        unix_us = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
        local = utc.astimezone(zone)
        return {"ok": True, "utc": utc.isoformat().replace("+00:00", "Z"),
                "local": local.isoformat(), "target_zone": target_zone,
                "local_date": local.date().isoformat(), "local_fold": local.fold,
                "unix_microseconds": unix_us}
    except (OverflowError, OSError):
        raise StampError("timestamp_out_of_range") from None

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--iso")
    g.add_argument("--unix-seconds")
    g.add_argument("--unix-milliseconds")
    p.add_argument("--to", required=True, metavar="ZONE")
    p.add_argument("--from-zone", metavar="ZONE")
    p.add_argument("--fold", type=int, choices=(0, 1))
    a = p.parse_args(argv)
    kind, value = next((k, v) for k, v in (("iso", a.iso), ("seconds", a.unix_seconds),
                                             ("milliseconds", a.unix_milliseconds)) if v is not None)
    try:
        result = convert(value, kind, a.to, a.from_zone, a.fold)
    except StampError as exc:
        print(json.dumps({"ok": False, "code": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
