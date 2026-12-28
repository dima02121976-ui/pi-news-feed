#!/usr/bin/env python3
"""Read-only structure check for UTF-8 CSV, TSV or semicolon-separated files."""
import argparse
import csv
import io
import json
import os
import stat
from pathlib import Path

VERSION = "0.1.0"
MAX_BYTES = 4 * 1024 * 1024
MAX_COLUMNS = 256
DELIMITERS = {"comma": ",", "semicolon": ";", "tab": "\t"}

class ShapeError(ValueError):
    pass

def read_regular(path):
    # Open nonblocking when supported, then check the opened object.
    # Avoid reading device nodes, pipes or directories. Symlinks may resolve to files.
    try:
        if not stat.S_ISREG(Path(path).stat().st_mode):
            raise ShapeError("not_regular_file")
        with os.fdopen(os.open(path, os.O_RDONLY | getattr(os,"O_NONBLOCK",0) |
                               getattr(os,"O_BINARY",0)), "rb") as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode):
                raise ShapeError("not_regular_file")
            if st.st_size > MAX_BYTES:
                raise ShapeError("file_too_large")
            raw = f.read(MAX_BYTES + 1)
    except OSError:
        raise ShapeError("file_unavailable") from None
    if len(raw) > MAX_BYTES:
        raise ShapeError("file_too_large")
    return raw

def report(code, records, expected=None, line=None, record=None):
    out = {"ok": False, "code": code, "records_checked": records}
    if expected is not None: out["expected_columns"] = expected
    if line is not None: out["physical_line_end"] = line
    if record is not None: out["record_number"] = record
    return out

def inspect(raw, delimiter="comma", header=True):
    if delimiter not in DELIMITERS:
        raise ShapeError("invalid_delimiter")
    if len(raw) > MAX_BYTES:
        raise ShapeError("file_too_large")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return report("invalid_utf8", 0)
    if "\x00" in text:
        return report("nul_byte", 0)
    expected = None
    checked = 0
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=DELIMITERS[delimiter],
                        strict=True)
    try:
        for record_number, row in enumerate(reader, 1):
            line = reader.line_num
            if not row:
                return report("empty_record", checked, expected, line, record_number)
            if len(row) > MAX_COLUMNS:
                return report("too_many_columns", checked, expected, line, record_number)
            if expected is None:
                expected = len(row)
                if header:
                    normalized = [x.strip().casefold() for x in row]
                    if any(not x for x in normalized):
                        return report("empty_header", checked, expected, line, record_number)
                    if len(set(normalized)) != len(normalized):
                        return report("duplicate_header", checked, expected, line, record_number)
            elif len(row) != expected:
                out = report("column_count_mismatch", checked, expected, line, record_number)
                out["actual_columns"] = len(row)
                return out
            checked += 1
    except csv.Error:
        return report("csv_parse_error", checked, expected, reader.line_num, checked + 1)
    if not checked:
        return report("empty_file", checked)
    return {"ok": True, "records_checked": checked, "data_records": checked - int(header),
            "columns": expected, "header_present": header, "delimiter": delimiter}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument("file")
    p.add_argument("--delimiter", choices=tuple(DELIMITERS), default="comma")
    p.add_argument("--no-header", action="store_true")
    a = p.parse_args(argv)
    try:
        result = inspect(read_regular(a.file), a.delimiter, not a.no_header)
    except ShapeError as exc:
        print(json.dumps({"ok": False, "code": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
