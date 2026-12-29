#!/usr/bin/env python3
"""Estimate transfer duration from explicit volume and rate; never measure a network."""
import argparse
from fractions import Fraction
import json
import re
import sys

VERSION = "0.1.0"
BYTE_UNITS = {"B": 1, "kB": 10**3, "MB": 10**6, "GB": 10**9, "TB": 10**12,
              "KiB": 2**10, "MiB": 2**20, "GiB": 2**30, "TiB": 2**40}
BIT_RATES = {"bps": 1, "kbps": 10**3, "Mbps": 10**6, "Gbps": 10**9, "Tbps": 10**12,
             "Kibit/s": 2**10, "Mibit/s": 2**20, "Gibit/s": 2**30, "Tibit/s": 2**40}
RATES = {**BIT_RATES, **{u + "/s": 8 * n for u, n in BYTE_UNITS.items()}}
NUMBER = re.compile(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,6})?\Z", re.ASCII)
MAX_VOLUME_BYTES = 10**18
MAX_RATE_BITS = 10**15
MAX_SECONDS = 10**15


class InputError(ValueError):
    """Fixed, non-sensitive error messages for unsupported input."""


def parse_number(value):
    """Bounded, exact nonnegative decimal input; no float or exponent."""
    if not isinstance(value, str) or len(value) > 19 or not NUMBER.fullmatch(value):
        raise InputError("invalid_number")
    whole, dot, fractional = value.partition(".")
    scale = 10**len(fractional)
    return Fraction(int(whole) * scale + (int(fractional) if dot else 0), scale)


def ceil_fraction(value):
    return (value.numerator + value.denominator - 1) // value.denominator


def format_duration(seconds):
    days, remaining = divmod(seconds, 86400)
    hours, remaining = divmod(remaining, 3600)
    minutes, secs = divmod(remaining, 60)
    return f"{days}d {hours:02}:{minutes:02}:{secs:02}"


def estimate(volume, volume_unit, rate, rate_unit, efficiency="100"):
    """Return ceiling seconds under ideal and explicitly chosen model efficiency."""
    if not isinstance(volume_unit, str) or volume_unit not in BYTE_UNITS:
        raise InputError("invalid_volume_unit")
    if not isinstance(rate_unit, str) or rate_unit not in RATES:
        raise InputError("invalid_rate_unit")
    size_bytes = parse_number(volume) * BYTE_UNITS[volume_unit]
    rate_bits = parse_number(rate) * RATES[rate_unit]
    pct = parse_number(efficiency)
    if size_bytes > MAX_VOLUME_BYTES:
        raise InputError("volume_out_of_range")
    if not 0 < rate_bits <= MAX_RATE_BITS:
        raise InputError("rate_out_of_range")
    if not 1 <= pct <= 100:
        raise InputError("efficiency_out_of_range")
    ideal = ceil_fraction(8 * size_bytes / rate_bits)
    scenario = ceil_fraction(8 * size_bytes * 100 / (rate_bits * pct))
    if scenario > MAX_SECONDS:
        raise InputError("duration_out_of_range")
    pct_label = efficiency.rstrip("0").rstrip(".") if "." in efficiency else efficiency
    return {"model": "constant_rate", "efficiency_percent": pct_label,
            "ideal_seconds_ceiling": ideal, "ideal_duration": format_duration(ideal),
            "scenario_seconds_ceiling": scenario, "scenario_duration": format_duration(scenario)}


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Ошибка: неверные аргументы. См. --help.\n")


def main(argv=None):
    p = SafeParser(description="Transfer ETA — оценка длительности передачи, не измерение.")
    p.add_argument("volume", help="объём, число с точкой при необходимости")
    p.add_argument("volume_unit", choices=BYTE_UNITS)
    p.add_argument("rate", help="скорость, число с точкой при необходимости")
    p.add_argument("rate_unit", choices=RATES)
    p.add_argument("--efficiency", default="100", help="доля заявленной скорости, 1..100 процентов")
    p.add_argument("--json", action="store_true", help="JSON для локальной автоматизации")
    p.add_argument("--version", action="version", version=VERSION)
    args = p.parse_args(argv)
    try:
        result = estimate(args.volume, args.volume_unit, args.rate, args.rate_unit, args.efficiency)
    except InputError as exc:
        print(f"Ошибка ввода: {exc}. См. --help.", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    else:
        print(f"Идеальная модель: {result['ideal_seconds_ceiling']} с ({result['ideal_duration']})")
        print(f"При доле скорости {result['efficiency_percent']}%: "
              f"{result['scenario_seconds_ceiling']} с ({result['scenario_duration']})")
        print("Это расчёт при постоянной скорости, не фактическое измерение.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
