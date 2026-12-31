"""Compare two small, synthetic log snapshots in first-seen order."""
import sys
from datetime import datetime
from pathlib import Path


def reconcile(paths):
    seen = {}
    repeats = 0
    for part, path in enumerate(paths, 1):
        with Path(path).open(encoding="utf-8") as stream:
            for line, raw in enumerate(stream, 1):
                place = f"{part}:{line}"
                stamp, run, seq, message = raw.rstrip("\n").split(" ", 3)
                datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
                if not (run and seq.isascii() and seq.isdecimal()
                        and not seq.startswith("0") and message.strip()):
                    raise ValueError
                key = run, seq
                payload = stamp, message
                if key not in seen:
                    seen[key] = payload, place
                    continue
                previous, origin = seen[key]
                if previous != payload:
                    raise RuntimeError(f"conflict {run}/{seq} {origin} {place}")
                repeats += 1
    return seen, repeats


def main(args):
    if len(args) != 2:
        print("usage: python3 check.py OLD NEW", file=sys.stderr)
        return 2
    try:
        events, repeats = reconcile(args)
    except RuntimeError as err:
        print(err, file=sys.stderr)
        return 1
    except (OSError, ValueError):
        print("input error", file=sys.stderr)
        return 2
    print(f"unique={len(events)} repeats={repeats}")
    for run, seq in events:
        print(f"{run}/{seq}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
