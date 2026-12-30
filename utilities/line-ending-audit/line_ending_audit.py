"""LineEnding Audit 0.1.0 — inspect one trusted local regular file."""
import json
import os
import stat
import sys

LIMIT = 4 * 1024 * 1024


def inspect_bytes(data):
    if len(data) > LIMIT:
        return {"error": "size"}
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return {"error": "encoding"}
    if b"\0" in data:
        return {"error": "nul"}
    data = data.removeprefix(b"\xef\xbb\xbf")
    pairs = data.count(b"\r\n")
    counts = {"LF": data.count(b"\n") - pairs,
              "CRLF": pairs, "CR": data.count(b"\r") - pairs}
    kinds = [key for key, value in counts.items() if value]
    style = "none" if data else "empty"
    if kinds:
        style = kinds[0] if len(kinds) == 1 else "mixed"
    return dict(counts, style=style, final=data.endswith((b"\r", b"\n")))


def audit(path):
    if not path or path.startswith(("//", "\\\\")) or "://" in path:
        return {"error": "input"}
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode):
            return {"error": "type"}
        if info.st_size > LIMIT:
            return {"error": "size"}
        with open(path, "rb") as stream:
            current = os.fstat(stream.fileno())
            if not stat.S_ISREG(current.st_mode) or not os.path.samestat(info, current):
                return {"error": "changed"}
            return inspect_bytes(stream.read(LIMIT + 1))
    except (OSError, ValueError):
        return {"error": "input"}


def main(args):
    if args in (["-h"], ["--help"]):
        print("LineEnding Audit 0.1.0 | python -B line_ending_audit.py FILE")
        return 0
    result = audit(args[0]) if len(args) == 1 else {"error": "usage"}
    print(json.dumps(result))
    return 2 if "error" in result else int(result["style"] == "mixed")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
