import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

import json_guard as guard


class GuardTests(unittest.TestCase):
    def assert_code(self, data, status, code):
        actual, report = guard.validate_bytes(data)
        self.assertEqual(actual, status)
        self.assertFalse(report["ok"])
        self.assertEqual(report["code"], code)
        return report

    def test_valid_summary(self):
        status, r = guard.validate_bytes(b'{"a":[1,true,null,{"b":2}]}')
        self.assertEqual(status, 0)
        self.assertEqual(r, {"ok": True, "root_type": "object", "objects": 2,
                             "arrays": 1, "max_container_depth": 3})

    def test_unicode(self):
        self.assertEqual(guard.validate_bytes('{"ключ":"значение"}'.encode())[0], 0)

    def test_duplicate(self):
        self.assert_code(b'{"token":1,"token":2}', 1, "duplicate_key")

    def test_escaped_duplicate(self):
        self.assert_code(b'{"a":1,"\\u0061":2}', 1, "duplicate_key")

    def test_nested_duplicate(self):
        self.assert_code(b'[{"x":0,"x":1}]', 1, "duplicate_key")

    def test_distinct_nested_keys(self):
        self.assertEqual(guard.validate_bytes(b'[{"x":1},{"x":2}]')[0], 0)

    def test_nonstandard_numbers(self):
        for value in (b"NaN", b"Infinity", b"-Infinity"):
            with self.subTest(value=value):
                self.assert_code(b'{"x":'+value+b'}', 1, "nonstandard_number")

    def test_large_valid_numbers_not_converted(self):
        for value in (b"1e999999999", b"9"*10000, b"-0.00e+12"):
            self.assertEqual(guard.validate_bytes(value), (0, {"ok":True,
                              "root_type":"number","objects":0,"arrays":0,
                              "max_container_depth":0}))

    def test_invalid_leading_zero(self):
        self.assert_code(b"01", 1, "invalid_syntax")

    def test_trailing_document(self):
        self.assert_code(b"{} {}", 1, "invalid_syntax")

    def test_trailing_comma_position(self):
        r=self.assert_code(b'{\n"a":1,\n}',1,"invalid_syntax")
        with self.assertRaises(json.JSONDecodeError) as caught:
            json.loads(b'{\n"a":1,\n}')
        self.assertEqual((r["line"], r["column"]), (caught.exception.lineno, caught.exception.colno))

    def test_invalid_utf8(self):
        self.assert_code(b'{"x":"\xff"}',1,"invalid_utf8")

    def test_bom(self):
        self.assert_code(b'\xef\xbb\xbf{}',1,"utf8_bom")

    def test_lone_surrogate_value(self):
        self.assert_code(b'"\\ud800"',1,"unpaired_surrogate")

    def test_lone_surrogate_key(self):
        self.assert_code(b'{"\\udfff":0}',1,"unpaired_surrogate")

    def test_surrogate_pair(self):
        self.assertEqual(guard.validate_bytes(b'"\\ud83d\\ude00"')[0],0)

    def test_depth_limit(self):
        good=b"["*64+b"0"+b"]"*64
        bad=b"["*65+b"0"+b"]"*65
        self.assertEqual(guard.validate_bytes(good)[1]["max_container_depth"],64)
        self.assert_code(bad,1,"nesting_limit")

    def test_parser_recursion(self):
        self.assert_code(b"["*5000+b"0"+b"]"*5000,1,"nesting_limit")

    def test_size_limit(self):
        self.assert_code(b" "*(guard.MAX_BYTES+1),2,"size_limit")

    def test_root_type(self):
        for data, kind in [(b"[]","array"),(b"{}","object"),(b"true","boolean"),
                           (b"null","null"),(b'"x"',"string"),(b"2","number")]:
            self.assertEqual(guard.validate_bytes(data)[1]["root_type"],kind)

    def test_read_only_file_and_privacy(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"test-secret-filename.json"
            p.write_bytes(b'{"secret-value":"NOT_FOR_OUTPUT"}')
            before=hashlib.sha256(p.read_bytes()).digest()
            buf=io.StringIO()
            with contextlib.redirect_stdout(buf):
                status=guard.main([str(p)])
            self.assertEqual(status,0)
            self.assertEqual(hashlib.sha256(p.read_bytes()).digest(),before)
            self.assertNotIn("NOT_FOR_OUTPUT",buf.getvalue())
            self.assertNotIn("secret",buf.getvalue())
            self.assertEqual(set(json.loads(buf.getvalue())),{"ok","root_type","objects","arrays","max_container_depth"})

    def test_missing_and_directory(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(guard.inspect_file(Path(td)/"missing")[1]["code"],"unreadable")
            self.assertEqual(guard.inspect_file(td)[1]["code"],"not_regular_file")

    def test_file_size_limit(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"large.json"
            with p.open("wb") as stream:
                stream.truncate(guard.MAX_BYTES+1)
            self.assertEqual(guard.inspect_file(p),(2,{"ok":False,"code":"size_limit"}))

    @unittest.skipUnless(hasattr(os,"mkfifo"),"FIFO support required")
    def test_fifo_rejected_without_waiting(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"fifo"
            os.mkfifo(p)
            self.assertEqual(guard.inspect_file(p),(2,{"ok":False,"code":"not_regular_file"}))


if __name__=="__main__":
    unittest.main()
