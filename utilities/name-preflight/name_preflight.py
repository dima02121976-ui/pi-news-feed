#!/usr/bin/env python3
"""Read-only filename preflight for a local folder headed to Windows."""
import argparse
import collections
import json
import os
import re
import unicodedata

VERSION = "0.1.0"
MAX_ENTRIES = 10000
INVALID = frozenset('<>:"/\\|?*')
RESERVED = re.compile(r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])\Z", re.IGNORECASE | re.ASCII)

class PreflightError(ValueError):
    pass

def read_names(path):
    names = []
    try:
        # Scan the specified directory only. No stat of its children, recursion,
        # file contents, or modification. A symlink directory may be supplied.
        with os.scandir(path) as entries:
            for entry in entries:
                if len(names) >= MAX_ENTRIES:
                    raise PreflightError("too_many_entries")
                names.append(entry.name)
    except OSError:
        raise PreflightError("directory_unavailable") from None
    return names

def flags(name):
    result = []
    if any(c in INVALID or ord(c) < 32 for c in name):
        result.append("forbidden_character")
    if name.endswith((".", " ")):
        result.append("trailing_dot_or_space")
    # Win32 device base names also cause problems when followed by an extension.
    stem = name.rstrip(" .").split(".", 1)[0].rstrip(" ")
    if RESERVED.fullmatch(stem):
        result.append("reserved_device_name")
    try:
        units = len(name.encode("utf-16-le")) // 2
    except UnicodeEncodeError:
        result.append("non_unicode_name")
    else:
        if units > 255:
            result.append("long_component")
    return result

def collision_key(name):
    # Conservative portable heuristic, not the exact NTFS comparison algorithm.
    # NFC + case-fold + final dot/space trimming catches common cross-platform conflicts.
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", name).casefold()).rstrip(" .")

def inspect(names, show_names=False):
    if len(names) > MAX_ENTRIES:
        raise PreflightError("too_many_entries")
    counts = collections.Counter()
    by_key = collections.defaultdict(list)
    flagged = []
    flagged_count = 0
    for name in sorted(names):
        fs = flags(name)
        if fs:
            counts.update(fs)
            flagged_count += 1
            if show_names:
                flagged.append({"name": name, "issues": fs})
        by_key[collision_key(name)].append(name)
    groups = sorted(v for v in by_key.values() if len(v) > 1)
    result = {"ok": not counts and not groups, "entries_checked": len(names),
              "flagged_entries": flagged_count, "issue_counts": dict(sorted(counts.items())),
              "possible_collision_groups": len(groups),
              "entries_in_possible_collisions": sum(map(len, groups))}
    if show_names:
        result["flagged_names"] = flagged
        result["possible_collision_names"] = groups
    return result

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument("directory")
    p.add_argument("--show-names", action="store_true",
                   help="include issue and collision filenames in local JSON output")
    a = p.parse_args(argv)
    try:
        result = inspect(read_names(a.directory), a.show_names)
    except PreflightError as exc:
        print(json.dumps({"ok": False, "code": str(exc)}, sort_keys=True))
        return 2
    # ASCII escaping preserves uncertain or invalid Unicode names in opt-in reports.
    print(json.dumps(result, sort_keys=True, ensure_ascii=True))
    return 0 if result["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
