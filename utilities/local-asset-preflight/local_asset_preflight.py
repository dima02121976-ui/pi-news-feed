#!/usr/bin/env python3
"""Check simple local HTML asset references without opening assets or the network."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
import os
from pathlib import PurePosixPath
import re
import stat
import sys
from urllib.parse import unquote_to_bytes, urlsplit

MAX_HTML = 1 << 20
MAX_REFS = 5000
MAX_REF = 4096
SKIP_SCHEMES = {"http", "https", "data", "blob", "mailto"}
BAD_PERCENT = re.compile(r"%(?![0-9a-fA-F]{2})")
ENCODED_SEPARATOR = re.compile(r"%2f|%5c", re.I)


class InputError(Exception):
    pass


def _control(s):
    return any(ord(c) < 32 or ord(c) == 127 for c in s)


def _component_ok(s):
    return bool(s) and not any(c in s for c in "\\:/<>|\"?*#") and not _control(s)


def _normalize(base, path):
    """Pure lexical URL path, never resolve a symlink."""
    if path.startswith("/") or path.endswith(("/", "/.", "/..")) or path in ("", ".", ".."):
        return "unsupported", None
    parts = list(base)
    for p in path.split("/"):
        if p in ("", "."):
            continue
        if p == "..":
            if not parts:
                return "escape", None
            parts.pop()
        elif _component_ok(p):
            parts.append(p)
        else:
            return "unsupported", None
    if not parts:
        return "unsupported", None
    return "local", parts


def _reference(base, raw):
    if not isinstance(raw, str) or not raw or len(raw) > MAX_REF or _control(raw):
        return "unsupported", None
    if raw != raw.strip() or "\\" in raw:
        return "unsupported", None
    try:
        split = urlsplit(raw)
    except ValueError:
        return "unsupported", None
    scheme = split.scheme.lower()
    if scheme in SKIP_SCHEMES:
        return "skipped", None
    if scheme:
        return "unsupported", None
    if raw.startswith("//"):
        return ("skipped", None) if split.netloc else ("unsupported", None)
    if split.netloc:
        return "unsupported", None
    if raw.startswith("#"):
        return "skipped", None
    path = split.path
    if BAD_PERCENT.search(path) or ENCODED_SEPARATOR.search(path):
        return "unsupported", None
    try:
        decoded = unquote_to_bytes(path).decode("utf-8", "strict")
    except (UnicodeError, ValueError):
        return "unsupported", None
    if len(decoded.encode("utf-8")) > MAX_REF:
        return "unsupported", None
    return _normalize(base, decoded)


class AssetParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs = []
        self.has_base = False

    def handle_starttag(self, tag, attrs):
        values = {}
        for key, value in attrs:
            values.setdefault(key, []).append(value)
        if tag == "base" and "href" in values:
            self.has_base = True
        if tag == "img" and "src" in values:
            candidates = values["src"]
        elif tag == "link" and any(
                "stylesheet" in (v or "").lower().split()
                for v in values.get("rel", [])):
            candidates = values.get("href", [])
            if len(values["rel"]) != 1:
                candidates = []
        else:
            return
        if len(self.refs) >= MAX_REFS:
            raise InputError("too_many_references")
        self.refs.append(candidates[0] if len(candidates) == 1 else None)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)


def _dirflags():
    # Deliberately fail closed on platforms lacking dir_fd + no-follow.
    if (os.open not in os.supports_dir_fd or os.stat not in os.supports_dir_fd
            or os.stat not in os.supports_follow_symlinks
            or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY")):
        raise InputError("platform_unsupported")
    return os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def _walk_parent(rootfd, parts):
    fd = os.dup(rootfd)
    try:
        for component in parts[:-1]:
            nxt = os.open(component, _dirflags(), dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise


def _asset_status(rootfd, parts):
    fd = None
    try:
        fd = _walk_parent(rootfd, parts)
        st = os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
        return "ok" if stat.S_ISREG(st.st_mode) else "unsupported"
    except FileNotFoundError:
        return "missing"
    except (OSError, ValueError, UnicodeError):
        return "unsupported"
    finally:
        if fd is not None:
            os.close(fd)


def _read_html(rootfd, name):
    if not isinstance(name, str) or len(name) > MAX_REF or _control(name):
        raise InputError("invalid_html_path")
    # HTML filename is a literal root-relative path, not a URL.
    kind, parts = _normalize([], name)
    if (kind != "local" or not parts or ".." in name.split("/")
            or PurePosixPath(name).suffix.lower() not in (".html", ".htm")):
        raise InputError("invalid_html_path")
    fd = source = None
    try:
        fd = _walk_parent(rootfd, parts)
        st = os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
        if not stat.S_ISREG(st.st_mode):
            raise InputError("html_not_regular")
        if st.st_size > MAX_HTML:
            raise InputError("html_too_large")
        flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
        source = os.open(parts[-1], flags, dir_fd=fd)
        current = os.fstat(source)
        if (not stat.S_ISREG(current.st_mode)
                or (st.st_dev, st.st_ino) != (current.st_dev, current.st_ino)):
            raise InputError("html_changed")
        with os.fdopen(source, "rb") as f:
            source = None
            b = f.read(MAX_HTML + 1)
        if len(b) > MAX_HTML:
            raise InputError("html_too_large")
        try:
            return parts[:-1], b.decode("utf-8-sig", "strict")
        except UnicodeError:
            raise InputError("html_invalid_utf8") from None
    except (OSError, ValueError, UnicodeError):
        raise InputError("html_unavailable") from None
    finally:
        if source is not None:
            os.close(source)
        if fd is not None:
            os.close(fd)


def check(root, html_path):
    fd = None
    try:
        fd = os.open(root, _dirflags())
        base, text = _read_html(fd, html_path)
        parser = AssetParser()
        try:
            parser.feed(text)
            parser.close()
        except AssertionError:
            raise InputError("html_parser_error") from None
        if parser.has_base:
            raise InputError("base_href_unsupported")
        counts = Counter({x: 0 for x in ("ok", "missing", "escape", "unsupported", "skipped")})
        first = None
        for index, value in enumerate(parser.refs, 1):
            kind, parts = _reference(base, value)
            if kind == "local":
                kind = _asset_status(fd, parts)
            counts[kind] += 1
            if first is None and kind in ("missing", "escape", "unsupported"):
                first = {"reference_number": index, "kind": kind}
        return (0 if first is None else 1), {
            "ok": first is None, "references": len(parser.refs),
            "counts": dict(counts), "first_issue": first}
    except InputError as e:
        return 2, {"ok": False, "code": str(e)}
    except (OSError, ValueError, UnicodeError, RecursionError):
        return 2, {"ok": False, "code": "input_unavailable"}
    finally:
        if fd is not None:
            os.close(fd)


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        print(json.dumps({"ok": False, "code": "invalid_arguments"}, sort_keys=True))
        raise SystemExit(2)


def main(argv=None):
    p = SafeParser(description=__doc__)
    p.add_argument("root", help="trusted local project directory")
    p.add_argument("html", help="literal path relative to root")
    a = p.parse_args(argv)
    code, report = check(a.root, a.html)
    print(json.dumps(report, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
