#!/usr/bin/env python3
"""JSON Guard 0.1.0: bounded, read-only JSON syntax and interoperability checks."""
import argparse
import json
import os
import stat
import sys

VERSION = "0.1.0"
MAX_BYTES = 4 * 1024 * 1024
MAX_CONTAINER_DEPTH = 64


class ValidationIssue(Exception):
    pass


class NumberToken:
    """A placeholder: validate number grammar without converting its value."""


NUMBER = NumberToken()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationIssue("duplicate_key")
        result[key] = value
    return result


def nonstandard_constant(_token):
    raise ValidationIssue("nonstandard_number")


def check_unicode(text):
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        raise ValidationIssue("unpaired_surrogate")


def summarize(root):
    root_type = (
        "object" if isinstance(root, dict) else
        "array" if isinstance(root, list) else
        "number" if root is NUMBER else
        "string" if isinstance(root, str) else
        "boolean" if isinstance(root, bool) else "null"
    )
    objects = arrays = max_depth = 0
    stack = [(root, 0)]
    while stack:
        value, parent_depth = stack.pop()
        if isinstance(value, (dict, list)):
            depth = parent_depth + 1
            if depth > MAX_CONTAINER_DEPTH:
                raise ValidationIssue("nesting_limit")
            max_depth = max(max_depth, depth)
            if isinstance(value, dict):
                objects += 1
                for key in value:
                    check_unicode(key)
                stack.extend((child, depth) for child in value.values())
            else:
                arrays += 1
                stack.extend((child, depth) for child in value)
        elif isinstance(value, str):
            check_unicode(value)
    return {
        "root_type": root_type, "objects": objects, "arrays": arrays,
        "max_container_depth": max_depth,
    }


def validate_bytes(data):
    if len(data) > MAX_BYTES:
        return 2, {"ok": False, "code": "size_limit"}
    if data.startswith(b"\xef\xbb\xbf"):
        return 1, {"ok": False, "code": "utf8_bom"}
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return 1, {"ok": False, "code": "invalid_utf8"}
    try:
        root = json.loads(
            text, object_pairs_hook=unique_object, parse_constant=nonstandard_constant,
            parse_int=lambda _s: NUMBER, parse_float=lambda _s: NUMBER,
        )
        return 0, {"ok": True, **summarize(root)}
    except json.JSONDecodeError as error:
        return 1, {"ok": False, "code": "invalid_syntax",
                   "line": error.lineno, "column": error.colno}
    except ValidationIssue as error:
        return 1, {"ok": False, "code": str(error)}
    except RecursionError:
        return 1, {"ok": False, "code": "nesting_limit"}


def inspect_file(path):
    fd = None
    try:
        if not stat.S_ISREG(os.stat(path).st_mode):
            return 2, {"ok": False, "code": "not_regular_file"}
        # Nonblocking open prevents accidentally waiting on a substituted FIFO
        # on platforms that offer O_NONBLOCK. Then verify the opened file.
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        fd = os.open(path, flags)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            return 2, {"ok": False, "code": "not_regular_file"}
        if info.st_size > MAX_BYTES:
            return 2, {"ok": False, "code": "size_limit"}
        with os.fdopen(fd, "rb") as stream:
            fd = None
            data = stream.read(MAX_BYTES + 1)
        return validate_bytes(data)
    except OSError:
        return 2, {"ok": False, "code": "unreadable"}
    finally:
        if fd is not None:
            os.close(fd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("file", help="path to a locally stored UTF-8 JSON file")
    args = parser.parse_args(argv)
    status, report = inspect_file(args.file)
    print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    return status


if __name__ == "__main__":
    sys.exit(main())
