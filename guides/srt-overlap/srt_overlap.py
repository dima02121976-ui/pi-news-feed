"""Read a bounded SRT subset and report pair durations in milliseconds."""
import re
import sys

MAX_BYTES = 131072
MAX_BLOCKS = 200
STAMP = r"[0-9]{2}:[0-5][0-9]:[0-5][0-9],[0-9]{3}"
TIMING = re.compile(f"({STAMP}) --> ({STAMP})")


def milliseconds(stamp):
    h, m, s, ms = map(int, re.split("[:,]", stamp))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def parse(data):
    if len(data) > MAX_BYTES:
        raise ValueError
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    if any(c in text for c in ("\r", "\x00", "\ufeff")):
        raise ValueError
    blocks = text.removesuffix("\n").split("\n\n")
    if len(blocks) > MAX_BLOCKS:
        raise ValueError
    seen = set()
    cues = []
    for block in blocks:
        lines = block.split("\n")
        if len(lines) < 3 or not re.fullmatch(r"[1-9][0-9]{0,8}", lines[0]):
            raise ValueError
        number = int(lines[0])
        match = TIMING.fullmatch(lines[1])
        if number in seen or not match:
            raise ValueError
        if any(not line.strip() or "-->" in line for line in lines[2:]):
            raise ValueError
        start, end = map(milliseconds, match.groups())
        if start >= end:
            raise ValueError
        seen.add(number)
        cues.append((start, end, number))
    return cues


def overlaps(cues):
    active = {}
    for start, end, number in sorted(cues):
        active = {i: stop for i, stop in active.items() if stop > start}
        for i, stop in active.items():
            yield min(i, number), max(i, number), min(stop, end) - start
        active[number] = end


def main(args):
    try:
        path, = args
        with open(path, "rb") as source:
            cues = parse(source.read(MAX_BYTES + 1))
    except (OSError, ValueError):
        print("Invalid input. Usage: python3 srt_overlap.py FILE", file=sys.stderr)
        return 2
    for row in overlaps(cues):
        print(*row)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
